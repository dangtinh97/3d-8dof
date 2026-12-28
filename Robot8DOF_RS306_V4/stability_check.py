"""Five-seed neutral home controller benchmark on each actual CAD V4."""
from pathlib import Path
import json,sys
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'Robot8DOF_RS306_V2'/'simulation'))
from biped_env import BipedEnv
r={}
for name in ('compact','skid'):
    e=BipedEnv('stand',model_path=H/name/'scene.xml',max_seconds=4,reset_noise=.08)
    row={}
    for force in (0.,.8,1.2,1.6):
        total=passed=0
        for seed in range(71,76):
            for direction in [(0,0)] if not force else [(1,0),(-1,0),(0,1),(0,-1)]:
                e.reset(seed=seed)
                for k in range(200):
                    if force and k==50:e.shove(direction,force,.15)
                    _,_,done,tr,info=e.step(np.zeros(8))
                    if done or tr:break
                total+=1;passed+=not done
        row[str(force)]=dict(total=total,survived=passed)
    e.close();r[name]=row;print(name,row,flush=True)
(H/'stability_report.json').write_text(json.dumps(dict(controller='home PD, no trained policy',seeds=list(range(71,76)),push_duration_s=.15,episode_s=4,results=r),indent=2))
