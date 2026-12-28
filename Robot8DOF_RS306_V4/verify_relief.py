"""Revalidate original side get-up trajectories on modified sole geometry."""
from pathlib import Path
import sys,json,argparse,time
import numpy as np
H=Path(__file__).resolve().parent;F=H/'skid_relief';S=H/'skid'
sys.path.insert(0,str(H.parent/'Robot8DOF_RS306_V2'/'simulation'))
from recovery_check import Probe
def main():
    p=argparse.ArgumentParser();p.add_argument('--replay',choices=['left','right']);p.add_argument('--refined',action='store_true');a=p.parse_args()
    wide=json.loads((S/'wide_experiment.json').read_text());ref=json.loads((S/'refined_side.json').read_text())
    lo=np.deg2rad(wide['lo_deg']);hi=np.deg2rad(wide['hi_deg'])
    out={'warning':'Hypothetical wider range; no hardware application','results':[]}
    for pose in [a.replay] if a.replay else ['left','right']:
        t=next(r for r in (wide if pose=='left' else ref)['results'] if r['pose']==pose)
        if a.refined:
            t=next(r for r in json.loads((F/'refined_relief.json').read_text())['results'] if r['pose']==pose)
        q=np.deg2rad(t['target_deg']);d=t['durations_s'];results=[]
        for seed,noise in [(42,0.)] if a.replay else [(42,0.),(71,3.),(72,3.),(73,3.),(74,3.),(75,3.)]:
            e=Probe(pose,seed,noise,model_path=F/'scene.xml');e.env.low=e.lo=lo;e.env.high=e.hi=hi;e.env.model.jnt_range[e.env.ids]=np.column_stack([lo,hi]);trace=[]
            if a.replay:e.env.render_mode='human';e.env.render()
            def sample(env):
                if seed==42:trace.append(np.rad2deg(env.data.qpos[env.qaddr]).tolist())
                if a.replay:
                    if not env.viewer.is_running():raise KeyboardInterrupt
                    env.render();time.sleep(env.dt)
            try:
                r=e.trial(q,d,hold=3.,render=sample);results.append(dict(seed=seed,noise_deg=noise,**r));print(pose,seed,r['success'],r['stable_final_s'],flush=True)
                if seed==42 and not a.replay:(F/f'{"refined" if a.refined else "wide"}_trace_{pose}.json').write_text(json.dumps(dict(dt=.02,angles_deg=trace)))
                if a.replay:
                    while e.env.viewer.is_running():e.env.render();time.sleep(.05)
            except KeyboardInterrupt:pass
            finally:e.env.close()
        out['results'].append(dict(pose=pose,target_deg=np.rad2deg(q).tolist(),durations_s=d,hold_s=3.,passed=sum(v['success'] for v in results),total=len(results),runs=results))
    if not a.replay:(F/('refined_verification.json' if a.refined else 'wide_verification.json')).write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
