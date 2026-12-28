"""Evaluate actual simulated trajectories and checkpoint success rates."""
import argparse,json
from pathlib import Path
import numpy as np
from biped_env import BipedEnv

def evaluate(policy=None,task='stand',episodes=10,vx=0.,yaw=0.,randomize=False,seconds=10.,
             seed=10000,gait_strength=1.,pushes=False,reset_noise=0.,model_path=None):
    if episodes<1 or seconds<=0:raise ValueError('positive episodes and seconds required')
    model=None
    if policy:
        from control import require_walk_actor
        require_walk_actor(policy)
        from stable_baselines3 import PPO
        model=PPO.load(str(policy),device='cpu')
    env=BipedEnv(task,randomize,max_seconds=seconds,gait_strength=gait_strength,
                 pushes=pushes,reset_noise=reset_noise,model_path=model_path)
    stats=[]
    try:
        for e in range(episodes):
            obs,_=env.reset(seed=seed+e,options={'command':[vx,yaw]})
            end=cut=False;xs=[];yaws=[];score=0.;uprights=[];effort=[];contacts=[]
            while not(end or cut):
                act=model.predict(obs,deterministic=True)[0] if model else np.zeros(8)
                obs,r,end,cut,info=env.step(act)
                xs.append(info['vx_m_s']);yaws.append(info['yaw_rad_s']);uprights.append(info['upright'])
                effort.append(info['effort_w']);contacts.append(info['foot_contacts']);score+=r
            stats.append({'episode':e,'fall':bool(end),'duration_s':env.t*env.dt,
                          'mean_vx_m_s':float(np.mean(xs)),'mean_yaw_rad_s':float(np.mean(yaws)),
                          'mean_upright':float(np.mean(uprights)),'mean_power_w':float(np.mean(effort)),
                          'mean_feet_touching':float(np.mean(contacts)),'reason':info['reason'],
                          'reward':float(score)})
    finally:env.close()
    return {'policy':str(policy) if policy else 'zero residual baseline','task':task,
            'episodes':stats,'fall_rate':sum(x['fall'] for x in stats)/len(stats),
            'survival_rate':sum(not x['fall'] for x in stats)/len(stats),
            'mean_duration_s':float(np.mean([x['duration_s'] for x in stats])),
            'mean_vx_m_s':float(np.mean([x['mean_vx_m_s'] for x in stats])),
            'command_vx_m_s':vx,'command_yaw_rad_s':yaw,
            'mean_upright':float(np.mean([x['mean_upright'] for x in stats])),
            'randomize':bool(randomize),'pushes':bool(pushes)}

def main():
    p=argparse.ArgumentParser();p.add_argument('--policy',type=Path)
    p.add_argument('--task',default='stand',choices=['stand','walk']);p.add_argument('--model-path',type=Path)
    p.add_argument('--episodes',type=int,default=10);p.add_argument('--vx',type=float,default=0.)
    p.add_argument('--yaw',type=float,default=0.);p.add_argument('--randomize',action='store_true')
    p.add_argument('--seconds',type=float,default=10.);p.add_argument('--seed',type=int,default=10000)
    p.add_argument('--gait-strength',type=float,default=1.);p.add_argument('--pushes',action='store_true')
    p.add_argument('--reset-noise',type=float,default=0.);p.add_argument('--output',type=Path)
    a=p.parse_args();out=a.output;kwargs=vars(a);kwargs.pop('output')
    result=evaluate(**kwargs)
    if out:
        out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
