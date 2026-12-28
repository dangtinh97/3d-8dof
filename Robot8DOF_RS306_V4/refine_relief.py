"""Attempt local trajectory reoptimization on the sole relief variant."""
from pathlib import Path
import json,sys
import numpy as np
H=Path(__file__).resolve().parent;F=H/'skid_relief';S=H/'skid'
sys.path.insert(0,str(H.parent/'Robot8DOF_RS306_V2'/'simulation'))
from recovery_check import Probe
wide=json.loads((S/'wide_experiment.json').read_text());ref=json.loads((S/'refined_side.json').read_text())
lo=np.deg2rad(wide['lo_deg']);hi=np.deg2rad(wide['hi_deg'])
out={'warning':'Simulation only, hypothetical larger ranges, independently check CAD before any hardware testing','results':[]}
for pose in ('left','right'):
    r=next(v for v in (wide if pose=='left' else ref)['results'] if v['pose']==pose)
    p=Probe(pose,42,model_path=F/'scene.xml');p.env.low=p.lo=lo;p.env.high=p.hi=hi;p.env.model.jnt_range[p.env.ids]=np.column_stack([lo,hi])
    rng=np.random.default_rng(168);elite=[]
    def test(q,d):
        x=p.trial(q,d,hold=3.)
        elite.append((x['score'],x,q.copy(),d.copy()));elite.sort(key=lambda v:v[0],reverse=True);del elite[8:];return x
    x=test(np.deg2rad(r['target_deg']),np.array(r['durations_s']))
    for i in range(119):
        if x['success']:break
        _,_,q0,d0=elite[rng.integers(min(4,len(elite)))];sig=(hi-lo)*(.08 if i<80 else .04)
        q=np.clip(q0+rng.normal(0,sig,q0.shape),lo,hi);d=np.clip(d0+rng.normal(0,.055,d0.shape),.18,.95)
        x=test(q,d)
    _,v,q,d=elite[0];p.env.close()
    out['results'].append(dict(pose=pose,trial_count=i+2,hold_s=3.,target_deg=np.rad2deg(q).tolist(),durations_s=d.tolist(),**v))
    (F/'refined_relief.json').write_text(json.dumps(out,indent=2));print(pose,v['success'],v['peak_up'],v['peak_height_m'],v['stable_final_s'],flush=True)
