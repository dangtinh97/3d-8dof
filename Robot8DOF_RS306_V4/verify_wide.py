"""Recheck the most promising wide-range experiment; no real servo control.
Mirrors a left-fall trajectory for a right fall, verifies perturbed starts.
"""
from pathlib import Path
import sys,json,argparse,time
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'Robot8DOF_RS306_V2'/'simulation'))
from recovery_check import Probe
def main():
    p=argparse.ArgumentParser();p.add_argument('--replay',choices=['left','right']);p.add_argument('--design',choices=['skid','compact'],default='skid')
    a=p.parse_args();folder=H/a.design
    data=json.loads((folder/'wide_experiment.json').read_text())
    r=next(v for v in data['results'] if v['pose']=='left')
    q0=np.deg2rad(r['target_deg']);d=r['durations_s'];lo=np.deg2rad(data['lo_deg']);hi=np.deg2rad(data['hi_deg'])
    result={'warning':'experimental larger angles, not hardware validated','source':'wide_experiment left; mirror right, extend final home hold to 3 s','results':[]}
    for pose in [a.replay] if a.replay else ['left','right']:
        q=q0.copy()
        if pose=='right':q=q[:,[4,5,6,7,0,1,2,3]];q[:,[0,4]]*=-1
        if a.replay and pose=='right' and (folder/'refined_side.json').is_file():
            refined=next((v for v in json.loads((folder/'refined_side.json').read_text())['results'] if v['pose']=='right'),None)
            if refined is not None:q=np.deg2rad(refined['target_deg']);d=refined['durations_s']
        if a.replay:print('SIMULATION ONLY: expanded angles; sampled CAD interference / hardware fit not cleared.',flush=True)
        for seed,noise in [(42,0.)] if a.replay else [(42,0.),(71,3.),(72,3.),(73,3.),(74,3.),(75,3.)]:
            probe=Probe(pose,seed,noise=noise,model_path=folder/'scene.xml')
            probe.env.low=probe.lo=lo;probe.env.high=probe.hi=hi
            probe.env.model.jnt_range[probe.env.ids]=np.column_stack([lo,hi])
            trace=[]
            def sample(e):
                trace.append(np.rad2deg(e.data.qpos[e.qaddr]).tolist())
                if a.replay:
                    if not e.viewer.is_running():raise KeyboardInterrupt
                    e.render();time.sleep(e.dt)
            if a.replay:probe.env.render_mode='human';probe.env.render()
            try:
                v=probe.trial(q,d,hold=3.,render=sample)
                result['results'].append(dict(pose=pose,seed=seed,noise_deg=noise,target_deg=np.rad2deg(q).tolist(),durations_s=d,hold_s=3.,**v))
                print(pose,seed,'success',v['success'],'stable',v['stable_final_s'],flush=True)
                if seed==42 and not a.replay:
                    (folder/f'wide_trace_{pose}.json').write_text(json.dumps(dict(angles_deg=trace,dt=probe.dt)))
                if a.replay:
                    while probe.env.viewer.is_running():probe.env.render();time.sleep(.05)
            except KeyboardInterrupt:pass
            finally:probe.env.close()
    if not a.replay:(folder/'wide_verification.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
