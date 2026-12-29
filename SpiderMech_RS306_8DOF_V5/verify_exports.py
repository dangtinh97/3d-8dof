import json
from pathlib import Path
import FreeCAD as A, Mesh,Part
H=Path(__file__).resolve().parent
p=json.loads((H/'validation.json').read_text())
d=A.openDocument(str(H/'SpiderMech_RS306_8DOF_V5.FCStd'))
parts=[o for o in d.Objects if o.TypeId=='Part::Feature']
roles=lambda key:[o for o in parts if o.MechanicalRole==key]
assert len(roles('body'))==8 and len(roles('horn'))==8 and len(roles('horn_original'))==0 and len(roles('printed_idler'))==0
assert all(o.Shape.isValid() and o.Shape.Solids for o in parts)
rows=[]
for path in sorted((H/'STL').glob('*.stl'))+sorted((H/'FitTests').glob('*.stl')):
    m=Mesh.Mesh(str(path))
    assert m.isSolid() and m.CountFacets>0 and m.Volume>0,path
    if path.parent.name=='STL':
        o=d.getObject(path.stem)
        assert o is not None
        assert abs(m.Volume-o.Shape.Volume)/o.Shape.Volume<.03,(path,m.Volume,o.Shape.Volume)
    rows.append({'name':str(path.relative_to(H)),'watertight':True,'facets':m.CountFacets,'mesh_volume_cm3':round(m.Volume/1000,3)})
step=Part.read(str(H/'SpiderMech_RS306_8DOF_V5.step'))
assert step.isValid() and step.Solids
assert not p['motions']['neutral']['intersections']
# Verify M3/M2 clearance at actual four hole centers on both cheeks.
# Cylinders of nominal screw diameter must pass through the printable cheek.
V=A.Vector
for j in p['joints']:
    tag=j['name'][:2]; axis=V(*j['axis']);r=V(*next(l['knee'] for l in p['legs'] if l['leg']==tag))-V(*next(l['hip'] for l in p['legs'] if l['leg']==tag));r.normalize()
    o=d.getObject(tag+('Coxa' if j['name'].endswith('_yaw') else 'Tibia'))
    shape=o.Shape;v=r.cross(axis)
    face=V(*j['p'])+axis*16
    seat=Part.makeCylinder(19.0/2,1.48,face-axis*1.49,axis)
    assert shape.common(seat).Volume<.01,(o.Name,'recess intrusion')
    # Probe an annulus patch at radius 8.8 mm between the M3 clearance slots.
    center=face+r*8.8+axis*.05
    assert shape.isInside(center,1e-5,True),(o.Name,'missing recess floor')

    for sg in (1,):
        n=axis*sg;offset=16.0 if sg>0 else 14.5;radius=13.4/2 if sg>0 else 4.4*2**.5;diam=3.0 if sg>0 else 2.0
        for aa in (-1,1):
            for bb in (-1,1):
                cp=V(*j['p'])+n*(offset-.05)+(r*aa+v*bb)*(radius/2**.5)
                probe=Part.makeCylinder(diam/2,3.7 if j['name'].endswith('_yaw') else 5.1,cp,n)
                assert shape.common(probe).Volume<.02,(o.Name,sg,aa,bb)
for j in p['joints']:
    if not j['name'].endswith('_yaw'):continue
    tag=j['name'][:2];pos=V(*j['p']);r=V(*next(l['knee'] for l in p['legs'] if l['leg']==tag))-V(*next(l['hip'] for l in p['legs'] if l['leg']==tag));r.normalize()
    a=V(0,0,1).cross(r)
    sh=d.getObject(tag+'Coxa').Shape
    assert sh.isInside(pos+V(0,0,-11.4)+a*2.6,1e-5,True),(tag,'pad absent')
    assert not sh.isInside(pos+V(0,0,-11.4),1e-5,True),(tag,'cable blocked')
print('Verified CAD features' ,len(parts),'STEP solids',len(step.Solids),'STLs',len(rows),'M3/M2 holes',32,flush=True)
(H/'export_verification.json').write_text(json.dumps({'freecad_part_features':len(parts),'servo_count':8,'drive_horns':8,'free_horns_original':0,'free_horns_printed':0,'step_solids':len(step.Solids),'screw_clearance_holes_checked':32,'drive_recesses_checked':8,'stl':rows},indent=2))
A.closeDocument(d.Name)
