"""Local trajectory search for face-down/back-down wide experiments."""
from pathlib import Path
import json,sys
import numpy as np
H=Path(__file__).resolve().parent;F=H/'skid'
sys.path.insert(0,str(H.parent/'Robot8DOF_RS306_V2'/'simulation'))
from recovery_check import Probe
data=json.loads((F/'wide_experiment.json').read_text());lo=np.deg2rad(data['lo_deg']);hi=np.deg2rad(data['hi_deg'])
out={'warning':'Unverified expanded combined joint limits; simulation only','results':[]}
for pose in ('supine','prone'):
    r=next(x for x in data['results'] if x['pose']==pose)
    p=Probe(pose,42,model_path=F/'scene.xml');p.env.low=p.lo=lo;p.env.high=p.hi=hi;p.env.model.jnt_range[p.env.ids]=np.column_stack([lo,hi])
    rng=np.random.default_rng(2468);elite=[];n=0
    def test(q,d):
        nonlocal_dummy=None
        x=p.trial(q,d,hold=3.)
        elite.append((x['score'],x,q.copy(),d.copy()));elite.sort(key=lambda v:v[0],reverse=True);del elite[8:]
        return x
    q=np.deg2rad(r['target_deg']);d=np.array(r['durations_s'])
    x=test(q,d)
    for i in range(159):
        if x['success']:break
        _,_,q0,d0=elite[rng.integers(min(4,len(elite)))];sig=(hi-lo)*(.105 if i<100 else .05)
        q=np.clip(q0+rng.normal(0,sig,q0.shape),lo,hi);d=np.clip(d0+rng.normal(0,.075,d0.shape),.18,.95)
        x=test(q,d)
    _,v,q,d=elite[0];p.env.close()
    out['results'].append(dict(pose=pose,trial_count=i+2,hold_s=3.,target_deg=np.rad2deg(q).tolist(),durations_s=d.tolist(),**v))
    (F/'refined_front_back.json').write_text(json.dumps(out,indent=2));print(pose,v['success'],v['peak_up'],v['peak_height_m'],v['stable_final_s'],flush=True)
