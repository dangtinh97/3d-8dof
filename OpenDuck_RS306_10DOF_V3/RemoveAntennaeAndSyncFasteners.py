"""Remove the passive antenna system and integrate standard visual fasteners.
No printed geometry except head patch changes. The actual screws have not
been measured. Keep the collision proxies separate and hidden in normal GUI.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, Import, math, json, hashlib, sys, shutil, tempfile
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector;Z=V(0,0,1)
sys.path.insert(0,str(H.parent/'Components'))
from load_component import read_shapes, dimensions, _document
path=H/'Draft.FCStd'; before=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path));br=json.loads((H/'Draft_build.json').read_text());models=json.loads((H/'Draft_mesh.json').read_text())
assert not br.get('antenna_fastener_update')
plans=json.loads((H/'ShellLighteningPlan.json').read_text())['ODM_head']
head=d.getObject('ODM_head')
s=Part.Shape();s.makeShapeFromMesh(head.Mesh.Topology,.001);s=Part.makeSolid(s.Shells[0]);assert s.isValid() and len(s.Solids)==1
patches=[]
for sg in (-1,1):
 q=next(q for q in plans if q['axis']==0 and q['sign']==sg and q['bounds'][0]>-45)
 a,b,c=q['outer'];normal=math.sqrt(1+a*a+b*b)
 # Fit the exact side plane around the unused holder slot. Face is 8 um
 # inward from exterior to avoid proud material; ~2.06 mm normal skin.
 pts=[V(sg*(a*y+b*z+c+.008),y,z) for y,z in [(51.,236.),(64.,236.),(64.,249.),(51.,249.)]]
 p=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(sg*(2.08*normal-.016),0,0))
 patches.append(p)
ns=s.fuse(tuple(patches),.0001)
assert ns.isValid() and len(ns.Solids)==1 and 200<ns.Volume-s.Volume<600
res=MeshPart.meshFromShape(Shape=ns,LinearDeflection=.08,AngularDeflection=.16,Relative=False)
assert res.isSolid() and len(res.getSeparateComponents())==1
head.Mesh=res
vs,fs=res.Topology
next(m for m in models if m['name']=='ODM_head').update(v=[list(v) for v in vs],f=[list(f) for f in fs])
em=res.copy();b=em.BoundBox;em.translate(-b.XMin,-b.YMin,-b.ZMin)
new_head_volume=round(em.Volume/1000,3)
old_head_row=next(p for p in br['parts'] if p['file']=='ODM_head.stl');old_head_volume=old_head_row['volume_cm3']
old_head_row.update(volume_cm3=new_head_volume,size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)])
removed=['LPassiveAntenna','RPassiveAntenna','ODM_left_antenna_holder','ODM_right_antenna_holder']
for name in removed:
 assert d.getObject(name) is not None
 d.removeObject(name)
if d.getObject('PassiveAntennae'):d.removeObject('PassiveAntennae')
models=[m for m in models if m['name'] not in removed]
old_holders=[p for p in br['parts'] if p['file'] in {n+'.stl' for n in removed}]
assert len(old_holders)==2
br['parts']=[p for p in br['parts'] if p not in old_holders]
print('ANTENNA removed; patch added',ns.Volume-s.Volume,'mm3',flush=True)
# Snapshot of library shapes/meshes: avoids fragile external file dependencies.
# Part heads and visual thread meshes come from the same component file.
cache={}
def standard(ident):
 if ident not in cache:
  c=dimensions(ident);doc,opened=_document(ident)
  parts={o.Name:o.Shape.copy() for o in doc.Objects if o.TypeId=='Part::Feature'}
  meshes={o.Name:o.Mesh.copy() for o in doc.Objects if o.TypeId=='Mesh::Feature'}
  cache[ident]=parts,meshes,c
  if opened:A.closeDocument(doc.Name)
 return cache[ident]
def prop(o,n,v):
 if not hasattr(o,n):o.addProperty('App::PropertyString',n,'Design')
 setattr(o,n,v)
def place(s,t):
 q=s.copy();q.Placement=t.multiply(q.Placement);return q
def meshplace(m,t):
 q=m.copy();q.Placement=t.multiply(q.Placement);return q
g=d.addObject('App::DocumentObjectGroup','DetailedFasteners');g.Label='Standard fastener visuals / ốc vít tham chiếu'
visual=[];hidden=[]
def hide_proxy(o):
 hidden.append(o.Name);prop(o,'VisualHidden','true')
def add_head(o,ident,t,with_thread):
 parts,meshes,c=standard(ident)
 # BRep exactly as library; includes actual rounded rim and hex socket.
 sh=place(parts['SocketHead'],t)
 assert sh.isValid()
 h=d.addObject('Part::Feature',o.Name+'_Visual');h.Label=o.Label+' • '+c['label']+' (reference)'
 h.Shape=sh;g.addObject(h)
 for n,v in [('MechanicalRole','reference'),('MotionLink',o.MotionLink),('RGB','.68,.70,.74'),('ComponentID',ident),('SourceProxy',o.Name)]:prop(h,n,v)
 vv,ff=sh.tessellate(.045)
 models.append(dict(name=h.Name,role='fastener_visual',label=h.Label,color=[.68,.70,.74],v=[list(v) for v in vv],f=[list(f) for f in ff]))
 if with_thread:
  mm=meshplace(meshes['HelicalThread'],t)
  # User-visible thread is a cosmetic standard-model surface; not a printed part.
  th=d.addObject('Mesh::Feature',o.Name+'_Thread');th.Label=c['label']+' • helical thread';th.Mesh=mm;g.addObject(th)
  for n,v in [('MechanicalRole','visual_fastener'),('MotionLink',o.MotionLink),('RGB','.68,.70,.74'),('ComponentID',ident),('SourceProxy',o.Name)]:prop(th,n,v)
  assert mm.isSolid()
  v,f=mm.Topology;models.append(dict(name=th.Name,role='fastener_visual',label=th.Label,color=[.68,.70,.74],v=[list(p) for p in v],f=[list(q) for q in f]))
 visual.append(dict(proxy=o.Name,component_id=ident,head=h.Name,thread=bool(with_thread),seat_mm=list(t.Base),axis=list(t.Rotation.multVec(Z))))
 hide_proxy(o)
 return sh
# Check candidate shank against servo/electronics (intended tapped pilot is
# excluded; actual screw length still needs physical confirmation).
core=[p for p in d.Objects if p.TypeId=='Part::Feature' and hasattr(p,'MechanicalRole')]
def bb(a,b):return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-5 for k in 'XYZ')
def coll(a,b):return a.common(b).Volume if bb(a.BoundBox,b.BoundBox) else 0
shank_checks=[]
for o in core:
 n=o.Name
 if 'CapScrewHead' in n or 'HornScrewHead' in n:
  cyl=next(f.Surface for f in o.Shape.Faces if isinstance(f.Surface,Part.Cylinder))
  seat,axis=cyl.Center,cyl.Axis; t=A.Placement(seat,A.Rotation(Z,axis))
  if 'CapScrewHead' in n:
   ident='Screw_M2x8_Socket'
   # The previous proxy was only 1.8 high; check a true 2.2 clearance height.
   o.Shape=Part.makeCylinder(2.1,2.2,seat,axis)
   shank=Part.makeCylinder(1,8,seat,-axis)
   hits=[p.Name for p in core if p.MechanicalRole in ('servo','electronics') and coll(shank,p.Shape)>.01]
   shank_checks.append(dict(fastener=n,unconfirmed_nominal_length_mm=8,servo_or_electronics_overlap=hits))
   add_head(o,ident,t,True)
  else:
   # Only the socket cap (length-independent) is displayed; vendor length
   # of horn screws is not known. Keep the 6.5 x 3.2 original clearance proxy.
   add_head(o,'Screw_M3x6_Socket',t,False)
 elif 'AnkleGuideBolt' in n:
  cyl=next(f.Surface for f in o.Shape.Faces if isinstance(f.Surface,Part.Cylinder) and abs(f.Surface.Radius-1.5)<.001)
  seat=cyl.Center;axis=-Z;t=A.Placement(seat,A.Rotation(Z,axis))
  # ISO 4762 nominal head fits the 6.5 opening, its bottom nominally z=0.
  # Do not claim a real recess until head height is measured.
  o.Shape=Part.makeCylinder(2.75,3,seat,axis).fuse(Part.makeCylinder(1.5,10,seat,-axis)).removeSplitter()
  add_head(o,'Screw_M3x10_Socket',t,True)
 elif 'AnkleGuideNut' in n:
  cyl=next(f.Surface for f in o.Shape.Faces if isinstance(f.Surface,Part.Cylinder))
  seat=V(cyl.Center.x,cyl.Center.y,o.Shape.BoundBox.ZMin)
  t=A.Placement(seat,A.Rotation())
  parts,meshes,c=standard('Nut_M3_Hex');mm=meshplace(meshes['DetailedHexNut'],t)
  v,f=mm.Topology
  no=d.addObject('Mesh::Feature',n+'_Visual');no.Label='M3 hex nut (standard reference)';no.Mesh=mm;g.addObject(no)
  for k,val in [('MechanicalRole','visual_fastener'),('MotionLink',o.MotionLink),('RGB','.68,.70,.74'),('ComponentID','Nut_M3_Hex'),('SourceProxy',n)]:prop(no,k,val)
  assert mm.isSolid()
  models.append(dict(name=no.Name,role='fastener_visual',label=no.Label,color=[.68,.70,.74],v=[list(p) for p in v],f=[list(q) for q in f]))
  visual.append(dict(proxy=n,component_id='Nut_M3_Hex',head=no.Name,thread=True,seat_mm=list(seat),axis=[0,0,1]))
  hide_proxy(o)
assert len(visual)==68 and len(hidden)==68 and len(shank_checks)==20
# Do not show the legacy block/cylinder proxies in the external 3D preview.
models=[m for m in models if m['name'] not in hidden]
# Export only actual printed head; holders are moved out of the print folder
# into the existing temporary backup when applying this revision.
backup=Path(tempfile.mkdtemp(prefix='duck-antenna-removals-'))
for r in old_holders:
 p=P/r['file'];assert p.is_file()
 shutil.move(str(p),str(backup/('removed_'+p.name)))
em.write(str(P/'ODM_head.stl'));assert Mesh.Mesh(str(P/'ODM_head.stl')).isSolid()
br['volume_cm3']=round(sum(p['volume_cm3'] for p in br['parts']),3)
br['antenna_fastener_update']=dict(prior_cad_sha256=before,removed_objects=removed,removed_print_parts=[r['file'] for r in old_holders],head_before_cm3=old_head_volume,head_after_cm3=new_head_volume,patch_added_cm3=round((ns.Volume-s.Volume)/1000,3),hidden_proxies=hidden,visuals=visual,cap_shank_checks=shank_checks,cap_head_proxy_mm=[4.2,2.2],ankle_head_nominal_mm=[5.5,3.0],notes='Nominal library visual references, not measured hardware. Horn head only; shank length unknown. M2 screw engagement is provisional; ankle socket head bottom nominally flush with sole.')
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',len(visual),len(d.Objects),'objects','volume',br['volume_cm3'],'shank checks',shank_checks,flush=True)
