"""Three-step curriculum and clean-ascent criterion."""
import mujoco
import numpy as np
from gymnasium.spaces import Box
from train import DT, SpiderEnv

RISERS = np.array([.50, .62, .74])
RISE = .015
LANDING_END = 1.25
COURSE = (
    ("step_1", .56, 0, .12, .43, .015, ".74 .28 .11 1"),
    ("step_2", .68, 0, .12, .43, .030, ".77 .42 .13 1"),
    ("step_3", .995, 0, .51, .43, .045, ".83 .59 .18 1"),
)


def terrain_height(x):
    levels = np.searchsorted(RISERS, x, side="right")
    return np.where(np.asarray(x) < LANDING_END, levels * RISE, 0)


class StairsEnv(SpiderEnv):
    def __init__(self, training=False, refine=False, course=COURSE):
        super().__init__("walk", episode_seconds=17 if training else None, course=course)
        self.training = training
        self.refine = refine
        self.observation_space = Box(-10, 10, (35,), np.float32)
        self.step_ids = self.terrain - {self.floor}
        self.home_pos = self.data.geom_xpos[self.toes] - self.data.qpos[:3]
        self.nominal_friction = self.model.geom_friction[:, 0].copy()
        self.touched_steps = False
        self.cleared = False

    def _observe(self):
        x = self.data.qpos[0]
        front = RISERS[np.clip(np.searchsorted(RISERS, x + .035), 0, 2)]
        terrain = np.clip([(front - x)/.25, (RISERS[-1] - x)/.25], -10, 10)
        return np.r_[super()._observe(), terrain].astype(np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed, options=options)
        if self.training:
            if self.refine and self.np_random.random() < .75:
                self.data.qpos[0] = self.np_random.uniform(-.004, .004)
                self.data.qpos[1] = self.np_random.uniform(-.004, .004)
                friction = self.np_random.uniform(.97, 1.03)
            else:
                self.data.qpos[0] = self.np_random.uniform(.09, .29)
                self.data.qpos[1] = self.np_random.uniform(-.012, .012)
                friction = self.np_random.uniform(.90, 1.10)
            self.model.geom_friction[:, 0] = self.nominal_friction * friction
        self.last_x = float(self.data.qpos[0])
        self.touched_steps = self.cleared = False
        self.max_level = 0
        mujoco.mj_forward(self.model, self.data)
        return self._observe(), {}

    def _reference(self):
        root = self.data.qpos[:3]
        if root[0] < .30 or root[0] > LANDING_END + .16:
            return super()._reference()
        rotation = self.data.xmat[self.base].reshape(3, 3)
        foot_home = self.home_pos @ rotation.T + root
        phases = (self.phase + np.array([0, .5, .5, 0])) % 1
        under_body = float(terrain_height(root[0] + .046))
        behind_body = float(terrain_height(root[0] - .06))
        desired_root_z = self.home_height + max(under_body + .009, behind_body + .011)
        # A modest stance bias lifts the body instead of merely following its
        # present height. Full residual actions remain available to PPO.
        body_lift = np.clip(desired_root_z-root[2], -.008, .014)
        targets = []
        for i, (phase, inverse) in enumerate(zip(phases, self.ik)):
            if phase < .66:
                dx = .027*(.5-phase/.66)
                swing_lift = 0.
                surface = terrain_height(foot_home[i, 0] + dx + .006)
            else:
                swing = (phase-.66)/.34
                dx = .027*(-.5+.5*(1-np.cos(np.pi*swing)))
                surface = terrain_height(foot_home[i, 0] + dx + .007)
                upcoming = terrain_height(foot_home[i, 0] + .021)
                swing_lift = .018*np.sin(np.pi*swing)**2 + max(0, upcoming-surface)*np.sin(np.pi*swing)
            dz = surface + .0064 - foot_home[i, 2] - body_lift + swing_lift
            targets.extend(inverse @ np.array([dx,dz]))
        return np.clip(targets, -.44, .44)

    def _step_physics(self):
        self.contact_now = False
        for _ in range(self.steps_per_action):
            mujoco.mj_step(self.model,self.data)
            if not self.contact_now:
                for c in self.data.contact[:self.data.ncon]:
                    if self.belly in (c.geom1,c.geom2) and (
                        c.geom1 in self.step_ids or c.geom2 in self.step_ids
                    ):
                        self.contact_now = True
                        break

    def step(self,action):
        obs, _, fell, timeout, info = super().step(action)
        self.touched_steps |= self.contact_now
        toes = self.data.geom_xpos[self.toes]
        level = int(np.searchsorted(RISERS, min(toes[:,0])- .006))
        max_level = max(level,self.max_level)
        first_clear = not self.cleared and bool(np.all(toes[:,0] > RISERS[-1]+.007)
                                               and np.all(toes[:,2] > .044))
        self.cleared |= first_clear
        progress = info["x_m"]-self.last_x
        self.last_x = info["x_m"]
        reward = np.clip(850*progress,-4,4) - .31 + .12*info["upright"]
        reward -= 1.5*abs(self.data.qvel[1]) + .04*np.mean(np.asarray(action)**2)
        reward += 15*(max_level-self.max_level)
        self.max_level = max_level
        if self.contact_now:
            reward -= 65
        if fell:
            reward -= 30
        if first_clear and not self.touched_steps and not fell:
            reward += 110
        info.update(stairs_contact=self.touched_steps,stairs_crossed=self.cleared,
                    stairs_success=self.cleared and not self.touched_steps and not fell,
                    completed_steps=self.max_level)
        stop = fell or (self.training and (self.contact_now or first_clear))
        return obs,float(reward),stop,timeout,info
