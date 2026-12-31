"""Direct four-point head-to-neck mount: preserve original lower column, replace wide clamp and reinforce original floor with four integral spokes.
Run on working Draft only after shell/fastener and foot stages.
"""
import FreeCAD as A,Part,Mesh,MeshPart,math,json,hashlib,sys,shutil,tempfile
import numpy as np
from pathlib import Path
V=A.Vector;Z=V(0,0,1);H=Path(__file__).resolve().parent;P=H/"Print_Draft"
path=H/"Draft.FCStd";prior=hashlib.sha256(path.read_bytes()).hexdigest()
br=json.loads((H/"Draft_build.json").read_text());models=json.loads((H/"Draft_mesh.json").read_text())
assert not br.get("neck_direct_mount")
sys.path.insert(0,str(H.parent/"Components"))
from load_component import _document, dimensions
d=A.openDocument(str(H/'Draft.FCStd'))
neck=d.getObject('FixedNeck').Shape;sheet=d.getObject('ODM_head_bot_sheet').Mesh
s=Part.Shape();s.makeShapeFromMesh(sheet.Topology,.001);s=Part.makeSolid(s.Shells[0]);assert s.isValid()
zf=neck.BoundBox.ZMax;zp=s.BoundBox.ZMin;zfl=zf-3.2;pt=zp+3.2
centers=[V(x,y,0) for x in (-16,16) for y in(-14.5,14.5)]
def valid(sh,n):
 f=sh.removeSplitter()
 if f.isValid() and len(f.Solids)==1:return f
 assert sh.isValid() and len(sh.Solids)==1,(n,sh.isValid(),len(sh.Solids),len(f.Solids))
 return sh
def cyl(ra,z,h,p):return Part.makeCylinder(ra,h,V(p.x,p.y,z))
def xyprism(coords,z,h):
 pts=[V(x,y,z) for x,y in coords];return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(Z*h)
def tapered(p,q,w1,w2,z,h):
 a=(q-p);a.normalize();b=V(-a.y,a.x,0)
 points=[p+b*w1/2,q+b*w2/2,q-b*w2/2,p-b*w1/2]
 return xyprism([(v.x,v.y) for v in points],z,h)
def hexcut(p,af,z,h):
 # aligns flats with library hex nut, vertex at 30°.
 r=af/math.sqrt(3);coords=[(p.x+r*math.cos(math.pi/6+i*math.pi/3),p.y+r*math.sin(math.pi/6+i*math.pi/3)) for i in range(6)]
 return xyprism(coords,z,h)
# Keep lower neck exact, remove existing broad clamp above zfl. Rounded ears
# connect to the existing neck's top tie and support all screws.
bottom=neck.common(Part.makeBox(150,60,zfl-160,V(-75,-30,160)))
flange=[]
for p in centers:
 sg=1 if p.x>0 else -1;sy=1 if p.y>0 else -1
 flange += [cyl(6,zfl-.1,3.3,p),tapered(V(sg*16,0,0),p,8.8,10,zfl-.1,3.3)]
for sg in (-1,1):
 flange.append(tapered(V(sg*7.5,0,0),V(sg*16,0,0),12,12,zfl-.1,3.3))
newneck=valid(bottom.fuse(flange),'neck ears')
for p in centers:newneck=valid(newneck.cut(cyl(1.65,zfl-.2,3.5,p)),'neck bore')
assert abs(newneck.BoundBox.ZMax-zf)<.01
# Preserve the original lower structure below the transition.
assert abs(neck.common(Part.makeBox(150,60,zfl-.2-160,V(-75,-30,160))).Volume-newneck.common(Part.makeBox(150,60,zfl-.2-160,V(-75,-30,160))).Volume)<.05
# Four radially tapered integral plate spokes, each with full nut bearing
# bed and open top capture hex. Continuity at the original ring.
arms=[];ribs=[]
for p in centers:
 radial=V(p.x,p.y,0);radial.normalize();r=p.Length
 q=radial*47.5
 arms += [cyl(6.3,zp,3.2,p),tapered(p,q,12.2,15,zp,3.2)]
 # tapered upper rib 3.4mm wide with smooth ramp ends, not full solid plate
 # spans from behind nut boss toward original annulus.
 b=V(-radial.y,radial.x,0)*1.7
 profile=[(r+6.4,pt-.12),(r+10,pt+2.2),(39,pt+2.2),(46.5,pt-.12)]
 vs=[radial*rr-b+V(0,0,z) for rr,z in profile]
 rib=Part.Face(Part.makePolygon(vs+[vs[0]])).extrude(b*2)
 ribs.append(rib)
 # 2.7 mm tall anti-rotation boss above the flat 3.2mm bed.
 arms.append(cyl(5.2,pt-.05,2.75,p))

