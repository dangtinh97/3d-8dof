"""V4 runner using the V2 Python 3.12 environment, keeping all old runs unchanged."""
import argparse,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
V2=H.parent/'Robot8DOF_RS306_V2'/'simulation'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['simulate','train','watch','evaluate','train-recovery','play-recovery','check-recovery','replay-wide'])
    p.add_argument('--design',choices=['compact','skid','skid_relief'])
    a,rest=p.parse_known_args()
    a.design=a.design or ('skid' if a.command=='replay-wide' else 'compact')
    if a.command=='replay-wide' and a.design=='compact':p.error('wide replay available for skid and skid_relief only')
    scene=H/a.design/'scene.xml'
    if not scene.is_file():p.error('CAD-derived model unavailable')
    if a.command=='replay-wide':
        if a.design=='skid_relief':
            return subprocess.call([str(V2/'.venv'/'bin'/'python'),str(H/'verify_relief.py'),'--refined',*rest],cwd=H)
        return subprocess.call([str(V2/'.venv'/'bin'/'python'),str(H/'verify_wide.py'),'--design','skid',*rest],cwd=H)
    if a.command=='check-recovery':
        return subprocess.call([str(V2/'.venv'/'bin'/'python'),str(H/'recovery_benchmark.py'),'--design',a.design,*rest],cwd=H)
    args=[sys.executable,str(V2/'run.py'),a.command,*rest]
    if a.command!='watch':args+=['--model-path',str(scene)]
    if a.command in ('simulate','watch') and '--recover' not in rest:args+=['--recover']
    return subprocess.call(args,cwd=V2)
if __name__=='__main__':sys.exit(main())
