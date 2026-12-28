"""Check selected combined pose in CAD, export floor-aligned keyframe."""
from pathlib import Path
import json, math
import FreeCAD as A
import Part
V=A.Vector
P=Path(__file__).resolve().parent
d=A.openDocument(str(P/'Robot8DOF_RS306_V2.FCStd'))
js=json.loads((P/'validation.json').read_text())['parameters']['joint_centers']
parts=[o for o in d.Objects if o.TypeId=='Part::Feature' and o.MechanicalRole in {'structure','body','horn','electronics','pad'}]
def intersection(a,b):
    aa,bb=a.BoundBox,b.BoundBox
    for k in 'XYZ':
        if min(getattr(aa,k+'Max'),getattr(bb,k+'Max'))-max(getattr(aa,k+'Min'),getattr(bb,k+'Min'))<1e-6:return 0.
    return a.common(b).Volume
results=[]
for deg in (12,8,4,0):
    ts={'Torso':A.Placement()};q=[0,-deg,2*deg,-deg]
    for side in 'LR':
        t=A.Placement()
        for i,j in enumerate(js[side]):
            p=V(*j['world_mm']);axis=V(*j['axis'])
            ang=q[i]*(-1 if side=='R' and i else 1)
            r=A.Rotation(axis,ang)
            t=t.multiply(A.Placement(p-r.multVec(p),r))
            ts[side+str(i+1)]=t
    placed=[]
    for o in parts:
        sh=o.Shape.copy();sh.Placement=ts[o.MotionLink].multiply(sh.Placement)
        placed.append((o.Name,o.MotionLink,sh))
    hits=[]
    for i,(n,l,s) in enumerate(placed):
        for m,k,t in placed[i+1:]:
            if l==k:continue
            v=intersection(s,t)
            if v>.05:hits.append([n,m,round(v,4)])
    floor=min(s.BoundBox.ZMin for n,k,s in placed)
    result={'angles_deg':q*2,'floor_min_mm':floor,'base_height_m':(190-floor+1.5)*.001,'intersections':hits}
    results.append(result)
    print(deg,len(hits),floor,flush=True)
    if not hits:break
(P/'home_pose.json').write_text(json.dumps({'status':'Discrete combined CAD pose, no dynamics or load verification','attempts':results,'selected':results[-1]},indent=2))
