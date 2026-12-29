"""Re-tessellate the verified FreeCAD assembly for the visual-only GLB."""
from pathlib import Path
import json
import FreeCAD as A
H=Path(__file__).resolve().parent
d=A.openDocument(str(H/'SpiderMech_RS306_8DOF_V5.FCStd'))
records=[]
for o in d.Objects:
    if o.TypeId!='Part::Feature':continue
    assert o.Shape.isValid(),o.Name
    p,t=o.Shape.tessellate(.20)
    records.append({'name':o.Name,'label':o.Label,'role':o.MechanicalRole,'color':[float(x) for x in o.RGB.split(',')],
                    'v':[[v.x,v.y,v.z] for v in p],'f':[list(x) for x in t]})
assert len(records)==59 and sum(i['role']=='body' for i in records)==8
(H/'_viewmesh.json').write_text(json.dumps(records,separators=(',',':')))
print('Exported',len(records),'CAD objects')
A.closeDocument(d.Name)
