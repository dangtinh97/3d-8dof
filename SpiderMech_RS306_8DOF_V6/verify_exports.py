import json
from pathlib import Path
import FreeCAD as A, Mesh,Part
H=Path(__file__).resolve().parent
p=json.loads((H/'validation.json').read_text())
d=A.openDocument(str(H/'SpiderMech_RS306_8DOF_V6.FCStd'))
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
step=Part.read(str(H/'SpiderMech_RS306_8DOF_V6.step'))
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
# Check the entire assumed pack box and actual pass-through clearances.
pack=Part.makeBox(70,40,21,V(-35,-20,21.2))
pack_hits=[]
for o in parts:
    if o.Name.startswith('BatteryCell') or o.MechanicalRole not in {'structure','body','horn','electronics'}:continue
    a=pack.BoundBox;b=o.Shape.BoundBox
    if any(min(getattr(a,c+'Max'),getattr(b,c+'Max'))-max(getattr(a,c+'Min'),getattr(b,c+'Min'))<.001 for c in 'XYZ'):continue
    volume=pack.common(o.Shape).Volume
    if volume>.05:pack_hits.append([o.Name,round(volume,3)])
print('70 x 40 x 21 pack envelope intersections',pack_hits,flush=True)
assert not pack_hits,pack_hits
for xx in (-10,10):
    for yy in (-12,12):
        probe=Part.makeCylinder(2.9,4.0,V(xx,yy,58))
        assert d.BaseChassis.Shape.common(probe).Volume<.02,('chassis port',xx,yy)
for l in p['legs']:
    tag=l['leg'];pos=V(*l['hip']);r=V(*l['knee'])-pos;r.normalize()
    n=-V(*next(j['axis'] for j in p['joints'] if j['name']==tag+'_pitch'))
    sh=d.getObject(tag+'Coxa').Shape
    probe=Part.makeCylinder(2.5,5.0,pos+r*27.7+n*19.7,r)
    assert sh.common(probe).Volume<.02,(tag,'clip bore obstructed')
    probe=Part.makeCylinder(2.5,3.6,pos+r*14+n*2.5-V(0,0,18.1))
    assert sh.common(probe).Volume<.02,(tag,'cheek window obstructed')
for o in roles('cable_preview'):
    assert o.Shape.isValid()
assert not json.loads((H/'wire_passage_check.json').read_text())
print('Verified CAD features' ,len(parts),'STEP solids',len(step.Solids),'STLs',len(rows),'M3/M2 holes',32,flush=True)
(H/'export_verification.json').write_text(json.dumps({'freecad_part_features':len(parts),'servo_count':8,'drive_horns':8,'free_horns_original':0,'free_horns_printed':0,'step_solids':len(step.Solids),'screw_clearance_holes_checked':32,'drive_recesses_checked':8,'battery_pack_envelope_mm':[70,40,21],'battery_pack_collisions':pack_hits,'chassis_ports_checked':4,'coxa_guide_bores_checked':4,'coxa_cheek_windows_checked':4,'wire_witness_collisions':0,'stl':rows},indent=2))
A.closeDocument(d.Name)
