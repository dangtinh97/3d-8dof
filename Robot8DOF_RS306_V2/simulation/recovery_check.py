"""Get-up feasibility probe, using the existing V2 model and actuator limits.

No state reset/teleport or external force during a candidate trajectory.
A seed pose is placed without floor penetration, then allowed to settle
unpowered. This is an open-loop search, not a proof of impossibility.
"""
import argparse,json,math,time
from pathlib import Path
from collections import deque
import numpy as np
import mujoco
from biped_env import BipedEnv
from control import CONFIG as C
P=Path(__file__).resolve().parent
POSES={'prone':(0,90),'supine':(0,-90),'left':(-90,0),'right':(90,0),'crouch':(0,0)}

def floor_place(env,roll_deg,pitch_deg,joints=None,clearance=.001):
    """Place an initial state above floor using actual collision box extents."""
    d,m=env.data,env.model
    if joints is not None:d.qpos[env.qaddr]=np.clip(joints,env.low,env.high)
    r,p=np.deg2rad([roll_deg,pitch_deg])/2
    d.qpos[:3]=0
    d.qpos[3:7]=[np.cos(r)*np.cos(p),np.sin(r)*np.cos(p),np.cos(r)*np.sin(p),-np.sin(r)*np.sin(p)]
    d.qvel[:]=0;d.ctrl[:]=0;d.xfrc_applied[:]=0
    mujoco.mj_forward(m,d)
    support=[]
    for i in np.flatnonzero(m.geom_contype!=0):
        typ=int(m.geom_type[i]);size=m.geom_size[i];R=d.geom_xmat[i].reshape(3,3)
        if typ==int(mujoco.mjtGeom.mjGEOM_BOX):
            radius=np.sum(np.abs(R[2,:])*size)
        elif typ==int(mujoco.mjtGeom.mjGEOM_CAPSULE):
            radius=size[0]+abs(R[2,2])*size[1]
        elif typ==int(mujoco.mjtGeom.mjGEOM_CYLINDER):
            radius=size[0]*math.sqrt(max(0.,1.-R[2,2]**2))+size[1]*abs(R[2,2])
        elif typ==int(mujoco.mjtGeom.mjGEOM_SPHERE):
            radius=size[0]
        elif typ==int(mujoco.mjtGeom.mjGEOM_ELLIPSOID):
            radius=np.linalg.norm(R[2,:]*size)
        else:continue
        support.append(d.geom_xpos[i,2]-radius)
    if not support:raise RuntimeError('no supported collision geometry')
    d.qpos[2]=clearance-min(support)
    mujoco.mj_forward(m,d)

def fallen_state(env,pose,seed=42,noise=0.,settle=.50):
    obs,_=env.reset(seed=seed,options={'exact_home':True,'command':[0,0]})
    roll,pitch=POSES[pose]
    rng=np.random.default_rng(seed)
    joints=env.home.copy()
    if pose=='crouch':joints=np.deg2rad([0,-30,60,-30]*2)
    if noise:
        roll+=rng.uniform(-noise,noise);pitch+=rng.uniform(-noise,noise)
        joints+=np.deg2rad(rng.uniform(-noise/2,noise/2,8))
    floor_place(env,roll,pitch,joints)
    # Crouch remains motor-supported initially; fallen states settle without torque.
    if pose!='crouch':
        mujoco.mj_step(env.model,env.data,nstep=round(settle/env.model.opt.timestep))
    return env._obs()

def state_metrics(env):
    d=env.data
    up=float(d.xmat[env.root,8])
    h=float(d.xpos[env.root,2])
    feet,other=env._contacts()
    sole_ids=env.sole_ids
    both_soles=all(any((c.geom1==env.floor and c.geom2==gid) or (c.geom2==env.floor and c.geom1==gid)
                      for c in d.contact[:d.ncon]) for gid in sole_ids)
    stable=up>.94 and h>.158 and both_soles and not other and np.linalg.norm(d.qvel[:3])<.12 and np.linalg.norm(d.qvel[3:6])<.8
    return up,h,len(feet),other,both_soles,bool(stable)

