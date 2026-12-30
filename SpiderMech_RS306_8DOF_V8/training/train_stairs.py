"""Continue notebook PPO on three 15 mm stair rises."""
import argparse
import json
from pathlib import Path

import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.vec_env import DummyVecEnv
import torch
from stairs import RISE, StairsEnv
from train import DT, HERE
from train_obstacle import publish


def evaluate(policy,seeds):
    env=StairsEnv()
    results=[]
    for seed in seeds:
        obs,_=env.reset(seed=seed)
        for tick in range(1250):
            action,_=policy.predict(obs,deterministic=True)
            obs,_,stop,_,info=env.step(action)
            if stop or info["stairs_contact"] or info["stairs_crossed"]:
                break
        results.append(dict(seed=seed,seconds=round((tick+1)*DT,2),x_m=round(info["x_m"],4),
                            fall=info["fall"], belly_contact=info["stairs_contact"],
                            clean_ascent=info["stairs_success"], completed_steps=info["completed_steps"]))
    env.close()
    return dict(successes=sum(r["clean_ascent"] for r in results),trials=len(results),runs=results)


class Select(BaseCallback):
    def __init__(self,folder):
        super().__init__()
        self.folder=folder
        self.best=(-1,-1,-1,-np.inf)
        self.selected=0

    def _on_step(self):
        return True

    def _on_rollout_start(self):
        if self.num_timesteps % 12288==0:
            self.record()

    def record(self):
        publish(self.model,self.folder/"live.zip")
        trial=evaluate(self.model,(101,102,103,104,105))
        runs=trial["runs"]
        key=(trial["successes"], sum(r["completed_steps"] for r in runs),
             sum(not r["belly_contact"] for r in runs),
             float(np.mean([r["x_m"] if not r["clean_ascent"] else -r["seconds"]/10 for r in runs])))
        if key>self.best:
            self.best=key
            self.selected=self.num_timesteps
            publish(self.model,self.folder/"policy.zip")
        print(f"steps={self.model.num_timesteps} clean={key[0]}/{trial["trials"]} "
              f"completed_rises={[r['completed_steps'] for r in runs]} "
              f"grazes={[r['belly_contact'] for r in runs]} best={self.selected}",flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--steps",type=int,default=245760)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--resume",type=Path,default=HERE/"notebook/policy.zip")
    parser.add_argument("--refine", action="store_true")
    args=parser.parse_args()
    torch.set_num_threads(1)
    check_env(StairsEnv(training=True,refine=args.refine),warn=True)
    args.out.mkdir(parents=True,exist_ok=False)
    env=DummyVecEnv([lambda:StairsEnv(training=True,refine=args.refine) for _ in range(4)])
    model=PPO.load(str(args.resume),env=env,device="cpu",seed=44,n_steps=384,batch_size=192,
                   n_epochs=5,learning_rate=7e-5 if args.refine else 2e-4,gamma=.995,ent_coef=.0006)
    cb=Select(args.out)
    model.learn(total_timesteps=args.steps,callback=cb)
    cb.record()
    selected=PPO.load(str(args.out/"policy.zip"),device="cpu")
    result=evaluate(selected,(301,302,303,304,305))
    summary=dict(rise_mm=1000*RISE,steps=model.num_timesteps,best_step=cb.selected,contact_sample_dt_s=.002,**result)
    (args.out/"evaluation.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(f"Final: {result['successes']}/{result['trials']} clean ascents",flush=True)
    env.close()


if __name__=="__main__":
    main()
