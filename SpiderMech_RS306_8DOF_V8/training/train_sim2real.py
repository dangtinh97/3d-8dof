"""Train a simulated slow-gait candidate using measured LAN FLOOR TEST timing.
Never deploy, flash, publish actions, or treat real telemetry as PPO rollouts.
"""
import argparse
import json
import hashlib
from pathlib import Path
import numpy as np
import mujoco
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.vec_env import DummyVecEnv
from train import SpiderEnv, save_atomic

HERE=Path(__file__).resolve().parent
IDS=[7,6,5,2,4,1,8,3]
SIGNS=[-1,1,-1,-1,-1,1,-1,-1]
RAD=np.pi/180


def calibrate(log:Path):
    records=[]
    for line in log.open():
        try: r=json.loads(line)
        except ValueError: continue
        if r.get('mode')=='walk_floor' and r.get('axes_confirmed') is True and r.get('action_applied') is True and r.get('ids')==IDS and r.get('signs')==SIGNS:
            if all(isinstance(r.get(k),list) and len(r[k])==8 and np.isfinite(r[k]).all() for k in ('q_rad','target_rad')): records.append(r)
    pairs=[(a,b) for a,b in zip(records,records[1:]) if b['frame']==a['frame']+1 and 100000<b['t_us']-a['t_us']<400000 and b.get('device_boot')==a.get('device_boot')]
    if len(pairs)<20: raise ValueError(f'Need at least 20 adjacent confirmed floor samples; got {len(pairs)}')
    period=np.array([(b['t_us']-a['t_us'])*1e-6 for a,b in pairs])
    q=np.array([a['q_rad'] for a,b in pairs]);nq=np.array([b['q_rad'] for a,b in pairs]);target=np.array([a['target_rad'] for a,b in pairs]);err=target-q;response=nq-q
    fits=[]
    for i,id_ in enumerate(IDS):
        mask=np.abs(err[:,i])>=.6*RAD;e=err[mask,i];d=response[mask,i]
        a=float(np.dot(e,d)/max(np.dot(e,e),1e-9)) if mask.sum()>=8 else .5
        fits.append(dict(id=id_,excited_samples=int(mask.sum()),alpha_estimate=a,alpha_used=float(np.clip(a,.1,1)),
                         median_tracking_error_deg=float(np.median(np.abs(target[:,i]-nq[:,i]))/RAD)))
    return dict(source=str(log),floor_records=len(records),adjacent_pairs=len(pairs),ids=IDS,signs=SIGNS,
                period_seconds=float(np.median(period)),period_range_seconds=[float(period.min()),float(period.max())],joints=fits,
                model='empirical one-sample response trend; not an identified servo torque/current/delay model',
                note='No real base displacement or reward in telemetry; simulation learning only.')


class HardwareEnv(SpiderEnv):
    """Firmware-like policy target pipeline with observed control interval."""
    def __init__(self,profile,scene,randomize=True):
        super().__init__('walk',episode_seconds=12,model_path=scene)
        self.profile=profile;self.randomize=randomize
        self.base_alpha=np.array([j['alpha_used'] for j in profile['joints']])
        self.steps_per_action=max(1,round(profile['period_seconds']/self.model.opt.timestep))
        self.period=self.steps_per_action*self.model.opt.timestep
        self.max_ticks=round(12/self.period)
        self.alpha=self.base_alpha.copy()
        self.floor_friction=self.model.geom_friction[self.floor].copy()
        self.sample_vel=np.zeros(8)
        self.applied=np.zeros(8)
    def _observe(self):
        rot=self.data.xmat[self.base].reshape(3,3); phase=2*np.pi*self.phase
        return np.clip(np.r_[rot[2],self.data.sensor('imu_gyro').data*.2,self.data.qpos[7:]*2,
                             self.sample_vel/6,self.previous,self.command/.08,np.sin(phase),np.cos(phase)],-10,10).astype(np.float32)
    def reset(self,*,seed=None,options=None):
        self.sample_vel=np.zeros(8);self.applied=np.zeros(8)
        super().reset(seed=seed,options={'command':.030})
        self.alpha=np.clip(self.base_alpha*(self.np_random.uniform(.85,1.15,8) if self.randomize else 1),.08,1)
        self.model.geom_friction[self.floor]=self.floor_friction*(self.np_random.uniform(.85,1.15) if self.randomize else 1)
        self.command=.030 # Firmware input; gait cadence remains intentionally slow.
        return self._observe(),{}
    def step(self,action):
        action=np.asarray(action,dtype=np.float64)
        if action.shape!=(8,) or not np.isfinite(action).all():raise ValueError('Expected eight finite joint actions')
        action=np.clip(action,-1,1)
        # policy_model.c: internal target slew and gait phase; walk_guard.c: half scale,
        # +/-8 degrees, 2 degree increment, quantized to 0.1 degree.
        wanted=np.clip(self._reference()+.18*action,-.52,.52)
        self.target+=np.clip(wanted-self.target,-.12,.12)
        limited=np.clip(self.target*.5,-8*RAD,8*RAD)
        limited=np.round(limited/(.1*RAD))*(.1*RAD)
        self.applied+=np.clip(limited-self.applied,-2*RAD,2*RAD)
        previous_q=self.data.qpos[7:].copy();previous_pos=self.data.qpos[:2].copy()
        # Approximate measured one-interval tracking via a commanded position;
        # MuJoCo, not a forced state overwrite, determines the contact dynamics.
        self.data.ctrl[:]=previous_q+self.alpha*(self.applied-previous_q)
        mujoco.mj_step(self.model,self.data,nstep=self.steps_per_action)
        self.sample_vel=(self.data.qpos[7:]-previous_q)/self.period
        vx,vy=(self.data.qpos[:2]-previous_pos)/self.period
        self.phase=(self.phase+1.55*.02)%1.;self.ticks+=1
        up=float(self.data.xmat[self.base,8]);height=float(self.data.qpos[2]);gyro=self.data.sensor('imu_gyro').data
        belly=any(self.belly in (c.geom1,c.geom2) and self.floor in (c.geom1,c.geom2) for c in self.data.contact[:self.data.ncon])
        fall=bool(up<.93969 or height<.038 or belly or np.dot(gyro,gyro)>6.25 or np.max(np.abs(self.data.qpos[7:]))>12*RAD)
        # Physical speed goal is deliberately smaller than the firmware's internal reference.
        reward=1.2*up+.6*np.exp(-((height-self.home_height)/.025)**2)+.65*np.exp(-((vx-.005)/.012)**2)
        reward+=.8*np.clip(vx/.01,-1,1)-1.5*np.clip(abs(vy)/.01,0,2)-.08*np.mean((action-self.previous)**2)-.03*np.mean(action**2)-.08*np.dot(gyro,gyro)
        if fall:reward-=8
        self.previous=action
        return self._observe(),float(reward),fall,self.ticks>=self.max_ticks,dict(fall=fall,x_m=float(self.data.qpos[0]),y_m=float(self.data.qpos[1]),upright=up,height_m=height,vx_m_s=float(vx))


