"""Locate the observed experimental interferences in each sole's CAD-local frame."""
from pathlib import Path
import json
import FreeCAD as A
V=A.Vector
H=Path(__file__).resolve().parent;F=H/'skid'
js=json.loads((H.parent/'Robot8DOF_RS306_V2'/'validation.json').read_text())['parameters']['joint_centers']
doc=A.openDocument(str(F/'Robot8DOF_RS306_V4_skid.FCStd'))
out=[]
for n in ('wide_trace_clearance','refined_trace_right_clearance'):
    report=json.loads((F/(n+'.json')).read_text())
    for s in report['hit_poses']:
        q=s['angles_deg'];tf={'Torso':A.Placement()}
        for side in 'LR':
            t=A.Placement()
            for i,j in enumerate(js[side]):
                p=V(*j['world_mm']);axis=V(*j['axis']);r=A.Rotation(axis,q[(0 if side=='L' else 4)+i]*(-1 if side=='R' and i>0 else 1))
                t=t.multiply(A.Placement(p-r.multVec(p),r));tf[side+str(i+1)]=t
        for h in s['hits']:
            o1=doc.getObject(h['a']);o2=doc.getObject(h['b'])
            sole=o1 if o1.Name.endswith('Sole') else o2 if o2.Name.endswith('Sole') else None
            if not sole:continue
            a=o1.Shape.copy();a.Placement=tf[o1.MotionLink].multiply(a.Placement)
            b=o2.Shape.copy();b.Placement=tf[o2.MotionLink].multiply(b.Placement)
            x=a.common(b);x.Placement=tf[sole.MotionLink].inverse().multiply(x.Placement);bb=x.BoundBox
            # Mirror right into left frame and center on the sole ankle x=37.
            xs=sorted([bb.XMin,bb.XMax] if sole.Name.startswith('L') else [-bb.XMin,-bb.XMax])
            out.append(dict(source=n,t_s=s['t_s'],sole=sole.Name,other=(o2 if sole==o1 else o1).Name,volume_mm3=x.Volume,
                left_equiv_bounds_mm=[xs[0],xs[1],bb.YMin,bb.YMax,bb.ZMin,bb.ZMax]))
print(json.dumps(out,indent=2))
(F/'sole_contact_regions.json').write_text(json.dumps(out,indent=2))
A.closeDocument(doc.Name)
