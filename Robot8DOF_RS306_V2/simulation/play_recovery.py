"""Evaluate or visually inspect recovery from a chosen starting pose."""
import argparse,json,time
from pathlib import Path
import numpy as np
import torch
from stable_baselines3 import PPO
from recovery_env import RecoveryEnv,RECOVERY_SCHEMA
from recovery_check import POSES

def main():
    p=argparse.ArgumentParser()
    src=p.add_mutually_exclusive_group();src.add_argument('--policy',type=Path);src.add_argument('--watch-run',type=Path)
    p.add_argument('--output',type=Path)
    p.add_argument('--pose',choices=[*POSES,'near','all'],default='all')
    p.add_argument('--model-path',type=Path)
    p.add_argument('--episodes',type=int,default=3)
    p.add_argument('--seconds',type=float,default=6.)
    p.add_argument('--seed',type=int,default=1000)
    p.add_argument('--headless',action='store_true')
    a=p.parse_args()
    if a.episodes<1 or a.seconds<1:p.error('invalid episodes/seconds')
    torch.set_num_threads(1)
    m=None;watcher=None;meta={}
    if a.watch_run:
        from live_checkpoint import Watcher,manifest
        meta=manifest(a.watch_run)
        if meta.get('observation_schema')!=RECOVERY_SCHEMA:p.error('not a recovery run')
        watcher=Watcher(a.watch_run);watcher.poll(force=True);m=watcher.model
    if a.policy:
        manifests=[a.policy.parent/'run.json',a.policy.parent.parent/'run.json']
        mp=next((x for x in manifests if x.is_file()),None)
        meta=json.loads(mp.read_text()) if mp else {}
        if meta.get('observation_schema')!=RECOVERY_SCHEMA:
            p.error('requires a recovery run manifest; walk policy is incompatible')
        m=PPO.load(str(a.policy),device='cpu')
    e=RecoveryEnv('mixed',render_mode=None if a.headless else 'human',max_seconds=a.seconds,model_path=a.model_path or meta.get('model_path'))
    poses=[*POSES,'near'] if a.pose=='all' else [a.pose]
    results=[]
    try:
        while True:
            for pose in poses:
                wins=0
                for k in range(a.episodes):
                    obs,_=e.reset(seed=a.seed+k,options={'pose':pose})
                    done=False;info={}
                    if not a.headless:e.render()
                    while not done:
                        if e.viewer and not e.viewer.is_running():return
                        if watcher and watcher.poll():m=watcher.model
                        tic=time.monotonic()
                        act=m.predict(obs,deterministic=True)[0] if m is not None else np.zeros(8)
                        obs,_,end,trunc,info=e.step(act);done=end or trunc
                        if not a.headless:time.sleep(max(0,e.dt-(time.monotonic()-tic)))
                    wins+=int(info['success'])
                    results.append({'pose':pose,'seed':a.seed+k,'success':bool(info['success']),'reason':info['reason'],
                                    'duration_s':e.t*e.dt,'final_up':info.get('upright_signed',0),'height_m':info['height_m']})
                    print(f"{pose} {k+1}: {info['reason']} t={e.t*e.dt:.2f}s up={info.get('upright_signed',0):.2f} h={info['height_m']:.3f}",flush=True)
                print(f'{pose}: {wins}/{a.episodes} recovered',flush=True)
            if not watcher or a.headless:break
            results.clear()
    finally:
        e.close()
        if a.output:a.output.write_text(json.dumps({'policy':str(a.policy) if a.policy else 'home reference','results':results},indent=2))
if __name__=='__main__':main()
