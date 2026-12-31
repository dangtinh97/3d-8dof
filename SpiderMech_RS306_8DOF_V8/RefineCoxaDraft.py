"""Thin the horn-side Coxa web, and reinforce the two M2 ends of the removable nose cap.
Operate on the active Draft geometry; no changes to servo, mating datums or Tibia.
"""
from pathlib import Path
import FreeCAD as A,Part,Mesh,MeshPart,Import,json,hashlib
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector;Z=V(0,0,1)
path=H/'Draft.FCStd';prior=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path));j=json.loads((H/'validation.json').read_text())
pbuild=H/'Draft_horn_build.json';br=json.loads(pbuild.read_text());models=json.loads((H/'Draft_mesh.json').read_text())
assert br.get('horn_depth_2mm') and br.get('tibia_web_35mm') and not br.get('coxa_web_and_cap')
def bb(s,t):
 a=s.BoundBox;b=t.BoundBox
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ')
def coll(s,t):return s.common(t).Volume if bb(s,t) else 0.
def poly(points,extr):return Part.Face(Part.makePolygon(points+[points[0]])).extrude(extr)
def one(s,name):
 t=s.removeSplitter();assert t.isValid() and len(t.Solids)==1,name;return t
def export(s,file,axis):
 q=s.copy()
 if axis is not None:q.rotate(V(),axis.cross(Z),-90)
 b=q.BoundBox;q.translate(V(-b.XMin,-b.YMin,-b.ZMin))
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 m.write(str(file));m=Mesh.Mesh(str(file));assert m.isSolid() and len(m.getSeparateComponents())==1
 return dict(file=file.name,facets=m.CountFacets,size_mm=[round(x,2) for x in (b.XLength,b.YLength,b.ZLength)],closed=True,components=1,volume_error_percent=round(abs(m.Volume-s.Volume)/s.Volume*100,4))
rows=[];prepared=[]
for l in j['legs']:
 tag=l['leg'];p=V(*l['hip']);r=V(*l['knee'])-p;r.normalize();a=Z.cross(r)
 co=d.getObject(tag+'Coxa');cap=d.getObject(tag+'CoxaNoseCap')
 if (cap.Shape.Solids[0].CenterOfMass-p).dot(a)<0:a=-a
 # Trim the outer face only; unchanged inner plane z=14.5.
 # Full disk R13 preserved. Taper 2.8mm to the 3.6mm web; transition
 # back into original thickness across its connection to the upright.
 cut=poly([p+r*x+Z*z-a*40 for x,z in ((13,19.6),(15.8,18.1),(19,18.1),(22.5,19.6),(22.5,25),(13,25))],a*80)
 old=co.Shape;new=one(old.cut(cut),co.Name)
 assert old.Volume>new.Volume and new.cut(old).Volume<.001
 core=Part.makeCylinder(13,10,p+Z*13,Z)
 assert abs(coll(old,core)-coll(new,core))<.001
 section=poly([p+r*x+a*y+Z*13 for x,y in ((16.8,-6),(17.2,-6),(17.2,6),(16.8,6))],Z*8)
 slab=new.common(section)
 assert abs(slab.BoundBox.ZMin-(p.z+14.5))<1e-5 and abs(slab.BoundBox.ZMax-(p.z+18.1))<1e-5
 prepared.append((co,new,None,'3.6 mm horn-side web; 5.6 mm horn disk and root transition retained'))
 co_record=dict(part=co.Name,old_web_mm=5.1,new_web_mm=round(slab.BoundBox.ZLength,5),full_disk_mm=5.6,pocket_floor_mm=3.6,inner_face_z_local_mm=14.5,flat_web_radial_mm=[15.8,19],taper_radial_mm=[[13,15.8],[19,22.5]],old_volume_cm3=round(old.Volume/1000,6),new_volume_cm3=round(new.Volume/1000,6))
 # Reinforce the narrow end ligaments with external rounded extensions.
 # Same 3.2mm thickness, full flat head bearing surface, M2 hole unchanged.
 orig=cap.Shape
 def end(sign):
  def pt(x,z):return p+r*x+a*12.5+Z*(sign*z)
  w=poly([pt(24.4,12.85),pt(32.4,12.85),pt(32.4,15),pt(24.4,15)],a*3.2)
  es=[e for e in w.Edges if abs(e.Length-3.2)<1e-5 and all(abs((vx.Point-p).dot(Z)-sign*15)<1e-5 for vx in e.Vertexes)]
  assert len(es)==2
  return w.makeFillet(1.0,es)
 q=orig.fuse(end(1)).fuse(end(-1)).removeSplitter()
 for z in (-11.6,11.6):
  q=q.cut(Part.makeCylinder(1.1,3.4,p+r*28.6+a*12.4+Z*z,a))
 q=one(q,cap.Name);assert orig.cut(q).Volume<.001
 delta=q.cut(orig);assert delta.Volume>0
 for o in d.Objects:
  if o.TypeId=='Part::Feature' and o!=cap:
   assert coll(delta,o.Shape)<.001,(cap.Name,o.Name,coll(delta,o.Shape))
 # Direct geometric proof of annular flat head bearing coverage (diameter 4.2).
 for z in (-11.6,11.6):
  at=p+r*28.6+a*15.65+Z*z
  ann=Part.makeCylinder(2.1,.05,at,a).cut(Part.makeCylinder(1.1001,.05,at,a))
  assert ann.cut(q).Volume<.001
  assert coll(q,Part.makeCylinder(1.099,3.4,p+r*28.6+a*12.4+Z*z,a))<.001
 prepared.append((cap,q,a,'3.2 mm plate; 30 mm overall end length; M2 end ligament 2.3 mm; R1 corners'))
 cap_record=dict(part=cap.Name,plate_thickness_mm=3.2,overall_length_old_mm=26,overall_length_new_mm=30,holes_diameter_mm=2.2,hole_pitch_mm=23.2,end_ligament_old_mm=.3,end_ligament_new_mm=2.3,head_bearing_diameter_mm=4.2,corner_radius_mm=1,old_volume_cm3=round(orig.Volume/1000,6),new_volume_cm3=round(q.Volume/1000,6))
 rows.append(dict(coxa=co_record,cap=cap_record))
 print(tag,co_record,cap_record,flush=True)
for o,q,axis,description in prepared:
 o.Shape=q
 if not hasattr(o,'LocalRefinement'):o.addProperty('App::PropertyString','LocalRefinement','Design')
 o.LocalRefinement=description
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 vs,fs=m.Topology;next(x for x in models if x['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
 it=next(x for x in br['stl_parts'] if x['file'].endswith('_'+o.Name+'.stl'));it.update(export(q,P/it['file'],axis))
br['coxa_web_and_cap']=dict(prior_cad_sha256=prior,legs=rows,notes='Removed outer web material only; retained disk and inner face. Nose cap ends enlarged without screw moves or change in thickness; geometric checks not a physical load or fit test.')
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')));pbuild.write_text(json.dumps(br,indent=2))
Import.export([o for o in d.Objects if o.TypeId=='Part::Feature'],str(H/'Draft_Core.step'))
print('DONE 4 Coxa webs and 4 nose caps',flush=True)