newplate=valid(s.fuse(arms+ribs),'integrated plate')
for p in centers:
 newplate=valid(newplate.cut(cyl(1.65,zp-.1,3.4,p)).cut(hexcut(p,5.8,pt,3.0)),'plate bore hex')
assert newneck.isValid() and newplate.isValid()
# Inspect the final contact and paths, including preserved legacy base access.
def bb(a,b):return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ')
def coll(a,b):return a.common(b).Volume if bb(a.BoundBox,b.BoundBox) else 0.
def shellsolid(name):
 m=d.getObject(name).Mesh;q=Part.Shape();q.makeShapeFromMesh(m.Topology,.001);q=Part.makeSolid(q.Shells[0]);assert q.isValid(),name;return q
top=shellsolid('ODM_body_middle_top')
# The current head is a closed faceted mesh. Re-sewing its thousands of
# tiny antenna-patch facets into a new BRep need not be valid; test its actual
# closed mesh directly (surface section + ray parity per candidate solid).
head=d.getObject('ODM_head').Mesh
assert head.isSolid() and len(head.getSeparateComponents())==1
hv,hf=head.Topology
tri=np.array([list(v) for v in hv])[np.array(hf,dtype=int)]
ray=np.array([1.,.371,.517]);e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0]
hvec=np.cross(ray,e2);det=np.sum(e1*hvec,axis=1)
def inside_head(pt):
 mask=np.abs(det)>1e-10
 inv=np.zeros_like(det);inv[mask]=1/det[mask]
 q=np.array(list(pt))-tri[:,0];u=inv*np.sum(q*hvec,axis=1)
 cr=np.cross(q,e1);v=inv*np.sum(ray*cr,axis=1);t=inv*np.sum(e2*cr,axis=1)
 hits=np.sort(t[mask&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>1e-6)])
 return bool(len(hits) and (1+int(np.sum(np.diff(hits)>1e-6)))%2)
def head_clear(shape):
 if not bb(shape.BoundBox,head.BoundBox):return True
 m=MeshPart.meshFromShape(Shape=shape,LinearDeflection=.08,AngularDeflection=.16,Relative=False)
 if m.section(head):return False
 # No enclosing head material can lie wholly inside these small local probes.
 return all(not inside_head(q.Vertexes[0].Point) for q in shape.Solids if q.Vertexes)
added=newplate.cut(s)
assert head_clear(added) and head_clear(newneck) and coll(newneck,top)<.001
for name in ('ODM_left_eye','ODM_right_eye','ODM_bulb'):
 assert coll(added,shellsolid(name))<.001,name
contact=newneck.translated(V(0,0,zp-zf+.05)).common(newplate)
contact_area=contact.Volume/.05
assert contact_area>420 and len(contact.Solids)==4
frame=d.getObject('TrunkFrame').Shape
seat_z=zfl-.1
fastener_checks=[]
for p in centers:
 shaft=cyl(1.6,seat_z-.2,10.4,p)
 he=cyl(3.25,seat_z-3.2,3.2,p)
 driver=cyl(2.2,202,seat_z-3.2-202,p)
 insert=cyl(3.25,202,seat_z-202,p)
 assert coll(shaft,newneck)<.001 and coll(shaft,newplate)<.001
 assert all(coll(q,obj)<.001 for q in (he,driver,insert) for obj in (newneck,top,frame)),p
 ring=cyl(3.25,zf-.05,.05,p).cut(cyl(1.65,zf-.06,.07,p))
 assert coll(ring,newneck)/ring.Volume>.999
 ring2=cyl(3.25,zp,.05,p).cut(cyl(1.65,zp-.01,.07,p))
 assert coll(ring2,newplate)/ring2.Volume>.999
 fastener_checks.append(dict(x_mm=p.x,y_mm=p.y,shaft_clear=True,head_envelope_clear=True,driver_clear=True,seat_ring_fraction=1.0))
# Slender 2.5 mm Allen hex-key shaft (3 mm diameter envelope) for original
# four base screws. Original larger driver clearance is not increased.
base_access=[]
for x in (-9.5,9.5):
 for y in (-9.5,9.5):
  tool=Part.makeCylinder(1.5,60,V(x,y,175.81))
  vol=coll(tool,newneck);assert vol<.01,(x,y,vol)
  base_access.append(dict(x_mm=x,y_mm=y,overlap_mm3=round(vol,5)))
channel=Part.makeBox(12,8,33,V(-6,13,203))
assert all(coll(channel,q)<.001 for q in (newneck,newplate,top)) and head_clear(channel)
# Neck lowers into the already assembled body-top opening. Removing head floor
# downwards preserves clearance of the new material from the original shell.
neck_paths=[]
for mm in (0,5,10,20,30,40,55):
 val=coll(newneck.translated(V(0,0,mm)),top);assert val<.001,(mm,val);neck_paths.append(round(val,5))
