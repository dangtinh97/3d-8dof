"""Check sampled successful simulated wide recovery motion against actual CAD solids.
Sampled CAD test only, not a continuous sweep or cable/fastener/load validation.
"""
from pathlib import Path
import json,os
import FreeCAD as A
V=A.Vector
H=Path(__file__).resolve().parent
variant=os.environ.get('V4_DESIGN','skid')
folder=H/variant
js=json.loads((H.parent/'Robot8DOF_RS306_V2'/'validation.json').read_text())['parameters']['joint_centers']
doc=A.openDocument(str(folder/f'Robot8DOF_RS306_V4_{variant}.FCStd'))
parts=[(o.Name,o.MotionLink,o.Shape.copy()) for o in doc.Objects if o.TypeId=='Part::Feature' and getattr(o,'MechanicalRole','') in ('structure','body','horn','electronics','pad')]
def overlap(a,b):
    aa,bb=a.BoundBox,b.BoundBox
    if any(min(getattr(aa,k+'Max'),getattr(bb,k+'Max'))-max(getattr(aa,k+'Min'),getattr(bb,k+'Min'))<1e-5 for k in 'XYZ'):return 0.
    return a.common(b).Volume
def check(q):
    tfs={'Torso':A.Placement()}
    for side in 'LR':
        t=A.Placement()
        for i,j in enumerate(js[side]):
            p=V(*j['world_mm']);axis=V(*j['axis'])
            ang=q[(0 if side=='L' else 4)+i]*(-1 if side=='R' and i>0 else 1)
            r=A.Rotation(axis,ang);t=t.multiply(A.Placement(p-r.multVec(p),r));tfs[side+str(i+1)]=t
    placed=[]
    for n,l,s0 in parts:
        s=s0.copy();s.Placement=tfs[l].multiply(s.Placement);placed.append((n,l,s,s.BoundBox))
    hits=[]
    for i,(n,l,s,aa) in enumerate(placed):
        for m,k,t,bb in placed[i+1:]:
            if l==k:continue
            if any(min(getattr(aa,x+'Max'),getattr(bb,x+'Max'))-max(getattr(aa,x+'Min'),getattr(bb,x+'Min'))<=1e-5 for x in 'XYZ'):continue
            v=s.common(t).Volume
            if v>.05:hits.append(dict(a=n,b=m,volume_mm3=round(v,4)))
    return hits
trace_name=os.environ.get('V4_TRACE','wide_trace_left')
trace=json.loads((folder/(trace_name+'.json')).read_text())
q=trace['angles_deg'];indices=list(range(0,len(q),5))
if indices[-1]!=len(q)-1:indices.append(len(q)-1)
out={'note':'All interlink hard CAD BReps sampled every .10 s; no hardware, cable, continuous or load validation','poses':len(indices),'hit_poses':[]}
for i in indices:
    h=check(q[i])
    if h:out['hit_poses'].append(dict(t_s=(i+1)*trace['dt'],angles_deg=q[i],hits=h))
    if i%40==0:print(i,len(out['hit_poses']),flush=True)
(folder/('wide_trace_clearance.json' if trace_name=='wide_trace_left' else trace_name+'_clearance.json')).write_text(json.dumps(out,indent=2))
print('wide trace',len(indices),'poses,',len(out['hit_poses']),'collision poses',flush=True)
A.closeDocument(doc.Name)
