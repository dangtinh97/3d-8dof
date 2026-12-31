"""Update live Duck or Spider Draft from the dimensioned horn image.
Nominal OD20, physical reported 19.6, PCD14, 4 M3; printed seat Ø21 × 1.5.
Use the existing joint datums, replace (not elongate) the old hole pattern.
"""
from pathlib import Path
import json,math,hashlib,sys,re
import FreeCAD as A,Part,Mesh,MeshPart,Import
from load_component import read_shapes,dimensions
ROOT=Path(__file__).resolve().parent.parent;V=A.Vector;Z=V(0,0,1)
duck=sys.argv[1]=='duck';assert duck or sys.argv[1]=='spider'
H=ROOT/('OpenDuck_RS306_10DOF_V3' if duck else 'SpiderMech_RS306_8DOF_V8');P=H/'Print_Draft'
path=H/'Draft.FCStd';prior=hashlib.sha256(path.read_bytes()).hexdigest();d=A.openDocument(str(path))
j=json.loads((H/'validation.json').read_text());buildpath=H/('Draft_build.json' if duck else 'Draft_horn_build.json')
br=json.loads(buildpath.read_text());models=json.loads((H/'Draft_mesh.json').read_text())
assert not br.get('horn_pcd14');c=dimensions('Horn_Aluminum_25T')
assert (c['outer_diameter'],c['pcd'],c['bracket_seat_diameter'])==(20.,14.,21.)
local=read_shapes('Horn_Aluminum_25T')['AluminumHorn']
assert abs(local.BoundBox.YLength-20.)<.00001
def cyl(r,h,p,a):return Part.makeCylinder(r,h,p,a)
def single(s,n):
 q=s.removeSplitter()
 assert q.isValid() and len(q.Solids)==1,(n,q.isValid(),len(q.Solids))
 return q
def coll(s,t):
 a=s.BoundBox;b=t.BoundBox
 return s.common(t).Volume if all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ') else 0.
def poly(p,u,w,pts,extr):
 q=[p+u*x+w*y for x,y in pts];return Part.Face(Part.makePolygon(q+[q[0]])).extrude(extr)
def wall(s,p,a,rad):
 out=[]
 for f in s.Faces:
  c=f.Surface
  if isinstance(c,Part.Cylinder) and abs(c.Radius-rad)<1e-5 and abs(c.Axis.dot(a))>.9999 and (c.Center-p).cross(a).Length<1e-5:
   z=[(v.Point-p).dot(a) for v in f.Vertexes];out.append((min(z),max(z),f.Area))
 return out
def update_model(o,mesh=None):
 m=next(q for q in models if q['name']==o.Name)
 vs,fs=mesh.Topology if mesh else o.Shape.tessellate(.06)
 m.update(v=[list(v) for v in vs],f=[list(f) for f in fs],label=o.Label)
