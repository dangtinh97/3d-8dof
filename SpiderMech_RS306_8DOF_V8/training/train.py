"""PPO training and evaluation for the CAD-derived SpiderMech simulator."""
import argparse
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET

import gymnasium as gym
from gymnasium.spaces import Box
import mujoco
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.vec_env import DummyVecEnv
import torch

HERE = Path(__file__).resolve().parent
LEGS = ("FL", "FR", "RL", "RR")
DT = .02


OBSTACLES = (
    # Center x/y, length/width and full height in metres.
    ("notebook", .59, 0, .18, .31, .015, ".74 .28 .11 1"),
    ("low_strip", .96, 0, .045, .35, .007, ".77 .60 .15 1"),
    ("small_platform", 1.29, -.07, .15, .20, .022, ".24 .55 .41 1"),
)


def load_model(course):
    path = HERE / "scene.xml"
    if not course:
        return mujoco.MjModel.from_xml_path(str(path))
    root = ET.parse(path).getroot()
    root.find("compiler").set("meshdir", str(HERE))
    world = root.find("worldbody")
    for name, x, y, length, width, height, color in course:
        ET.SubElement(world, "geom", name=name, type="box",
                      pos=f"{x} {y} {height/2}", size=f"{length/2} {width/2} {height/2}",
                      rgba=color, friction=".90 .008 .0001", contype="1", conaffinity="2")
    return mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


