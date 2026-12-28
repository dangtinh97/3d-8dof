"""Preview-only powered recovery from the *actual* state after falling.

Never teleports/reset the robot. Failed attempts leave it fallen. Not a
hardware controller, and not a certified recovery policy.
"""
import json
from collections import deque
from pathlib import Path
import numpy as np
from control import targets
from recovery_check import state_metrics

class RecoveryAttempt:
    def __init__(self,env,model_path=None,policy=None,stand_actor=None,timeout_s=7.):
        self.e=env;self.policy=policy;self.stand_actor=stand_actor
        self.timeout_s=max(2.,timeout_s)
        base=Path(model_path).resolve().parent if model_path else Path(__file__).resolve().parent
        try:
            doc=json.loads((base/'recovery_report.json').read_text())
            self.trajectories={r['pose']:r for r in doc['results']}
        except (OSError,ValueError,KeyError):self.trajectories={}
        self.elapsed=0.;self.phase_time=0.;self.stable_ticks=0
        self.state='settling';self.pose='pending';self.mode='home fallback'
        self.saved_command=env.command.copy()
        env.set_command([0.,0.]);env.manual_push_steps=0
        self.qseq=[];self.times=[];self.index=0
    def classify(self):
        r=self.e.data.xmat[self.e.root].reshape(3,3)[2,:]
        if r[2]>.65:return 'crouch'
        if abs(r[0])>=abs(r[1]):return 'prone' if r[0]<0 else 'supine'
        return 'left' if r[1]<0 else 'right'
    def _start(self):
        e=self.e;self.pose=self.classify();self.state='recovering'
        e.target=np.clip(e.data.qpos[e.qaddr],e.low,e.high)
        e.queue=deque([e.target.copy()]*(e.delay+1),maxlen=e.delay+1)
        e.prev=np.zeros(8)
        r=self.trajectories.get(self.pose)
        if self.policy is not None:self.mode='recovery policy'
        elif r is not None:
            self.mode='bounded trajectory'
            self.qseq=list(np.deg2rad(r['target_deg']))+[e.home.copy()]
            self.times=list(r['durations_s'])+[self.timeout_s]
        else:self.qseq=[e.home.copy()];self.times=[self.timeout_s]
        print(f'Recovery started: {self.pose}, {self.mode}',flush=True)
    def tick(self):
        e=self.e;self.elapsed+=e.dt
        if self.state=='settling':
            e.coast()
            if self.elapsed>=.36:self._start()
            return self.state
        if self.state=='failed':
            e.coast();return self.state
        if self.state=='recovered':return self.state
        up,h,feet,other,soles,stable=state_metrics(e)
        if self.policy is not None:
            action=np.asarray(self.policy.predict(e._obs(),deterministic=True)[0])
            target=e.home+np.where(action>=0,action*(e.high-e.home),action*(e.home-e.low))
        elif up>.90 and h>.15 and feet and not other:
            # Balance only once the robot has raised itself, not by replacing
            # the pose. A stand actor is optional; home PD is a usable baseline.
            action=self.stand_actor.predict(e._obs(),deterministic=True)[0] if self.stand_actor is not None else np.zeros(8)
            target=targets(action,0.,[0.,0.],0.)
        else:
            self.phase_time+=e.dt
            if self.index<len(self.qseq)-1 and self.phase_time>=self.times[self.index]:
                self.phase_time=0.;self.index+=1
            target=np.asarray(self.qseq[self.index] if self.qseq else e.home)
            action=np.clip((target-e.home)/np.where(target>=e.home,e.high-e.home,e.home-e.low),-1,1)
        _,_,_,_,info=e.step(action,joint_target=target)
        *_,stable=state_metrics(e)
        self.stable_ticks=self.stable_ticks+1 if stable else 0
        if info['reason']=='numerical':
            self.state='failed'
        elif self.stable_ticks*e.dt>=1.:
            self.state='recovered';e.set_command(self.saved_command)
            print('Recovery SUCCESS: stood on both soles for 1.0 s without reset.',flush=True)
        elif self.elapsed>=self.timeout_s:
            self.state='failed';e.data.ctrl[:]=0.
            print('Recovery FAILED: robot remains down; R resets manually.',flush=True)
        return self.state
