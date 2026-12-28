"""Separate recovery actor and training run. Does not overwrite stand/walk."""
import argparse,json,time,hashlib,subprocess,sys
from pathlib import Path
from functools import partial
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv,SubprocVecEnv
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.callbacks import CheckpointCallback
from stable_baselines3.common.env_checker import check_env
from recovery_env import RecoveryEnv,RECOVERY_SCHEMA,STAGES
P=Path(__file__).resolve().parent

def make(stage,randomize,seconds,model_path=None):
    return Monitor(RecoveryEnv(stage,randomize,max_seconds=seconds,curriculum=(stage=='near'),model_path=model_path),info_keywords=('success','start_pose','stable_s'))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--stage',choices=STAGES,default='near')
    p.add_argument('--model-path',type=Path)
    p.add_argument('--steps',type=int,default=300000)
    p.add_argument('--envs',type=int,default=4)
    p.add_argument('--rollout',type=int,default=1024)
    p.add_argument('--batch-size',type=int,default=256)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--seconds',type=float,default=6.)
    p.add_argument('--randomize',action='store_true')
    p.add_argument('--name')
    p.add_argument('--runs-dir',type=Path,default=P/'runs')
    p.add_argument('--resume',type=Path)
    p.add_argument('--live',action='store_true',help='open recovery viewer and publish rollout checkpoints')
    a=p.parse_args()
    if min(a.envs,a.steps,a.rollout,a.batch_size)<1 or a.seconds<1 or a.batch_size<2 or (a.envs*a.rollout)%a.batch_size:p.error('invalid PPO parameters')
    if a.model_path and not a.model_path.is_file():p.error('model-path not found')
    if a.model_path:a.model_path=a.model_path.resolve()
    if a.resume:
        # SB3 files alone do not distinguish the two mappings (both are 8-D).
        # Require a recovery run manifest for initialization.
        manifests=[a.resume.parent/'run.json',a.resume.parent.parent/'run.json']
        manifest=next((path for path in manifests if path.is_file()),None)
        if not a.resume.is_file() or manifest is None or json.loads(manifest.read_text()).get('observation_schema')!=RECOVERY_SCHEMA:
            p.error('resume requires a recovery checkpoint with recovery manifest; not stand/walk')
    name=a.name or 'recovery_'+a.stage+'_'+time.strftime('%Y%m%d_%H%M%S')
    if Path(name).name!=name or name in ('.','..'):p.error('simple name required')
    folder=a.runs_dir.resolve()/name
    if folder.exists():p.error('run exists; new name required')
    torch.set_num_threads(1)
    probe=RecoveryEnv(a.stage,model_path=a.model_path)
    try:check_env(probe,warn=True)
    finally:probe.close()
    folder.mkdir(parents=True)
    manifest={**vars(a),'status':'running','task':'recovery','observation_schema':RECOVERY_SCHEMA,
              'action_schema':'8 bounded absolute joint targets centered on home (NOT walking residual)',
              'model_sha256':hashlib.sha256((a.model_path or P/'scene.xml').read_bytes()).hexdigest()}
    def save(): (folder/'run.json').write_text(json.dumps(manifest,indent=2,default=str))
    save()
    fn=partial(make,a.stage,a.randomize,a.seconds,a.model_path);env=None;m=None
    try:
        env=DummyVecEnv([fn]) if a.envs==1 else SubprocVecEnv([fn]*a.envs,start_method='spawn')
        env.seed(a.seed)
        kw=dict(env=env,n_steps=a.rollout,batch_size=a.batch_size,device='cpu',seed=a.seed,tensorboard_log=str(folder/'tb'))
        m=PPO.load(str(a.resume),**kw) if a.resume else PPO('MlpPolicy',policy_kwargs={'net_arch':[64,64],'log_std_init':-1.6},verbose=1,ent_coef=0.,**kw)
        m.robot_action_schema=RECOVERY_SCHEMA
        callbacks=[CheckpointCallback(save_freq=max(1,25000//a.envs),save_path=str(folder/'checkpoints'))]
        if a.live:
            from live_checkpoint import LiveSnapshotCallback,publish
            publish(m,folder,m.num_timesteps)
            callbacks.append(LiveSnapshotCallback(folder,4096))
            try:
                with (folder/'preview'/'viewer.log').open('a') as log:
                    subprocess.Popen([sys.executable,str(P/'play_recovery.py'),'--watch-run',str(folder),'--pose','near'],
                                     cwd=P,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            except OSError as exc:print('Viewer launch failed; training continues:',exc,flush=True)
        m.learn(total_timesteps=a.steps,callback=callbacks)
        m.save(str(folder/'final'));manifest.update(status='completed',actual_steps=m.num_timesteps)
    except KeyboardInterrupt:
        if m is not None:m.save(str(folder/'interrupted'))
        manifest.update(status='interrupted')
    except Exception as exc:
        manifest.update(status='failed',error=str(exc));raise
    finally:
        if env is not None:env.close()
        save()
if __name__=='__main__':main()
