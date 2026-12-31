"""Deepen nominal Ø21 horn pocket to 2 mm while retaining the actual bearing plane.
Extend only the original mouth/rim face by 0.5 mm toward servo, not the floor.
No horn, screw, bore center, joint or purchased component shape is moved.
"""
from pathlib import Path
import FreeCAD as A,Part,Mesh,MeshPart,Import,math,json,hashlib,sys
from load_component import dimensions
ROOT=Path(__file__).resolve().parent.parent;V=A.Vector;Z=V(0,0,1)
duck=sys.argv[1]=='duck';assert duck or sys.argv[1]=='spider'
H=ROOT/('OpenDuck_RS306_10DOF_V3' if duck else 'SpiderMech_RS306_8DOF_V8');P=H/'Print_Draft'
path=H/'Draft.FCStd';prior=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path));j=json.loads((H/'validation.json').read_text())
buildpath=H/('Draft_build.json' if duck else 'Draft_horn_build.json');br=json.loads(buildpath.read_text());models=json.loads((H/'Draft_mesh.json').read_text())
assert br.get('horn_pcd14') and not br.get('horn_depth_2mm')
def single(s,name):
 q=s.removeSplitter();assert q.isValid() and len(q.Solids)==1,(name,q.isValid(),len(q.Solids));return q
def cyl(r,h,p,a):return Part.makeCylinder(r,h,p,a)
def bb(a,b):
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ')
def coll(s,t):return s.common(t).Volume if bb(s.BoundBox,t.BoundBox) else 0.
def wall(s,p,a):
 out=[]
 for f in s.Faces:
  c=f.Surface
  if isinstance(c,Part.Cylinder) and abs(c.Radius-10.5)<1e-5 and abs(c.Axis.dot(a))>.99999 and (c.Center-p).cross(a).Length<1e-5:
   zz=[(v.Point-p).dot(a) for v in f.Vertexes];out.append((min(zz),max(zz),f.Area))
 return out
