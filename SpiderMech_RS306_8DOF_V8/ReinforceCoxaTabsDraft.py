"""Reinforce the two highlighted regions of the current Coxa.
Thicken removable-cap-side latch tongues outward; fuse the crown/upper cheek gap.
No change to the fitted servo envelope, center axes or active pad dimensions.
"""
import FreeCAD as A,Part,Mesh,MeshPart,Import,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector;Z=V(0,0,1)
path=H/'Draft.FCStd';prior=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path));j=json.loads((H/'validation.json').read_text())
pbuild=H/'Draft_horn_build.json';br=json.loads(pbuild.read_text());models=json.loads((H/'Draft_mesh.json').read_text())
assert br.get('final_leg_thickness') and not br.get('coxa_tab_root_reinforcement')
def bb(s,t):
 a=s.BoundBox;b=t.BoundBox
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ')
def coll(s,t):return s.common(t).Volume if bb(s,t) else 0.
def one(s,n):
 t=s.removeSplitter();assert t.isValid() and len(t.Solids)==1,n;return t
def poly(pts,extr):return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(extr)
def export(s,file):
 q=s.copy();b=q.BoundBox;q.translate(V(-b.XMin,-b.YMin,-b.ZMin))
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 m.write(str(file));m=Mesh.Mesh(str(file));assert m.isSolid() and len(m.getSeparateComponents())==1
 return dict(file=file.name,facets=m.CountFacets,size_mm=[round(x,2) for x in (b.XLength,b.YLength,b.ZLength)],closed=True,components=1,volume_error_percent=round(abs(m.Volume-s.Volume)/s.Volume*100,4))
rows=[];prepared=[]
for l in j['legs']:
 tag=l['leg'];p=V(*l['hip']);r=V(*l['knee'])-p;r.normalize();a=Z.cross(r);o=d.getObject(tag+'Coxa');cap=d.getObject(tag+'CoxaNoseCap')
 if (cap.Shape.Solids[0].CenterOfMass-p).dot(a)<0:a=-a
 s=o.Shape
 # Cap-side retaining ears, old inner lead-in preserved exactly. At x=36.5,
 # old tip z=11..11.8; new outer z=13.5 gives 2.5mm through thickness.
 def tongue(sign):
  return poly([p+r*x+a*2+Z*(sign*z) for x,z in ((32.8,12.5),(35,12.5),(36.5,11.6),(36.5,13.5),(34.5,13.5),(32.8,13))],a*8)
 t=one(s.fuse(tongue(1)).fuse(tongue(-1)),tag+' tabs')
 # Fill the 1.5mm air gap between socket crown (z=13) and underside of
 # upper cheek (z=14.5), with a bevel into the existing upper plate.
 # Upper root extends radially from x20.5 to x26, while the old vertical
 # web ended at x23.5; no change to lower socket cavity or hip servo face.
 def wire(z,xf,y):
  pts=[p+r*x+a*yy+Z*z for x,yy in ((20.5,-y),(xf-.8,-y),(xf,-y+.8),(xf,y-.8),(xf-.8,y),(20.5,y))]
  return Part.makePolygon(pts+[pts[0]])
 g=Part.makeLoft([wire(12.8,26,10),wire(14.5,26,10),wire(16,25.6,9)],True,True)
 q=one(t.fuse(g),o.Name);assert s.cut(q).Volume<.001
 delta=q.cut(s)
 # No positive overlap with any actual neutral assembly component.
 for other in d.Objects:
  if other.TypeId=='Part::Feature' and other!=o:assert coll(delta,other.Shape)<.001,(o.Name,other.Name)
 for sign in (-1,1):
  # Tip section must have 2.5mm with untouched inner edge.
  fcs=[f for f in q.Faces if all(abs((vx.Point-p).dot(r)-36.5)<1e-5 for vx in f.Vertexes) and all(1.99<=(vx.Point-p).dot(a)<=10.01 and 10.99<=sign*(vx.Point-p).z<=13.51 for vx in f.Vertexes)]
  assert any(abs(max(sign*(vx.Point-p).z for vx in f.Vertexes)-min(sign*(vx.Point-p).z for vx in f.Vertexes)-2.5)<1e-5 for f in fcs),tag
 # Check crown is uninterrupted across three strip samples.
 for y in (-8,0,8):
  support=poly([p+r*x+a*yy+Z*12.9 for x,yy in ((24,y-.1),(25.4,y-.1),(25.4,y+.1),(24,y+.1))],Z*1.6)
  assert support.cut(q).Volume<.001
 # The changed material may not create new interference as the joint servo
 # is withdrawn along the intended cap access direction.
 sweep=[]
 for mm in (0,.5,1,2,4,6,8,10,15,20,25,30):
  hits=[]
  for suf in ('2Body','2CaseScrews'):
   f=d.getObject(tag+suf).Shape.translated(a*mm);ov=coll(delta,f)
   if ov>.001:hits.append([suf,round(ov,5)])
  assert not hits,(tag,mm,hits)
  sweep.append(dict(offset_mm=mm,new_material_overlaps=hits))
 rows.append(dict(part=o.Name,old_tab_tip_mm=.8,new_tab_tip_mm=2.5,tab_count=2,cap_side_tab_width_mm=8,old_root_gap_mm=1.5,new_root_gap_mm=0.,root_extended_radial_mm=[20.5,26],tabs_added_mm3=round(t.Volume-s.Volume,5),root_added_mm3=round(q.Volume-t.Volume,5),total_added_mm3=round(q.Volume-s.Volume,5),knee_servo_slide=sweep))
 prepared.append((o,q));print('OK',rows[-1],flush=True)
for o,q in prepared:
 o.Shape=q
 if not hasattr(o,'ReinforcedTabRoot'):o.addProperty('App::PropertyString','ReinforcedTabRoot','Design')
 o.ReinforcedTabRoot='Cap-side 2 tabs: tip 2.5 mm; fill 1.5 mm gap below upper horn cheek at root. No mating surfaces moved.'
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 vs,fs=m.Topology;next(x for x in models if x['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
 it=next(x for x in br['stl_parts'] if x['file'].endswith('_'+o.Name+'.stl'));it.update(export(q,P/it['file']))
br['coxa_tab_root_reinforcement']=dict(prior_cad_sha256=prior,parts=rows,notes='Two cap-side retaining ears reinforced on external side, and crown-to-cheek root fused. No physical print test or fatigue test.')
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')));pbuild.write_text(json.dumps(br,indent=2))
Import.export([o for o in d.Objects if o.TypeId=='Part::Feature'],str(H/'Draft_Core.step'))
print('DONE only 4 Coxa shapes',flush=True)
