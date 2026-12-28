"""Test/visualize bounded powered recovery with the actual V4 model.
No resetting, lifting, or extra forces between the initial fallen pose and success.
"""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
V2=HERE.parent/'Robot8DOF_RS306_V2'/'simulation'
sys.path.insert(0,str(V2))
from recovery_check import Probe,search,POSES
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--design',choices=['all','compact','skid','skid_relief'],default='compact')
    p.add_argument('--pose',choices=['all',*POSES],default='all')
    p.add_argument('--trials',type=int,default=96)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--replay',choices=list(POSES))
    a=p.parse_args()
    if a.trials<1:p.error('trials must be positive')
    for n in ('compact','skid') if a.design=='all' else (a.design,):
        folder=HERE/n;scene=folder/'scene.xml';rp=folder/'recovery_report.json'
        if a.replay:
            r=next(x for x in json.loads(rp.read_text())['results'] if x['pose']==a.replay)
            probe=Probe(a.replay,seed=r.get('seed',42),model_path=scene)
            probe.env.render_mode='human';probe.env.render()
            def render(e):
                if not e.viewer.is_running():raise KeyboardInterrupt
                e.render();time.sleep(e.dt)
            try:
                print(probe.trial(np.deg2rad(r['target_deg']),r['durations_s'],r['hold_s'],render))
                while probe.env.viewer.is_running():probe.env.render();time.sleep(.05)
            except KeyboardInterrupt:pass
            finally:probe.env.close()
            continue
        report={'design':n,'joint_limits':'unchanged V2','seed':a.seed,'results':[],'method':'physics-only bounded trajectories from settled fallen states, no teleport or extra force'}
        for pose in (list(POSES) if a.pose=='all' else [a.pose]):
            r=search(pose,a.trials,seed=a.seed,model_path=scene);r['seed']=a.seed
            report['results'].append(r)
            rp.write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
