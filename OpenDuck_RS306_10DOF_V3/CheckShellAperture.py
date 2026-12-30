"""Independent one-axis sweeps vs the modified lower shell; not a powered motion limit."""
from pathlib import Path
import FreeCAD as A, MeshPart, json, hashlib
H=Path(__file__).resolve().parent
d=A.openDocument(str(H/'Draft.FCStd'));V=A.Vector
js=json.loads((H/'validation.json').read_text())['joints']
o=d.getObject('ODM_body_middle_bottom');shell=o.Mesh
def bb(a,b):
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-5 for k in 'XYZ')
data=[]
for side in 'LR':
 parts=[o for o in d.Objects if o.TypeId=='Part::Feature' and o.MotionLink.startswith(side) and o.MechanicalRole in ('structure','servo','horn','pad','cosmetic','hardware')]
 for typ,angles in [('yaw',range(-45,46,5)),('roll',range(-20,21,5))]:
  for ang in angles:
   hits=[]
   for o in parts:
    k=int(o.MotionLink[1:])
    if typ=='roll' and k<2:continue
    p=o.Shape.copy();j=js[side][0 if typ=='yaw' else 1]
    if ang:p.rotate(V(*j['center_mm']),V(*j['axis']),ang)
    if not bb(p.BoundBox,shell.BoundBox):continue
    m=MeshPart.meshFromShape(Shape=p,LinearDeflection=.22,AngularDeflection=.3,Relative=False)
    if m.section(shell):hits.append(o.Name)
   data.append(dict(side=side,axis=typ,angle_deg=ang,hits=hits)); print(data[-1],flush=True)
(H/'Draft_shell_motion.json').write_text(json.dumps(dict(part='ODM_body_middle_bottom',sha256=hashlib.sha256((H/'Draft.FCStd').read_bytes()).hexdigest(),tests=data),indent=2))
print('SUMMARY',len(data),sum(not t['hits'] for t in data),flush=True)
