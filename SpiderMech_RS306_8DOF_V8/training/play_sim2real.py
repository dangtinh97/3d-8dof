"""Replay the calibrated slow-gait simulation, not a hardware command sender."""
import argparse,json,time
from pathlib import Path
import mujoco.viewer
import torch
from stable_baselines3 import PPO
from train_sim2real import HardwareEnv


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--scene',type=Path);p.add_argument('--watch',action='store_true');a=p.parse_args();torch.set_num_threads(1)
    profile=json.loads((a.run/'hardware_profile.json').read_text());scene=a.scene or Path(profile['scene'])
    if not scene.is_file():scene=a.run.parent/'cad/scene.xml'
    checkpoint=a.run/('live.zip' if a.watch else 'candidate.zip');model=PPO.load(str(checkpoint),device='cpu');version=checkpoint.stat().st_mtime_ns
    env=HardwareEnv(profile,scene,randomize=False);obs,_=env.reset(seed=301)
    print(f'MuJoCo calibrated viewer: {env.period*1000:.0f}ms control interval, same guarded command envelope as firmware.',flush=True)
    with mujoco.viewer.launch_passive(env.model,env.data) as viewer:
        viewer.cam.distance=.55;viewer.cam.elevation=-25;viewer.cam.azimuth=135;viewer.opt.geomgroup[3]=0
        while viewer.is_running():
            start=time.monotonic();action=model.predict(obs,deterministic=True)[0];obs,_,fall,end,info=env.step(action)
            viewer.cam.lookat[:]=env.data.xpos[env.base];viewer.sync()
            if fall or end:
                print(f'{env.ticks*env.period:.1f}s: x={info["x_m"]*1000:.1f}mm y={info["y_m"]*1000:.1f}mm fall={fall}',flush=True)
                if a.watch and checkpoint.stat().st_mtime_ns!=version:
                    model=PPO.load(str(checkpoint),device='cpu');version=checkpoint.stat().st_mtime_ns
                obs,_=env.reset(seed=301)
            time.sleep(max(0,env.period-(time.monotonic()-start)))
    env.close()

if __name__=='__main__':main()
