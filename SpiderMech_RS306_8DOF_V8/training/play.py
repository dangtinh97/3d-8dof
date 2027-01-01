"""Replay a trained policy in the MuJoCo viewer."""
import argparse
from pathlib import Path
import time

import mujoco.viewer
from stable_baselines3 import PPO
import torch
from train import DT, SpiderEnv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("policy", type=Path)
    parser.add_argument("--task", choices=("stand", "walk"), default="walk")
    parser.add_argument("--continuous", action="store_true", help="no time reset; pause on a fall")
    parser.add_argument("--obstacles", action="store_true", help="add the notebook and two test obstacles")
    parser.add_argument("--notebook", action="store_true", help="use the notebook policy observation")
    parser.add_argument("--watch-policy", type=Path, help="reload atomic flat-ground PPO checkpoints")
    parser.add_argument("--watch-notebook", type=Path, help="reload atomic notebook checkpoints as training runs")
    parser.add_argument("--stairs", action="store_true", help="use the three-step course")
    parser.add_argument("--descent", action="store_true", help="replay from the upper landing")
    parser.add_argument("--down-policy", type=Path, help="switch to a descent policy after ascent")
    parser.add_argument("--start-phase", type=float, default=0)
    parser.add_argument("--command", type=float, default=.055)
    parser.add_argument("--seed", type=int, default=301)
    parser.add_argument("--handoff", type=float, default=1.0)
    parser.add_argument("--watch-down", type=Path, help="watch descent checkpoints between complete routes")
    args = parser.parse_args()
    torch.set_num_threads(1)
    model = PPO.load(str(args.policy), device="cpu")
    env = SpiderEnv(args.task, episode_seconds=None if args.continuous else 6,
                    obstacles=args.obstacles)
    if args.descent or args.down_policy:
        from stairs_down import DescentEnv
        env = DescentEnv(on_landing=args.descent, handoff=args.handoff)
    elif args.stairs:
        from stairs import StairsEnv
        env = StairsEnv()
    elif args.notebook or args.watch_notebook:
        from obstacle import NotebookEnv
        env = NotebookEnv()
    watched_version = None
    last_poll = 0.0
    env.model.vis.headlight.ambient[:] = [.42, .42, .42]
    env.model.vis.headlight.diffuse[:] = [.45, .45, .45]
    options = {"phase": args.start_phase, "command": args.command}
    observation, _ = env.reset(seed=args.seed, options=options)
    if args.stairs and not args.down_policy:
        env.phase = args.start_phase
        observation = env._observe()
    down = PPO.load(str(args.down_policy),device="cpu") if args.down_policy else None
    with mujoco.viewer.launch_passive(env.model, env.data) as viewer:
        print(f"MuJoCo viewer ready: {args.task} · {args.policy.name} · "
              f"continuous={args.continuous} obstacles={args.obstacles} stairs={args.stairs}", flush=True)
        paused = False
        touched_obstacle = False
        showed_crossing = False
        showed_descent = False
        viewer.opt.geomgroup[3] = 0
        viewer.cam.distance = .55
        viewer.cam.elevation = -25
        viewer.cam.azimuth = 135
        while viewer.is_running():
            start = time.monotonic()
            watched_path = args.watch_down or args.watch_notebook or args.watch_policy
            if watched_path and start-last_poll >= 1:
                last_poll = start
                try:
                    version = watched_path.stat().st_mtime_ns
                except FileNotFoundError:
                    version = None
                wait_seconds = 22 if args.watch_down else (6 if args.watch_policy else 16)
                new_rollout = args.watch_policy is not None or watched_version is None or paused or env.ticks * DT >= wait_seconds
                if version is not None and version != watched_version and new_rollout:
                    incoming = PPO.load(str(watched_path), device="cpu")
                    if args.watch_down:
                        down = incoming
                    else:
                        model = incoming
                    watched_version = version
                    observation, _ = env.reset(seed=args.seed,options=options)
                    paused = touched_obstacle = showed_crossing = showed_descent = False
                    print("Loaded training checkpoint", flush=True)
            if not paused:
                actor = down if down and env.descending else model
                action, _ = actor.predict(observation[:actor.observation_space.shape[0]], deterministic=True)
                observation, _, fallen, finished, info = env.step(action)
                if info["belly_obstacle"] and not touched_obstacle:
                    touched_obstacle = True
                    print(f"Obstacle contact: t={env.ticks * DT:.2f}s x={info['x_m']:.3f}m", flush=True)
                if info.get("down_success") and not showed_descent:
                    showed_descent = True
                    print(f"Clean three-step descent: t={env.ticks * DT:.2f}s", flush=True)
                if info.get("stairs_success") and not showed_crossing:
                    showed_crossing = True
                    print(f"Clean three-step ascent: t={env.ticks * DT:.2f}s", flush=True)
                if info.get("book_success") and not showed_crossing:
                    showed_crossing = True
                    print(f"Clean notebook crossing: t={env.ticks * DT:.2f}s", flush=True)
                if env.ticks % 500 == 0 or fallen:
                    print(f"t={env.ticks * DT:.2f}s x={info['x_m']:.3f}m "
                          f"upright={info['upright']:.3f} fall={fallen}", flush=True)
                if fallen and args.continuous:
                    paused = True
                elif fallen or finished:
                    observation, _ = env.reset()
                    touched_obstacle = False
                viewer.cam.lookat[:] = env.data.xpos[env.base]
                if args.obstacles or args.stairs or args.descent or args.down_policy:
                    viewer.cam.lookat[0] += .1
            viewer.sync()
            time.sleep(max(0.0, DT - (time.monotonic() - start)))


if __name__ == "__main__":
    main()
