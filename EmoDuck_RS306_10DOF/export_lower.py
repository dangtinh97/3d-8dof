"""Extract the exact lower assembly, verify it, and leave the full assembly intact."""
from pathlib import Path
import FreeCAD as A
import Part
H=Path(__file__).resolve().parent
d=A.openDocument(str(H/'EmoDuck_RS306_10DOF.FCStd'))
for group in ('Cover',):
    g=d.getObject(group)
    for o in list(g.Group):d.removeObject(o.Name)
    d.removeObject(group)
for o in list(d.Torso.Group):
    if o.Name!='Pelvis':d.removeObject(o.Name)
d.recompute()
assert len([o for o in d.Objects if o.Name.endswith('Body') and getattr(o,'MechanicalRole','')=='body'])==10
assert all(o.Shape.isValid() for o in d.Objects if o.TypeId=='Part::Feature')
d.Label='EmoDuck • lower assembly only / 10 DOF'
d.saveAs(str(H/'EmoDuck_RS306_10DOF_Lower.FCStd'))
A.closeDocument(d.Name)
