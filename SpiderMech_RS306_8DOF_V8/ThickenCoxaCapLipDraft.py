"""Thicken the actual 0.6mm lip directly adjacent to the removable cap.
Draft review only: update CAD/preview geometry, not the Print_Draft STL or ZIP.
"""
import FreeCAD as A,Part,MeshPart,Import,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;V=A.Vector;Z=V(0,0,1)
path=H/'Draft.FCStd';prior=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path));j=json.loads((H/'validation.json').read_text())
pbuild=H/'Draft_horn_build.json';br=json.loads(pbuild.read_text());models=json.loads((H/'Draft_mesh.json').read_text())
assert br.get('coxa_tab_root_reinforcement') and not br.get('coxa_cap_lip_3mm')
def bb(s,t):
 a=s.BoundBox;b=t.BoundBox
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ')
def coll(s,t):return s.common(t).Volume if bb(s,t) else 0.
def poly(pts,extr):return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(extr)
rows=[];prepared=[]
for l in j['legs']:
 tag=l['leg'];p=V(*l['hip']);r=V(*l['knee'])-p;r.normalize();a=Z.cross(r);o=d.getObject(tag+'Coxa');cap=d.getObject(tag+'CoxaNoseCap')
 if (cap.Shape.Solids[0].CenterOfMass-p).dot(a)<0:a=-a
 s=o.Shape
 # Existing thin lip spans radial x32.4..33.0 on the cap's far edge.
 # Keep the cap-facing plane x32.4; extend to x35.4. The supporting volume
 # merges with the previous reinforced tongue at lateral y~10.
 # Small 0.02mm noncoplanar external oversize prevents coincident-face
 # boolean degeneracy while retaining at least the existing internal gap.
 def lip(sign):
  pts=[p+r*x+a*y+Z*(sign*10.22) for x,y in ((32.65,9.72),(35.4,9.72),(35.4,15.72),(32.65,15.72))]
  return poly(pts,Z*(sign*2.88))
 q=s.fuse([lip(1),lip(-1)]).removeSplitter()
 assert q.isValid() and len(q.Solids)==1 and s.cut(q).Volume<.001
 delta=q.cut(s);assert abs(delta.Volume-(q.Volume-s.Volume))<.001
 for other in d.Objects:
  if other.TypeId=='Part::Feature' and other!=o:assert coll(delta,other.Shape)<.001,(tag,other.Name)
 measured=[]
 for sign in (-1,1):
  probe=poly([p+r*32.3+a*y+Z*(sign*z) for y,z in ((13.5,11),(14.5,11),(14.5,12),(13.5,12))],r*3.3)
  old=s.common(probe).Volume;new=q.common(probe).Volume
  assert abs(old-.6)<1e-5 and abs(new-3.)<1e-5
  measured.append(dict(side=sign,old_mm=round(old,5),new_mm=round(new,5)))
 for mm in (0,.5,1,2,4,6,10):assert coll(cap.Shape.translated(a*mm),q)<.001
 for mm in (0,.5,1,2,4,6,8,10,15,20,25,30):
  for suff in ('2Body','2CaseScrews'):
   assert coll(delta,d.getObject(tag+suff).Shape.translated(a*mm))<.001
 rows.append(dict(part=o.Name,lip_thickness_checks=measured,cap_side_lip_radial_bounds_mm=[32.4,35.4],old_bounds_mm=[32.4,33.0],added_volume_mm3=round(delta.Volume,5),cap_removal_samples=7,knee_servo_slide_samples=12))
 prepared.append((o,q));print('OK',rows[-1],flush=True)
for o,q in prepared:
 o.Shape=q
 o.addProperty('App::PropertyString','CapLipThickness','Design');o.CapLipThickness='3.0 mm cap edge lip; fused to retaining tab. Cap seating face unchanged.'
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 vs,fs=m.Topology;next(x for x in models if x['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
br['coxa_cap_lip_3mm']=dict(prior_cad_sha256=prior,parts=rows,notes='Draft review only; no new print export or ZIP on user request.')
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
br['pending_print_export']=dict(reason='User requested no ZIP yet; CAD-only review; existing Print_Draft and Print_Draft.zip remain at preceding verified revision.',last_print_source_sha256=prior)
pbuild.write_text(json.dumps(br,indent=2))
Import.export([o for o in d.Objects if o.TypeId=='Part::Feature'],str(H/'Draft_Core.step'))
print('DONE CAD-only 4 Coxa shapes',flush=True)
