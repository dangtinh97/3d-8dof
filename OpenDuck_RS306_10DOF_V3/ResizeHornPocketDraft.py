"""Enlarge only the ten printed horn recesses in the Duck Draft to Ø20.5 × 1.5.
Preserve purchased horn geometry, PCD, through bores and screw faces.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, json, math, hashlib
H=Path(__file__).resolve().parent; P=H/'Print_Draft'; V=A.Vector
path=H/'Draft.FCStd'; prior=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path)); j=json.loads((H/'validation.json').read_text())['joints']
br=json.loads((H/'Draft_build.json').read_text()); models=json.loads((H/'Draft_mesh.json').read_text())
assert not br.get('horn_pocket_205mm')
def mesh_for(s):
 m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 return m
def valid(s,n):
 s=s.removeSplitter(); assert s.isValid() and len(s.Solids)==1,n; return s
def cyl(r,h,p,a):return Part.makeCylinder(r,h,p,a)
def detect(s,p,a,r):
 out=[]
 for f in s.Faces:
  c=f.Surface
  if isinstance(c,Part.Cylinder) and abs(c.Radius-r)<1e-5 and abs(c.Axis.dot(a))>.99999 and (c.Center-p).cross(a).Length<1e-5:
   coords=[(v.Point-p).dot(a) for v in f.Vertexes];out.append((min(coords),max(coords),f.Area))
 return out
report=[]; prepared=[]
for side in 'LR':
 for i,n in enumerate(('YawRoll','RollPitch','Thigh','Shin','Foot')):
  o=d.getObject(side+n);s=o.Shape.copy();p=V(*j[side][i]['center_mm']);a=V(*j[side][i]['axis'])
  old=detect(s,p,a,9.55);assert len(old)==1 and abs(old[0][0]-14.5)<1e-6 and abs(old[0][1]-16)<1e-6,(o.Name,old)
  tool=cyl(10.25,1.6,p+a*14.4,a)
  q=valid(s.cut(tool),o.Name)
  new=detect(q,p,a,10.25)
  assert len(new)==1 and abs(new[0][0]-14.5)<1e-6 and abs(new[0][1]-16)<1e-6,(o.Name,new)
  removed=s.Volume-q.Volume; expected=math.pi*(10.25**2-9.55**2)*1.5
  assert abs(removed-expected)<.005 and q.cut(s).Volume<.001,(o.Name,removed,expected)
  assert q.common(cyl(10.249,1.499,p+a*14.5,a)).Volume<.001
  # Preserve the entire geometry beyond the original pocket floor.
  assert all(abs(getattr(q.BoundBox,k)-getattr(s.BoundBox,k))<.001 for k in ('XMin','XMax','YMin','YMax','ZMin','ZMax'))
  above=cyl(25,4,p+a*16,a);assert abs(s.common(above).Volume-q.common(above).Volume)<.001
  # A 20.5mm diameter fit probe and minimum 2mm radial nominal support.
  assert abs(new[0][2]-2*math.pi*10.25*1.5)<.001
  ring=cyl(12.499,1.499,p+a*14.5,a).cut(cyl(10.251,1.499,p+a*14.5,a))
  fraction=q.common(ring).Volume/ring.Volume; fraction_before=s.common(ring).Volume/ring.Volume
  assert abs(fraction-fraction_before)<1e-6 and fraction>.90,(o.Name,fraction_before,fraction)
  m=mesh_for(q)
  prepared.append((o,q,m))
  report.append(dict(part=o.Name,old_diameter_mm=19.1,new_diameter_mm=20.5,depth_mm=1.5,outer_disk_mm=25.0,nominal_radial_rim_mm=2.25,nominal_remaining_floor_mm=4.0,rim_material_fraction_before=round(fraction_before,6),rim_material_fraction_after=round(fraction,6),removed_mm3=round(removed,5)))
  print('OK',o.Name,'Ø20.5 x 1.5, rim',fraction,'removed',removed,flush=True)
# Same cross-section as a real mounting disk; coupon is print-only and isolated.
z=V(0,0,1);s=cyl(12.5,5.5,V(),z).cut(cyl(10.25,1.6,V(0,0,-.1),z)).cut(cyl(3,5.7,V(0,0,-.1),z))
for x in (-6.7/math.sqrt(2),6.7/math.sqrt(2)):
 for y in (-6.7/math.sqrt(2),6.7/math.sqrt(2)):
  s=s.cut(cyl(1.65,5.7,V(x,y,-.1),z))
coupon=mesh_for(valid(s,'horn test coupon'))
def stl(m,file):
 b=m.BoundBox; vs,fs=m.Topology
 mm=m.copy(); mm.translate(-b.XMin,-b.YMin,-b.ZMin);mm.write(str(file))
 reopen=Mesh.Mesh(str(file));assert reopen.isSolid() and len(reopen.getSeparateComponents())==1,file.name
 return dict(file=file.name,size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(m.Volume/1000,3),closed=True)
for o,q,m in prepared:
 o.Shape=q
 if not hasattr(o,'HornSeat'):o.addProperty('App::PropertyString','HornSeat','Design')
 o.HornSeat='Ø20.5 x 1.5 mm recess; PCD 13.4; Ø3.3 x4; Ø6 center; outer Ø25'
 vs,fs=m.Topology
 next(x for x in models if x['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
 next(x for x in br['parts'] if x['file']==o.Name+'.stl').update(stl(m,P/(o.Name+'.stl')))
stl(coupon,P/'FitTests'/'03_HornFace.stl')
br['horn_pocket_205mm']=dict(prior_cad_sha256=prior,diameter_mm=20.5,depth_mm=1.5,pcd_mm=13.4,through_hole_mm=3.3,center_hole_mm=6.,parts=report,fit_test='FitTests/03_HornFace.stl',mesh_linear_deflection_mm=.015,mesh_angular_deflection_rad=.08,note='User measured horn OD 19.6mm and requested Ø20.5 nominal recess. Other hardware dimensions remain nominal. Test actual printed fit and strength.')
br['volume_cm3']=round(sum(x['volume_cm3'] for x in br['parts']),3)

# Replace 10 hardware reference horns with corrected user-measured OD from library.
import sys
sys.path.insert(0,str(H.parent/'Components'))
from load_component import read_shapes,dimensions
assert dimensions('Horn_Aluminum_25T')['outer_diameter']==19.6
local=read_shapes('Horn_Aluminum_25T')['AluminumHorn']
for side in 'LR':
 sg=1 if side=='L' else -1
 for i in range(5):
  p=V(*j[side][i]['center_mm']);a=V(*j[side][i]['axis'])
  n=V(*[(0,-1,0),(-sg,0,0),(0,0,-1),(0,0,-1),(0,0,-1)][i])
  o=d.getObject(side+str(i+1)+'_AlHorn');old=o.Shape.copy()
  new=local.copy(); new.Placement=A.Placement(p,A.Rotation(a,n.cross(a),n,'ZXY')).multiply(new.Placement)
  assert old.cut(new).Volume<.001,(o.Name,old.cut(new).Volume)
  assert abs(new.Volume-old.Volume-math.pi*(9.8**2-9.3**2)*1.7)<.001
  o.Shape=new
  if not hasattr(o,'ComponentID'):o.addProperty('App::PropertyString','ComponentID','Design')
  o.ComponentID='Horn_Aluminum_25T'
  vs,fs=new.tessellate(.06)
  next(x for x in models if x['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
br['horn_pocket_205mm']['hardware_horn_outer_diameter_mm']=19.6
br['horn_pocket_205mm']['nominal_radial_clearance_mm']=.45
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',len(prepared), br['volume_cm3'],flush=True)
