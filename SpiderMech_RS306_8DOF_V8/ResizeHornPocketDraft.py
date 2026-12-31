"""Update only the live Spider Draft: Ø20.5 x 1.5 seats, open-sided hip entrances.
The measured Ø19.6 horn flange reuses the shared component's outer profile;
preserve the legacy spider's slotted hardware/retaining-screw reference.
"""
import FreeCAD as A,Part,Mesh,MeshPart,Import,json,math,hashlib,sys,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector;Z=V(0,0,1)
sys.path.insert(0,str(H.parent/'Components'))
from load_component import read_shapes,dimensions
D=20.5;OD=19.6;R=D/2;depth=1.5
path=H/'Draft.FCStd';prior=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path));v=json.loads((H/'validation.json').read_text());J=v['joints']
old={o.Name:o.Shape.copy() for o in d.Objects if o.TypeId=='Part::Feature'}
assert dimensions('Horn_Aluminum_25T')['outer_diameter']==OD
lib=read_shapes('Horn_Aluminum_25T')['AluminumHorn']
def cyl(r,h,p,a):return Part.makeCylinder(r,h,p,a)
def valid(s,n):
 s=s.removeSplitter();assert s.isValid() and len(s.Solids)==1,n;return s
def coll(s,t):
 a=s.BoundBox;b=t.BoundBox
 if any(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))<1e-6 for k in 'XYZ'):return 0.
 return s.common(t).Volume
def poly(p,u,w,pts,extr):
 q=[p+u*x+w*y for x,y in pts];return Part.Face(Part.makePolygon(q+[q[0]])).extrude(extr)
def seat_tool(p,a,r,is_hip,R):
 c=cyl(R,1.6,p+a*14.4,a)
 if is_hip:
  u=r.cross(a);c=c.fuse(poly(p+a*14.4,r,u,[(-17,-R),(0,-R),(0,R),(-17,R)],a*1.6))
 return c
def measures(s,p,a,rad):
 res=[]
 for f in s.Faces:
  c=f.Surface
  if isinstance(c,Part.Cylinder) and abs(c.Axis.dot(a))>.9999 and (c.Center-p).cross(a).Length<1e-5 and abs(c.Radius-rad)<1e-5:
   q=[(w.Point-p).dot(a) for w in f.Vertexes];res.append((min(q),max(q),f.Area))
 return res
changes={};rows=[];horn_changes={}
for jj,j in enumerate(J):
 tag=j['name'][:2];hip=j['name'].endswith('yaw');p=V(*j['p']);a=V(*j['axis']);l=next(l for l in v['legs'] if l['leg']==tag)
 r=V(*l['knee'])-V(*l['hip']);r.normalize();u=r.cross(a)
 n=tag+('Coxa' if hip else 'Tibia');s=old[n]
 ref=measures(s,p,a,9.55);assert len(ref)==1 and abs(ref[0][0]-14.5)<1e-6 and abs(ref[0][1]-16)<1e-6,(n,ref)
 q=valid(s.cut(seat_tool(p,a,r,hip,R)),n)
 wall=measures(q,p,a,R);assert len(wall)==1 and abs(wall[0][0]-14.5)<1e-6 and abs(wall[0][1]-16)<1e-6,(n,wall)
 assert abs(wall[0][2]-math.pi*R*1.5*(1 if hip else 2))<.001,(n,wall)
 assert coll(q,cyl(R-.001,1.499,p+a*14.5,a))<.001
 # Existing radial entry must be wide enough for the actual horn, not just the rounded end.
 if hip:
  for travel in (0,2,4,6,8,10,12,15,17,20,25,30):
   probe=cyl(OD/2,1.498,p+a*14.501-r*travel,a)
   assert coll(probe,q)<.001,(n,'radial horn passage',travel)
 # Preserve floor and original slot geometry on the opposite side of seat.
 post=cyl(40,10,p+a*16,a);assert abs(coll(s,post)-coll(q,post))<.001
 for x in (-1,1):
  for y in (-1,1):
   c=p+(r*x+u*y)*6.7/math.sqrt(2)+a*16
   assert coll(q,cyl(1.649,3.6 if hip else 5,c,a))<.001,(n,'bolt')
 assert coll(q,cyl(2.999,3.6 if hip else 5,p+a*16,a))<.001
 assert q.cut(s).Volume<.001;changes[n]=q
 # The common catalogue model's outer flange is the measured Ø19.6. Reuse
 # its annular strip only, not its unmeasured center/slot geometry.
 hn=tag+('1' if hip else '2')+'DriveHorn';hs=old[hn]
 h=lib.copy();h.Placement=A.Placement(p,A.Rotation(a,r.cross(a),r,'ZXY')).multiply(h.Placement)
 ann=cyl(OD/2,1.7,p+a*14.3,a).cut(cyl(9.25,1.72,p+a*14.29,a))
 band=h.common(ann);hnew=valid(hs.fuse(band),hn);assert hs.cut(hnew).Volume<.001
 assert abs(hnew.Volume-hs.Volume-math.pi*(9.8**2-9.3**2)*1.7)<.001
 assert coll(q,hnew)<.001,(n,hn)
 horn_changes[hn]=hnew
 rows.append(dict(part=n,old_diameter_mm=19.1,diameter_mm=D,depth_mm=1.5,pcd_mm=13.4,through_holes_nominal_mm=3.3,center_bore_mm=6,outer_disk_mm=26,nominal_radial_rim_mm=2.75,side_entry_width_mm=D if hip else None,removed_mm3=round(s.Volume-q.Volume,4)))
 print('OK',n,rows[-1],flush=True)
