"""Fine-tune descent from actual states reached by the ascent controller."""
import argparse
import json
from pathlib import Path

import mujoco
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.vec_env import DummyVecEnv
import torch

from stairs_down import DescentEnv
from train import HERE
from train_obstacle import publish
from verify_stair_route import run

PHASE = .75
COMMAND = .052


def collect(up, target=32):
    env=DescentEnv(on_landing=False)
    states=[]
    for seed in range(1100,1200):
        obs,_=env.reset(seed=seed,options={"phase":PHASE,"command":COMMAND})
        for _ in range(700):
            action,_=up.predict(obs,deterministic=True)
            obs,_,done,_,info=env.step(action)
            if done or env.touched_steps:
                break
            if env.descending:
                if env.cleared:
                    states.append((env.data.qpos.copy(),env.data.qvel.copy(),env.target.copy(),
                                   env.previous.copy(),env.phase))
                break
        if len(states)>=target:
            break
    env.close()
    if len(states)<8:
        raise RuntimeError("Too few clean ascent states for the handoff curriculum")
    return states


class HandoffEnv(DescentEnv):
    def __init__(self,states):
        super().__init__(training=True)
        self.states=states

    def reset(self, *, seed=None, options=None):
        obs,info=super().reset(seed=seed,options=options)
        if self.np_random.random()<.9:
            qpos,qvel,target,previous,phase=self.states[self.np_random.integers(len(self.states))]
            self.data.qpos[:]=qpos
            self.data.qvel[:]=qvel
            self.target=target.copy()
            self.previous=previous.copy()
            self.phase=phase
            self.command=COMMAND
            self.data.ctrl[:]=target
            self.last_x=float(qpos[0])
            self.model.geom_friction[:,0]=self.nominal_friction*self.np_random.uniform(.985,1.015)
            mujoco.mj_forward(self.model,self.data)
            obs=self._observe()
        return obs,info


class Progress(BaseCallback):
    def __init__(self,up,folder):
        super().__init__()
        self.up=up
        self.folder=folder
        self.best=(-1,-1,-np.inf)
        self.selected=0

    def _on_step(self):
        return True

    def _on_rollout_start(self):
        if self.num_timesteps%12288==0:
            self.record()

    def record(self):
        publish(self.model,self.folder/"live.zip")
        report=run(self.up,self.model,PHASE,COMMAND,(201,202,203,204,205))
        key=(report["successes"],sum(r["ascent_seconds"] is not None for r in report["runs"]),
             -sum(r["seconds"] for r in report["runs"]))
        if key>self.best:
            self.best=key
            self.selected=self.num_timesteps
            publish(self.model,self.folder/"policy.zip")
        print(f"handoff steps={self.num_timesteps} clean_route={key[0]}/5 best={self.selected}",flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=HERE/"stairs_handoff_run")
    parser.add_argument("--steps",type=int,default=122880)
    args=parser.parse_args()
    torch.set_num_threads(1)
    up=PPO.load(str(HERE/"stairs_refine/policy.zip"),device="cpu")
    states=collect(up)
    print(f"Collected {len(states)} clean arrival states from the ascent policy",flush=True)
    args.out.mkdir(parents=True,exist_ok=False)
    env=DummyVecEnv([lambda: HandoffEnv(states) for _ in range(4)])
    model=PPO.load(str(HERE/"stairs_down_run"/"policy.zip"),env=env,device="cpu",
                   seed=65,n_steps=384,batch_size=192,n_epochs=5,learning_rate=6e-5,
                   gamma=.995,ent_coef=.0005)
    progress=Progress(up,args.out)
    model.learn(total_timesteps=args.steps,callback=progress)
    progress.record()
    selected=PPO.load(str(args.out/"policy.zip"),device="cpu")
    report=run(up,selected,PHASE,COMMAND,(601,602,603,604,605))
    report.update(steps=model.num_timesteps,best_step=progress.selected,arrival_states=len(states),
                  phase=PHASE,command_m_s=COMMAND,handoff_m=1.0,rise_mm=15,contact_sample_dt_s=.002)
    (args.out/"evaluation.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Final handoff: {report['successes']}/{report['trials']} clean full routes",flush=True)
    env.close()


if __name__=="__main__":
    main()
