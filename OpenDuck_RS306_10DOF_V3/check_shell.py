"""Find mesh surface crossings between the adapted core and original shell.
This is not a continuous motion or volume-complete collision test."""
from pathlib import Path
import FreeCAD as A, Mesh, MeshPart, json
H=Path(__file__).resolve().parent
d=A.openDocument(str(H/'OpenDuck_RS306_10DOF_V3.FCStd'))
shell=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
core=[o for o in d.Objects if o.TypeId=='Part::Feature' and o.MechanicalRole in ('structure','electronics','servo','horn','pad','cosmetic')]
pairs=[]
def bbox(a,b):return min(a.XMax,b.XMax)>max(a.XMin,b.XMin) and min(a.YMax,b.YMax)>max(a.YMin,b.YMin) and min(a.ZMax,b.ZMax)>max(a.ZMin,b.ZMin)
for c in core:
 m=MeshPart.meshFromShape(Shape=c.Shape,LinearDeflection=.2,AngularDeflection=.3,Relative=False)
 for s in shell:
  if not bbox(c.Shape.BoundBox,s.Mesh.BoundBox):continue
  try:
   lines=m.section(s.Mesh)
   if lines:
    pts=[p for l in lines for p in l]
    pairs.append(dict(core=c.Name,shell=s.Name,curves=len(lines),bounds=[[round(min(p[i] for p in pts),2),round(max(p[i] for p in pts),2)] for i in range(3)]))
  except Exception as ex: print('ERROR',c.Name,s.Name,ex,flush=True)
(H/'shell_crossings.json').write_text(json.dumps(pairs,indent=2))
print(pairs,flush=True)
