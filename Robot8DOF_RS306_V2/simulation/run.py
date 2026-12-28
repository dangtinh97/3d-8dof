"""One command entry point. Uses only stdlib until the selected task executes.
Examples: python3 run.py setup; python3 run.py simulate --task walk --vx .06
"""
import argparse, importlib.util, json, os, shutil, subprocess, sys
from pathlib import Path
P=Path(__file__).resolve().parent
VENV=P/'.venv'
PY=VENV/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
BOOT=P/'.bootstrap'
BOOTPY=BOOT/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
UV=BOOT/('Scripts/uv.exe' if os.name=='nt' else 'bin/uv')

def run(args,env=None):
    print('+',' '.join(str(x) for x in args),flush=True)
    subprocess.run([str(x) for x in args],cwd=P,env=env,check=True)

def selected_python():
    # Permit an explicitly activated compatible environment.
    if PY.is_file():return PY
    if sys.prefix!=sys.base_prefix and (3,11)<=sys.version_info[:2]<=(3,12):return Path(sys.executable)
    raise SystemExit('Missing .venv. Run python3 run.py setup first (requires Internet).')

def setup():
    env=os.environ.copy()
    env.setdefault('UV_PYTHON_INSTALL_DIR',str(P/'.python'))
    env.setdefault('UV_CACHE_DIR',str(P/'.uv-cache'))
    env.setdefault('PIP_CACHE_DIR',str(P/'.pip-cache'))
    if not PY.is_file():
        suitable=shutil.which('python3.12') or shutil.which('python3.11')
        if suitable or (3,11)<=sys.version_info[:2]<=(3,12):
            run([suitable or sys.executable,'-m','venv',VENV],env)
        else:
            uv=shutil.which('uv')
            if not uv:
                if not BOOTPY.is_file():run([sys.executable,'-m','venv',BOOT],env)
                if not UV.is_file():run([BOOTPY,'-m','pip','install','uv'],env)
                uv=str(UV)
            # Local managed Python 3.12, no system-wide packages changed.
            run([uv,'python','install','3.12'],env)
            run([uv,'venv','--python','3.12','--seed',VENV],env)
    if not PY.is_file():raise RuntimeError('virtual environment not created')
    run([PY,'-c','import sys; assert sys.version_info[:2] in ((3,11),(3,12)), sys.version'],env)
    run([PY,'-m','pip','install','--upgrade','pip'],env)
    if sys.platform.startswith('linux'):
        # Use official CPU wheel, not CUDA packages, on this CPU-first project.
        run([PY,'-m','pip','install','torch==2.8.0','--index-url','https://download.pytorch.org/whl/cpu'],env)
    else:
        run([PY,'-m','pip','install','torch==2.8.0'],env)
    run([PY,'-m','pip','install','-r','requirements.txt'],env)
    run([PY,'-m','pip','check'],env)
    run([PY,'check_model.py','--report'],env)
    print('Setup finished. Use run.py simulate / train / pipeline.',flush=True)

def pipeline(rest):
    a=argparse.ArgumentParser(description='Stand, validate, then start walking.')
    a.add_argument('--name',default='v2')
    a.add_argument('--envs',type=int,default=4)
    a.add_argument('--stand-steps',type=int,default=500_000)
    a.add_argument('--walk-steps',type=int,default=2_000_000)
    a.add_argument('--seed',type=int,default=42)
    a.add_argument('--min-survival',type=float,default=.8)
    a.add_argument('--stand-test-episodes',type=int,default=10)
    args=a.parse_args(rest)
    if not 0<=args.min_survival<=1 or min(args.envs,args.stand_steps,args.walk_steps,args.stand_test_episodes)<1:
        a.error('invalid pipeline settings')
    if Path(args.name).name!=args.name or args.name in ('.','..',''):a.error('simple name required')
    py=selected_python()
    root=P/'runs'/args.name
    if root.exists():a.error('pipeline run exists; choose --name')
    root.mkdir(parents=True)
    stand=root/'stand';walk=root/'walk'
    run([py,'check_model.py','--report'])
    run([py,'train.py','--task','stand','--steps',args.stand_steps,
         '--envs',args.envs,'--seed',args.seed,'--name','stand','--runs-dir',root])
    checkpt=stand/'best'/'best_model.zip'
    if not checkpt.is_file():checkpt=stand/'final.zip'
    report=stand/'gate.json'
    run([py,'evaluate.py','--task','stand','--policy',checkpt,'--episodes',args.stand_test_episodes,
         '--seconds',10,'--reset-noise',.1,'--seed',args.seed+1000,'--output',report])
    gate=json.loads(report.read_text())
    # Gate is a heuristic, not a certificate of physical ability.
    if gate['survival_rate']<args.min_survival or gate['mean_upright']<.90:
        print(f"Stand gate FAILED (survival={gate['survival_rate']:.2f}, upright={gate['mean_upright']:.2f}). "
              "Walking training not started. Review baseline / stand checkpoint; adjust gains or geometry.")
        return 3
    run([py,'train.py','--task','walk','--steps',args.walk_steps,
         '--envs',args.envs,'--seed',args.seed+1,'--resume',checkpt,'--name','walk','--runs-dir',root])
    chosen=walk/'best'/'best_model.zip'
    if not chosen.is_file():chosen=walk/'final.zip'
    run([py,'evaluate.py','--task','walk','--policy',chosen,'--vx',.08,
         '--episodes',10,'--output',walk/'evaluation_final.json'])
    print(f'Checkpoint: {chosen} (evaluate the reported metrics before calling it successful).',flush=True)
    return 0

def main():
    a=argparse.ArgumentParser(description='RS306MD V2 simulation & PPO runner')
    a.add_argument('command',choices=['setup','static','check','simulate','watch','train','evaluate','pipeline','tensorboard','export','recovery-check','train-recovery','play-recovery'])
    # Keep sub-command help/options intact (argparse otherwise consumes --help).
    args=a.parse_args(sys.argv[1:2]);rest=sys.argv[2:]
    if args.command=='setup':
        if rest:a.error('setup accepts no extra args')
        setup();return 0
    if args.command=='static':
        run([sys.executable,'check_model.py','--static',*rest]);return 0
    if args.command=='pipeline':return pipeline(rest)
    py=selected_python()
    scripts={'check':'check_model.py','simulate':'play.py','train':'train.py','evaluate':'evaluate.py','export':'export_policy.py','recovery-check':'recovery_check.py','train-recovery':'train_recovery.py','play-recovery':'play_recovery.py'}
    if args.command=='watch':
        if not rest or rest[0].startswith('-'):a.error('usage: run.py watch RUN_DIR [options]')
        run([py,'play.py','--watch-run',*rest])
    elif args.command=='tensorboard':run([py,'-m','tensorboard.main','--logdir',P/'runs',*rest])
    else:run([py,scripts[args.command],*rest])
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except subprocess.CalledProcessError as e:
        print(f'Command failed (exit {e.returncode}). No success claimed. See error above.',file=sys.stderr)
        sys.exit(e.returncode if e.returncode>0 else 1)
    except KeyboardInterrupt:sys.exit(130)
