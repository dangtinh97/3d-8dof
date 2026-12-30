"""Flatten the ten horn screw interfaces; taper the hip link.
Use only the working draft. Bolt dimensions are clearance envelopes, not vendor hardware.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, Import, json, math
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector
d=A.openDocument(str(H/'Draft.FCStd'));br=json.loads((H/'Draft_build.json').read_text());j=json.loads((H/'validation.json').read_text())['joints']
assert not br.get('horn_seat_refinement')
def coll(a,b):
 ab=a.BoundBox;bb=b.BoundBox
 if not all(min(getattr(ab,k+'Max'),getattr(bb,k+'Max'))-max(getattr(ab,k+'Min'),getattr(bb,k+'Min'))>1e-5 for k in 'XYZ'):return 0.
 return a.common(b).Volume
def poly(points,v):return Part.Face(Part.makePolygon(points+[points[0]])).extrude(v)
def single(s,n):
 s=s.removeSplitter();assert s.isValid() and len(s.Solids)==1,(n,s.isValid(),len(s.Solids));return s
def locate(side,k):
 sg=1 if side=='L' else -1;q=j[side][k-1]
 p=V(*q['center_mm']);a=V(*q['axis']);n=V(*[(0,-1,0),(-sg,0,0),(0,0,-1),(0,0,-1),(0,0,-1)][k-1])
 return p,a,n,a.cross(n)
core=[o for o in d.Objects if o.TypeId=='Part::Feature' and o.MechanicalRole not in ('reference','cosmetic')]
changed=set();report=[];head_specs=[]
for side in 'LR':
 sg=1 if side=='L' else -1
 for k,name in enumerate(['YawRoll','RollPitch','Thigh','Shin','Foot'],1):
  o=d.getObject(side+name);base=o.Shape;p,a,n,u=locate(side,k)
  sections=[]
  if k==2:
   # Rear face of disk y=32. Taper to the original beam y=33 over 6 mm.
   # Local widening of the neck, not thickening into the servo swept area.
   trim=poly([V(sg*(32+x),y,90) for x,y in [(-15,32),(12.5,32),(18.5,33),(18.5,34.5),(-15,34.5)]],V(0,0,65))
   faced=single(base.cut(trim),o.Name+' planar face')
   extra=poly([V(sg*(32+x),28.4,120+z) for x,z in [(8,-8),(13,-6.8),(16,-5.8),(19,-4.5),(19,4.5),(16,5.8),(13,6.8),(8,8)]],V(0,4.6,0))
   extra=extra.cut(trim).cut(Part.makeCylinder(12.49,5.5,p+a*14.5,a))
   add=faced.fuse(extra).cut(faced)
   fixed=[f for f in core if f.MotionLink in (side+'1','Torso')]
   for ang in range(-25,26,5):
    for f in fixed:
     q=f.Shape.copy();q.rotate(p,a,-ang)
     if coll(q,add)>.0001:
      b=add.common(q).BoundBox;e=.45
      add=add.cut(Part.makeBox(b.XLength+2*e,b.YLength+2*e,b.ZLength+2*e,V(b.XMin-e,b.YMin-e,b.ZMin-e))).removeSplitter()
   new=single(faced.fuse(add),o.Name)
   def sec(s,x):return coll(s,Part.makeBox(.1,30,30,V(sg*(32+x)-(.1 if sg<0 else 0),15,105)))/.1
   for x in (11,12,13,14,15,16,17,18,19,20,22,24,26,28,32):
    prev=sec(base,x);now=sec(new,x);assert now>=prev-.01,(o.Name,x,prev,now)
    sections.append(dict(distance_mm=x,old_mm2=round(prev,2),new_mm2=round(now,2)))
  elif k==1:
   # Circular flat seat and a sloped relief blend into the neighboring cradle.
   new=single(base.cut(Part.makeCone(12.5,16,1.2,p+a*20,a)),o.Name)
  elif k in (3,4):
   # Both lower links have a rib end 0.9 mm proud of the screw face.
   b=base.BoundBox
   tool=Part.makeBox(5,b.YLength+2,b.ZLength+2,V(p.x+20 if sg>0 else p.x-25,b.YMin-1,b.ZMin-1))
   new=single(base.cut(tool),o.Name)
  else:new=base
  seats=[]
  for i,l in [(1,1),(1,-1),(-1,1),(-1,-1),(0,0)]:
   center=p+(n*i+u*l)*13.4/(2*math.sqrt(2));loc=center+a*20
   r=3.25 if i else 4.4
   ring=Part.makeCylinder(r,1,loc-a,a).cut(Part.makeCylinder(1.66 if i else 3.01,1,loc-a,a))
   hood=Part.makeCylinder(r,3.2,loc,a)
   before=coll(hood,base);after=coll(hood,new);seat=coll(ring,new)/ring.Volume
   assert after<.005 and seat>.999,(o.Name,i,l,after,seat)
   if i:head_specs.append((side,k,o.Name,center+a*20,a))
   seats.append(dict(i=i,j=l,head_radius_mm=r,old_obstruction_mm3=round(before,3),new_obstruction_mm3=round(after,5),annular_support=round(seat,5)))
  if abs(new.Volume-base.Volume)>.001:
   o.Shape=new;changed.add(o.Name)
   if not hasattr(o,'HornSeat'):o.addProperty('App::PropertyString','HornSeat','Design')
   o.HornSeat='Flat drive face; Ø3.3 x4, head envelope Ø6.5; pocket unchanged'
  report.append(dict(part=o.Name,volume_delta_mm3=round(new.Volume-base.Volume,3),seats=seats,sections=sections))
  print(o.Name,'flat seats',seats,'delta',round(new.Volume-base.Volume,2),flush=True)
# Check real installation space for head envelopes, without the cosmetic covers.
# Select one common height only if it passes all 19 baseline sampled poses.
# Existing kinematics exactly as CheckDraft.
ns={'__file__':str(H/'CheckDraft.py')}
txt=(H/'CheckDraft.py').read_text();exec(txt[txt.index('tests=['):txt.index('data=[test_pose')],ns);poses=ns['tests']
def pose(s,link,l,r):
 s=s.copy()
 if link[0] in 'LR':
  side=link[0];k=int(link[1:]);angles=l if side=='L' else r
  for i in range(k-1,-1,-1):
   if angles[i]:s.rotate(V(*j[side][i]['center_mm']),V(*j[side][i]['axis']),angles[i])
 return s
def motion_hits(height):
 hs=[(side+str(k),name,Part.makeCylinder(3.25,height,p,a)) for side,k,name,p,a in head_specs]
 bad=[]
 for tag,l,r in poses:
  fs=[(o,pose(o.Shape,o.MotionLink,l,r)) for o in core]
  hh=[(link,name,pose(s,link,l,r)) for link,name,s in hs]
  for i,(link,name,s) in enumerate(hh):
   for f,t in fs:
    if f.Name==name:continue
    v=coll(s,t)
    if v>.01:bad.append((tag,link,f.Name,round(v,3)))
   for link2,name2,t in hh[i+1:]:
    v=coll(s,t)
    if v>.01:bad.append((tag,link,link2,round(v,3)))
 return bad
height=3.2
hits=motion_hits(height);print('head_motion',height,hits,flush=True)
# If necessary check low-profile button heads, not a fictitious smaller screw radius.
if hits:
 height=1.8;hits=motion_hits(height);print('head_motion',height,hits,flush=True)
assert not hits,hits
# Keep envelopes in separate group; they are neither printed parts nor exact fasteners.
g=d.addObject('App::DocumentObjectGroup','DraftHornHardware');g.Label='M3 horn head envelopes (40; verify actual screws)'
for ii,(side,k,name,p,a) in enumerate(head_specs):
 o=d.addObject('Part::Feature',side+str(k)+'HornScrewHead'+str(ii%4+1));g.addObject(o)
 o.Shape=Part.makeCylinder(3.25,height,p,a)
 for prop,v in [('MechanicalRole','hardware'),('MotionLink',side+str(k)),('RGB','.65,.67,.70')]:
  o.addProperty('App::PropertyString',prop,'Design');setattr(o,prop,v)
# tool access: remove next servo before bolting previous horn, and remove cosmetic covers.
tool_check=[]
for side in 'LR':
 for k,name in enumerate(['YawRoll','RollPitch','Thigh','Shin','Foot'],1):
  o=d.getObject(side+name);p,a,n,u=locate(side,k);res=[]
  for i,l in [(1,1),(1,-1),(-1,1),(-1,-1),(0,0)]:
   q=p+(n*i+u*l)*13.4/(2*math.sqrt(2));loc=q+a*20
   tool=Part.makeCylinder(2.4 if i else 2.9,30,loc,a)
   bad=[f.Name for f in core if coll(f.Shape,tool)>.025 and not (k<5 and f.Name.startswith(side+str(k+1)+'_'))]
   res.append(dict(i=i,j=l,blocking_parts=bad))
  tool_check.append(dict(part=o.Name,tool=res))
  print('TOOL',o.Name,res,flush=True)
d.recompute()
def export(s,path):
 m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.10,AngularDeflection=.18,Relative=False)
 b=m.BoundBox;m.translate(-b.XMin,-b.YMin,-b.ZMin);assert m.isSolid(),str(path);m.write(str(path))
 return dict(file=path.name,size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(abs(m.Volume)/1000,3),closed=True)
exports={x['file']:x for x in br['parts']};models=[]
parts=[o for o in d.Objects if o.TypeId=='Part::Feature'];shells=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
for o in parts+shells:
 if o.TypeId=='Part::Feature':
  assert o.Shape.isValid(),o.Name;vs,fs=o.Shape.tessellate(.28);role=o.MechanicalRole
  if o.Name in changed:exports[o.Name+'.stl']=export(o.Shape,P/(o.Name+'.stl'))
 else:vs,fs=o.Mesh.Topology;role='shell'
 models.append(dict(name=o.Name,role=role,label=o.Name,color=list(map(float,o.RGB.split(','))),v=[list(v) for v in vs],f=[list(f) for f in fs]))
d.save();Import.export([o for o in parts if o.MechanicalRole!='reference'],str(H/'Draft_Core.step'))
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
br.update(parts=list(exports.values()),volume_cm3=round(sum(x['volume_cm3'] for x in exports.values()),3),horn_seat_refinement=dict(parts=report,head_diameter_mm=6.5,head_height_mm=height,head_count=40,head_motion_poses=len(poses),head_motion_hits=hits,tool_access=tool_check))
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('FINISHED',len(changed),'changed parts',br['volume_cm3'],flush=True)
