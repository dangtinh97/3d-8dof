"""Evaluate the policy handoff on a continuous three-up, three-down route."""
import argparse
import json
from pathlib import Path
from stable_baselines3 import PPO
import torch
from stairs_down import DescentEnv
from train import DT


def run(up, down, phase, command, seeds, handoff=1.0):
    env = DescentEnv(on_landing=False,handoff=handoff)
    runs = []
    for seed in seeds:
        observation, _ = env.reset(seed=seed, options={"phase": phase, "command": command})
        ascent_sec = None
        for step in range(1750):
            actor = down if env.descending else up
            action, _ = actor.predict(observation, deterministic=True)
            observation, _, stop, _, info = env.step(action)
            time = round((step+1)*DT, 2)
            if env.cleared and not env.touched_steps and ascent_sec is None:
                ascent_sec = time
            if stop or env.touched_steps or env.down_touched or env.down_cleared:
                break
        runs.append(dict(seed=seed, seconds=time, ascent_seconds=ascent_sec,
                         x_m=round(info["x_m"],4), fall=info["fall"],
                         ascent_contact=env.touched_steps, descent_contact=env.down_touched,
                         route_success=bool(info.get("route_success", False))))
    env.close()
    return dict(successes=sum(row["route_success"] for row in runs),trials=len(runs),runs=runs)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--up",type=Path,required=True)
    p.add_argument("--down",type=Path,required=True)
    p.add_argument("--phase",type=float,default=0)
    p.add_argument("--command",type=float,default=.055)
    p.add_argument("--handoff",type=float,default=1.0)
    p.add_argument("--seeds",type=int,nargs="+",default=(401,402,403,404,405))
    p.add_argument("--out",type=Path)
    a = p.parse_args()
    torch.set_num_threads(1)
    up = PPO.load(str(a.up),device="cpu")
    down = PPO.load(str(a.down),device="cpu")
    result=dict(phase=a.phase,command_m_s=a.command,rise_mm=15,contact_sample_dt_s=.002,handoff_m=a.handoff,
                **run(up,down,a.phase,a.command,a.seeds,a.handoff))
    report=json.dumps(result,indent=2)+"\n"
    if a.out:
        a.out.write_text(report)
    print(report,end="")


if __name__=="__main__":
    main()
