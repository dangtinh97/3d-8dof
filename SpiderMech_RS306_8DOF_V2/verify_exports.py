import json
from pathlib import Path
import FreeCAD as A
import Mesh,Part
H=Path(__file__).resolve().parent
p=json.loads((H/'validation.json').read_text())
d=A.openDocument(str(H/'SpiderMech_RS306_8DOF_V2.FCStd'))
parts=[o for o in d.Objects if o.TypeId=='Part::Feature']
assert len([o for o in parts if o.MechanicalRole=='body'])==8
assert all(o.Shape.isValid() and o.Shape.Solids for o in parts)
rows=[]
for row in p['printed']:
    f=H/'STL'/(row['name']+'.stl')
    m=Mesh.Mesh(str(f));o=d.getObject(row['name'])
    assert m.isSolid() and m.CountFacets>0
    assert abs(m.Volume-o.Shape.Volume)/o.Shape.Volume<.025,(row['name'],m.Volume,o.Shape.Volume)
    rows.append({'name':f.name,'watertight':True,'facets':m.CountFacets,'mesh_volume_cm3':round(m.Volume/1000,3)})
step=Part.read(str(H/'SpiderMech_RS306_8DOF_V2.step'))
assert step.isValid() and step.Solids
print('Verified CAD objects',len(parts),'STEP solids',len(step.Solids),'STL',len(rows),flush=True)
(H/'export_verification.json').write_text(json.dumps({'freecad_part_features':len(parts),'servo_count':8,'step_solids':len(step.Solids),'stl':rows},indent=2))
A.closeDocument(d.Name)