def export(s,file,rot=None):
 t=s.copy()
 if rot:t.rotate(V(),*rot)
 b=t.BoundBox;t.translate(V(-b.XMin,-b.YMin,-b.ZMin))
 m=MeshPart.meshFromShape(Shape=t,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 m.write(str(file));r=Mesh.Mesh(str(file));assert r.isSolid() and len(r.getSeparateComponents())==1
 data=dict(file=file.name,size_mm=[round(v,2) for v in (b.XLength,b.YLength,b.ZLength)],closed=True)
 if duck:data['volume_cm3']=round(r.Volume/1000,3)
 else:data.update(facets=r.CountFacets,components=1,volume_error_percent=round(abs(r.Volume-s.Volume)/s.Volume*100,4))
 return data
# Existing axes and unchanged floor thickness.
items=[]
if duck:
 for side in 'LR':
  sg=1 if side=='L' else -1
  for i,name in enumerate(('YawRoll','RollPitch','Thigh','Shin','Foot')):
   p=V(*j['joints'][side][i]['center_mm']);a=V(*j['joints'][side][i]['axis'])
   n=V(*[(0,-1,0),(-sg,0,0),(0,0,-1),(0,0,-1),(0,0,-1)][i])
   items.append((side+name,side+str(i+1)+'_AlHorn',p,a,n,4.,False))
else:
 for q in j['joints']:
  tag=q['name'][:2];hip=q['name'].endswith('yaw');p=V(*q['p']);a=V(*q['axis']);l=next(l for l in j['legs'] if l['leg']==tag)
  n=V(*l['knee'])-V(*l['hip']);n.normalize()
  items.append((tag+('Coxa' if hip else 'Tibia'),tag+('1' if hip else '2')+'DriveHorn',p,a,n,3.6 if hip else 5.,hip))
prepared=[];specs=[];reports=[]
for name,hn,p,a,n,t,hip in items:
 s=d.getObject(name).Shape.copy();u=n.cross(a);assert len(wall(s,p,a,10.25))==1
 # Refill the four prior bores with exact axial plug material before
 # cutting the corrected centers. Spider retains its prior radial slot tolerance ±.35.
 offsets=(0.,) if duck else (-.35,0.,.35)
 centers=[(n*x+u*y)/math.sqrt(2) for x in (-1,1) for y in (-1,1)]
 plugs=[];old_tools=[];new_tools=[]
 for ray in centers:
  for off in offsets:
   cp=p+ray*(6.7+off)+a*16;plugs.append(cyl(1.67,t,cp,a));old_tools.append(cyl(1.65,t,cp,a))
   new_tools.append(cyl(1.65,t+.2,p+ray*(7+off)+a*15.9,a))
 fill=single(s.fuse(plugs),name+' refill')
 expected_added=Part.makeCompound(old_tools) if duck else old_tools[0].fuse(old_tools[1:])
 assert abs(fill.Volume-s.Volume-expected_added.Volume)<.005,(name,fill.Volume-s.Volume,expected_added.Volume)
 # No new material outside original hole voids.
 assert fill.cut(s).cut(expected_added).Volume<.002,(name,'fill outside old holes')
 # Open the 21 mm recess and the existing open-sided coxa mouth (depth unchanged).
 seat=cyl(10.5,1.6,p+a*14.4,a)
 if hip:seat=seat.fuse(poly(p+a*14.4,n,u,[(-17,-10.5),(0,-10.5),(0,10.5),(-17,10.5)],a*1.6))
 q=single(fill.cut(new_tools).cut(seat),name+' pattern and pocket')
 w=wall(q,p,a,10.5);assert len(w)==1 and abs(w[0][0]-14.5)<1e-6 and abs(w[0][1]-16)<1e-6
 assert abs(w[0][2]-math.pi*10.5*1.5*(1 if hip else 2))<.001,(name,w)
 assert all(abs(getattr(q.BoundBox,k)-getattr(s.BoundBox,k))<.001 for k in ('XMin','XMax','YMin','YMax','ZMin','ZMax'))
 assert coll(q,cyl(2.999,t,p+a*16,a))<.0001
 for ray in centers:
  for off in offsets:
   cp=p+ray*(7+off)+a*16
   assert coll(q,cyl(1.649,t,cp,a))<.0001,(name,'new bore')
  # No residual crescent at the old hole outside the new cut.
  test=cyl(1.649,t,p+ray*6.7+a*16,a)
  for off in offsets:test=test.cut(cyl(1.65,t+.2,p+ray*(7+off)+a*15.9,a))
  if test.Volume>.001:assert abs(coll(q,test)-test.Volume)<.003,(name,'old crescent')
 # Exact volume conservation: old and new bores are congruent; the
 # net solid removal must equal the intersection of the wider seat with
 # the old solid. Refilling was separately restricted to the old bores.
 net=s.Volume-q.Volume
 seat_removed=math.pi*(10.5**2-10.25**2)*1.5
 if hip:
  # The open half is the pair of new parallel strips clipped by Ø26 disk.
  R=13.
  integral=lambda x:.5*(x*math.sqrt(R*R-x*x)+R*R*math.asin(x/R))
  seat_removed=seat_removed/2+2*(integral(10.5)-integral(10.25))*1.5
 assert abs(net-seat_removed)<.006,(name,'net volume',net,seat_removed)
 if hip:
  for mm in (0,2,4,6,8,10,12,15,17,20,25,30):
   assert coll(q,cyl(10,1.498,p+a*14.501-n*mm,a))<.001
 ho=d.getObject(hn);hs=ho.Shape.copy();placed=local.copy()
 placed.Placement=A.Placement(p,A.Rotation(a,n.cross(a),n,'ZXY')).multiply(placed.Placement)
 if duck:hnew=placed
 else:
  # Preserve legacy Spider counterbore/hub, but replace its complete
  # annular flange with the shared 20/14/4M3 part shape.
  inner=hs.cut(cyl(12,1.7,p+a*14.3,a).cut(cyl(4.5,1.72,p+a*14.29,a)))
  flange=placed.common(cyl(10,1.7,p+a*14.3,a).cut(cyl(4.4,1.72,p+a*14.29,a)))
  hnew=single(inner.fuse(flange),hn)
 assert hnew.isValid() and coll(q,hnew)<.001,(name,hn)
 prepared.append((d.getObject(name),q,ho,hnew,p,a,n,t,hip))
 reports.append(dict(part=name,horn_od_nominal_mm=20,physical_od_reported_mm=19.6,recess_mm=21,depth_mm=1.5,pcd_mm=14,through_hole_mm=3.3,center_hole_mm=6,slot_radial_tolerance_mm=0 if duck else .35,radial_rim_mm=2 if duck else 2.5,side_entry_width_mm=21 if hip else None,removed_net_mm3=round(s.Volume-q.Volume,5)))
 print('OK',name,'PCD14, Ø21',flush=True)
# Prepare actual CAD and mesh outputs only after every feature succeeded.
for o,q,ho,hnew,p,a,n,t,hip in prepared:
 o.Shape=q;ho.Shape=hnew;ho.Label=ho.Label.replace('Ø19.6','Ø20').replace('Ø19,6','Ø20').replace('Ø18.6','Ø20')
 o.HornSeat='Ø21 x 1.5 mm recess; PCD Ø14; Ø3.3 x4; Ø6 center'+('; radial slot ±0.35 retained' if not duck else '')
 if not hasattr(ho,'ComponentID'):ho.addProperty('App::PropertyString','ComponentID','Design')
 ho.ComponentID='Horn_Aluminum_25T'
 # Preserve existing mesh placement; finer mesh for modified print parts.
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False);assert m.isSolid()
 update_model(o,m);update_model(ho)
 if duck:
  dst=P/(o.Name+'.stl');r=export(q,dst)
  next(x for x in br['parts'] if x['file']==dst.name).update(r)
  tag=ho.Name.split('_')[0]
  for rec in br['antenna_fastener_update']['visuals']:
   if not rec['proxy'].startswith(tag+'HornScrewHead'):continue
   seat=V(*rec['seat_mm']);off=seat-p-a*20;assert abs(off.Length-6.7)<.001
   off.normalize();delta=off*.3;rec['seat_mm']=list(seat+delta)
   for n0 in (rec['proxy'],rec['head']):
    f=d.getObject(n0);f.Shape=f.Shape.translated(delta)
    if n0==rec['head']:
     m0=next(x for x in models if x['name']==f.Name)
     m0['v']=[list(V(*v)+delta) for v in m0['v']]
   proxy=d.getObject(rec['proxy']).Shape
   assert coll(proxy,q)<.001
   # Confirm flat seat around screw head using a 3.25 radius annulus.
   ring=cyl(3.25,.2,seat+delta-a*.2,a).cut(cyl(1.65,.2,seat+delta-a*.2,a))
   assert coll(q,ring)/ring.Volume>.999,(o.Name,rec['proxy'])
 else:
  it=next(x for x in br['stl_parts'] if x['file'].endswith('_'+o.Name+'.stl'))
  it.update(export(q,P/it['file'],(a.cross(Z),-90) if not hip else None))
