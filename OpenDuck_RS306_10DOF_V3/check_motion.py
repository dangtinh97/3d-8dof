"""Sample individual axes at small angles; zero others. Not a safe operating envelope."""
import FreeCAD as A, Part, MeshPart, json
from pathlib import Path
H=Path(__file__).resolve().parent
d=A.openDocument(str(H/'OpenDuck_RS306_10DOF_V3.FCStd'))
js=json.loads((H/'validation.json').read_text())['joints']
core=[o for o in d.Objects if o.TypeId=='Part::Feature' and o.MechanicalRole in ('structure','electronics','servo','horn','pad','cosmetic')]
shell=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
def bb(a,b):
 return min(a.XMax,b.XMax)-max(a.XMin,b.XMin)>1e-5 and min(a.YMax,b.YMax)-max(a.YMin,b.YMin)>1e-5 and min(a.ZMax,b.ZMax)-max(a.ZMin,b.ZMin)>1e-5
data=[]
for side in 'LR':
 for k,j in enumerate(js[side],1):
  moving=[o for o in core if o.MotionLink.startswith(side) and int(o.MotionLink[1:])>=k]
  fixed=[o for o in core if o not in moving]
  for ang in [-20,-10,-5,5,10,20]:
   moved=[]
   for o in moving:
    s=o.Shape.copy();s.rotate(A.Vector(*j['center_mm']),A.Vector(*j['axis']),ang);moved.append((o,s))
   cl=[];sc=[]
   for o,s in moved:
    for f in fixed:
     if bb(s.BoundBox,f.Shape.BoundBox):
      ov=s.common(f.Shape).Volume
      if ov>.15:cl.append([o.Name,f.Name,round(ov,2)])
    for f in shell:
     if bb(s.BoundBox,f.Mesh.BoundBox):
      m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.25,AngularDeflection=.32,Relative=False)
      if m.section(f.Mesh):sc.append([o.Name,f.Name])
   data.append(dict(axis=side+str(k),angle=ang,core=cl,shell=sc))
  print(side,k,[(a['angle'],len(a['core']),len(a['shell'])) for a in data if a['axis']==side+str(k)],flush=True)
(H/'motion_samples.json').write_text(json.dumps(data,indent=2))