class SpiderEnv(gym.Env):
    def __init__(self, task="stand", episode_seconds=6, obstacles=False, course=None, model_path=None):
        super().__init__()
        self.task = task
        course = OBSTACLES if obstacles and course is None else course
        if model_path is not None and course:
            raise ValueError("Custom model only supported on flat ground")
        self.model = mujoco.MjModel.from_xml_path(str(model_path)) if model_path is not None else load_model(course)
        self.max_ticks = None if episode_seconds is None else round(episode_seconds / DT)
        self.data = mujoco.MjData(self.model)
        self.base = self.model.body("base").id
        self.floor = self.model.geom("floor").id
        self.terrain = {self.floor}
        if course:
            self.terrain.update(self.model.geom(row[0]).id for row in course)
        self.belly = self.model.geom("belly").id
        self.toes = [self.model.geom(tag + "_toe").id for tag in LEGS]
        self.action_space = Box(-1, 1, (8,), np.float32)
        self.observation_space = Box(-10, 10, (33,), np.float32)
        self.steps_per_action = round(DT / self.model.opt.timestep)
        mujoco.mj_forward(self.model, self.data)
        self.home_height = self.data.qpos[2] - self.data.geom_xpos[self.toes, 2].min() + .0064
        self.ik = self._foot_jacobians()

    def _foot_jacobians(self):
        jac = np.zeros((3, self.model.nv))
        legs = []
        for index, tag in enumerate(LEGS):
            site = self.model.site(tag + "_toe_site").id
            mujoco.mj_jacSite(self.model, self.data, jac, None, site)
            columns = slice(6 + 2*index, 8 + 2*index)
            legs.append(np.linalg.pinv(jac[[0, 2], columns], rcond=.1))
        return np.asarray(legs)

    def _observe(self):
        rotation = self.data.xmat[self.base].reshape(3, 3)
        phase = 2*np.pi*self.phase
        observation = np.r_[rotation[2], self.data.sensor("imu_gyro").data*.2,
                            self.data.qpos[7:]*2, self.data.qvel[6:]/6, self.previous,
                            self.command/.08, np.sin(phase), np.cos(phase)]
        return np.clip(observation, -10, 10).astype(np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        mujoco.mj_resetData(self.model, self.data)
        self.data.qpos[2] = self.home_height
        self.data.qvel[6:] = self.np_random.uniform(-.05, .05, 8)
        self.previous = np.zeros(8)
        self.target = np.zeros(8)
        self.phase = 0.0
        self.ticks = 0
        self.command = .055 if self.task == "walk" else 0.0
        if options and "command" in options and self.task == "walk":
            self.command = float(np.clip(options["command"], -.08, .08))
        mujoco.mj_forward(self.model, self.data)
        return self._observe(), {}

    def _reference(self):
        if self.task == "stand" or abs(self.command) < .005:
            return np.zeros(8)
        phases = (self.phase + np.array([0, .5, .5, 0])) % 1
        targets = []
        stride = .022 * self.command / .055
        for phase, jac_inv in zip(phases, self.ik):
            if phase < .62:
                dx = stride * (.5-phase/.62)
                dz = 0.0
            else:
                swing = (phase-.62)/.38
                dx = stride*(-.5 + .5*(1-np.cos(np.pi*swing)))
                dz = .011*np.sin(np.pi*swing)**2
            targets.extend(jac_inv @ np.array([dx, dz]))
        return np.clip(targets, -.36, .36)

    def _step_physics(self):
        mujoco.mj_step(self.model, self.data, nstep=self.steps_per_action)

    def step(self, action):
        action = np.asarray(action, dtype=np.float64)
        if action.shape != (8,) or not np.isfinite(action).all():
            raise ValueError("Expected eight finite joint actions")
        action = np.clip(action, -1, 1)
        joint_target = np.clip(self._reference() + .18*action, -.52, .52)
        self.target += np.clip(joint_target-self.target, -.12, .12)
        self.data.ctrl[:] = self.target
        self._step_physics()
        self.ticks += 1
        if self.task == "walk":
            self.phase = (self.phase + 1.55*DT) % 1
        up = float(self.data.xmat[self.base, 8])
        height = float(self.data.qpos[2])
        vx, vy = self.data.qvel[:2]
        belly_contacts = {contact.geom2 if contact.geom1 == self.belly else contact.geom1
                          for contact in self.data.contact[:self.data.ncon]
                          if self.belly in (contact.geom1, contact.geom2)}
        belly_obstacle = bool(belly_contacts & (self.terrain - {self.floor}))
        fall = bool(up < .65 or height < .038 or self.floor in belly_contacts)
        tracking = np.exp(-((vx-self.command)/.052)**2)
        height_score = np.exp(-((height-self.home_height)/.025)**2)
        reward = 1.05*up+.55*height_score+1.35*tracking
        if self.task == "walk":
            reward += .7*np.clip(vx*np.sign(self.command)/.07, -1, 1)
        reward -= 2*abs(vy)+.08*np.mean((action-self.previous)**2)+.05*np.mean(action**2)
        reward -= .025*np.sum(self.data.qvel[3:6]**2)
        if fall:
            reward -= 8
        self.previous = action
        info = dict(x_m=float(self.data.qpos[0]), vx_m_s=float(vx), upright=up,
                    height_m=height, fall=fall, belly_obstacle=belly_obstacle)
        time_limit = self.max_ticks is not None and self.ticks >= self.max_ticks
        return self._observe(), float(reward), fall, time_limit, info


def evaluate(policy, task, seeds=(301, 302, 303, 304, 305)):
    env = SpiderEnv(task)
    episodes = []
    for seed in seeds:
        obs, _ = env.reset(seed=seed)
        steps = 0
        total = 0.0
        while True:
            action = policy.predict(obs, deterministic=True)[0] if policy else np.zeros(8)
            obs, reward, failed, timed_out, info = env.step(action)
            total += reward
            steps += 1
            if failed or timed_out:
                break
        episodes.append(dict(seed=seed, fall=failed, seconds=round(steps*DT, 2),
                             displacement_m=round(info["x_m"], 5), reward=round(total, 3)))
    env.close()
    return dict(episodes=episodes, falls=sum(row["fall"] for row in episodes),
                mean_displacement_m=round(float(np.mean([row["displacement_m"] for row in episodes])), 5),
                mean_reward=round(float(np.mean([row["reward"] for row in episodes])), 3))


def save_atomic(model, path):
    """The viewer never reads a partially written checkpoint."""
    temporary = path.with_name(path.stem + ".tmp.zip")
    model.save(str(temporary))
    os.replace(temporary, path)


class SaveBest(BaseCallback):
    def __init__(self, task, output, live=None):
        super().__init__()
        self.task = task
        self.output = output
        self.live = live
        self.best = None
        self.best_step = 0

    def _on_step(self):
        return True

    def _on_rollout_start(self):
        if self.num_timesteps and self.num_timesteps % 8192 == 0:
            self.record()

    def record(self):
        result = evaluate(self.model, self.task, seeds=(101, 102, 103, 104, 105))
        print(f"[PPO] steps={self.num_timesteps} reward={result['mean_reward']:.2f} "
              f"falls={result['falls']}/5 distance={result['mean_displacement_m']:.3f} m", flush=True)
        if self.live is not None:
            save_atomic(self.model, self.live)
        if self.best is None or result["mean_reward"] > self.best["mean_reward"]:
            self.best = result
            self.best_step = self.num_timesteps
            save_atomic(self.model, self.output / "policy.zip")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", choices=("stand","walk"), default="stand")
    parser.add_argument("--steps", type=int, default=32768)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--live", type=Path, help="atomically publish checkpoints for the viewer")
    args = parser.parse_args()
    if args.steps < 1024:
        parser.error("--steps must be at least 1024")
    if args.out.exists():
        parser.error("--out already exists")
    torch.set_num_threads(1)
    check_env(SpiderEnv(args.task), warn=True)
    baseline = evaluate(None, args.task)
    print(f"{args.task} baseline: {baseline['falls']} falls, {baseline['mean_displacement_m']:.3f} m", flush=True)
    args.out.mkdir(parents=True)
    env = DummyVecEnv([lambda: SpiderEnv(args.task) for _ in range(4)])
    settings = dict(device="cpu", seed=42, n_steps=256, batch_size=128, n_epochs=5, learning_rate=3e-4)
    if args.resume:
        model = PPO.load(str(args.resume), env=env, **settings)
    else:
        model = PPO("MlpPolicy", env, policy_kwargs={"net_arch":[64,64]}, **settings)
    selection = SaveBest(args.task, args.out, args.live)
    model.learn(total_timesteps=args.steps, callback=selection)
    selection.record()
    selected = PPO.load(str(args.out/"policy.zip"), device="cpu")
    result = evaluate(selected, args.task)
    manifest = dict(task=args.task, steps=model.num_timesteps, selected_step=selection.best_step,
                    baseline=baseline, policy=result)
    (args.out/"evaluation.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"{args.task} PPO: {result['falls']} falls, {result['mean_displacement_m']:.3f} m", flush=True)
    env.close()


if __name__ == "__main__":
    main()
