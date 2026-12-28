"""Deterministic, dependency-free policy interface for RS306 V2.

All joint angles use the simulation convention from config.json. Functions do
not communicate with real hardware. Gait reference is a *heuristic*, not a
validated walk or trajectory from the Juan robot.
"""
import math
from pathlib import Path
import json

CONFIG = json.loads((Path(__file__).resolve().parent/'config.json').read_text())
OBSERVATION_VERSION = 'rs306-v2-phase-34-v1'
HOME = tuple(CONFIG['home_rad'])
LIMITS = tuple(tuple(pair) for pair in CONFIG['joint_limits_rad'])
CONTROL_HZ = CONFIG['control_hz']
# Residual is a joint target offset, NOT direct torque. Conservative initial
# amplitude permits balance corrections without requesting full joint travel.
RESIDUAL_SCALE = tuple(math.radians(a) for a in (10, 22, 28, 22, 10, 22, 28, 22))

def clip(x, lo, hi):
    return max(lo, min(x, hi))

def phase_rate(vx, yaw):
    """Cycles/s: zero phase motion if commanded to stand."""
    if abs(vx) < .005 and abs(yaw) < .025:
        return 0.
    return .9 + .65*clip(abs(vx)/.15, 0., 1.) + .15*clip(abs(yaw)/.5, 0., 1.)

def nominal_pose(phase, vx, yaw, strength=1.):
    """Small alternating gait seed. phase in cycles, command m/s and rad/s.

    Hip pitch is negative when flexing forward, knee positive when flexing.
    No ankle roll is available on the mechanical design, so hip roll is small.
    The contact reward (not this function) determines whether it actually walks.
    """
    if phase_rate(vx,yaw)==0 or strength<=0:
        return HOME
    theta = 2*math.pi*(phase%1.)
    stride = math.radians(5+8*clip(abs(vx)/.12,0,1))
    lift = math.radians(9+8*clip(abs(vx)/.12,0,1))
    direction = -1. if vx < -.005 else 1.
    # When L is in swing (sin(theta)>0), shift the body toward the R stance.
    common_roll = math.radians(3.5)*math.sin(theta)
    out=list(HOME)
    for side,offset in enumerate((0.,math.pi)):
        a=theta+offset
        swing=max(0.,math.sin(a))
        # cos() goes down during swing: leg moves from rear to front.
        turn=clip(yaw/.5,-1.,1.)
        step_scale=clip(1.+(-1 if side==0 else 1)*turn*.40,.45,1.55)
        pitch=direction*stride*step_scale*math.cos(a)
        knee=lift*swing*swing
        roll=common_roll + (1 if side==0 else -1)*math.radians(1.5)*swing
        changes=(roll,pitch,knee,-pitch-knee)
        for j,v in enumerate(changes):
            k=4*side+j
            out[k]=clip(HOME[k]+strength*v,*LIMITS[k])
    return tuple(out)

def targets(action, phase, command, gait_strength):
    """Convert normalized residual action to bounded joint targets."""
    if len(action)!=8 or len(command)!=2:
        raise ValueError('expected 8 actions and 2 command components')
    if not all(math.isfinite(float(v)) for v in (*action,*command,phase,gait_strength)):
        raise ValueError('non-finite policy input')
    ref=nominal_pose(phase,*command,clip(gait_strength,0,1))
    return tuple(clip(q+clip(float(a),-1,1)*s,*bounds)
                 for a,q,s,bounds in zip(action,ref,RESIDUAL_SCALE,LIMITS))

def phase_features(phase, vx, yaw):
    if phase_rate(vx,yaw)==0:
        return (0.,1.)
    theta=2*math.pi*(phase%1)
    return (math.sin(theta),math.cos(theta))


def require_walk_actor(path):
    """Reject a known recovery actor even though both policies use 8 actions."""
    if not path:return
    p=Path(path)
    for f in (p.parent/'run.json',p.parent.parent/'run.json'):
        if f.is_file():
            d=json.loads(f.read_text())
            if d.get('observation_schema','').startswith('rs306-recovery'):
                raise ValueError('Recovery checkpoint has a different action mapping; use play-recovery/train-recovery.')
            break