def export(s,file,rot=None):
 t=s.copy()
 if rot:t.rotate(V(),*rot)
 b=t.BoundBox;t.translate(V(-b.XMin,-b.YMin,-b.ZMin))
 m=MeshPart.meshFromShape(Shape=t,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 m.write(str(file));r=Mesh.Mesh(str(file));assert r.isSolid() and len(r.getSeparateComponents())==1
 data=dict(file=file.name,size_mm=[round(x,2) for x in (b.XLength,b.YLength,b.ZLength)],closed=True)
 if duck:data['volume_cm3']=round(r.Volume/1000,3)
 else:data.update(facets=r.CountFacets,components=1,volume_error_percent=round(abs(r.Volume-s.Volume)/s.Volume*100,4))
 return data
items=[]
if duck:
 for side in 'LR':
  sg=1 if side=='L' else -1
  for i,name in enumerate(('YawRoll','RollPitch','Thigh','Shin','Foot')):
   p=V(*j['joints'][side][i]['center_mm']);a=V(*j['joints'][side][i]['axis'])
   n=V(*[(0,-1,0),(-sg,0,0),(0,0,-1),(0,0,-1),(0,0,-1)][i])
   items.append((side+name,side+str(i+1)+'_AlHorn',p,a,n,12.5,4.,False))
else:
 for q in j['joints']:
  tag=q['name'][:2];hip=q['name'].endswith('yaw');p=V(*q['p']);a=V(*q['axis'])
  l=next(l for l in j['legs'] if l['leg']==tag);n=V(*l['knee'])-V(*l['hip']);n.normalize()
  items.append((tag+('Coxa' if hip else 'Tibia'),tag+('1' if hip else '2')+'DriveHorn',p,a,n,13.,3.6 if hip else 5.,hip))
prepared=[];reports=[]
for name,hn,p,a,n,R,t,hip in items:
 o=d.getObject(name);s=o.Shape.copy();w=wall(s,p,a)
 assert len(w)==1 and abs(w[0][0]-14.5)<1e-6 and abs(w[0][1]-16)<1e-6,(name,w)
 circle=Part.Face(Part.Wire([Part.makeCircle(R,p+a*14.5,a)]))
 faces=[]
 for f in s.Faces:
  if isinstance(f.Surface,Part.Plane) and all(abs((v.Point-p).dot(a)-14.5)<1e-5 for v in f.Vertexes):
   faces+=f.common(circle).Faces
 assert faces,name
 add=faces[0].extrude(-a*.5)
 for f in faces[1:]:add=add.fuse(f.extrude(-a*.5))
 add=add.removeSplitter();q=single(s.fuse(add),name)
 ar=sum(f.Area for f in faces)
 assert abs(q.Volume-s.Volume-ar*.5)<.005,(name,q.Volume-s.Volume,ar*.5)
 assert s.cut(q).Volume<.001,(name,'old material removed')
 # The actual original bearing plane remained at 16mm (no shift); all old
 # material is retained and added material only exists between x14 and14.5.
 newwall=wall(q,p,a)
 assert abs(min(x[0] for x in newwall)-14)<1e-6 and abs(max(x[1] for x in newwall)-16)<1e-6
 assert abs(sum(x[2] for x in newwall)-math.pi*10.5*2*(1 if hip else 2))<.001,(name,newwall)
 assert coll(q,cyl(10.499,1.999,p+a*14,a))<.001
 bearing=cyl(10.,.05,p+a*16,a)
 assert abs(coll(s,bearing)-coll(q,bearing))<.001
 assert coll(q,d.getObject(hn).Shape)<.001,(name,hn)
 # No intersections added with current non-reference purchased parts or printed neighbors.
 hits=[]
 for f in d.Objects:
  if f.Name==name or f.TypeId!='Part::Feature' or getattr(f,'MechanicalRole','') in ('reference','visual_fastener','cable_preview'):continue
  vol=coll(add,f.Shape)
  if vol>.001:hits.append((f.Name,round(vol,5)))
 assert not hits,(name,hits)
 # Preserve existing bolt and central holes, including the exact coxa/tibia slots.
 u=n.cross(a)
 for x in (-1,1):
  for y in (-1,1):
   ray=(n*x+u*y)/math.sqrt(2)
   for off in ((0.,) if duck else (-.35,0.,.35)):
    assert coll(q,cyl(1.649,t,p+ray*(7+off)+a*16,a))<.0001
 assert coll(q,cyl(2.999,t,p+a*16,a))<.0001
 if hip:
  # Horn nominal OD20 moves horizontally through the now 2mm deep mouth.
  for mm in (0,2,4,6,8,10,12,15,17,20,25,30):
   assert coll(q,cyl(10,1.998,p+a*14.001-n*mm,a))<.001,(name,mm)
 prepared.append((o,q,a,hip))
 reports.append(dict(part=name,recess_diameter_mm=21.,depth_mm=2.,old_mouth_datum_mm=14.5,new_mouth_datum_mm=14.,unchanged_floor_datum_mm=16.,floor_thickness_mm=t,pcd_mm=14.,through_hole_mm=3.3,center_hole_mm=6.,added_volume_mm3=round(q.Volume-s.Volume,5),added_rim_area_mm2=round(ar,5),neutral_intersections=hits))
 print('OK',name,'depth2',round(q.Volume-s.Volume,3),flush=True)
for o,q,a,hip in prepared:
 o.Shape=q;o.HornSeat='Ø21 x 2.0 mm recess; PCD Ø14; Ø3.3 x4; Ø6 center; bearing plane unchanged'
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 vs,fs=m.Topology
 next(x for x in models if x['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
 if duck:
  it=next(x for x in br['parts'] if x['file']==o.Name+'.stl')
  it.update(export(q,P/it['file']))
 else:
  it=next(x for x in br['stl_parts'] if x['file'].endswith('_'+o.Name+'.stl'))
  it.update(export(q,P/it['file'],(a.cross(Z),-90) if not hip else None))
# Coupon inherits 4mm (duck) or 5mm (spider) remaining floor; mouth extended 0.5.
outer=12.5 if duck else 13.;t=6. if duck else 7.
coupon=cyl(outer,t,V(),Z).cut(cyl(10.5,2.1,-Z*.1,Z)).cut(cyl(3,t+.2,-Z*.1,Z))
for x in (-1,1):
 for y in (-1,1):
  ray=V(x,y,0)/math.sqrt(2)
  for off in ((0.,) if duck else (-.35,0,.35)):coupon=coupon.cut(cyl(1.65,t+.2,ray*(7+off)-Z*.1,Z))
cf=P/'FitTests'/('03_HornFace.stl' if duck else 'DriveHorn_Face.stl');sample=export(single(coupon,'coupon'),cf)
br['horn_depth_2mm']=dict(prior_cad_sha256=prior,printed_seat_mm=21.,depth_mm=2.,pcd_mm=14.,method='Extend the exact original mouth rim 0.5mm toward servo, keep bearing plane and all hardware locations, old solid not cut',parts=reports,fit_coupon=sample)
if duck:br['volume_cm3']=round(sum(x['volume_cm3'] for x in br['parts']),3)
else:
 br['depth_mm']=2.;br['fit_coupon']=sample
 br['parts']=reports
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')));buildpath.write_text(json.dumps(br,indent=2))
Import.export([o for o in d.Objects if o.TypeId=='Part::Feature' and (not duck or o.MechanicalRole!='reference')],str(H/'Draft_Core.step'))
print('DONE',len(prepared),'Ø21 x 2.0 PCD14',flush=True)