class Probe:
    def __init__(self,pose,seed=42,noise=0.,variant="v2",model_path=None):
        self.env=BipedEnv('stand',model_path=model_path)
        self.pose=pose
        self.variant=variant
        if variant=='wide':
            # Hypothetical experiment only, NOT valid V2 CAD or real commands.
            # Keep servo torque, mass, geometry and roll range unchanged.
            self.env.low[[1,2,3,5,6,7]]=np.deg2rad([-85,-110,-65]*2)
            self.env.high[[1,2,3,5,6,7]]=np.deg2rad([85,110,65]*2)
            self.env.model.jnt_range[self.env.ids]=np.column_stack([self.env.low,self.env.high])
        fallen_state(self.env,pose,seed,noise)
        self.m,self.d=self.env.model,self.env.data
        self.spec=mujoco.mjtState.mjSTATE_INTEGRATION
        self.initial=np.empty(mujoco.mj_stateSize(self.m,self.spec))
        mujoco.mj_getState(self.m,self.d,self.initial,self.spec)
        self.initial_metrics=state_metrics(self.env)
        self.lo,self.hi=self.env.low,self.env.high
        self.vaddr,self.qaddr=self.env.vaddr,self.env.qaddr
        self.home=self.env.home.copy()
        self.dt=self.env.dt
        self.substeps=self.env.substeps

    def trial(self,targets,durations=(.35,.45,.5),hold=1.5,render=None,stabilizer=None):
        # Restore only before the trial. All recovery after that uses motor torques.
        e,m,d=self.env,self.m,self.d
        mujoco.mj_setState(m,d,self.initial,self.spec);mujoco.mj_forward(m,d)
        target=np.clip(d.qpos[self.qaddr],self.lo,self.hi)
        lag=deque([target.copy()]*(C['delay_control_ticks']+1),maxlen=C['delay_control_ticks']+1)
        # Same PD and speed-dependent torque model as BipedEnv.
        cap=e.torque; sp=e.speed; kp=e.kp;kd=e.kd
        consecutive=0;maxstable=0;best=-1.;peak_up=-1.;peak_h=0.;peak_torque=0.;limit_violation=0.
        last=None;time_s=0.;last_score=-1.;latched=False;e.prev=np.zeros(8)
        for qref,duration in zip([*targets,self.home],[*durations,hold]):
            qref=np.clip(qref,self.lo,self.hi)
            for _ in range(round(duration/self.dt)):
                desired=qref
                if stabilizer is not None:
                    up0,h0,feet0,other0,*_=state_metrics(e)
                    if up0>.87 and h0>.145 and feet0 and not other0:latched=True
                    if latched:
                        desired=np.clip(stabilizer(e),self.lo,self.hi)
                lag.append(desired)
                target+=np.clip(lag[0]-target,-sp*self.dt,sp*self.dt)
                for _ in range(self.substeps):
                    q=d.qpos[self.qaddr];qd=d.qvel[self.vaddr]
                    tau=kp*(target-q)-kd*qd
                    avail=np.where(tau*qd>0,cap*np.maximum(0,1-np.abs(qd)/sp),cap)
                    d.ctrl[:]=np.clip(tau,-avail,avail)
                    peak_torque=max(peak_torque,float(np.max(np.abs(d.ctrl))))
                    mujoco.mj_step(m,d)
                time_s+=self.dt
                up,h,feet,other,soles,stable=state_metrics(e)
                last=(up,h,feet,other,soles,stable)
                consecutive=consecutive+1 if stable else 0
                maxstable=max(maxstable,consecutive)
                peak_up=max(peak_up,up);peak_h=max(peak_h,h)
                lim=np.maximum(self.lo-d.qpos[self.qaddr],d.qpos[self.qaddr]-self.hi)
                limit_violation=max(limit_violation,float(np.max(lim)))
                # A transient upright posture is less valuable than sustained
                # feet-only support. Height/orientation guide search from the floor.
                last_score=1.5*up+5*min(h,.2)+.35*feet-.45*other+.25*soles
                best=max(best,last_score)
                if render:render(e)
        passed=consecutive*self.dt>=1.0
        # Allow exploration, but prefer final stable standing over peak height.
        score=best+.65*last_score+2*maxstable*self.dt+4*int(passed)
        if not np.isfinite(d.qpos).all():score=-100;passed=False
        return dict(success=bool(passed),score=float(score),initial_up=self.initial_metrics[0],
                    initial_height_m=self.initial_metrics[1],initial_feet=self.initial_metrics[2],
                    initial_nonfoot_contact=bool(self.initial_metrics[3]),
                    peak_up=peak_up,peak_height_m=peak_h,stable_final_s=consecutive*self.dt,
                    max_stable_s=maxstable*self.dt,final_up=last[0],final_height_m=last[1],
                    final_feet=last[2],final_both_soles=last[4],final_nonfoot_contact=bool(last[3]),
                    stabilizer_engaged=latched,peak_torque_nm=peak_torque,max_joint_limit_overshoot_deg=math.degrees(max(0,limit_violation)))

