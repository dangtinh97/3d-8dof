"""Independent interactive MuJoCo preview, following optional PPO checkpoints."""
import argparse,csv,queue,time
from pathlib import Path
import numpy as np
import mujoco
from biped_env import BipedEnv


def main():
    p=argparse.ArgumentParser()
    source=p.add_mutually_exclusive_group()
    source.add_argument('--policy',type=Path)
    source.add_argument('--watch-run',type=Path,help='reload newest checkpoint in a training run')
    p.add_argument('--watch-period',type=float,default=1.)
    p.add_argument('--checkpoint',choices=['best','latest'],help='default best for stand, latest for walk')
    p.add_argument('--recover',action='store_true',help='attempt powered recovery; do not reset after a fall')
    p.add_argument('--recovery-policy',type=Path,help='optional separately trained recovery actor')
    p.add_argument('--recovery-seconds',type=float,default=7.)
    p.add_argument('--task',choices=['stand','walk'])
    p.add_argument('--model-path',type=Path,help='use selected CAD model; watcher reads manifest by default')
    p.add_argument('--vx',type=float);p.add_argument('--yaw',type=float,default=0.)
    p.add_argument('--gait-strength',type=float)
    p.add_argument('--randomize',action='store_true');p.add_argument('--pushes',action='store_true')
    p.add_argument('--speed',type=float,default=1.,help='wall-time replay multiplier')
    p.add_argument('--seconds',type=float,default=20.,help='max time per episode')
    p.add_argument('--headless',action='store_true',help='no viewer, faster physics')
    p.add_argument('--episodes',type=int,default=1,help='headless only')
    p.add_argument('--csv',type=Path,help='write joint/IMU/effort telemetry')
    p.add_argument('--force',type=float,default=.8,help='keyboard shove force in N')
    p.add_argument('--manual-reset',action='store_true',help='after falling, stay down until R')
    p.add_argument('--test-push-at',type=float,help='scripted lateral shove at simulation time (seconds)')
    p.add_argument('--test-push-force',type=float,default=3.)
    p.add_argument('--test-push-direction',choices=['forward','back','left','right'],default='left')
    p.add_argument('--test-push-duration',type=float,default=.25)
    a=p.parse_args()
    if a.speed<=0 or a.episodes<1 or a.seconds<=0 or a.watch_period<=0 or not 0<a.force<=4 or not 0<a.test_push_force<=4 or a.recovery_seconds<2 or not .02<=a.test_push_duration<=.5:
        p.error('invalid time, episodes or force (0 < force <= 4 N)')
    if a.test_push_at is not None and not 0<=a.test_push_at<a.seconds:p.error('test-push-at must be within episode')
    if a.csv and a.csv.exists():p.error('CSV already exists')
    watcher=None;model=None;meta={}
    if a.watch_run or a.policy:
        import torch
        torch.set_num_threads(1)
    if a.watch_run:
        from live_checkpoint import Watcher,manifest
        if not a.watch_run.is_dir():p.error('training run not found: '+str(a.watch_run))
        meta=manifest(a.watch_run)
        if meta.get('task')=='recovery':p.error('use play-recovery --watch-run for recovery')
        selection=a.checkpoint or ("best" if (a.task or meta.get("task"))=="stand" else "latest")
        watcher=Watcher(a.watch_run,a.watch_period,selection=selection)
        watcher.poll(force=True)
        model=watcher.model
    elif a.policy:
        from control import require_walk_actor
        require_walk_actor(a.policy)
        from stable_baselines3 import PPO
        model=PPO.load(str(a.policy),device='cpu')
    task=a.task or meta.get('task','stand')
    recovery_policy=None
    if a.recovery_policy:
        import json,hashlib
        from stable_baselines3 import PPO
        from recovery_env import RECOVERY_SCHEMA
        from control import CONFIG
        paths=[a.recovery_policy.parent/'run.json',a.recovery_policy.parent.parent/'run.json']
        mp=next((p for p in paths if p.is_file()),None)
        md=json.loads(mp.read_text()) if mp else {}
        if md.get('observation_schema')!=RECOVERY_SCHEMA:p.error('recovery-policy must be a recovery actor')
        scene=Path(a.model_path or meta.get('model_path') or Path(__file__).resolve().parent/CONFIG['model'])
        if md.get('model_sha256')!=hashlib.sha256(scene.read_bytes()).hexdigest():p.error('recovery checkpoint was trained for a different CAD model')
        recovery_policy=PPO.load(str(a.recovery_policy),device='cpu');a.recover=True
    strength=a.gait_strength if a.gait_strength is not None else meta.get('gait_strength',1.)
    model_path=a.model_path or meta.get('model_path')
    env=BipedEnv(task,a.randomize,render_mode=None if a.headless else 'human',model_path=model_path,
                 gait_strength=strength,pushes=a.pushes,max_seconds=a.seconds)
    commands=queue.SimpleQueue()
    env.key_callback=commands.put
    vx=a.vx if a.vx is not None else (.08 if task=='walk' else 0.)
    yaw=a.yaw;paused=False;episodes=0;fallen=0;manual=a.manual_reset;force=a.force;tested=False
    f=None;w=None;recovery=None
    def reset(seed=None):
        nonlocal fallen,tested,recovery
        fallen=0;tested=False;recovery=None
        return env.reset(seed=seed,options={'command':[vx,yaw]})[0]
    def overlay():
        if not env.viewer or not env.viewer.is_running():return
        status=('RECOVERY FAILED - G retry / R reset' if recovery.state=='failed' else 'RECOVERY: '+recovery.state+' '+recovery.pose) if recovery else 'FALLEN - R reset' if fallen else 'PAUSED' if paused else 'RUNNING'
        checkpoint_label='Best' if watcher and watcher.loaded and Path(watcher.loaded[0]).name=='best_model.zip' else 'Latest'
        source=(f'{checkpoint_label}: {watcher.steps:,} steps' if watcher and model else 'Waiting for checkpoint'
                if watcher else f'Policy: {model.num_timesteps:,} steps' if model else 'Baseline')
        env.viewer.set_texts([
            (mujoco.mjtFontScale.mjFONTSCALE_100,mujoco.mjtGridPos.mjGRID_TOPLEFT,
             source+'\n'+status,f'{task} | vx {vx:+.2f} m/s\nShove {force:.1f} N'),
            (mujoco.mjtFontScale.mjFONTSCALE_100,mujoco.mjtGridPos.mjGRID_BOTTOMLEFT,
             'W/S speed | A/D turn | X stop\nI/J/K/L push | F topple | [ ] force\nR reset | G retry | H hold | P pause',
             'Double-click body + Ctrl drag\n'+('Powered recovery (no auto reset)' if a.recover else 'Auto reset off' if manual else 'Auto reset on')+'\nC collision proxies')])
    if a.csv:
        a.csv.parent.mkdir(parents=True,exist_ok=True);f=a.csv.open('x',newline='')
        w=csv.writer(f)
        w.writerow(['episode','time_s','reward','height_m','upright','vx_m_s','yaw_rad_s','effort_w','phase','reason',
                    *[n+'_rad' for n in env.names],*[n+'_target_rad' for n in env.names],*[n+'_action' for n in env.names]])
    try:
        obs=reset(42)
        print(f'Watching {a.watch_run}' if watcher else f'Policy: {a.policy}' if model else 'Baseline: zero residual',flush=True)
        if not a.headless:
            env.render()
            print('W/S speed, A/D turn, X stop; I/K forward/back push, J/L left/right push, F topple; '
                  '[ ] force, R reset, H hold fall, P pause, C proxies. Double-click body then Ctrl+drag.',flush=True)
        while a.headless or (env.viewer is not None and env.viewer.is_running()):
            tic=time.monotonic()
            if watcher and watcher.poll():model=watcher.model
            while not commands.empty():
                key=commands.get()
                if 97<=key<=122:key-=32
                if key==ord('W'):vx=min(.20,vx+.02)
                elif key==ord('S'):vx=max(-.15,vx-.02)
                elif key==ord('A'):yaw=min(.5,yaw+.1)
                elif key==ord('D'):yaw=max(-.5,yaw-.1)
                elif key==ord('X'):vx=yaw=0.
                elif key==ord('P'):paused=not paused
                elif key==ord('H'):manual=not manual
                elif key==ord('R'):
                    episodes+=1;obs=reset(42+episodes)
                elif key==ord('G') and recovery and recovery.state=='failed':
                    from recovery_runtime import RecoveryAttempt
                    recovery=RecoveryAttempt(env,model_path,recovery_policy,model if task=='stand' else None,a.recovery_seconds)
                elif key==ord('C') and env.viewer:
                    with env.viewer.lock():env.viewer.opt.geomgroup[3]=1-int(env.viewer.opt.geomgroup[3])
                elif key in (ord('I'),ord('K'),ord('J'),ord('L')):
                    env.shove({ord('I'):(1,0),ord('K'):(-1,0),ord('J'):(0,1),ord('L'):(0,-1)}[key],force,.15)
                elif key==ord('F'):env.shove((0,1),4.,.35)
                elif key==ord('['):force=max(.1,force-.2)
                elif key==ord(']'):force=min(4.,force+.2)
                if recovery is None:env.set_command([vx,yaw])
                obs=env._obs()
            if not a.headless:overlay()
            if paused:
                env.render();time.sleep(.04);continue
            if recovery is not None:
                state=recovery.tick()
                if state=='recovered':
                    recovery=None;env.set_command([vx,yaw]);obs=env._obs()
                    if a.headless:break
                elif state=='failed' and a.headless:break
                if not a.headless:time.sleep(max(0,env.dt/a.speed-(time.monotonic()-tic)))
                continue
            if fallen:
                # The robot continues passive dynamics until it reaches the floor.
                env.coast();fallen+=1
                if not manual and fallen>=max(2,round(1.2/env.dt)):
                    episodes+=1;obs=reset(42+episodes)
                time.sleep(max(0,env.dt/a.speed-(time.monotonic()-tic)))
                continue
            if a.test_push_at is not None and not tested and env.t*env.dt>=a.test_push_at:
                directions={"forward":(1,0),"back":(-1,0),"left":(0,1),"right":(0,-1)}
                env.shove(directions[a.test_push_direction],a.test_push_force,a.test_push_duration);tested=True
                print(f'Test shove {a.test_push_force:g} N at {env.t*env.dt:.2f}s',flush=True)
            action=model.predict(obs,deterministic=True)[0] if model is not None else np.zeros(8)
            obs,r,end,trunc,info=env.step(action)
            if w:
                w.writerow([episodes,env.t*env.dt,r,info['height_m'],info['upright'],info['vx_m_s'],info['yaw_rad_s'],
                            info['effort_w'],info['phase'],info['reason'],*env.data.qpos[env.qaddr],*env.target,*action])
            if env.t%50==0 or end or trunc:
                print(f"t={env.t*env.dt:.2f}s  h={info['height_m']:.3f}m  vx={info['vx_m_s']:.3f} "
                      f"target={info['command_vx']:.2f}  yaw={info['yaw_rad_s']:.2f} "
                      f"feet={info['foot_contacts']}  {info['reason'] or 'running'}",flush=True)
            if end or trunc:
                if end and a.recover and info['reason']!='numerical':
                    from recovery_runtime import RecoveryAttempt
                    recovery=RecoveryAttempt(env,model_path,recovery_policy,model if task=='stand' else None,a.recovery_seconds)
                elif trunc and a.recover and not a.headless:
                    env.max_steps+=max(1,round(a.seconds/env.dt))
                elif end and not a.headless and info['reason']!='numerical':
                    fallen=1
                else:
                    episodes+=1
                    if a.headless and episodes>=a.episodes:break
                    obs=reset(42+episodes)
            if not a.headless:time.sleep(max(0,env.dt/a.speed-(time.monotonic()-tic)))
    finally:
        if f:f.close()
        env.close()
if __name__=='__main__':main()