for n,q in {**changes,**horn_changes}.items():
 o=d.getObject(n);o.Shape=q
 if n in horn_changes:
  if not hasattr(o,'ComponentID'):o.addProperty('App::PropertyString','ComponentID','Design')
  o.ComponentID='Horn_Aluminum_25T';o.Label=o.Label.replace('Ø18.6','Ø19.6')
 else:
  if not hasattr(o,'HornSeat'):o.addProperty('App::PropertyString','HornSeat','Design')
  o.HornSeat='Ø20.5 x 1.5; PCD 13.4 retained; side entry Ø20.5 width on coxa'
d.recompute();d.save()
# Export only affected parts; unchanged parts use the verified latest 20-part
# Draft set, not the previous 12-part Print_Draft. The sent/archived sets remain intact.
src=H/'Print_Draft_Current 2';rpt=json.loads((src/'verification.json').read_text());assert rpt['source_sha256']==prior
# Current canonical folder has been backed up outside project.
for item in rpt['parts']:
 nm=item['file'].split('_',1)[1][:-4]
 if nm not in changes:shutil.copy2(src/item['file'],P/item['file'])
def export(s,file,rot=None):
 t=s.copy()
 if rot:t.rotate(V(),*rot)
 b=t.BoundBox;t.translate(V(-b.XMin,-b.YMin,-b.ZMin))
 m=MeshPart.meshFromShape(Shape=t,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 m.write(str(file));m2=Mesh.Mesh(str(file));assert m2.isSolid() and len(m2.getSeparateComponents())==1
 return dict(file=file.name,facets=m2.CountFacets,size_mm=[round(x,2) for x in (b.XLength,b.YLength,b.ZLength)],closed=True,components=1,volume_error_percent=round(abs(m2.Volume-s.Volume)/s.Volume*100,4))
files=[]
for item in rpt['parts']:
 n=item['file'].split('_',1)[1][:-4];f=P/item['file']
 if n in changes:
  axis=V(*next(j['axis'] for j in J if j['name']==n[:2]+'_pitch')) if n.endswith('Tibia') else None
  files.append(export(changes[n],f,(axis.cross(Z),-90) if axis else None))
 else:files.append(item)
# Current-only calibration coupon. Match original spider radial hole slots.
c=cyl(13,6.5,V(),Z).cut(cyl(R,1.6,V(0,0,-.1),Z)).cut(cyl(3,6.7,V(0,0,-.1),Z))
for x in (-1,1):
 for y in (-1,1):
  u=V(x,y,0)/math.sqrt(2)
  for off in (-.35,0,.35):c=c.cut(cyl(1.65,6.7,u*(6.7+off)-Z*.1,Z))
fit=P/'FitTests';fit.mkdir(exist_ok=True)
coupon=export(valid(c,'coupon'),fit/'DriveHorn_Face.stl')
# Actual CAD rendering/export mesh.
models=[]
for o in d.Objects:
 if o.TypeId!='Part::Feature':continue
 s=o.Shape;assert s.isValid(),o.Name
 vv,ff=s.tessellate(.10);col=getattr(o,'RGB','') or ('.72,.74,.77' if 'M2x8' in o.Name else '.11,.48,.69')
 models.append(dict(name=o.Name,label=o.Label,role=getattr(o,'MechanicalRole','') or ('hardware' if 'M2x8' in o.Name else 'structure'),color=[float(x) for x in col.split(',')],v=[list(x) for x in vv],f=[list(x) for x in ff]))
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
Import.export([o for o in d.Objects if o.TypeId=='Part::Feature'],str(H/'Draft_Core.step'))
(H/'Draft_horn_build.json').write_text(json.dumps(dict(prior_cad_sha256=prior,hardware_od_mm=OD,seat_od_mm=D,depth_mm=depth,radial_clearance_mm=.45,parts=rows,stl_parts=files,fit_coupon=coupon),indent=2))
print('DONE eight pockets and hardware, 20 print parts',flush=True)
