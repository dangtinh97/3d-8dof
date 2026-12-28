"""Reduce wide-trial knee/ankle over-folding and optimize mirrored right fall.
Candidate acceptance here is physics only; independent BRep trace check follows.
"""
from pathlib import Path
import sys,json,itertools
import numpy as np
H=Path(__file__).resolve().parent;F=H/'skid'
sys.path.insert(0,str(H.parent/'Robot8DOF_RS306_V2'/'simulation'))
from recovery_check import Probe
data=json.loads((F/'wide_experiment.json').read_text());r=next(x for x in data['results'] if x['pose']=='left')
q0=np.array(r['target_deg']);d0=np.array(r['durations_s']);lo=np.deg2rad(data['lo_deg']);hi=np.deg2rad(data['hi_deg'])
def make(pose,seed,noise):
    p=Probe(pose,seed,noise=noise,model_path=F/'scene.xml')
    p.env.low=p.lo=lo;p.env.high=p.hi=hi;p.env.model.jnt_range[p.env.ids]=np.column_stack([lo,hi])
    return p
out={'note':'Simulation only - bounded experimental travel; independent BRep check required','results':[]}
for pose in ('left','right'):
    q=q0.copy()
    if pose=='right':q=q[:,[4,5,6,7,0,1,2,3]];q[:,[0,4]]*=-1
    k=6 if pose=='left' else 2;an=k+1
    p=make(pose,42,0.)
    candidates=[]
    for knee,ankle in itertools.product([-100,-105,-110,-115],[-35,-40,-45,-50]):
        t=q.copy();t[2,k]=knee;t[2,an]=ankle
        r=p.trial(np.deg2rad(t),d0,hold=3.)
        if r['success']:candidates.append((t,d0.copy(),r))
    print(pose,'grid success',len(candidates),flush=True)
    if not candidates:
        rng=np.random.default_rng(343);elite=[]
        def test(t,d):
            x=p.trial(np.deg2rad(t),d,hold=3.)
            elite.append((x['score'],t.copy(),d.copy(),x));elite.sort(key=lambda e:e[0],reverse=True);del elite[8:]
            return x
        test(q,d0)
        for i in range(144):
            _,t,d,_=elite[rng.integers(min(4,len(elite)))];t=np.clip(t+rng.normal(0,5 if i<100 else 2,t.shape),np.rad2deg(lo),np.rad2deg(hi));d=np.clip(d+rng.normal(0,.045,d.shape),.20,.85)
            x=test(t,d)
            if x['success']:
                candidates.append((t,d,x))
                if len(candidates)>=4:break
    p.env.close()
    if not candidates:continue
    # Prefer successful smaller-fold candidate and verify multiple starts.
    candidates.sort(key=lambda v:abs(v[0][2,k])+abs(v[0][2,an]))
    winner=None
    for t,d,r in candidates[:5]:
        checks=[];trace=[]
        for seed,noise in [(42,0),(71,3),(72,3),(73,3),(74,3),(75,3)]:
            p=make(pose,seed,noise)
            def sample(e):
                if seed==42:trace.append(np.rad2deg(e.data.qpos[e.qaddr]).tolist())
            x=p.trial(np.deg2rad(t),d,hold=3.,render=sample)
            checks.append(dict(seed=seed,noise_deg=noise,**x));p.env.close()
        passed=sum(x['success'] for x in checks);print(pose,'fold',t[2,k],t[2,an],passed,'/6',flush=True)
        if winner is None or passed>winner[0]:winner=(passed,t,d,checks,trace)
        if passed==6:break
    passed,t,d,checks,trace=winner
    out['results'].append(dict(pose=pose,target_deg=t.tolist(),durations_s=d.tolist(),hold_s=3.,passed=passed,total=len(checks),runs=checks))
    (F/f'refined_trace_{pose}.json').write_text(json.dumps(dict(dt=.02,angles_deg=trace)))
    (F/'refined_side.json').write_text(json.dumps(out,indent=2))
