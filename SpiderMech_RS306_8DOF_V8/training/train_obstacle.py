"""Warm-start PPO on the notebook course and publish live replay checkpoints."""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.vec_env import DummyVecEnv
import torch

from obstacle import HEIGHT, NotebookEnv
from train import DT, HERE


def evaluate(policy, seeds):
    env = NotebookEnv()
    runs = []
    for seed in seeds:
        obs, _ = env.reset(seed=seed)
        for step in range(1000):
            action = policy.predict(obs, deterministic=True)[0]
            obs, _, stopped, _, info = env.step(action)
            if stopped or info["book_contact"] or info["book_crossed"]:
                break
        runs.append(dict(seed=seed, seconds=round((step+1)*DT, 2),
                         x_m=round(info["x_m"], 4), fall=info["fall"],
                         book_contact=info["book_contact"], crossed_cleanly=info["book_success"]))
    env.close()
    return dict(successes=sum(row["crossed_cleanly"] for row in runs),
                trials=len(runs), runs=runs)


def warm_start(env):
    base = PPO.load(str(HERE/"walk/policy.zip"), device="cpu")
    model = PPO("MlpPolicy", env, policy_kwargs={"net_arch":[64,64]}, device="cpu",
                seed=42, n_steps=384, batch_size=192, n_epochs=6, learning_rate=2.5e-4,
                gamma=.995, ent_coef=.001)
    state = model.policy.state_dict()
    for name, value in base.policy.state_dict().items():
        if state[name].shape == value.shape:
            state[name] = value.clone()
        elif name in {"mlp_extractor.policy_net.0.weight", "mlp_extractor.value_net.0.weight"}:
            state[name].zero_()
            state[name][:, :value.shape[1]] = value
        else:
            raise ValueError(f"Unexpected policy parameter shape: {name}")
    model.policy.load_state_dict(state)
    return model


def publish(model, path):
    temp = path.with_name("pending.zip")
    model.save(str(temp))
    os.replace(temp, path)


class Progress(BaseCallback):
    def __init__(self, output):
        super().__init__()
        self.output = output
        self.best = (-1, -np.inf)
        self.best_step = 0

    def _on_step(self):
        return True

    def record(self):
        publish(self.model, self.output/"live.zip")
        result = evaluate(self.model, (101, 102, 103))
        # Successful approaches come first; distance breaks ties when
        # no checkpoint has yet cleared the obstacle.
        key = (result["successes"], float(np.mean([r["x_m"] for r in result["runs"]])))
        if key > self.best:
            self.best, self.best_step = key, self.model.num_timesteps
            publish(self.model,self.output/"policy.zip")
        print(f"steps={self.model.num_timesteps} clean={key[0]}/3 "
              f"mean_x={key[1]:.3f}m best_step={self.best_step}",flush=True)

    def _on_rollout_start(self):
        if self.num_timesteps % 9216 == 0:
            self.record()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=184320)
    parser.add_argument("--out", type=Path, default=HERE/"notebook")
    args = parser.parse_args()
    torch.set_num_threads(1)
    check_env(NotebookEnv(training=True),warn=True)
    args.out.mkdir(parents=True, exist_ok=False)
    env = DummyVecEnv([lambda: NotebookEnv(training=True) for _ in range(4)])
    model = warm_start(env)
    progress = Progress(args.out)
    model.learn(total_timesteps=args.steps, callback=progress)
    progress.record()
    chosen = PPO.load(str(args.out/"policy.zip"),device="cpu")
    result = evaluate(chosen,(301,302,303,304,305))
    report = dict(height_mm=HEIGHT*1000, steps=model.num_timesteps,
                  best_step=progress.best_step, **result)
    (args.out/"evaluation.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Final: {result['successes']}/{result['trials']} clean crossings",flush=True)
    env.close()


if __name__ == "__main__":
    main()