def evaluate(policy,profile,scene,seeds=(301,302,303,304,305)):
    env=HardwareEnv(profile,scene,randomize=True);rows=[]
    for seed in seeds:
        obs,_=env.reset(seed=seed);reward=0
        while True:
            action=policy.predict(obs,deterministic=True)[0] if policy else np.zeros(8)
            obs,r,fall,end,info=env.step(action);reward+=r
            if fall or end:break
        rows.append(dict(seed=seed,fall=fall,seconds=round(env.ticks*env.period,3),x_m=info['x_m'],y_m=info['y_m'],reward=reward))
    env.close()
    return dict(episodes=rows,falls=sum(x['fall'] for x in rows),forward_m=float(np.mean([x['x_m'] for x in rows])),lateral_m=float(np.mean([abs(x['y_m']) for x in rows])),mean_reward=float(np.mean([x['reward'] for x in rows])))

class Select(BaseCallback):
    def __init__(self,profile,scene,out):
        super().__init__();self.profile=profile;self.scene=scene;self.out=out;self.best=None;self.best_step=0
    def _on_step(self):return True
    def _on_rollout_start(self):
        if self.num_timesteps and self.num_timesteps%2048==0:self.record()
    def record(self):
        result=evaluate(self.model,self.profile,self.scene,(101,102,103,104,105));key=(-result['falls'],result['mean_reward'])
        print(f'[CALIBRATED PPO] {self.num_timesteps} steps | falls {result["falls"]}/5 | forward {result["forward_m"]*1000:.1f} mm/12s | reward {result["mean_reward"]:.1f}',flush=True)
        save_atomic(self.model,self.out/'live.zip')
        if self.best is None or key>self.best:self.best=key;self.best_step=self.num_timesteps;save_atomic(self.model,self.out/'candidate.zip')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--log',type=Path,required=True);p.add_argument('--scene',type=Path,required=True);p.add_argument('--resume',type=Path,default=HERE/'walk/policy.zip');p.add_argument('--out',type=Path,required=True);p.add_argument('--steps',type=int,default=8192);a=p.parse_args()
    if a.steps<512:p.error('--steps must be >=512')
    torch.set_num_threads(1);a.out.mkdir(parents=True,exist_ok=False)
    profile=calibrate(a.log);meta=json.loads(a.scene.with_name('model.json').read_text());profile['cad_hash']=meta['cad_sha256'];profile['current_draft_hash']=hashlib.sha256((HERE.parent/'Draft.FCStd').read_bytes()).hexdigest();profile['cad_hash_matches']=profile['cad_hash']==profile['current_draft_hash'];profile['scene']=str(a.scene.resolve());(a.out/'hardware_profile.json').write_text(json.dumps(profile,indent=2)+'\n')
    print(f'Actual FLOOR TEST: {profile["adjacent_pairs"]} valid adjacent pairs, {profile["period_seconds"]*1000:.1f}ms/update. CAD hash match: {profile["cad_hash_matches"]}',flush=True)
    env=DummyVecEnv([lambda:HardwareEnv(profile,a.scene) for _ in range(4)]);model=PPO.load(str(a.resume),env=env,device='cpu',n_steps=128,batch_size=64,n_epochs=5,learning_rate=2e-4,gamma=.985)
    baseline=evaluate(model,profile,a.scene);print(f'Before learning: {baseline["falls"]}/5 falls, {baseline["forward_m"]*1000:.1f}mm forward/12s',flush=True)
    cb=Select(profile,a.scene,a.out);cb.model=model;cb.num_timesteps=0;cb.record()
    model.learn(total_timesteps=a.steps,callback=cb);cb.record();selected=PPO.load(str(a.out/'candidate.zip'),device='cpu');result=evaluate(selected,profile,a.scene)
    report=dict(baseline=baseline,candidate=result,selected_step=cb.best_step,train_steps=model.num_timesteps,hardware_verified=False,warning='Simulation only; current mesh, simplified contacts, approximate servo response; no automatic deployment.')
    (a.out/'evaluation.json').write_text(json.dumps(report,indent=2)+'\n');print(f'Selected candidate: {result["falls"]}/5 falls, {result["forward_m"]*1000:.1f}mm/12s. Not deployed.',flush=True);env.close()

if __name__=='__main__':main()
