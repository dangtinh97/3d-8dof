"""MuJoCo/Gymnasium env for the V2 CAD robot. Stand, then residual walking.

Simulation only; servo dynamics and contact are estimates. No real bus I/O.
The 34-float observation is compatible between stand and walk phases.
"""
from collections import deque
from pathlib import Path
import math
import numpy as np
import gymnasium as gym
from gymnasium import spaces
import mujoco
from control import CONFIG as C, HOME, LIMITS, OBSERVATION_VERSION, phase_rate, phase_features, targets

P=Path(__file__).resolve().parent
OBS_DIM=34
class BipedEnv(gym.Env):
    metadata={'render_modes':['human','rgb_array'],'render_fps':50}
    def __init__(self,task='stand',randomize=False,render_mode=None,max_seconds=10.,
                 gait_strength=1.,command_max=.13,reset_noise=0.,pushes=False,model_path=None,balance_train=False):
        super().__init__()
        if task not in ('stand','walk'):raise ValueError(task)
        if render_mode not in (None,'human','rgb_array'):raise ValueError(render_mode)
        if max_seconds<=0 or not 0<=gait_strength<=1 or not .025<=command_max<=.2:
            raise ValueError('invalid environment settings')
        self.task=task;self.randomize=bool(randomize);self.render_mode=render_mode
        self.gait_strength=0. if task=='stand' else gait_strength
        self.command_max=command_max;self.reset_noise=reset_noise;self.pushes=bool(pushes or balance_train);self.balance_train=bool(balance_train)
        self.model=mujoco.MjModel.from_xml_path(str(Path(model_path).resolve() if model_path is not None else P/C['model']))
        self.data=mujoco.MjData(self.model)
        self.names=C['joint_order']
        self.ids=np.array([self.model.joint(n).id for n in self.names],dtype=int)
        self.qaddr=self.model.jnt_qposadr[self.ids].copy()
        self.vaddr=self.model.jnt_dofadr[self.ids].copy()
        self.aids=np.array([self.model.actuator(n).id for n in self.names],dtype=int)
        self.root=self.model.body('base_link').id
        self.floor=self.model.geom('floor').id
        self.feet=[self.model.body(n).id for n in ['left_foot_link','right_foot_link']]
        self.sole_ids=[self.model.geom(n).id for n in ['LSole','RSole']]
        self.foot_ids=set(self.feet)
        self.low,self.high=np.array(LIMITS).T
        self.home=np.array(HOME)
        self.dt=1/C['control_hz']
        self.substeps=round(self.dt/self.model.opt.timestep)
        if self.substeps<=0 or abs(self.substeps*self.model.opt.timestep-self.dt)>1e-8:
            raise ValueError('simulation dt must divide control dt')
        self.max_steps=max(1,round(max_seconds/self.dt))
        self.observation_space=spaces.Box(-10.,10.,(OBS_DIM,),dtype=np.float32)
        self.action_space=spaces.Box(-1.,1.,(8,),dtype=np.float32)
        self.orig_mass=self.model.body_mass.copy()
        self.orig_inertia=self.model.body_inertia.copy()
        self.orig_friction=self.model.geom_friction.copy()
        self.viewer=None;self.renderer=None
        self.key_callback=None
        self.mouse_wrench=np.zeros((self.model.nbody,6))
        self.manual_push_steps=0
        self.manual_push_force=np.zeros(3)
        self.phase=0.
        self.prev=np.zeros(8)
        self.command=np.zeros(2)
    def _state(self):
        # IMU site frame axes aligned to base by CAD. Only orientation, gyro and
        # servo readback are needed for observations, not privileged simulator state.
        R=self.data.site('imu').xmat.reshape(3,3)
        gravity=R.T@np.array([0.,0.,-1.])
        gyro=self.data.sensor('imu_gyro').data.copy()
        return gravity,gyro
    def _obs(self):
        gravity,gyro=self._state()
        q=(self.data.qpos[self.qaddr]-self.home)*2.
        qd=self.data.qvel[self.vaddr]/6.
        command=self.command/np.array([.15,.5])
        raw=np.concatenate([gravity,gyro/5.,q,qd,self.prev,command,phase_features(self.phase,*self.command)])
        return np.clip(raw,-10,10).astype(np.float32)
    def set_command(self,command):
        cmd=np.asarray(command,dtype=float)
        if cmd.shape!=(2,) or not np.isfinite(cmd).all():raise ValueError('command should be [vx,yaw_rate]')
        self.command=np.clip(cmd,[-.15,-.5],[.2,.5])
        if self.task=='stand':self.command[:]=0.
    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed)
        rng=self.np_random
        self.model.body_mass[:]=self.orig_mass
        self.model.body_inertia[:]=self.orig_inertia
        self.model.geom_friction[:]=self.orig_friction
        factor=rng.uniform(.9,1.1,len(self.orig_mass)) if self.randomize else np.ones(len(self.orig_mass))
        self.model.body_mass[:]*=factor
        self.model.body_inertia[:]*=factor[:,None]
        if self.randomize:self.model.geom_friction[:,0]*=rng.uniform(.75,1.2)
        mujoco.mj_resetData(self.model,self.data)
        mujoco.mj_setConst(self.model,self.data)
        mujoco.mj_resetDataKeyframe(self.model,self.data,self.model.key('home').id)
        self.kp=C['kp']*(rng.uniform(.8,1.2,8) if self.randomize else np.ones(8))
        self.kd=C['kd']*(rng.uniform(.8,1.2,8) if self.randomize else np.ones(8))
        self.torque=C['torque_limit_nm']*(rng.uniform(.75,1.15,8) if self.randomize else np.ones(8))
        self.speed=C['no_load_speed_rad_s']*(rng.uniform(.85,1.10,8) if self.randomize else np.ones(8))
        self.delay=int(rng.integers(0,4)) if self.randomize else C['delay_control_ticks']
        self.prev=np.zeros(8)
        self.target=self.home.copy()
        self.queue=deque([self.home.copy() for _ in range(self.delay+1)],maxlen=self.delay+1)
        self.phase=0.
        self.t=0
        self.travel_start=self.data.qpos[:3].copy()
        self.set_command([0,0] if self.task=='stand' else [rng.uniform(.025,self.command_max),rng.uniform(-.2,.2)])
        if options and 'command' in options:self.set_command(options['command'])
        if self.reset_noise>0 and not (options and options.get('exact_home')):
            # Perturb velocities rather than geometry/initial foot height.
            self.data.qvel[self.vaddr]=rng.uniform(-self.reset_noise,self.reset_noise,8)
            self.data.qvel[:3]=rng.uniform(-.02,.02,3)*min(1,self.reset_noise/.1)
        self.data.xfrc_applied[:]=0.
        self.mouse_wrench.fill(0.)
        self.manual_push_steps=0
        self.manual_push_force.fill(0.)
        self.next_push=int(rng.integers(100,180))
        self.push_until=-1
        self.push_vec=np.zeros(3)
        mujoco.mj_forward(self.model,self.data)
        return self._obs(),{}
    def _contacts(self):
        contacts=set();nonfoot=False
        for i in range(self.data.ncon):
            c=self.data.contact[i]
            a,b=int(c.geom1),int(c.geom2)
            if self.floor not in (a,b):continue
            geom=b if a==self.floor else a
            body=int(self.model.geom_bodyid[geom])
            if body in self.foot_ids:
                contacts.add(body)
            else:nonfoot=True
        return contacts,nonfoot
    def shove(self,direction,force_n=.8,duration_s=.15):
        """Bounded external force in the horizontal *body* frame (simulation)."""
        direction=np.asarray(direction,dtype=float)
        mag=np.linalg.norm(direction)
        if direction.shape!=(2,) or not np.isfinite(direction).all() or mag<1e-8:
            raise ValueError('nonzero finite horizontal direction required')
        R=self.data.xmat[self.root].reshape(3,3)
        world=R@np.r_[direction/mag,0.]
        world[2]=0.
        self.manual_push_force=world/max(1e-8,np.linalg.norm(world))*float(np.clip(force_n,0.,4.))
        self.manual_push_steps=max(1,round(float(np.clip(duration_s,.02,.5))/self.dt))
    def _push(self):
        # Keep the force that the passive viewer applied via sync. Clear only
        # once per control step and combine independent manual/automatic shoves.
        self.data.xfrc_applied[:]=self.mouse_wrench
        if self.manual_push_steps>0:
            self.data.xfrc_applied[self.root,:3]+=self.manual_push_force
            self.manual_push_steps-=1
        if not self.pushes:return
        if self.t==self.next_push:
            theta=self.np_random.uniform(0,2*math.pi)
            if self.balance_train:
                # Prefer weak fore/aft disturbances, still sample all directions.
                if self.np_random.random()<.5:theta=float(self.np_random.choice([0.,math.pi]))+self.np_random.uniform(-.2,.2)
                magnitude=self.np_random.uniform(.35,1.45)
                self.push_until=self.t+int(self.np_random.integers(6,10))
            else:
                magnitude=self.np_random.uniform(.1,.35)
                self.push_until=self.t+5
            self.push_vec=np.array([math.cos(theta),math.sin(theta),0.])*magnitude
            self.next_push=self.t+int(self.np_random.integers(120,250))
        if self.t<self.push_until:self.data.xfrc_applied[self.root,:3]+=self.push_vec
    def _joint_targets(self,action):
        return targets(action,self.phase,self.command,self.gait_strength)
    def step(self,action,*,joint_target=None):
        a=np.asarray(action,dtype=float)
        if a.shape!=(8,) or not np.isfinite(a).all():raise ValueError('invalid action')
        a=np.clip(a,-1,1)
        cmd=np.asarray(self._joint_targets(a) if joint_target is None else joint_target,dtype=float)
        if cmd.shape!=(8,) or not np.isfinite(cmd).all():raise ValueError('invalid joint target')
        cmd=np.clip(cmd,self.low,self.high)
        self.queue.append(cmd)
        self.target+=np.clip(self.queue[0]-self.target,-self.speed*self.dt,self.speed*self.dt)
        self._push()
        total_effort=0.;bad_state=False
        for _ in range(self.substeps):
            q=self.data.qpos[self.qaddr];qd=self.data.qvel[self.vaddr]
            torque=self.kp*(self.target-q)-self.kd*qd
            # Speed-dependent driving torque; braking torque remains available.
            accelerating=torque*qd>0
            available=np.where(accelerating,self.torque*np.clip(1-np.abs(qd)/self.speed,0,1),self.torque)
            self.data.ctrl[self.aids]=np.clip(torque,-available,available)
            total_effort+=float(np.sum(np.abs(self.data.ctrl[self.aids]*qd)))/self.substeps
            mujoco.mj_step(self.model,self.data)
            if not (np.isfinite(self.data.qpos).all() and np.isfinite(self.data.qvel).all()):
                bad_state=True;break
        self.t+=1
        self.phase=(self.phase+phase_rate(*self.command)*self.dt)%1.
        g,gyro=self._state()
        R=self.data.xmat[self.root].reshape(3,3)
        # mj_objectVelocity returns rotational then translational world velocity.
        root_vel=np.zeros(6)
        mujoco.mj_objectVelocity(self.model,self.data,mujoco.mjtObj.mjOBJ_BODY,self.root,root_vel,0)
        vel=R.T@root_vel[3:]
        height=float(self.data.xpos[self.root,2])
        contacts,bad_contact=self._contacts()
        finite=not bad_state and bool(np.isfinite(np.r_[g,gyro,vel,height,total_effort]).all())
        upright=max(0.,-float(g[2])) if finite else 0.
        reason=('numerical' if not finite else 'low_height' if height<.105 else
                'tilt' if upright<.55 else 'body_contact' if bad_contact else '')
        terminated=bool(reason)
        truncated=self.t>=self.max_steps and not terminated
        if finite:
            track=math.exp(-((vel[0]-self.command[0])/.09)**2-((gyro[2]-self.command[1])/.45)**2)
            # Reward contact stability, command tracking and smooth/low-power control.
            reward=(1.0*upright + 1.1*track - .6*abs(float(vel[1])) - .025*total_effort
                    -.07*float(np.mean((a-self.prev)**2))-.025*float(np.mean((self.data.qvel[self.vaddr]/3.)**2))
                    -.5*abs(height-float(self.model.key('home').qpos[2])))
            if phase_rate(*self.command)==0.:
                reward+=(.20 if self.balance_train else .35)*(len(contacts)==2)-.25*float(np.mean((self.data.qpos[self.qaddr]-self.home)**2))
                if self.balance_train:
                    # Make motionless standing and low-frequency correction
                    # more valuable than rapid servo oscillations.
                    reward-=.18*float(np.mean(gyro**2))+.6*float(np.linalg.norm(vel[:2]))
                    reward-=.12*float(np.mean(self.data.qvel[self.vaddr]**2))
                    reward-=.20*float(np.mean((a-self.prev)**2))+.08*float(np.mean(a**2))
                    reward-=.25*float(np.linalg.norm(self.data.qpos[:2]-self.travel_start[:2]))
            else:
                # Encourage alternate support, with a smooth target at transitions.
                theta=2*math.pi*self.phase
                expected=[math.sin(theta)<0,math.sin(theta)>0]
                align=sum(int((foot in contacts)==support) for foot,support in zip(self.feet,expected))/2
                reward+=.18*abs(math.sin(theta))*align
                if self.command[0]>.005:
                    reward+=.3*float(np.clip(vel[0]/max(.03,self.command[0]),-1,1))
            # A contact point should not move rapidly relative to the floor.
            slip=0.
            for foot,geom in zip(self.feet,self.sole_ids):
                if foot in contacts:
                    v=np.zeros(6)
                    mujoco.mj_objectVelocity(self.model,self.data,mujoco.mjtObj.mjOBJ_GEOM,geom,v,0)
                    slip+=float(np.linalg.norm(v[3:5]))
            reward-=.15*slip
        else:reward=-5.
        if terminated:reward=-5.
        self.prev=a.copy()
        obs=self._obs() if finite else np.zeros(OBS_DIM,dtype=np.float32)
        if not np.isfinite(obs).all():
            obs=np.zeros(OBS_DIM,dtype=np.float32);terminated=True;truncated=False;reward=-5.;reason='numerical'
        info={'height_m':height if finite else 0.,'upright':upright,'vx_m_s':float(vel[0]) if finite else 0.,
              'vy_m_s':float(vel[1]) if finite else 0.,'yaw_rad_s':float(gyro[2]) if finite else 0.,
              'foot_contacts':len(contacts),'left_contact':self.feet[0] in contacts,
              'right_contact':self.feet[1] in contacts,'effort_w':total_effort if finite else 0.,
              'command_vx':float(self.command[0]),'command_yaw':float(self.command[1]),
              'reason':reason,'phase':self.phase}
        if self.render_mode=='human':self.render()
        return obs,float(reward),bool(terminated),bool(truncated),info
    def coast(self):
        """Preview-only unpowered physics after a fall; never used by PPO."""
        self.data.ctrl[:]=0.
        self.data.xfrc_applied[:]=self.mouse_wrench
        for _ in range(self.substeps):
            mujoco.mj_step(self.model,self.data)
        if self.render_mode=='human':self.render()
    def render(self):
        if self.render_mode=='rgb_array':
            if self.renderer is None:self.renderer=mujoco.Renderer(self.model,height=480,width=640)
            self.renderer.update_scene(self.data,camera='follow')
            return self.renderer.render().copy()
        if self.render_mode!='human':return None
        if self.viewer is None:
            from mujoco import viewer
            self.viewer=viewer.launch_passive(self.model,self.data,key_callback=self.key_callback,show_left_ui=False,show_right_ui=False)
            with self.viewer.lock():
                self.viewer.opt.geomgroup[3]=0
                self.viewer.cam.type=mujoco.mjtCamera.mjCAMERA_TRACKING
                self.viewer.cam.trackbodyid=self.root
                self.viewer.cam.distance=.65
                self.viewer.cam.azimuth=120
                self.viewer.cam.elevation=-15
        if self.viewer.is_running():
            # sync() imports mouse perturbations from the GUI. Do not erase them
            # in step(), and do not accumulate the previous scripted force.
            self.data.xfrc_applied[:]=0.
            self.viewer.sync()
            with self.viewer.lock():
                self.mouse_wrench.fill(0.)
                selector=self.viewer.perturb
                body=int(selector.select)
                if selector.active and 0<body<self.model.nbody:
                    wrench=self.data.xfrc_applied[body].copy()
                    if np.isfinite(wrench).all():
                        # Clamp large drag impulses to avoid numerical blow-up.
                        for sl,limit in ((slice(0,3),4.),(slice(3,6),.25)):
                            norm=np.linalg.norm(wrench[sl])
                            if norm>limit:wrench[sl]*=limit/norm
                        self.mouse_wrench[body]=wrench
    def close(self):
        if self.viewer is not None:self.viewer.close();self.viewer=None
        if self.renderer is not None:self.renderer.close();self.renderer=None
