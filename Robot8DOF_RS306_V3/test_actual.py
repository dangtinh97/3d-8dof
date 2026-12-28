"""Recovery benchmark for true CAD-derived V3 (unchanged joint limits)."""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;V2=HERE.parent/'Robot8DOF_RS306_V2'/'simulation'
sys.path.insert(0,str(V2))
from recovery_check import search,Probe
def main():
    p=argparse.ArgumentParser();p.add_argument('--design',choices=['compact','mid'],default='compact')
    p.add_argument('--trials',type=int,default=48);p.add_argument('--pose',choices=['all','prone','supine','left','right','crouch'],default='all')
    p.add_argument('--replay',choices=['prone','supine','left','right','crouch']);a=p.parse_args()
    folder=HERE/a.design;scene=folder/'scene.xml';report=folder/'recovery_report.json'
    if a.replay:
        r=next(x for x in json.loads(report.read_text())['results'] if x['pose']==a.replay)
        probe=Probe(a.replay,42,model_path=scene);probe.env.render_mode='human';probe.env.render()
        def render(e):
            if not e.viewer.is_running():raise KeyboardInterrupt
            e.render();time.sleep(e.dt)
        try:
            print(probe.trial(np.deg2rad(r['target_deg']),r['durations_s'],hold=r['hold_s'],render=render))
            while probe.env.viewer.is_running():probe.env.render();time.sleep(.05)
        except KeyboardInterrupt:pass
        finally:probe.env.close()
        return
    result={'design':a.design,'joint_limits':'unchanged V2','results':[]}
    for pose in (['prone','supine','left','right','crouch'] if a.pose=='all' else [a.pose]):
        result['results'].append(search(pose,a.trials,model_path=scene))
        report.write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
