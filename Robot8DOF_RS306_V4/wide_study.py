"""Hypothetical wider joint travel experiment. NOT a hardware angle configuration.
Uses identical CAD collision proxies, servo torque/speed and mass; no external force.
"""
import argparse,sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Robot8DOF_RS306_V2'/'simulation'))
from recovery_check import Probe,seeds
def study(name,pose,n=200,seed=42):
    probe=Probe(pose,seed,model_path=HERE/name/'scene.xml')
    # Geometric isolated CAD sweep is not confirmation of combined/cable/servo travel.
    lo=np.deg2rad([-7,-105,-115,-95,-45,-105,-115,-95])
    hi=np.deg2rad([45,105,115,95,7,105,115,95])
    e=probe.env;e.low=lo;e.high=hi;e.model.jnt_range[e.ids]=np.column_stack([lo,hi])
    probe.lo=lo;probe.hi=hi
    rng=np.random.default_rng(seed)
    best=[];trials=0
    def run(q,d):
        nonlocal trials
        r=probe.trial(q,d,hold=1.5);trials+=1
        best.append((r['score'],r,q.copy(),d.copy()))
        best.sort(key=lambda x:x[0],reverse=True);del best[12:]
        return r
    def symmetric(roll,hip,knee,ankle):return np.deg2rad([roll,hip,knee,ankle,-roll,hip,knee,ankle])
    # Large tuck, rock, and extend sequences mirrored sagittally. Include
    # asymmetric legs (one foot gains contact while the other pushes).
    tuck=symmetric(0,-95,110,-15);reverse=symmetric(0,95,-110,15)
    squat=symmetric(0,-60,110,-50);back=symmetric(0,60,-110,50)
    ext=symmetric(0,0,0,0);splay=symmetric(40,-85,105,-30)
    for a,b in [(tuck,squat),(reverse,back),(reverse,squat),(tuck,back),(splay,squat),(tuck,ext),(reverse,ext)]:
        for ds in ([.55,.6,.5,.55],[.30,.4,.4,.4]):
            q=np.array([a,b,probe.home,probe.home])
            if run(np.clip(q,lo,hi),np.array(ds))['success']:break
            q[0,4:]=reverse[4:] if np.allclose(a,tuck) else tuck[4:]
            if run(np.clip(q,lo,hi),np.array(ds))['success']:break
        if best[0][1]['success']:break
    while trials<n and not best[0][1]['success']:
        if trials%7==0:
            q=rng.uniform(lo,hi,(4,8));d=rng.uniform(.24,.65,4)
        else:
            _,_,q0,d0=best[rng.integers(min(6,len(best)))];q=q0.copy();d=d0.copy()
            sig=(hi-lo)*(.22 if trials<n*.65 else .11)
            q+=rng.normal(0,sig,q.shape)
            if trials%3==0: d+=rng.normal(0,.10,4)
            q=np.clip(q,lo,hi);d=np.clip(d,.18,.85)
        run(q,d)
    _,r,q,d=best[0]
    probe.env.close()
    out=dict(pose=pose,trials=trials,target_deg=np.rad2deg(q).tolist(),durations_s=d.tolist(),hold_s=1.5,**r)
    print(name,pose,trials,'success',r['success'],'peak up',round(r['peak_up'],3),'height',round(r['peak_height_m'],3),'stable',r['stable_final_s'],flush=True)
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--trials',type=int,default=192);p.add_argument('--design',choices=['compact','skid','all'],default='all');p.add_argument('--pose',choices=['prone','supine','left','right','all'],default='all');a=p.parse_args()
    for n in ('skid','compact') if a.design=='all' else (a.design,):
        report={'warning':'Hypothetical combined range; not approved or used in runnable scene','lo_deg':[-7,-105,-115,-95,-45,-105,-115,-95],'hi_deg':[45,105,115,95,7,105,115,95],'results':[]}
        for pose in ('supine','prone','left','right') if a.pose=='all' else (a.pose,):
            report['results'].append(study(n,pose,a.trials))
            (HERE/n/'wide_experiment.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
