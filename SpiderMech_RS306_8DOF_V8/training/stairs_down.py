"""Continuous up/down course and separate PPO curriculum for descending."""
import mujoco
import numpy as np
from stairs import COURSE, RISE, StairsEnv
from train import SpiderEnv

BREAKS = np.array([1.24, 1.36, 1.48])
HANDOFF = 1.00
ROUND_COURSE = COURSE[:2] + (
    ("landing", .99, 0, .50, .43, .045, ".83 .59 .18 1"),
    ("down_1", 1.30, 0, .12, .43, .030, ".77 .46 .16 1"),
    ("down_2", 1.42, 0, .12, .43, .015, ".74 .35 .14 1"),
)


class DescentEnv(StairsEnv):
    def __init__(self, training=False, on_landing=True, handoff=HANDOFF):
        super().__init__(course=ROUND_COURSE)
        self.descent_training = training
        self.on_landing = on_landing
        self.handoff = handoff
        self.down_touched = False
        self.down_cleared = False

    @property
    def descending(self):
        return self.on_landing or self.data.qpos[0] >= self.handoff

    def _observe(self):
        if not self.descending:
            return super()._observe()
        x = self.data.qpos[0]
        next_edge = BREAKS[np.clip(np.searchsorted(BREAKS, x+.025), 0, 2)]
        terrain = np.clip([(next_edge-x)/.25, (BREAKS[-1]-x)/.25], -10, 10)
        return np.r_[SpiderEnv._observe(self), terrain].astype(np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed, options=options)
        if self.on_landing:
            self.data.qpos[0] = self.np_random.uniform(.94, 1.05) if self.descent_training else HANDOFF
            self.data.qpos[2] += .045
            if self.descent_training:
                self.data.qpos[1] = self.np_random.uniform(-.015,.015)
                self.model.geom_friction[:,0] = self.nominal_friction*self.np_random.uniform(.92,1.08)
        self.last_x = float(self.data.qpos[0])
        self.down_touched = self.down_cleared = False
        self.down_level = 0
        self.phase = float(options.get("phase",0)) % 1 if options else 0.
        mujoco.mj_forward(self.model,self.data)
        return self._observe(), {}

    @staticmethod
    def _height(x):
        return (3 - np.searchsorted(BREAKS, x, side="right")) * RISE

    def _reference(self):
        if not self.descending:
            return super()._reference()
        if self.data.qpos[0] > BREAKS[-1]+.23:
            return SpiderEnv._reference(self)
        root=self.data.qpos[:3]
        rotation=self.data.xmat[self.base].reshape(3,3)
        feet=self.home_pos @ rotation.T+root
        phases=(self.phase+np.array([0,.5,.5,0]))%1
        # Keep the belly high until the rear feet have established support
        # on the lower tread. Forefeet reach gradually to the lower surface.
        support_height=self._height(root[0]-.086)
        desired_root=self.home_height+support_height+.007
        lift=np.clip(desired_root-root[2],-.007,.013)
        targets=[]
        for i,(phase,inverse) in enumerate(zip(phases,self.ik)):
            if phase < .67:
                dx=.022*(.5-phase/.67)
                swing=0.
            else:
                progress=(phase-.67)/.33
                dx=.022*(-.5+.5*(1-np.cos(np.pi*progress)))
                swing=.015*np.sin(np.pi*progress)**2
            surface=self._height(feet[i,0]+dx-.006)
            dz=surface+.0064-feet[i,2]-lift+swing
            targets.extend(inverse @ np.array([dx,dz]))
        return np.clip(targets,-.44,.44)

    def step(self,action):
        if not self.descending:
            return super().step(action)
        obs,_,fell,timeout,info=SpiderEnv.step(self,action)
        self.down_touched |= self.contact_now
        toes=self.data.geom_xpos[self.toes]
        level=int(np.searchsorted(BREAKS,min(toes[:,0])-.006))
        new_level=max(level,self.down_level)
        first_clear=not self.down_cleared and bool(np.all(toes[:,0] > BREAKS[-1]+.007)
                                                and np.all(toes[:,2] < .020))
        self.down_cleared |= first_clear
        progress=info["x_m"]-self.last_x
        self.last_x=info["x_m"]
        reward=np.clip(850*progress,-4,4)-.28+.14*info["upright"]
        reward-=1.6*abs(self.data.qvel[1])+.035*np.mean(np.asarray(action)**2)
        reward+=17*(new_level-self.down_level)
        self.down_level=new_level
        if self.contact_now:
            reward-=65
        if fell:
            reward-=30
        if first_clear and not self.down_touched and not fell:
            reward+=110
        stop=fell or (self.descent_training and (self.contact_now or first_clear))
        timeout=self.descent_training and self.ticks>=650
        info.update(down_crossed=self.down_cleared,down_contact=self.down_touched,
                    down_success=self.down_cleared and not self.down_touched and not fell,
                    route_success=self.cleared and self.down_cleared and
                    not self.touched_steps and not self.down_touched and not fell,
                    completed_steps=self.down_level)
        return obs,float(reward),stop,timeout,info
