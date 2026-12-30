"""Iterating draft from archived V3 geometry. FreeCAD Python 1.1.
Run from any directory via the FreeCAD Python runtime.
Never writes to original V3 model, STL or reference meshes.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, Import, json, math
H=Path(__file__).resolve().parent
V=A.Vector; X=V(1,0,0); Y=V(0,1,0); Z=V(0,0,1)
d=A.openDocument(str(H/'OpenDuck_RS306_10DOF_V3.FCStd'))
d.Label='RS306 10DOF - working Draft'
js=json.loads((H/'validation.json').read_text())['joints']
P=H/'Print_Draft'; P.mkdir(exist_ok=True); (P/'FitTests').mkdir(exist_ok=True)
def box(x,y,z,w,dd,h):return Part.makeBox(w,dd,h,V(x,y,z))
def cyl(d,h,p,a):return Part.makeCylinder(d/2,h,p,a)
def transform(s,t):
 s=s.copy();s.Placement=t.multiply(s.Placement);return s
def bound_overlap(a,b):
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-5 for k in 'XYZ')
def common(a,b):return a.common(b) if bound_overlap(a.BoundBox,b.BoundBox) else Part.Shape()
def volume(s):return s.Volume if not s.isNull() else 0
def valid(s,name):
 s=s.removeSplitter()
 assert s.isValid() and len(s.Solids)==1,(name,len(s.Solids),s.isValid())
 return s
def bcut(bb,m=.8):
 return box(bb.XMin-m,bb.YMin-m,bb.ZMin-m,bb.XLength+2*m,bb.YLength+2*m,bb.ZLength+2*m)
def prop(o,n,v):
 if not hasattr(o,n):o.addProperty('App::PropertyString',n,'Design')
 setattr(o,n,v)
def newpart(g,name,s,link,color='0.18,0.22,0.26'):
 o=d.addObject('Part::Feature',name);o.Label=name;o.Shape=valid(s,name);g.addObject(o)
 prop(o,'MechanicalRole','structure');prop(o,'MotionLink',link);prop(o,'RGB',color)
 return o
def pose(s,side,index,a):
 j=js[side][index-1];s=s.copy();s.rotate(V(*j['center_mm']),V(*j['axis']),a);return s
def local_mount(side,k):
 sg=1 if side=='L' else -1
 j=js[side][k-1]; a=V(*j['axis']); n=V(*( [(0,-1,0),(-sg,0,0),(0,0,-1),(0,0,-1),(0,0,-1)][k-1]))
 return A.Placement(V(*j['center_mm']),A.Rotation(a,n.cross(a),n,'ZXY'))
def ensure_cut(s,c,name):
 if volume(common(s,c))>1e-6:return valid(s.cut(c),name)
 return s
# Side cap follows original cradle. Old strap slots remain only in fixed sidewalls.
# All material for screws is printed; nothing penetrates case.
g=d.addObject('App::DocumentObjectGroup','DraftServoCaps');g.Label='Draft / 10 removable servo clamp plates'
mounts=[]; coupon=None
for side in 'LR':
 sg=1 if side=='L' else -1
 names=['TrunkFrame',side+'YawRoll',side+'RollPitch',side+'Thigh',side+'Shin']
 for k,name in enumerate(names,1):
  parent=d.getObject(name); t=local_mount(side,k); s=parent.Shape.copy()
  # Remove the side wall within existing footprint, preserving the solid tail floor.
  f=sg; y0=10.2 if f>0 else -13.25
  opening=box(-15.81,y0,-27.24,31.62,3.05,13.26)
  s=valid(s.cut(transform(opening,t)),name+' open cradle')
  # A slightly recessed side lid with 0.2 mm assembly gap at its mounting face.
  cap=box(-15.78,10.4 if f>0 else -13.1,-27.20,31.56,2.70,13.16)
  cap=cap.cut(box(-13.0,10.35 if f>0 else -13.15,-27.25,26,0.05,13.35))
  # Two round screw-support bosses at the ends. The inner flat is kept outside
  # the 26 mm case pocket. M2 pilot Ø1.65 into printed wall, M2 clearance Ø2.2 lid.
  for x in (-14.4,14.4):
   z=-20.5; a=Y*f
   boss=cyl(5.2,5.6,V(x,f*4.6,z),a)
   # Keep 0.5 mm nominal clearance from the servo's maximum thickness.
   boss=boss.cut(box(-13,-10.3,-30,26,20.6,18))
   capboss=cyl(5.2,2.7,V(x,f*10.4,z),a)
   s=valid(s.fuse(transform(boss,t)),name+' boss')
   cap=valid(cap.fuse(capboss),name+' cap boss')
   pilot=cyl(1.65,5.8,V(x,f*10.25,z),-a)
   s=ensure_cut(s,transform(pilot,t),name+' pilot')
   cap=valid(cap.cut(cyl(2.2,3.05,V(x,f*10.25,z),a)),name+' cap through')
  # The cap face remains 0.6 mm from the nominal 19.6 mm case;
  # use a thin compliant shim after measuring the actual servo, not force-fit.
  parent.Shape=s
  cap_o=newpart(g,side+str(k)+'ServoCap',transform(cap,t),parent.MotionLink)
  mounts.append(dict(servo=side+str(k),parent=name,cap=cap_o.Name,cap_side=f,nominal_gap_mm=.6,screw='2x M2 x 8, verify length',pilot_mm=1.65))
  if coupon is None:
   # Extract exact socket interface around one servo from the actual final parent.
   local=transform(s,t.inverse());coupon=local.common(box(-18,-13.3,-30,36,26.6,16))
   coupon=valid(coupon,'fit coupon')
   testcap=cap
  print('CAP',side,k,flush=True)
# Remove conflict material from the ankle side wall, using relative-motion
# intersections in foot coordinates; leave horn flange and sole untouched.
foot_report=[]
for side in 'LR':
 foot=d.getObject(side+'Foot'); shin=d.getObject(side+'Shin')
 s=foot.Shape.copy(); before=s.Volume
 for ang in range(-40,41,5):
  c=common(s,pose(shin.Shape,side,5,-ang))
  if volume(c)>.005:
   s=ensure_cut(s,bcut(c.BoundBox,1.0),foot.Name+' ankle clearance')
 foot.Shape=s;foot_report.append(dict(part=foot.Name,removed_cm3=round((before-s.Volume)/1000,3)))
# Trim the old removable thigh cosmetic cover around actual collisions,
# including newly added caps, via small local clearance cuts. If the cover
# splits or loses attachment, deliberately omit it from mechanical draft.
cover_report=[]
for side in 'LR':
 o=d.getObject(side+'ThighCover'); s=o.Shape.copy(); before=s.Volume
 candidates=[q for q in d.Objects if q.TypeId=='Part::Feature' and hasattr(q,'MotionLink') and q.MotionLink.startswith(side) and q.MotionLink!=side+'3']
 trouble=False
 for q in candidates:
  k=int(q.MotionLink[1:])
  if k not in (2,4,5):continue
  for ang in range(-65,66,5):
   p=pose(q.Shape,side,3,-ang) if k==2 else pose(q.Shape,side,4,ang)
   c=common(s,p)
   if volume(c)<.005:continue
   cut=s.cut(bcut(c.BoundBox,1.0)).removeSplitter()
   if not cut.Solids or not cut.isValid():trouble=True;break
   if len(cut.Solids)>1:trouble=True;break
   s=cut
  if trouble:break
 if trouble or s.Volume<.5*before:
  cover_report.append(dict(part=o.Name,status='omitted - conflict or disconnected after clearance relief'));d.removeObject(o.Name)
 else:
  # Check retained clip has a substantial geometry intersection with original clip area.
  sg=1 if side=='L' else -1
  clip=common(s,box(min(sg*92,sg*108),6,96,16,12,8.5))
  if volume(clip)<50:
   cover_report.append(dict(part=o.Name,status='omitted - clip lost'));d.removeObject(o.Name)
  else:
   o.Shape=s;cover_report.append(dict(part=o.Name,status='trimmed',removed_cm3=round((before-s.Volume)/1000,3)))
 print('COVER',cover_report[-1],flush=True)
# Lower shell opening: use exact mesh sections of yawed mechanics. Convert
# triangulated shell into a valid solid and trim local crossing envelopes.
def solid(m):
 s=Part.Shape();s.makeShapeFromMesh(m.Topology,.035)
 assert len(s.Shells)==1
 return valid(Part.makeSolid(s.Shells[0]),'shell solid')
def mesh(s):return MeshPart.meshFromShape(Shape=s,LinearDeflection=.15,AngularDeflection=.24,Relative=False)
shell=d.getObject('ODM_body_middle_bottom')
# Use placed mesh vertices; Topology already incorporates placement.
ss=solid(shell.Mesh); before=ss.Volume
shell_boxes=[]
for side in 'LR':
 parts=[o for o in d.Objects if o.TypeId=='Part::Feature' and hasattr(o,'MotionLink') and o.MotionLink.startswith(side)]
 for ang in range(-45,46,5):
  for o in parts:
   q=pose(o.Shape,side,1,ang)
   if not bound_overlap(q.BoundBox,ss.BoundBox):continue
   c=common(ss,q)
   if volume(c)>.01:
    b=c.BoundBox; cut=bcut(b,1.2)
    ns=ss.cut(cut).removeSplitter()
    if ns.isValid() and len(ns.Solids)==1:
     ss=ns;shell_boxes.append(dict(side=side,angle=ang,part=o.Name))
    else:print('SHELL cut skipped',side,ang,o.Name,flush=True)
shell.Mesh=mesh(ss)
print('SHELL',len(shell_boxes),round((before-ss.Volume)/1000,3),flush=True)
# CAD and physical-source draft export, with print meshes translated to origin.
d.recompute()
reports=[]
def export(s,path):
 m=mesh(s) if not isinstance(s,Mesh.Mesh) else s.copy()
 b=m.BoundBox;m.translate(-b.XMin,-b.YMin,-b.ZMin)
 assert m.isSolid(),str(path)
 m.write(str(path));return dict(file=str(path.relative_to(P)),size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(abs(m.Volume)/1000,3),closed=True)
parts=[o for o in d.Objects if o.TypeId=='Part::Feature']
shells=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
for o in parts:
 if o.MechanicalRole in ('structure','cosmetic','pad'):reports.append(export(o.Shape,P/(o.Name+'.stl')))
for o in shells:reports.append(export(o.Mesh,P/(o.Name+'.stl')))
export(coupon,P/'FitTests'/'01_ServoCradle.stl');export(testcap,P/'FitTests'/'02_ServoCap.stl')
# reuse V3 exact horn interface coupon and pattern coupon
import shutil
for f in ('02_HornFace.stl','03_Body_16mmPattern.stl'):
 shutil.copy2(H/'FitTests'/f,P/'FitTests'/('03_HornFace.stl' if f.startswith('02') else '04_Body_16mmPattern.stl'))
d.saveAs(str(H/'Draft.FCStd'))
Import.export([o for o in parts if o.MechanicalRole!='reference'],str(H/'Draft_Core.step'))
models=[]
for o in parts+shells:
 if o.TypeId=='Part::Feature':vs,fs=o.Shape.tessellate(.28);role=o.MechanicalRole
 else:vs,fs=o.Mesh.Topology;role='shell'
 models.append(dict(name=o.Name,role=role,label=o.Name,color=list(map(float,o.RGB.split(','))),v=[list(v) for v in vs],f=[list(f) for f in fs]))
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
(H/'Draft_build.json').write_text(json.dumps(dict(parts=reports,mounts=mounts,foot=foot_report,cover=cover_report,shell_reliefs=shell_boxes,shell_removed_cm3=round((before-ss.Volume)/1000,3),volume_cm3=round(sum(o['volume_cm3'] for o in reports),3)),indent=2))
print('DONE',len(reports),flush=True)
