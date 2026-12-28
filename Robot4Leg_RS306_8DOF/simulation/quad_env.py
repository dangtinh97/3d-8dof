"""8-DOF quad RL environment; simulation only, two sagittal hinges per leg.
Observation deliberately avoids external root velocity/position; reward may use it.
"""
from pathlib import Path
from collections import deque
import json,math
import numpy as np
import mujoco
import gymnasium as gym
from gymnasium import spaces
H=Path(__file__).resolve().parent
C=json.loads((H/'config.json').read_text())
SCHEMA='quad8-rs306-33-v1'
LEG_NAMES=('FL','FR','RL','RR')
DT=.020
L1,L2=.054,.0455
class QuadEnv(gym.Env):
    metadata={'render_modes':['human','rgb_array'],'render_fps':50}
    def __init__(self,task='stand',pose='home',max_seconds=8.,randomize=False,pushes=False,
                 gait_strength=1.,render_mode=None,reset_noise=.06,command_max=.09):
        if task not in ('stand','walk'):raise ValueError(task)
        if pose not in ('home','outward'):raise ValueError(pose)
        self.task=task;self.pose=pose;self.randomize=randomize;self.pushes=pushes;self.gait_strength=float(gait_strength)
        self.render_mode=render_mode;self.reset_noise=reset_noise;self.command_max=float(command_max)
        self.model=mujoco.MjModel.from_xml_path(str(H/'scene.xml'));self.data=mujoco.MjData(self.model)
        self.root=self.model.body('base').id;self.floor=self.model.geom('floor').id
        self.ids=np.array([self.model.joint(n).id for n in C['joint_order']])
        self.qaddr=self.model.jnt_qposadr[self.ids].copy();self.vaddr=self.model.jnt_dofadr[self.ids].copy()
        self.lo,self.hi=self.model.jnt_range[self.ids].T.copy()
        self.home=np.deg2rad(C['home_deg'] if pose=='home' else C['outward_deg'])
        self.toes=[self.model.geom(n+'Toe').id for n in LEG_NAMES]
        self.foot_sites=[self.model.site(n+'_lower_contact').id for n in LEG_NAMES]
        self.dt=DT;self.substeps=round(DT/self.model.opt.timestep);self.max_steps=round(max_seconds/DT)
        self.action_space=spaces.Box(-1.,1.,(8,),dtype=np.float32);self.observation_space=spaces.Box(-10.,10.,(33,),dtype=np.float32)
        self.orig_mass=self.model.body_mass.copy();self.orig_inertia=self.model.body_inertia.copy();self.orig_friction=self.model.geom_friction.copy()
        self.viewer=None;self.renderer=None;self.key_callback=None
        self.command=0.;self.phase=0.;self.prev=np.zeros(8);self.mouse_wrench=np.zeros((self.model.nbody,6))
        self.height=float(self.model.key(pose).qpos[2])
        self.home_foot=np.array([[-L1*np.sin(q1)-L2*np.sin(q1+q2),-L1*np.cos(q1)-L2*np.cos(q1+q2)] for q1,q2 in self.home.reshape(4,2)])
    def set_command(self,v):self.command=0. if self.task=='stand' else float(np.clip(v,-.14,.14))
    def _obs(self):
        R=self.data.site('imu').xmat.reshape(3,3);g=R.T@np.array([0.,0.,-1.])
        gyro=self.data.sensor('imu_gyro').data.copy()
        q=(self.data.qpos[self.qaddr]-self.home)*2.;qd=self.data.qvel[self.vaddr]/6.
        theta=2*np.pi*self.phase
        a=np.r_[g,gyro/5,q,qd,self.prev,self.command/.12,np.sin(theta) if abs(self.command)>.005 else 0.,np.cos(theta) if abs(self.command)>.005 else 0.]
        return np.clip(a,-10,10).astype(np.float32)
    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed);rng=self.np_random
        self.model.body_mass[:]=self.orig_mass;self.model.body_inertia[:]=self.orig_inertia;self.model.geom_friction[:]=self.orig_friction
        if self.randomize:
            factor=rng.uniform(.90,1.1,self.model.nbody)
            self.model.body_mass[:]*=factor;self.model.body_inertia[:]*=factor[:,None]
            self.model.geom_friction[:,0]*=rng.uniform(.8,1.15)
        mujoco.mj_resetData(self.model,self.data);mujoco.mj_setConst(self.model,self.data)
        mujoco.mj_resetDataKeyframe(self.model,self.data,self.model.key(self.pose).id)
        self.kp=C['kp']*(rng.uniform(.88,1.12,8) if self.randomize else np.ones(8));self.kd=C['kd']*(rng.uniform(.85,1.15,8) if self.randomize else np.ones(8))
        self.torque=C['servo_torque_nm']*(rng.uniform(.85,1.05,8) if self.randomize else np.ones(8));self.speed=C['servo_speed_rad_s']*(rng.uniform(.9,1.05,8) if self.randomize else np.ones(8))
        self.delay=int(rng.integers(0,3)) if self.randomize else C['delay_ticks']
        self.target=self.home.copy();self.queue=deque([self.home.copy()]*(self.delay+1),maxlen=self.delay+1)
        self.phase=0.;self.t=0;self.prev=np.zeros(8);self.mouse_wrench.fill(0.);self.manual_force=np.zeros(3);self.manual_steps=0
        self.next_push=int(rng.integers(75,150));self.automatic_force=np.zeros(3);self.until=-1
        # Velocity noise avoids initial geometric penetration.
        if self.reset_noise:
            self.data.qvel[self.vaddr]=rng.uniform(-self.reset_noise,self.reset_noise,8)
            self.data.qvel[:3]=rng.uniform(-.012,.012,3)
        cmd=0. if self.task=='stand' else rng.uniform(.025,self.command_max)
        if self.task=='walk' and rng.random()<.15:cmd=-cmd
        if options and 'command' in options:cmd=options['command']
        self.set_command(cmd);mujoco.mj_forward(self.model,self.data)
        self.start=self.data.qpos[:3].copy();return self._obs(),{}
    def contacts(self):
        grounded=np.zeros(4,dtype=bool);nonfoot=False;torso=False
        for c in self.data.contact[:self.data.ncon]:
            a,b=int(c.geom1),int(c.geom2)
            if self.floor not in (a,b):continue
            g=b if a==self.floor else a
            if g in self.toes:grounded[self.toes.index(g)]=True
            else:
                nonfoot=True
                if self.model.geom_bodyid[g]==self.root:torso=True
        return grounded,nonfoot,torso
    def shove(self,direction,force=.8,seconds=.15):
        v=np.asarray(direction,float);v=v/max(1e-8,np.linalg.norm(v))
        self.manual_force=np.r_[v,0.]*np.clip(force,.1,4.);self.manual_steps=round(seconds/DT)
    def _push(self):
        self.data.xfrc_applied[:]=self.mouse_wrench
        if self.manual_steps>0:self.data.xfrc_applied[self.root,:3]+=self.manual_force;self.manual_steps-=1
        if self.pushes:
            if self.t==self.next_push:
                angle=self.np_random.uniform(0,2*np.pi);mag=self.np_random.uniform(.20,1.1)
                self.automatic_force=np.array([np.cos(angle),np.sin(angle),0.])*mag;self.until=self.t+7;self.next_push=self.t+int(self.np_random.integers(85,180))
            if self.t<self.until:self.data.xfrc_applied[self.root,:3]+=self.automatic_force
    def reference(self):
        """Original gait seed: diagonal pair trot with foot-space IK. Not a trained policy."""
        if self.task=='stand' or abs(self.command)<.005 or self.gait_strength<=0:return self.home.copy(),np.ones(4,dtype=bool)
        stride=(.010+.014*min(abs(self.command)/.10,1.))*self.gait_strength*np.sign(self.command)
        lift=(.007+.009*min(abs(self.command)/.10,1.))*self.gait_strength
        duty=.60;qs=[];stance=[]
        for i,(x0,z0) in enumerate(self.home_foot):
            phi=(self.phase+(0 if i in (0,3) else .5))%1.
            if phi<duty:
                u=phi/duty;x=x0+stride*(.5-u);z=z0;stance.append(True)
            else:
                u=(phi-duty)/(1-duty);x=x0+stride*(-.5+.5*(1-np.cos(np.pi*u)));z=z0+lift*np.sin(np.pi*u)**2;stance.append(False)
            cosq=np.clip((x*x+z*z-L1*L1-L2*L2)/(2*L1*L2),-.99,.995)
            q2=np.sign(self.home[2*i+1])*np.arccos(cosq)
            q1=np.arctan2(-x,-z)-np.arctan2(L2*np.sin(q2),L1+L2*np.cos(q2))
            qs.extend([q1,q2])
        return np.clip(qs,self.lo,self.hi),np.array(stance)
    def step(self,action):
        a=np.asarray(action,float)
        if a.shape!=(8,) or not np.isfinite(a).all():raise ValueError('action must be 8 finite values')
        a=np.clip(a,-1,1);ref,stance=self.reference()
        # Smaller residual around the IK gait preserves reachable range.
        scale=np.deg2rad([18,25]*4)
        cmd=np.clip(ref+a*scale,self.lo,self.hi);self.queue.append(cmd)
        self.target+=np.clip(self.queue[0]-self.target,-self.speed*DT,self.speed*DT)
        self._push();effort=0.
        for _ in range(self.substeps):
            q=self.data.qpos[self.qaddr];qd=self.data.qvel[self.vaddr]
            tau=self.kp*(self.target-q)-self.kd*qd
            avail=np.where(tau*qd>0,self.torque*np.maximum(0,1-np.abs(qd)/self.speed),self.torque)
            self.data.ctrl[:]=np.clip(tau,-avail,avail);effort+=float(np.sum(np.abs(self.data.ctrl*qd)))/self.substeps
            mujoco.mj_step(self.model,self.data)
        self.t+=1
        if self.task=='walk' and abs(self.command)>.005:self.phase=(self.phase+(.9+3.*abs(self.command))*DT)%1.
        else:self.phase=0.
        d=self.data;R=d.xmat[self.root].reshape(3,3);up=float(R[2,2]);height=float(d.xpos[self.root,2])
        vel=R.T@d.qvel[:3];gyro=d.sensor('imu_gyro').data
        feet,bad_contact,torso_contact=self.contacts()
        # World state only for reward/evaluation; body-centric speed tracking.
        track=np.exp(-((vel[0]-self.command)/.075)**2);upright=max(0.,up)
        reward=1.1*upright+.5*np.exp(-((height-self.height)/.025)**2)+1.5*track
        reward-=.7*min(1.,abs(vel[1])/.10)+.035*np.sum(gyro**2)+.008*effort
        reward-=.05*np.mean(a*a)+.10*np.mean((a-self.prev)**2)+.012*np.mean(d.qvel[self.vaddr]**2)
        if self.task=='stand' or abs(self.command)<.005:
            reward+=.50*feet.mean()-.30*np.linalg.norm(vel[:2])/.10
        else:
            reward+=.18*np.mean(feet==stance)
        if bad_contact:reward-=.8
        # Penalty for feet sliding while in contact.
        slip=0.
        for contact,site in zip(feet,self.foot_sites):
            if contact:
                v=np.zeros(6);mujoco.mj_objectVelocity(self.model,d,mujoco.mjtObj.mjOBJ_SITE,site,v,0)
                slip+=float(np.linalg.norm(v[3:5]))
        reward-=.18*slip
        self.prev=a.copy()
        bad=not np.isfinite(d.qpos).all() or not np.isfinite(d.qvel).all()
        end=bool(bad or up<.55 or height<.050 or torso_contact)
        if end:reward-=8;reason='numerical' if bad else 'fall'
        else:reason=''
        info=dict(height_m=height,upright=up,vx_m_s=float(vel[0]),vy_m_s=float(vel[1]),feet=int(feet.sum()),effort_w=effort,reason=reason,
                  displacement_m=float(d.qpos[0]-self.start[0]),expected_stance=stance.tolist())
        if self.render_mode=='human':self.render()
        return self._obs(),float(reward if np.isfinite(reward) else -10),end,self.t>=self.max_steps,info
    def coast(self):
        self.data.ctrl[:]=0;self.data.xfrc_applied[:]=0;mujoco.mj_step(self.model,self.data,nstep=self.substeps)
        if self.render_mode=='human':self.render()
    def render(self):
        if self.render_mode=='human':
            if self.viewer is None:
                import mujoco.viewer
                self.viewer=mujoco.viewer.launch_passive(self.model,self.data,key_callback=self.key_callback)
                self.viewer.cam.distance=.55;self.viewer.cam.elevation=-23;self.viewer.cam.azimuth=120
                self.viewer.opt.geomgroup[3]=0
            if self.viewer.is_running():
                self.viewer.sync();self.mouse_wrench[:]=self.data.xfrc_applied
        elif self.render_mode=='rgb_array':
            if self.renderer is None:self.renderer=mujoco.Renderer(self.model,height=480,width=640)
            self.renderer.update_scene(self.data,camera='follow');return self.renderer.render()
    def close(self):
        if self.viewer:self.viewer.close();self.viewer=None
        if self.renderer:self.renderer.close();self.renderer=None
