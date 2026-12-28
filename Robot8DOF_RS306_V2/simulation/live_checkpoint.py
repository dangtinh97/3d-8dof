"""Non-blocking preview snapshots and concurrent checkpoint selection."""
from pathlib import Path
import json, os, re, time, zipfile
from stable_baselines3.common.callbacks import BaseCallback

def _atomic_json(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2))
    os.replace(tmp,path)

def publish(model,run,steps):
    root=Path(run)/'preview';root.mkdir(parents=True,exist_ok=True)
    tmp=root/'latest.tmp.zip';target=root/'latest.zip'
    model.save(str(tmp));os.replace(tmp,target)
    _atomic_json(root/'status.json',{'steps':int(steps),'updated_at':time.time()})
    return target

class LiveSnapshotCallback(BaseCallback):
    """Save after rollout/training updates (one rollout delayed), not every step."""
    def __init__(self,folder,interval=4096):
        super().__init__()
        self.folder=Path(folder);self.interval=max(1,int(interval))
        self.last=-self.interval
    def _on_training_start(self):
        publish(self.model,self.folder,self.num_timesteps);self.last=self.num_timesteps
    def _on_rollout_start(self):
        if self.num_timesteps-self.last>=self.interval:
            publish(self.model,self.folder,self.num_timesteps);self.last=self.num_timesteps
    def _on_step(self):return True
    def _on_training_end(self):
        publish(self.model,self.folder,self.num_timesteps);self.last=self.num_timesteps

def manifest(folder):
    try:return json.loads((Path(folder)/'run.json').read_text())
    except (OSError,ValueError):return {}

def candidates(folder):
    run=Path(folder)
    # Sort by modification time. Existing runs (without --live) still expose
    # best/periodic checkpoints. Never read an in-progress .tmp.zip.
    paths=[run/'preview/latest.zip',run/'final.zip',run/'interrupted.zip',run/'best/best_model.zip']
    paths+=list((run/'checkpoints').glob('*.zip'))
    meta=manifest(run)
    resume=meta.get('resume')
    if resume:
        q=Path(resume)
        if not q.is_absolute():q=Path(__file__).resolve().parent/q
        paths.append(q)
    result=[]
    for p in paths:
        try:
            st=p.stat()
            if st.st_size>0:result.append((p,st.st_mtime_ns,st.st_size))
        except OSError:pass
    return sorted(result,key=lambda item:item[1],reverse=True)

class Watcher:
    """Load new snapshots in a separate preview process only.
    Concurrent/non-atomic legacy saves are retried; previous actor stays loaded.
    """
    def __init__(self,run,period=1.,selection="latest"):
        if selection not in ("latest","best"):raise ValueError(selection)
        self.selection=selection
        self.run=Path(run);self.period=max(.25,float(period));self.last_check=-1e30
        self.loaded=None;self.model=None;self.steps=0;self.error=None
    def poll(self,force=False):
        now=time.monotonic()
        if not force and now-self.last_check<self.period:return False
        self.last_check=now
        from stable_baselines3 import PPO
        from biped_env import OBS_DIM
        available=candidates(self.run)
        best=self.run/'best'/'best_model.zip'
        # Once evaluation has produced a valid best checkpoint, stay with it.
        # Until then use the newest snapshot; switching to older-but-best is
        # intentional, and is not a stale checkpoint race.
        if self.selection=='best':
            best_candidates=[x for x in available if x[0]==best]
            if best_candidates:available=best_candidates
        for path,mtime,size in available:
            token=(str(path),mtime,size)
            if token==self.loaded:return False
            if self.selection=="latest" and self.loaded and mtime<self.loaded[1]:return False
            try:
                # ZIP central directory exists only after save completes. SB3
                # then loads the actual actor; keep previous model on transient error.
                with zipfile.ZipFile(path) as z:
                    if z.testzip() is not None:continue
                model=PPO.load(str(path),device='cpu')
                if model.observation_space.shape!=(OBS_DIM,) or model.action_space.shape!=(8,):
                    raise ValueError('checkpoint schema does not match V2')
                self.model=model;self.loaded=token;self.steps=int(model.num_timesteps);self.error=None
                print(f'Preview loaded {path.name}, steps={self.steps:,}',flush=True)
                return True
            except (OSError,ValueError,RuntimeError,EOFError,KeyError,AssertionError,TypeError,zipfile.BadZipFile) as e:
                self.error=str(e)
        return False
