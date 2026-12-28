"""Refine a promising trajectory and try closed-loop standing transition."""
import argparse,json,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
V2=HERE.parent/'Robot8DOF_RS306_V2'/'simulation'
sys.path.insert(0,str(V2))
from recovery_check import Probe
from control import targets
from stable_baselines3 import PPO
import torch
def main():
    a=argparse.ArgumentParser();a.add_argument('--trials',type=int,default=180)
    a.add_argument('--pose',choices=['prone','supine','left','right'],default='supine')
    a.add_argument('--replay',action='store_true');x=a.parse_args()
    torch.set_num_threads(1)
    path=HERE/'study_deep_wide.json';raw=json.loads(path.read_text())
    r=next(r for r in raw['candidates'][0]['results'] if r['pose']==x.pose)
    p=Probe(x.pose,42,variant='wide',model_path=HERE/'concepts'/'deep.xml')
    stand=PPO.load(str(V2/'runs/first/stand/best/best_model.zip'),device='cpu')
    def stabilize(e):
        a=stand.predict(e._obs(),deterministic=True)[0];e.prev=a.copy()
        return targets(a,0.,[0,0],0.)
    out=HERE/('refined_'+x.pose+'.json')
    if x.replay:
        import time
        q=json.loads(out.read_text());p.env.render_mode='human';p.env.render()
        def render(e):e.render();time.sleep(e.dt)
        try:
            print(p.trial(np.deg2rad(q['target_deg']),q['durations_s'],hold=2.,render=render,
                          stabilizer=stabilize if q['use_stabilizer'] else None))
            while p.env.viewer.is_running():p.env.render();time.sleep(.05)
        finally:p.env.close()
        return
    seedq=np.vstack([np.deg2rad(r['target_deg']),p.home]);seedt=np.r_[r['durations_s'],.35]
    rng=np.random.default_rng(31415);elite=[]
    def test(q,t,stab):
        v=p.trial(q,t,hold=2.,stabilizer=stabilize if stab else None)
        elite.append((v['score'],v,q.copy(),t.copy(),stab));elite.sort(key=lambda r:r[0],reverse=True);del elite[8:]
        return v
    for b in (False,True):
        test(seedq,seedt,b)
    for i in range(x.trials-2):
        base=elite[rng.integers(min(4,len(elite)))]
        _,_,q,t,stab=base
        if i%5==0:stab=not stab
        sigma=(p.hi-p.lo)*(.13 if i<x.trials*.7 else .06)
        q=np.clip(q+rng.normal(0,sigma,(4,8)),p.lo,p.hi)
        t=np.clip(t+rng.normal(0,.09,4),.18,1.15)
        v=test(q,t,stab)
        if v['success']:break
    score,v,q,t,stab=elite[0]
    result={**v,'target_deg':np.rad2deg(q).tolist(),'durations_s':t.tolist(),'use_stabilizer':bool(stab),'pose':x.pose,'trials':i+3}
    out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2),flush=True)
    p.env.close()
if __name__=='__main__':main()
