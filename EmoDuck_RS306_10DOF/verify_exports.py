from pathlib import Path
import FreeCAD as A
import Part,Mesh,Import,json
H=Path(__file__).resolve().parent
out={'stl':[],'fcstd':[]}
for p in sorted([*H.glob('STL/**/*.stl'),*H.glob('FitTests/*.stl')]):
    m=Mesh.Mesh(str(p));assert m.isSolid(),str(p)
    out['stl'].append({'file':str(p.relative_to(H)),'solid':True,'facets':m.CountFacets})
for p in sorted(H.glob('*.FCStd')):
    d=A.openDocument(str(p))
    shapes=[o for o in d.Objects if o.TypeId=='Part::Feature']
    assert len([o for o in shapes if o.MechanicalRole=='body'])==10
    assert all(o.Shape.isValid() for o in shapes)
    out['fcstd'].append({'file':p.name,'valid_features':len(shapes),'servo_bodies':10})
    A.closeDocument(d.Name)
step=Part.read(str(H/'EmoDuck_RS306_10DOF.step'))
assert step.isValid() and len(step.Solids)>=10
out['step']={'file':'EmoDuck_RS306_10DOF.step','solids':len(step.Solids),'valid':True}
(H/'export_verification.json').write_text(json.dumps(out,indent=2))
print('Verified',len(out['stl']),'STLs',len(out['fcstd']),'FCStd and STEP',len(step.Solids),'solids')
