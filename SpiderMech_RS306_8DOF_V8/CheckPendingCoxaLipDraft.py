"""Verify latest Draft BRep and additions while the prior print set is frozen."""
import FreeCAD as A,Part,MeshPart,json,hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent;V=A.Vector;Z=V(0,0,1)
path=H/'Draft.FCStd';d=A.openDocument(str(path));ref=Path(sys.argv[1]);old=A.openDocument(str(ref/'Draft.FCStd'))
j=json.loads((H/'validation.json').read_text());br=json.loads((H/'Draft_horn_build.json').read_text())
def bb(s,t):
 a=s.BoundBox;b=t.BoundBox
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ')
def coll(s,t):return s.common(t).Volume if bb(s,t) else 0.
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def poly(pts,extr):return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(extr)
assert sha(ref/'Draft.FCStd')==br['coxa_cap_lip_3mm']['prior_cad_sha256']
deltas={};rows=[]
for l in j['legs']:
 tag=l['leg'];p=V(*l['hip']);r=V(*l['knee'])-p;r.normalize();a=Z.cross(r)
 n=tag+'Coxa';s=d.getObject(n).Shape;t=old.getObject(n).Shape;cap=d.getObject(tag+'CoxaNoseCap').Shape
 if (cap.Solids[0].CenterOfMass-p).dot(a)<0:a=-a
 assert s.isValid() and len(s.Solids)==1 and t.cut(s).Volume<.001
 delta=s.cut(t);assert abs(delta.Volume-(s.Volume-t.Volume))<.001 and delta.Volume>0
 deltas[n]=delta
 m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 th=[]
 for sign in (-1,1):
  probe=poly([p+r*32.3+a*y+Z*(sign*z) for y,z in ((13.5,11),(14.5,11),(14.5,12),(13.5,12))],r*3.3)
  v=coll(s,probe);assert abs(v-3.)<1e-5;th.append(round(v,5))
 for mm in (0,.5,1,2,4,6,10):assert coll(cap.translated(a*mm),s)<.001
 for mm in (0,.5,1,2,4,6,8,10,15,20,25,30):
  for suff in ('2Body','2CaseScrews'):assert coll(delta,d.getObject(tag+suff).Shape.translated(a*mm))<.001
 rows.append(dict(part=n,lip_mm=th,new_material_mm3=round(delta.Volume,5),brep_valid=True,tessellation_closed=True,cap_removal_samples=7,knee_case_slide_samples=12))
 print('verified',rows[-1],flush=True)
# All other solid features retained bytewise-equivalent exported shape geometry
# by construction; check every newly added volume versus all actual moving parts.
def link(o):
 name=o.Name
 if name.endswith('CoxaNoseCap') or 'CoxaCapM2x8' in name:return name[:2]+'_coxa'
 return getattr(o,'MotionLink','') or 'base'
objects=[o for o in d.Objects if o.TypeId=='Part::Feature']
poses=[]
for name,m in j['motions'].items():
 ts={'base':A.Placement()}
 for k,deg in zip(j['joints'],m['angles_deg']):
  p=V(*k['p']);rot=A.Rotation(V(*k['axis']),deg);ts[k['child']]=ts[k['parent']].multiply(A.Placement(p-rot.multVec(p),rot))
 def place(s,k):
  q=s.copy();q.Placement=ts[k].multiply(q.Placement);return q
 others={o.Name:place(o.Shape,link(o)) for o in objects}
 hits=[]
 for n,delta in deltas.items():
  q=place(delta,link(d.getObject(n)))
  for n2,sh in others.items():
   if n2==n:continue
   v=coll(q,sh)
   if v>.001:hits.append([n,n2,round(v,5)])
 assert not hits,(name,hits)
 poses.append(dict(pose=name,added_material_overlaps=hits))
 print('pose',name,'PASS',flush=True)
out=dict(source='Draft.FCStd',source_sha256=sha(path),prior_source_sha256=sha(ref/'Draft.FCStd'),status='CAD review only; Print_Draft and Print_Draft.zip NOT regenerated',parts=rows,poses=poses)
(H/'Draft_pending_verification.json').write_text(json.dumps(out,indent=2))
print('CAD ONLY PASS',flush=True)
