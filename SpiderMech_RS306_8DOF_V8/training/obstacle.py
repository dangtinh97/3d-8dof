"""Notebook curriculum and rollout criteria shared by trainer and preview."""
import mujoco
import numpy as np
from gymnasium.spaces import Box

from train import DT, OBSTACLES, SpiderEnv

NAME, CENTER, _, LENGTH, _, HEIGHT, _ = OBSTACLES[0]
FRONT = CENTER - LENGTH / 2
BACK = CENTER + LENGTH / 2


class NotebookEnv(SpiderEnv):
    def __init__(self, training=False):
        super().__init__("walk", episode_seconds=14 if training else None, obstacles=True)
        self.training = training
        self.orig_friction = self.model.geom_friction[:, 0].copy()
        self.observation_space = Box(-10, 10, (35,), np.float32)
        self.hit_book = False
        self.crossed_book = False

    def _observe(self):
        x = self.data.qpos[0]
        terrain = np.clip([(FRONT-x)/.25, (BACK-x)/.25], -10, 10)
        return np.r_[super()._observe(), terrain].astype(np.float32)

    def reset(self, *, seed=None, options=None):
        _, _ = super().reset(seed=seed, options=options)
        tail = self.data.qpos
        if self.training:
            tail[0] = self.np_random.uniform(.05, .30)
            tail[1] = self.np_random.uniform(-.014, .014)
            friction = self.np_random.uniform(.9, 1.1)
            self.model.geom_friction[:, 0] = self.orig_friction * friction
        self.start_x = self.last_x = float(tail[0])
        self.hit_book = self.crossed_book = False
        self.book_id = self.model.geom(NAME).id
        mujoco.mj_forward(self.model, self.data)
        return self._observe(), {}

    def _reference(self):
        if self.data.qpos[0] < FRONT-.27 or self.data.qpos[0] > BACK+.16:
            return super()._reference()
        # Raise the body before reaching the notebook and lift the swing
        # feet higher while over it. The policy learns bounded corrections.
        x = self.data.qpos[0]
        blend = min(np.clip((x-FRONT+.27)/.12, 0, 1), np.clip((BACK+.16-x)/.06, 0, 1))
        phases = (self.phase + np.array([0, .5, .5, 0])) % 1
        targets = []
        stride = .022 * self.command / .055
        for phase, jacobian in zip(phases, self.ik):
            dz = -.012*blend
            if phase < .62:
                dx = stride*(.5-phase/.62)
            else:
                swing = (phase-.62)/.38
                dx = stride*(-.5 + .5*(1-np.cos(np.pi*swing)))
                dz += (.011+.017*blend)*np.sin(np.pi*swing)**2
            targets.extend(jacobian @ np.array([dx, dz]))
        return np.clip(targets, -.43, .43)

    def _step_physics(self):
        self.book_contact_during_step = False
        for _ in range(self.steps_per_action):
            mujoco.mj_step(self.model, self.data)
            if not self.book_contact_during_step:
                self.book_contact_during_step = any(
                    (c.geom1 == self.belly and c.geom2 == self.book_id) or
                    (c.geom2 == self.belly and c.geom1 == self.book_id)
                    for c in self.data.contact[:self.data.ncon])

    def step(self, action):
        obs, _, fall, timeout, info = super().step(action)
        contact_now = self.book_contact_during_step
        self.hit_book |= contact_now
        fully_over = bool(np.all(self.data.geom_xpos[self.toes, 0] > BACK + .007))
        first_cross = fully_over and not self.crossed_book
        self.crossed_book |= fully_over
        x = info["x_m"]
        progress = x-self.last_x
        self.last_x = x
        reward = np.clip(720*progress, -4, 4)-.28+.15*info["upright"]
        reward -= 2.5*abs(self.data.qvel[1])+.04*np.mean(np.asarray(action)**2)
        if contact_now:
            reward -= 35
        if fall:
            reward -= 25
        if first_cross and not self.hit_book and not fall:
            reward += 70
        success = self.crossed_book and not self.hit_book
        info.update(book_contact=self.hit_book, book_crossed=self.crossed_book,
                    book_success=success)
        terminated = fall or (self.training and (contact_now or first_cross))
        return obs, float(reward), terminated, timeout, info
