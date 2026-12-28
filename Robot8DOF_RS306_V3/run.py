"""V3 commands using the installed V2 environment; V2 training run files untouched."""
import argparse,sys,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
V2=H.parent/'Robot8DOF_RS306_V2'/'simulation'
def main():
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=['simulate','train','evaluate','watch','train-recovery','play-recovery','check-recovery'])
    p.add_argument('--design',choices=['compact','mid'],default='compact')
    a,rest=p.parse_known_args()
    scene=H/a.design/'scene.xml'
    if not scene.is_file():p.error('CAD-derived scene unavailable')
    if a.command=='check-recovery':
        return subprocess.call([str(V2/'.venv'/'bin'/'python'),str(H/'test_actual.py'),'--design',a.design,*rest],cwd=H)
    args=[sys.executable,str(V2/'run.py'),a.command,*rest]
    # Watch takes the actual model from the manifest, so do not force a design.
    if a.command not in ('watch',):args+=['--model-path',str(scene)]
    if a.command in ('simulate','watch') and '--recover' not in rest:args+=['--recover']
    return subprocess.call(args,cwd=V2)
if __name__=='__main__':sys.exit(main())
