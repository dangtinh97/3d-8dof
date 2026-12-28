"""Deterministic V3 stand jitter and force-response comparison."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import torch
HERE=Path(__file__).resolve().parent;V2=HERE.parent/'Robot8DOF_RS306_V2'/'simulation'
sys.path.insert(0,str(V2))
from biped_env import BipedEnv
from stable_baselines3 import PPO
def evaluate(scene,policy,seed=42):
    actor=PPO.load(str(policy),device='cpu') if policy else None
    e=BipedEnv('stand',model_path=scene,max_seconds=5)
    def episode(force=0.,direction=(0.,0.)):
        o,_=e.reset(seed=seed);vel=[];jv=[];u=[]
        for k in range(250):
            if force and k==50:e.shove(direction,force,.15)
            a=actor.predict(o,deterministic=True)[0] if actor else np.zeros(8)
            o,r,end,cut,info=e.step(a)
            if k>=50:
                vel.append(e.data.qvel[:6].copy());jv.append(e.data.qvel[e.vaddr].copy());u.append(info['upright'])
            if end or cut:break
        rms=lambda x:float(np.sqrt(np.mean(np.asarray(x)**2))) if len(x) else None
        v=np.asarray(vel)
        return {'survived':not end,'reason':info['reason'],'duration_s':e.t*e.dt,
                'base_velocity_rms_m_s':rms(v[:,:3]) if len(v) else None,
                'base_angular_rms_rad_s':rms(v[:,3:]) if len(v) else None,
                'joint_angular_rms_rad_s':rms(jv),'minimum_upright':min(u) if u else None,
                'drift_m':float(np.linalg.norm(e.data.qpos[:2]))}
    out={'checkpoint':str(policy) if policy else 'home PD','steps':actor.num_timesteps if actor else 0,
         'stationary':episode(),'pushes':{}}
    dirs={'I_forward':(1,0),'K_back':(-1,0),'J_left':(0,1),'L_right':(0,-1)}
    for force in (.8,1.2,1.6,2.,2.5):
        p={n:episode(force,d) for n,d in dirs.items()}
        out['pushes'][str(force)]={'survived':sum(x['survived'] for x in p.values()),'total':4,'directions':p}
    e.close();return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--design',choices=['compact','mid'],default='compact')
    p.add_argument('--policy',type=Path,action='append',default=[]);p.add_argument('--output',type=Path,default=HERE/'stability_report.json')
    a=p.parse_args();torch.set_num_threads(1)
    scene=HERE/a.design/'scene.xml';rows=[]
    for policy in [None,*a.policy]:
        r=evaluate(scene,policy);rows.append(r)
        print(f"{r['checkpoint']} {r['steps']} steps: joint RMS={r['stationary']['joint_angular_rms_rad_s']}, pushes="+str({k:v['survived'] for k,v in r['pushes'].items()}),flush=True)
    a.output.write_text(json.dumps({'design':a.design,'seed':42,'test_duration_s':5.,'push_duration_s':.15,'results':rows},indent=2))
if __name__=='__main__':main()