plate_paths=[]
for mm in (0,1,3,5,10,20):
 clear=head_clear(added.translated(V(0,0,-mm)));assert clear,mm;plate_paths.append(0.0)
# Body top is not claimed to slide over the installed flange. Assembly order
# is top shell, neck lowered through opening, then head assembly.
print('GEOMETRY',round(newneck.Volume/1000,3),round(newplate.Volume/1000,3),'contact',round(contact_area,2),flush=True)
# Prepare export meshes before modifying the Draft.
nm=MeshPart.meshFromShape(Shape=newneck,LinearDeflection=.08,AngularDeflection=.16,Relative=False)
pm=MeshPart.meshFromShape(Shape=newplate,LinearDeflection=.08,AngularDeflection=.16,Relative=False)
assert all(m.isSolid() and len(m.getSeparateComponents())==1 for m in (nm,pm))
# Standard, actual library fastener visuals (four M3x10 hex socket + four nuts).
# A lightweight proxy includes the actual dimensions and is hidden in the GUI.
def load(ident):
 doc,opened=_document(ident)
 try:return ({o.Name:o.Shape.copy() for o in doc.Objects if o.TypeId=='Part::Feature'},{o.Name:o.Mesh.copy() for o in doc.Objects if o.TypeId=='Mesh::Feature'})
 finally:
  if opened:A.closeDocument(doc.Name)
screw_parts,screw_mesh=load('Screw_M3x10_Socket')
nut_parts,nut_mesh=load('Nut_M3_Hex')
def place(q,t):
 r=q.copy();r.Placement=t.multiply(r.Placement);return r
def prop(o,n,v):
 if not hasattr(o,n):o.addProperty('App::PropertyString',n,'Design')
 setattr(o,n,v)
def feature(name,shape,group,role,hidden=False):
 o=d.addObject('Part::Feature',name);o.Shape=shape;group.addObject(o)
 for n,v in [('MechanicalRole',role),('MotionLink','Torso'),('RGB','.68,.70,.74')]:prop(o,n,v)
 if hidden:prop(o,'VisualHidden','true')
 return o
def meshfeature(name,m,group):
 o=d.addObject('Mesh::Feature',name);o.Mesh=m;group.addObject(o)
 for n,v in [('MechanicalRole','visual_fastener'),('MotionLink','Torso'),('RGB','.68,.70,.74')]:prop(o,n,v)
 return o
def addmodel(o,m=None):
 if m is None:vv,ff=o.Shape.tessellate(.08)
 else:vv,ff=m.Topology
 models.append(dict(name=o.Name,role='fastener_visual',label=o.Label,color=[.68,.70,.74],v=[list(v) for v in vv],f=[list(f) for f in ff]))
# Validate actual standard fasteners and cap/shaft clearance. Thread mating is
# expected; nut collision proxy uses Ø3.16 clear bore, not thread engagement.
specs=[]
for i,p in enumerate(centers,1):
 t=A.Placement(V(p.x,p.y,seat_z),A.Rotation(Z,-Z))
 tn=A.Placement(V(p.x,p.y,pt),A.Rotation())
 env=place(screw_parts['CollisionEnvelope'],t)
 headshape=place(screw_parts['SocketHead'],t);thread=place(screw_mesh['HelicalThread'],t)
 nutproxy=place(nut_parts['CollisionEnvelope'],tn).cut(cyl(1.58,pt-.1,2.6,p))
 nutproxy=valid(nutproxy,'nut proxy')
 nutdetail=place(nut_mesh['DetailedHexNut'],tn)
 assert all(coll(env,j)<.005 for j in (newneck,newplate,top)) and head_clear(env)
 assert all(coll(nutproxy,j)<.005 for j in (newneck,newplate,top)) and head_clear(nutproxy)
 assert coll(env,nutproxy)<.005
 assert thread.isSolid() and nutdetail.isSolid()
 specs.append((i,p,t,tn,env,headshape,thread,nutproxy,nutdetail))
