"""PPO training for the 3 × 15 mm descent."""
import argparse
import json
from pathlib import Path

import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.vec_env import DummyVecEnv
import torch
from stairs_down import DescentEnv
from train import DT, HERE
from train_obstacle import publish


def evaluate(policy,seeds):
    env=DescentEnv()
    runs=[]
    for seed in seeds:
        obs,_=env.reset(seed=seed)
        for tick in range(950):
            action,_=policy.predict(obs,deterministic=True)
            obs,_,ended,_,info=env.step(action)
            if ended or info["down_contact"] or info["down_crossed"]:
                break
        runs.append(dict(seed=seed, seconds=round((tick+1)*DT,2), x_m=round(info["x_m"],4),
                         fall=info["fall"], belly_contact=info["down_contact"],
                         clean_descent=info["down_success"], completed_steps=info["completed_steps"]))
    env.close()
    return dict(successes=sum(r["clean_descent"] for r in runs),trials=len(runs),runs=runs)


class SaveProgress(BaseCallback):
    def __init__(self,output):
        super().__init__()
        self.output=output
        self.best=(-1,-1,-1.)
        self.selected=0

    def _on_step(self):
        return True

    def _on_rollout_start(self):
        if self.num_timesteps % 12288==0:
            self.record()

    def record(self):
        publish(self.model,self.output/"live.zip")
        report=evaluate(self.model,(111,112,113,114,115))
        runs=report["runs"]
        key=(report["successes"],sum(r["completed_steps"] for r in runs),
             float(np.mean([-r["seconds"] if r["clean_descent"] else r["x_m"] for r in runs])))
        if key>self.best:
            self.best=key
            self.selected=self.num_timesteps
            publish(self.model,self.output/"policy.zip")
        print(f"down steps={self.num_timesteps} clean={key[0]}/5 "
              f"risers={[r['completed_steps'] for r in runs]} best={self.selected}",flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--steps",type=int,default=147456)
    p.add_argument("--out",type=Path,default=HERE/"stairs_down_run")
    p.add_argument("--resume",type=Path,default=HERE/"stairs_refine/policy.zip")
    args=p.parse_args()
    torch.set_num_threads(1)
    check_env(DescentEnv(training=True),warn=True)
    args.out.mkdir(parents=True,exist_ok=False)
    env=DummyVecEnv([lambda:DescentEnv(training=True) for _ in range(4)])
    model=PPO.load(str(args.resume),env=env,device="cpu",seed=49,n_steps=384,batch_size=192,
                   n_epochs=5,learning_rate=1.5e-4,gamma=.995,ent_coef=.0006)
    progress=SaveProgress(args.out)
    model.learn(total_timesteps=args.steps,callback=progress)
    progress.record()
    check=evaluate(PPO.load(str(args.out/"policy.zip"),device="cpu"),(311,312,313,314,315))
    report=dict(steps=model.num_timesteps, selected_step=progress.selected, rise_mm=15,
                contact_sample_dt_s=.002,**check)
    (args.out/"evaluation.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Final descent: {check['successes']}/{check['trials']} clean",flush=True)
    env.close()


if __name__=="__main__":
    main()