def seeds(probe):
    # Explicit symmetric bends plus asymmetric kicks, using only model limits.
    H=probe.home;lo=probe.lo;hi=probe.hi
    home=H.copy()
    deep=np.deg2rad([0,-40,60,-20]*2)
    extend=np.deg2rad([0,40,-60,20]*2)
    tuck=np.deg2rad([0,-40,-60,40]*2)
    back=np.deg2rad([0,40,60,-40]*2)
    splay=np.deg2rad([32,-40,60,-20,-32,-40,60,-20])
    l=deep.copy();l[4:]=extend[4:]
    r=extend.copy();r[4:]=deep[4:]
    for a,b,c in [(home,home,home),(deep,deep,home),(extend,deep,home),
                  (deep,extend,home),(tuck,back,home),(back,tuck,home),
                  (splay,deep,home),(l,r,deep),(r,l,deep),(l,deep,home),(r,deep,home)]:
        yield np.clip(np.array([a,b,c]),lo,hi)

def search(pose,trials,seed=42,variant="v2",durations=(.35,.45,.5),model_path=None):
    p=Probe(pose,seed,variant=variant,model_path=model_path)
    rng=np.random.default_rng(seed)
    all_best=[]
    n=0
    # All candidate durations are fixed in the main benchmark for comparability.
    def evaluate(q):
        nonlocal n
        n+=1;res=p.trial(q,durations)
        all_best.append((res['score'],res,q.copy()))
        all_best.sort(key=lambda x:x[0],reverse=True);del all_best[8:]
        return res
    for seq in seeds(p):
        if n>=trials:break
        result=evaluate(seq)
        if result['success']:break
    while n<trials and not all_best[0][1]['success']:
        if n%5==0:
            q=rng.uniform(p.lo,p.hi,(3,8))
        else:
            # Mutate elites, gradually reducing step size.
            base=all_best[rng.integers(min(4,len(all_best)))][2]
            sigma=(p.hi-p.lo)*(.34 if n<trials*.55 else .18)
            q=np.clip(base+rng.normal(0,sigma,(3,8)),p.lo,p.hi)
        evaluate(q)
    _,res,q=all_best[0]
    out={'pose':pose,'trials':n,'durations_s':list(durations),'hold_s':1.5,
         'target_deg':np.rad2deg(q).tolist(),**res}
    p.env.close()
    print(f"{pose:8}: {n:3} trials, success={res['success']}, peak up={res['peak_up']:.2f}, peak h={res['peak_height_m']:.3f}, stable final={res['stable_final_s']:.2f}s, final up={res['final_up']:.2f}",flush=True)
    return out

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--pose',choices=[*POSES,'all'],default='all')
    a.add_argument('--trials',type=int,default=48)
    a.add_argument('--seed',type=int,default=42)
    a.add_argument('--variant',choices=['v2','wide'],default='v2',help='wide is hypothetical, not CAD verified')
    a.add_argument('--durations',type=float,nargs=3,default=[.35,.45,.5])
    a.add_argument('--output',type=Path,default=P/'recovery_report.json')
    a.add_argument('--replay',choices=list(POSES),help='replay saved best trajectory in viewer')
    args=a.parse_args()
    if args.trials<1 or min(args.durations)<=0:a.error('positive trials and durations required')
    if args.replay:
        report=json.loads(args.output.read_text())
        best=next(x for x in report['results'] if x['pose']==args.replay)
        p=Probe(args.replay,report['seed'],variant=report.get('variant','v2'))
        p.env.render_mode='human'
        p.env.render()
        def render(e):
            if not e.viewer.is_running():raise KeyboardInterrupt
            e.render();time.sleep(e.dt)
        try:
            print(p.trial(np.deg2rad(best['target_deg']),best['durations_s'],best['hold_s'],render))
            while p.env.viewer.is_running():p.env.render();time.sleep(.05)
        except KeyboardInterrupt:pass
        finally:p.env.close()
        return
    import hashlib
    report={'variant':args.variant,'warning':'Wide limits are hypothetical and not verified for physical interference' if args.variant=='wide' else 'V2 geometry, provisional collisions/masses', 'method':'bounded open-loop trajectory search, same V2 model/PID/torque/speed; no applied forces after reset',
            'success_criterion':'last 1.0 s: upright cosine >0.94, hip height >0.158 m, both sole contacts, no nonfoot contacts, low base velocity',
            'seed':args.seed,'model_sha256':hashlib.sha256((P/'scene.xml').read_bytes()).hexdigest(),
            'results':[]}
    for pose in (list(POSES) if args.pose=='all' else [args.pose]):
        report['results'].append(search(pose,args.trials,args.seed,args.variant,args.durations))
        args.output.write_text(json.dumps(report,indent=2))
    print('Saved',args.output,flush=True)
if __name__=='__main__':main()
