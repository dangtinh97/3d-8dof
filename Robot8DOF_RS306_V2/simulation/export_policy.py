"""Export the deterministic SB3 actor as portable float32 weights for later use.
No physical servo mapping is available; never sends commands to hardware.
"""
import argparse,json
from pathlib import Path
import numpy as np
import torch
from stable_baselines3 import PPO
from control import OBSERVATION_VERSION, CONFIG
from biped_env import OBS_DIM

def main():
    p=argparse.ArgumentParser()
    p.add_argument('policy',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.suffix!='.npz':p.error('output must have .npz extension')
    meta=a.out.with_suffix('.json')
    if a.out.exists() or meta.exists():p.error('output already exists')
    from control import require_walk_actor
    require_walk_actor(a.policy)
    model=PPO.load(str(a.policy),device='cpu')
    policy=model.policy
    if model.observation_space.shape!=(OBS_DIM,) or model.action_space.shape!=(8,):
        p.error('checkpoint observation/action shape differs from V2')
    # Only the default flat SB3 MLP with tanh activations is supported.
    layers=[]
    for layer in policy.mlp_extractor.policy_net:
        if isinstance(layer,torch.nn.Linear):layers.append(layer)
        elif not isinstance(layer,torch.nn.Tanh):p.error('unsupported activation')
    layers.append(policy.action_net)
    params={}
    for i,l in enumerate(layers):
        params[f'w{i}']=l.weight.detach().cpu().numpy().astype(np.float32)
        params[f'b{i}']=l.bias.detach().cpu().numpy().astype(np.float32)
    # Roundtrip comparison of the actor (predict() clips Box commands).
    rng=np.random.default_rng(42)
    obs=rng.uniform(-1,1,(128,OBS_DIM)).astype(np.float32)
    v=obs
    for i in range(len(layers)):
        v=v@params[f'w{i}'].T+params[f'b{i}']
        if i<len(layers)-1:v=np.tanh(v)
    v=np.clip(v,-1,1)
    reference=model.predict(obs,deterministic=True)[0]
    err=float(np.max(np.abs(v-reference)))
    if err>5e-5:raise RuntimeError(f'actor parity failed: {err}')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    np.savez(a.out,**params)
    meta.write_text(json.dumps({'schema':OBSERVATION_VERSION,'layers':[int(x.out_features) for x in layers],
        'input':OBS_DIM,'output':8,'activation':'tanh except final linear + clip',
        'max_abs_error':err,'joint_order':CONFIG['joint_order'],
        'calibration_required':True,'notice':'Actor weights only, do not drive hardware directly.'},indent=2))
    print(f'Saved {a.out}; actor parity max error {err:.3g}. No physical calibration included.')
if __name__=='__main__':main()