print('HARDWARE FIT',len(specs),flush=True)
# Only now update actual objects and exports.
removed=['HeadClampUpper','HeadClampSpacer1','HeadClampSpacer2']
removed_rows=[p for p in br['parts'] if p['file'] in {n+'.stl' for n in removed}]
assert len(removed_rows)==3
before_vol=sum(r['volume_cm3'] for r in br['parts'] if r['file'] in {n+'.stl' for n in removed+['FixedNeck','ODM_head_bot_sheet']})
for name in removed:d.removeObject(name)
models=[m for m in models if m['name'] not in removed]
br['parts']=[r for r in br['parts'] if r not in removed_rows]
neckobj=d.getObject('FixedNeck');neckobj.Shape=newneck
plateobj=d.getObject('ODM_head_bot_sheet');plateobj.Mesh=pm
prop(neckobj,'DirectMount','Four M3 through holes, X 32 x Y 29; original lower mount preserved')
g=d.getObject('DetailedFasteners');assert g is not None
proxygroup=d.addObject('App::DocumentObjectGroup','NeckMountHardware');proxygroup.Label='M3 direct head mount - hidden collision proxies'
visuals=[];hidden=[]
for i,p,t,tn,env,hshape,thread,nutproxy,nutdetail in specs:
 prefix='NeckMount'+str(i)
 so=feature(prefix+'Bolt',env,proxygroup,'hardware',True)
 no=feature(prefix+'Nut',nutproxy,proxygroup,'hardware',True)
 h=feature(so.Name+'_Visual',hshape,g,'reference');h.Label='M3 x 10 socket cap screw (reference)'
 th=meshfeature(so.Name+'_Thread',thread,g);th.Label='M3 x 10 helical thread'
 nut=meshfeature(no.Name+'_Visual',nutdetail,g);nut.Label='M3 hex nut (reference)'
 for o,ident,src in ((h,'Screw_M3x10_Socket',so.Name),(th,'Screw_M3x10_Socket',so.Name),(nut,'Nut_M3_Hex',no.Name)):
  prop(o,'ComponentID',ident);prop(o,'SourceProxy',src)
 addmodel(h);addmodel(th,thread);addmodel(nut,nutdetail)
 visuals.extend([dict(proxy=so.Name,component_id='Screw_M3x10_Socket',head=h.Name,thread=True,seat_mm=list(t.Base),axis=[0,0,-1]),dict(proxy=no.Name,component_id='Nut_M3_Hex',head=nut.Name,thread=True,seat_mm=list(tn.Base),axis=[0,0,1])])
 hidden.extend([so.Name,no.Name])
# Print-only outputs, spare clamp files preserved in temp backup instead of
# any new numbered version. Do not export fasteners as STL.
backup=Path(tempfile.mkdtemp(prefix='duck-old-neck-clamps-'))
for row in removed_rows:shutil.move(str(P/row['file']),str(backup/row['file']))
new_vol=0.
for name,m in [('FixedNeck',nm),('ODM_head_bot_sheet',pm)]:
 vv,ff=m.Topology;next(q for q in models if q['name']==name).update(v=[list(v) for v in vv],f=[list(f) for f in ff])
 cm=m.copy();b=cm.BoundBox;cm.translate(-b.XMin,-b.YMin,-b.ZMin)
 f=P/(name+'.stl');cm.write(str(f));assert Mesh.Mesh(str(f)).isSolid()
 row=next(q for q in br['parts'] if q['file']==f.name)
 volume=round(cm.Volume/1000,3);new_vol+=volume
 row.update(size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=volume,closed=True)
report=dict(prior_cad_sha256=prior,removed_objects=removed,removed_print_parts=[r['file'] for r in removed_rows],modified_print_parts=['FixedNeck.stl','ODM_head_bot_sheet.stl'],mount_width_mm=44,mount_depth_mm=41,flange_thickness_mm=3.3,plate_bed_thickness_mm=3.2,bolt_pattern_mm=[32,29],bolt_through_mm=3.3,nut_pocket_af_mm=5.8,nut_pocket_depth_mm=2.7,cable_proxy_clear_mm=[12,8],bearing_area_mm2=round(contact_area,2),assembly_order='Install top shell; lower neck through opening; fasten base; fit M3 nuts into head plate top pockets and lower head assembly; bolt from below. Remove neck first before lifting top shell.',fastener_checks=fastener_checks,base_access_3mm_probe=base_access,neck_insertion_samples_mm=[0,5,10,20,30,40,55],neck_insertion_overlaps_mm3=neck_paths,added_head_plate_removal_samples_mm=[0,1,3,5,10,20],added_head_plate_removal_clear=[x==0 for x in plate_paths],head_clearance_method='actual closed head mesh section plus inside/outside ray parity, not a new sewn BRep',hidden_proxies=hidden,visuals=visuals,old_print_group_cm3=round(before_vol,3),new_print_group_cm3=round(new_vol,3),net_removed_cm3=round(before_vol-new_vol,3),note='Nominal M3x10 socket cap reference, 3.3+3.2+2.4mm stack; verify screw and nut actual lengths, driver grip, cable/connector and load.')
br['neck_direct_mount']=report;br['volume_cm3']=round(sum(p['volume_cm3'] for p in br['parts']),3)
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',report['net_removed_cm3'],'cm3 removed',br['volume_cm3'],'total',flush=True)
