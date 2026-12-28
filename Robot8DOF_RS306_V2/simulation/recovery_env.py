"""Recovery-only environment: keep simulating fallen states, with bounded full-range targets.

This policy has a DIFFERENT action meaning than walk/stand. Do not load a
walking checkpoint into it or deploy the experimental recovery actor directly.
"""
from collections import deque
import numpy as np
import mujoco
from biped_env import BipedEnv
from recovery_check import POSES,floor_place,state_metrics

RECOVERY_SCHEMA='rs306-recovery-34-v1'
STAGES=('near','fallen','mixed')
class RecoveryEnv(BipedEnv):
    def __init__(self,stage='near',randomize=False,render_mode=None,max_seconds=6.,curriculum=False,model_path=None):
        if stage not in STAGES:raise ValueError(stage)
        super().__init__('stand',randomize,render_mode,max_seconds=max_seconds,model_path=model_path)
        self.stage=stage
        self.curriculum=bool(curriculum)
        self.lifetime_steps=0
        self.stable_ticks=0
        self.pose='crouch'
        self.last_progress=0.
    def _joint_targets(self,action):
        # Center action=0 at home while allowing the complete configured travel
        # on either side. Unlike the walk policy, action is not a gait residual.
        a=np.asarray(action)
        return self.home+np.where(a>=0,a*(self.high-self.home),a*(self.home-self.low))
    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed,options={'exact_home':True,'command':[0,0]})
        rng=self.np_random
        requested=(options or {}).get('pose')
        if requested is not None:
            if requested not in (*POSES,'near'):raise ValueError(requested)
            pose=requested
        elif self.stage=='fallen' or (self.stage=='mixed' and rng.random()<.5):
            pose=str(rng.choice(['prone','supine','left','right']))
        else:pose='crouch' if rng.random()<.3 else 'near'
        self.pose=pose
        if pose=='near':
            # Small to moderate loss of balance, in all four directions.
            theta=rng.uniform(0,2*np.pi)
            max_angle=20.+22.*min(1.,self.lifetime_steps/30_000) if self.curriculum else 42.
            angle=rng.uniform(8. if self.curriculum else 12.,max_angle)
            roll,pitch=angle*np.sin(theta),angle*np.cos(theta)
            joints=self.home+np.deg2rad(rng.uniform(-5,5,8))
        elif pose=='crouch':
            roll,pitch=rng.uniform(-3,3,2)
            joints=np.deg2rad([0,-30,60,-30]*2)
        else:
            roll,pitch=np.array(POSES[pose])+rng.uniform(-7,7,2)
            joints=self.home+np.deg2rad(rng.uniform(-6,6,8))
        floor_place(self,roll,pitch,joints)
        if pose in ('prone','supine','left','right'):
            mujoco.mj_step(self.model,self.data,nstep=round(.5/self.model.opt.timestep))
        # Do not command home instantly after settling. Align command state
        # to the actual angles, then let policy change targets within speed cap.
        self.target=np.clip(self.data.qpos[self.qaddr],self.low,self.high)
        self.queue=deque([self.target.copy()]*(self.delay+1),maxlen=self.delay+1)
        self.t=0;self.stable_ticks=0;self.prev=np.zeros(8)
        up,h,*_=state_metrics(self)
        self.last_progress=up+4*h
        return self._obs(),{'start_pose':pose}
    def step(self,action):
        self.lifetime_steps+=1
        old=self.prev.copy()
        obs,_,_,_,info=super().step(action)
        if info['reason']=='numerical':
            return obs,-10.,True,False,{**info,'success':False,'start_pose':self.pose,'stable_s':0.}
        up,h,feet,nonfoot,both_soles,stable=state_metrics(self)
        self.stable_ticks=self.stable_ticks+1 if stable else 0
        progress=up+4*h
        delta=progress-self.last_progress;self.last_progress=progress
        # World height/contact used for reward only; observations still
        # consist of projected gravity, gyro, servo feedback and previous action.
        reward=.8*up+3*h+.15*feet-.25*nonfoot+.25*both_soles+2.*delta
        reward-=.025*info['effort_w']+.035*np.mean((np.clip(action,-1,1)-old)**2)+.08*np.mean(np.clip(action,-1,1)**2)
        reward+=.5*stable
        success=self.stable_ticks*self.dt>=1.
        if success:reward+=8.
        timeout=self.t>=self.max_steps and not success
        info.update(success=bool(success),start_pose=self.pose,stable_s=self.stable_ticks*self.dt,
                    reason='recovered' if success else 'timeout' if timeout else '',
                    upright_signed=up,both_soles=both_soles,nonfoot_contact=nonfoot)
        return obs,float(reward),bool(success),bool(timeout),info
