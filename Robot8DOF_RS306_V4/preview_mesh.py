"""FreeCAD BRep tessellation for the V4 review image."""
from pathlib import Path
import json
import FreeCAD as A
H=Path(__file__).resolve().parent
COL={'body':(.12,.13,.15),'structure':(.52,.66,.76),'hardware':(.65,.67,.70),
    'shaft':(.65,.67,.70),'axle':(.12,.13,.15),'cable':(.07,.09,.11),
    'electronics':(.08,.39,.24),'pad':(.07,.09,.11),'strap':(.07,.09,.11),'horn':(.18,.46,.74)}
for n in ('compact','skid'):
    d=A.openDocument(str(H/n/('Robot8DOF_RS306_V4_'+n+'.FCStd')))
    data=[]
    for o in d.Objects:
        if o.TypeId!='Part::Feature' or not hasattr(o,'MechanicalRole') or o.MechanicalRole=='cable':continue
        c=COL.get(o.MechanicalRole,(.52,.66,.76))
        if o.Name.startswith('Skid_'):c=(.91,.49,.16)
        if o.Name=='Battery':c=(.25,.35,.60)
        v,f=o.Shape.tessellate(.35);data.append(dict(name=o.Name,v=[[x.x,x.y,x.z] for x in v],f=f,color=c))
    (Path('/tmp')/('v4_'+n+'_mesh.json')).write_text(json.dumps(data))
    A.closeDocument(d.Name)