# Isolated sample reproduces the actual hole pattern and recess.
outer=12.5 if duck else 13.;thickness=5.5 if duck else 6.5
coupon=cyl(outer,thickness,V(),Z).cut(cyl(10.5,1.6,V(0,0,-.1),Z)).cut(cyl(3,thickness+.2,V(0,0,-.1),Z))
for x in (-1,1):
 for y in (-1,1):
  ray=V(x,y,0)/math.sqrt(2)
  for off in ((0.,) if duck else (-.35,0.,.35)):coupon=coupon.cut(cyl(1.65,thickness+.2,ray*(7+off)-Z*.1,Z))
coupon=single(coupon,'coupon')
cf=P/'FitTests'/('03_HornFace.stl' if duck else 'DriveHorn_Face.stl');sample=export(coupon,cf)
br['horn_pcd14']=dict(prior_cad_sha256=prior,source='User provided dimensioned horn image OD20, 14mm opposite centers, 4xM3; user requested Ø21 recess',nominal_horn_od_mm=20,measured_horn_od_mm=19.6,printed_seat_mm=21,depth_mm=1.5,pcd_mm=14,nominal_radial_clearance_mm=.5,measured_radial_clearance_mm=.7,parts=reports,fit_coupon=sample)
if duck:br['volume_cm3']=round(sum(x['volume_cm3'] for x in br['parts']),3)
else:
 br['previous_horn_configuration']={k:br[k] for k in ('hardware_od_mm','seat_od_mm','depth_mm','radial_clearance_mm','parts')}
 br.update(hardware_od_mm=20.,measured_hardware_od_mm=19.6,seat_od_mm=21.,pcd_mm=14.,radial_clearance_mm=.5,radial_clearance_actual_od_mm=.7,parts=reports,fit_coupon=sample)
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')));buildpath.write_text(json.dumps(br,indent=2))
Import.export([o for o in d.Objects if o.TypeId=='Part::Feature' and (not duck or o.MechanicalRole!='reference')],str(H/'Draft_Core.step'))
print('DONE',len(prepared),'parts, final PCD14 / Ø21',flush=True)
