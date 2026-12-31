"""Thin spider tibia web to 3.5 mm without thinning horn mounting pad.
Intersect current CAD with a continuous, concentric tapered axial envelope.
Only the four tibias are changed, no joint/ground/screw/hardware position shifts.
"""
from pathlib import Path
import FreeCAD as A,Part,Mesh,MeshPart,Import,math,json,hashlib
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector;Z=V(0,0,1)
path=H/'Draft.FCStd';prior=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path));j=json.loads((H/'validation.json').read_text())
pbuild=H/'Draft_horn_build.json';br=json.loads(pbuild.read_text());models=json.loads((H/'Draft_mesh.json').read_text())
assert br.get('horn_depth_2mm') and not br.get('tibia_web_35mm')
def bb(s,t):
 a=s.BoundBox;b=t.BoundBox
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ')
def coll(s,t):return s.common(t).Volume if bb(s,t) else 0.
def cyl(r,h,p,a):return Part.makeCylinder(r,h,p,a)
def one(s,name):
 t=s.removeSplitter();assert t.isValid() and len(t.Solids)==1,name;return t
def export(s,file,a):
 q=s.copy();q.rotate(V(),a.cross(Z),-90)
 b=q.BoundBox;q.translate(V(-b.XMin,-b.YMin,-b.ZMin))
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 m.write(str(file));r=Mesh.Mesh(str(file));assert r.isSolid() and len(r.getSeparateComponents())==1
 return dict(file=file.name,facets=r.CountFacets,size_mm=[round(x,2) for x in (b.XLength,b.YLength,b.ZLength)],closed=True,components=1,volume_error_percent=round(abs(r.Volume-s.Volume)/s.Volume*100,4))
rows=[];prepared=[]
for jt in j['joints']:
 if not jt['name'].endswith('_pitch'):continue
 tag=jt['name'][:2];p=V(*jt['p']);a=V(*jt['axis']);o=d.getObject(tag+'Tibia');s=o.Shape.copy()
 l=next(l for l in j['legs'] if l['leg']==tag);r=V(*l['knee'])-V(*l['hip']);r.normalize()
 # The middle of the existing 6.5 mm web is at local +17.75 mm.
 # New parallel faces at 16.0 and 19.5 preserve its midplane.
 # Keep all existing material through R14.5; taper each 1.5mm side
 # over R14.5..25.0, no step in thickness. The horn disk R13 and new
 # 14.0..16.0 recess remain entirely untouched.
 prof=[(14.,0.),(14.,14.5),(14.5,14.5),(16.,25.),(16.,100.),(19.5,100.),(19.5,25.),(21.,14.5),(21.,0.)]
 pts=[p+a*x+r*y for x,y in prof];keep=one(Part.Face(Part.makePolygon(pts+[pts[0]])).revolve(p,a,360),tag+' keep')
 q=one(s.common(keep),o.Name)
 assert q.Volume<s.Volume and q.cut(s).Volume<.001
 # Full original 7mm pad and nearby stress-transfer zone preserved.
 core=cyl(14.499,7.2,p+a*13.9,a)
 assert abs(coll(s,core)-coll(q,core))<.001,(o.Name,'pad changed')
 # The complete projected silhouette/through hole pattern is retained across
 # the new 3.5 mm centered web, so toe elevation and toe hole position stay.
 slab=cyl(100,3.5,p+a*16,a)
 assert abs(coll(s,slab)-coll(q,slab))<.001,(o.Name,'center slab changed')
 assert q.BoundBox.ZMin==s.BoundBox.ZMin or abs(q.BoundBox.ZMin-s.BoundBox.ZMin)<.001
 outer=cyl(100,7.2,p+a*13.9,a).cut(cyl(25,7.2,p+a*13.9,a))
 outside=q.common(outer);h=[(v.Point-p).dot(a) for v in outside.Vertexes]
 assert abs(min(h)-16.)<1e-5 and abs(max(h)-19.5)<1e-5,(o.Name,min(h),max(h))
 # Actual section areas along the radial direction. These are geometry
 # samples, not mechanical load verification.
 section=[]
 for x in (16,20,25,30,35,40,45):
  pts=[p+r*(x-.1)+a*aa+Z*zz for aa,zz in ((12,-80),(23,-80),(23,50),(12,50))]
  tool=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(r*.2)
  before=coll(s,tool)/.2;after=coll(q,tool)/.2
  section.append(dict(radial_x_mm=x,old_area_mm2=round(before,3),new_area_mm2=round(after,3)))
 assert coll(q,d.getObject(tag+'2DriveHorn').Shape)<.001
 # Same geometric toe hole and full exact bearing surface (separate tests
 # in CheckHornDraft.py after saved file opened).
 report=dict(part=o.Name,web_thickness_mm=3.5,old_web_thickness_mm=6.5,web_datum_limits_mm=[16,19.5],horn_disk_thickness_mm=7.,horn_floor_thickness_mm=5.,full_thickness_radial_limit_mm=14.5,web_thickness_radial_start_mm=25.,taper_length_mm=10.5,old_volume_cm3=round(s.Volume/1000,5),new_volume_cm3=round(q.Volume/1000,5),removed_volume_cm3=round((s.Volume-q.Volume)/1000,5),reduction_percent=round(100*(s.Volume-q.Volume)/s.Volume,3),section_samples=section)
 rows.append(report);prepared.append((o,q,a));print('OK',o.Name,'removed',report['removed_volume_cm3'],'cm3',report['reduction_percent'],'%',flush=True)
for o,q,a in prepared:
 o.Shape=q
 if not hasattr(o,'WebThickness'):o.addProperty('App::PropertyString','WebThickness','Design')
 o.WebThickness='3.5 mm centered web; tapered R14.5..25; horn disk and floor unchanged (7 and 5 mm)'
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 vs,fs=m.Topology;next(x for x in models if x['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
 it=next(x for x in br['stl_parts'] if x['file'].endswith('_'+o.Name+'.stl'));it.update(export(q,P/it['file'],a))
br['tibia_web_35mm']=dict(prior_cad_sha256=prior,parts=rows,total_removed_cm3=round(sum(x['removed_volume_cm3'] for x in rows),5),notes='Preserves full mounting pad and center web/toe hole; strictly removes geometry outside tapered keep. Reduced sectional area/stiffness, no load test.')
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')));pbuild.write_text(json.dumps(br,indent=2))
Import.export([o for o in d.Objects if o.TypeId=='Part::Feature'],str(H/'Draft_Core.step'))
print('DONE 4 tibias, total',br['tibia_web_35mm']['total_removed_cm3'],'cm3 saved',flush=True)
