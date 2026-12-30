from pathlib import Path
import FreeCAD as A,json
H=Path(__file__).resolve().parent
stuff={}
for id in ['Screw_M2x8_Socket','Screw_M3x10_Socket','Screw_M3x8_Button','Nut_M2_Hex','Nut_M3_Hex']:
 d=A.openDocument(str(H/'Models'/(id+'.FCStd')));ms=[]
 for o in d.Objects:
  if o.TypeId=='Part::Feature' and o.MechanicalRole=='visual':vs,fs=o.Shape.tessellate(.035)
  elif o.TypeId=='Mesh::Feature':vs,fs=o.Mesh.Topology
  else:continue
  ms.append(dict(name=o.Name,color=[.68,.71,.75],v=[list(v) for v in vs],f=[list(f) for f in fs]))
 stuff[id]=ms;A.closeDocument(d.Name)
(H/'fastener_mesh.json').write_text(json.dumps(stuff,separators=(',',':')))
