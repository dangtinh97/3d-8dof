"""CPU PPO trainer. Stand first, then walk with a bounded gait residual."""
import argparse
from pathlib import Path
from functools import partial
import hashlib,json,sys,time,subprocess
from biped_env import BipedEnv, OBS_DIM
from control import OBSERVATION_VERSION
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.callbacks import CheckpointCallback, EvalCallback
from stable_baselines3.common.env_checker import check_env
import torch
P=Path(__file__).resolve().parent

def make(task,randomize,kwargs):
    return Monitor(BipedEnv(task,randomize,**kwargs),info_keywords=('reason','upright','vx_m_s'))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--task',choices=['stand','walk'],default='stand')
    p.add_argument('--model-path',type=Path,help='optional CAD-derived XML with same 8-joint topology')
    p.add_argument('--steps',type=int,default=500_000)
    p.add_argument('--envs',type=int,default=4)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--randomize',action='store_true')
    p.add_argument('--pushes',action='store_true',help='simulation disturbances')
    p.add_argument('--balance',action='store_true',help='stand-only stronger pushes and anti-jitter objective')
    p.add_argument('--gait-strength',type=float,default=1.)
    p.add_argument('--command-max',type=float,default=.13)
    p.add_argument('--reset-noise',type=float,default=.08)
    p.add_argument('--episode-seconds',type=float,default=10.)
    p.add_argument('--rollout',type=int,default=1024,help='steps per environment per PPO update')
    p.add_argument('--batch-size',type=int,default=256)
    p.add_argument('--learning-rate',type=float,default=3e-4)
    p.add_argument('--resume',type=Path,help='initialize from a checkpoint; rollout and LR use current args')
    p.add_argument('--name',default=None)
    p.add_argument('--runs-dir',type=Path,default=P/'runs')
    p.add_argument('--skip-env-check',action='store_true')
    p.add_argument('--live',action='store_true',help='open independent viewer following new PPO snapshots')
    p.add_argument('--live-interval',type=int,default=4096,help='minimum steps between live snapshots; checked at rollout boundaries')
    a=p.parse_args()
    if a.live_interval<1:p.error('live-interval must be positive')
    if a.balance and a.task!='stand':p.error('--balance is stand only')
    if min(a.steps,a.envs,a.rollout,a.batch_size)<1 or a.rollout*a.envs<2:
        p.error('positive steps/envs/rollout/batch required, rollout*envs >=2')
    n=a.rollout*a.envs
    if a.batch_size<2 or n%a.batch_size:
        p.error('batch-size must be >=2 and divide rollout*envs')
    if a.episode_seconds<=0 or a.reset_noise<0 or not 0<=a.gait_strength<=1 or not .025<=a.command_max<=.2:
        p.error('invalid episode / gait parameters')
    if a.model_path and not a.model_path.is_file():p.error("model-path not found")
    if a.model_path:a.model_path=a.model_path.resolve()
    name=a.name or (a.task+'_'+time.strftime('%Y%m%d_%H%M%S'))
    if Path(name).name != name or name in ('.','..',''):
        p.error('name must be a simple folder name')
    folder=a.runs_dir.resolve()/name
    if folder.exists():p.error('run exists: choose another --name')
    if a.resume and not a.resume.is_file():p.error('resume checkpoint not found')
    from control import require_walk_actor
    require_walk_actor(a.resume)
    torch.set_num_threads(1)
    settings=dict(gait_strength=a.gait_strength,command_max=a.command_max,
                  reset_noise=a.reset_noise,pushes=a.pushes,max_seconds=a.episode_seconds,model_path=a.model_path,balance_train=a.balance)
    if not a.skip_env_check:
        probe=BipedEnv(a.task,a.randomize,**settings)
        try:check_env(probe,warn=True)
        finally:probe.close()
    folder.mkdir(parents=True)
    manifest=vars(a).copy()
    manifest.update(observation_schema=OBSERVATION_VERSION,obs_dim=OBS_DIM,
                    model_sha256=hashlib.sha256((a.model_path or P/'scene.xml').read_bytes()).hexdigest(),
                    config_sha256=hashlib.sha256((P/'config.json').read_bytes()).hexdigest(),
                    action_schema='bounded residual around home or heuristic gait',
                    status='running')
    def save_manifest():
        (folder/'run.json').write_text(json.dumps(manifest,indent=2,default=str))
    save_manifest()
    make_train=partial(make,a.task,a.randomize,settings)
    env=None;ev=None;model=None
    try:
        env=SubprocVecEnv([make_train for _ in range(a.envs)],start_method='spawn') if a.envs>1 else DummyVecEnv([make_train])
        env.seed(a.seed)
        eval_settings={**settings,'reset_noise':0.,'pushes':False}
        ev=DummyVecEnv([partial(make,a.task,False,eval_settings)])
        ev.seed(a.seed+10000)
        common=dict(device='cpu',tensorboard_log=str(folder/'tb'),n_steps=a.rollout,
                    batch_size=a.batch_size,learning_rate=a.learning_rate,seed=a.seed)
        if a.resume:
            # A V1 or earlier 32-observation policy is intentionally incompatible.
            model=PPO.load(str(a.resume),env=env,**common)
        else:
            model=PPO('MlpPolicy',env,**common,gamma=.99,gae_lambda=.95,ent_coef=.002,
                      policy_kwargs={'net_arch':[64,64]},verbose=1)
        if a.balance:
            with torch.no_grad():model.policy.log_std.fill_(-1.6)
            model.ent_coef=0.
        print(f'TRAIN {a.task}: envs={a.envs}, rollout={a.rollout}, batch={a.batch_size}, '
              f'minimum steps={a.steps}, folder={folder}',flush=True)
        callbacks=[CheckpointCallback(save_freq=max(1,50_000//a.envs),save_path=str(folder/'checkpoints')),
                   EvalCallback(ev,best_model_save_path=str(folder/'best'),log_path=str(folder/'evaluation'),
                                eval_freq=max(1,(8192 if a.balance else 25_000)//a.envs),n_eval_episodes=6,deterministic=True)]
        if a.live:
            from live_checkpoint import LiveSnapshotCallback,publish
            publish(model,folder,model.num_timesteps)
            callbacks.append(LiveSnapshotCallback(folder,a.live_interval))
            try:
                with (folder/'preview'/'viewer.log').open('a') as log:
                    viewer=subprocess.Popen([sys.executable,str(P/'play.py'),'--watch-run',str(folder),
                        '--task',a.task,'--checkpoint','best' if a.task=='stand' else 'latest','--recover'],cwd=P,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                print(f'Live preview PID {viewer.pid}; log: {folder}/preview/viewer.log',flush=True)
            except OSError as e:
                print(f'Viewer launch failed; training continues: {e}',flush=True)
        model.learn(total_timesteps=a.steps,callback=callbacks,reset_num_timesteps=True)
        model.save(str(folder/'final'))
        manifest.update(status='completed',actual_steps=model.num_timesteps)
    except KeyboardInterrupt:
        if model is not None:
            model.save(str(folder/'interrupted'))
            manifest.update(status='interrupted',actual_steps=model.num_timesteps)
        else:manifest.update(status='interrupted')
        print('Stopped. No completed policy claimed; see run folder.',flush=True)
        raise SystemExit(130)
    except Exception as e:
        manifest.update(status='failed',error=str(e))
        raise
    finally:
        if env is not None:env.close()
        if ev is not None:ev.close()
        save_manifest()
if __name__=='__main__':main()
