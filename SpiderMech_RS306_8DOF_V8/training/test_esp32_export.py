import ctypes,sys,pathlib,math,subprocess,argparse,tempfile,shutil
import numpy as np
import torch
root=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"SpiderMech_RS306_8DOF_V8/training"))
from export_esp32 import actor_arrays,gait_jacobians
training=root/"SpiderMech_RS306_8DOF_V8/training"
parser=argparse.ArgumentParser()
parser.add_argument('--policy',type=pathlib.Path,default=training/'walk/policy.zip')
parser.add_argument('--scene',type=pathlib.Path,default=training/'scene.xml')
parser.add_argument('--weights',type=pathlib.Path,default=root/'es32c28p/main/policy_weights.h')
parser.add_argument('--command',type=float,default=.055)
args=parser.parse_args()
arr=actor_arrays(args.policy);ik=gait_jacobians(args.scene)
src=root/'es32c28p/main'
tmp=tempfile.TemporaryDirectory();tmpdir=pathlib.Path(tmp.name)
for name in ('policy_model.c','policy_model.h','walk_guard.c','walk_guard.h'):shutil.copyfile(src/name,tmpdir/name)
shutil.copyfile(args.weights,tmpdir/'policy_weights.h')
lib=str(tmpdir/'policy_test.dylib')
subprocess.run(['cc','-std=c11','-O2','-shared','-fPIC',str(tmpdir/'policy_model.c'),str(tmpdir/'walk_guard.c'),'-o',lib,'-lm'],check=True)
c=ctypes.CDLL(lib); ptr=ctypes.POINTER(ctypes.c_float)
c.policy_predict.argtypes=[ptr,ptr];c.policy_predict.restype=ctypes.c_bool
def p(x): return x.ctypes.data_as(ptr)
def actor(o):
 x=torch.tensor(o,dtype=torch.float32)
 for i in range(3):
  x=torch.nn.functional.linear(x,torch.from_numpy(arr[i*2]),torch.from_numpy(arr[i*2+1]))
  if i<2:x=torch.tanh(x)
 return x.clamp(-1,1).numpy()
rng=np.random.default_rng(47)
max_error=0.
for i in range(200):
 o=rng.uniform(-12,12,33).astype(np.float32)
 a=np.zeros(8,np.float32)
 assert c.policy_predict(p(o),p(a))
 max_error=max(max_error,float(np.max(np.abs(a-actor(np.clip(o,-10,10))))))
assert max_error<1e-5,max_error
class State(ctypes.Structure):
 _fields_=[("phase",ctypes.c_float),("previous",ctypes.c_float*8),("target",ctypes.c_float*8)]
c.policy_step.argtypes=[ctypes.POINTER(State),ptr,ptr,ptr,ptr,ctypes.c_float,ptr]
c.policy_step.restype=ctypes.c_bool
s=State(); phase=0.;previous=np.zeros(8);target=np.zeros(8);max_step_err=0.
for i in range(300):
 gravity=np.array([0,0,1],np.float32);gyro=rng.normal(0,.04,3).astype(np.float32)
 q=rng.normal(0,.08,8).astype(np.float32);qd=rng.normal(0,.15,8).astype(np.float32);cmd=args.command
 obs=np.r_[gravity,gyro*.2,q*2,qd/6,previous,cmd/.08,np.sin(2*np.pi*phase),np.cos(2*np.pi*phase)]
 act=actor(np.clip(obs,-10,10))
 ref=[]
 for leg,ph in enumerate((phase+np.array([0,.5,.5,0]))%1):
  stride=.022*cmd/.055
  if ph<.62:dx=stride*(.5-ph/.62);dz=0
  else:
   swing=(ph-.62)/.38;dx=stride*(-.5+.5*(1-np.cos(np.pi*swing)));dz=.011*np.sin(np.pi*swing)**2
  ref.extend(ik[leg]@np.array([dx,dz]))
 wanted=np.clip(np.clip(ref,-.36,.36)+.18*act,-.52,.52)
 target+=np.clip(wanted-target,-.12,.12)
 result=np.zeros(8,np.float32)
 assert c.policy_step(ctypes.byref(s),p(gravity),p(gyro),p(q),p(qd),cmd,p(result))
 max_step_err=max(max_step_err,float(np.max(np.abs(result-target))))
 previous=act;phase=(phase+1.55*.02)%1
assert max_step_err<0.0001,max_step_err
print("PASS: 200 actor inputs, 300 full gait steps; max actor error",max_error,"max joint target error",max_step_err)

# Verify the exact limited hardware command pipeline over many policy targets.
class Guard(ctypes.Structure):
 _fields_=[('target',ctypes.c_int16),('last_actual',ctypes.c_int16),('tracking_bad',ctypes.c_uint8),('stalled',ctypes.c_uint8)]
c.walk_guard_reset.argtypes=[ctypes.POINTER(Guard),ctypes.c_int16]
c.walk_guard_target.argtypes=[ctypes.POINTER(Guard),ctypes.c_float,ctypes.c_int,ctypes.c_int16,ctypes.POINTER(ctypes.c_int16)]
c.walk_guard_target.restype=ctypes.c_bool
signs=[-1,1,-1,-1,-1,1,-1,-1];guards=[Guard() for _ in range(8)];actual=np.zeros(8)
for g in guards:c.walk_guard_reset(ctypes.byref(g),0)
for step in range(300):
 proposal=rng.uniform(-.52,.52,8)
 desired=np.clip(proposal*.5,-8*np.pi/180,8*np.pi/180)/(np.pi/1800)
 desired=np.sign(desired)*np.floor(abs(desired)+.5)
 expected=actual+np.clip(desired-actual,-20,20)
 for i,g in enumerate(guards):
  raw=ctypes.c_int16();assert c.walk_guard_target(ctypes.byref(g),float(proposal[i]),signs[i],0,ctypes.byref(raw))
  assert abs(raw.value)<=80 and abs(raw.value-actual[i]*signs[i])<=20
  assert abs(raw.value*signs[i]-expected[i])<=1e-5
 actual=expected
print('PASS: 300 bounded eight-joint hardware command vectors')
