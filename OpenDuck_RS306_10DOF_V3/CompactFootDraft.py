"""Lighten the two foot shells in-place while preserving real horn interface.
Run after ImproveAnkleDraft on the working Draft, not archived V3.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, Import, math, json
H=Path(__file__).resolve().parent;P=H/'Print_Draft'
d=A.openDocument(str(H/'Draft.FCStd'));V=A.Vector;Z=V(0,0,1)
br=json.loads((H/'Draft_build.json').read_text())
assert d.getObject('LAnkleRearGuide')
assert 'compact_foot' not in br or abs(d.getObject('LFoot').Shape.BoundBox.YLength-82)<.1,'Already compact'
def valid(s,name):
 s=s.removeSplitter()
 assert s.isValid() and len(s.Solids)==1,(name,s.isValid(),len(s.Solids))
 return s
def coll(a,b):
 aa=a.BoundBox;bb=b.BoundBox
 if not all(min(getattr(aa,k+'Max'),getattr(bb,k+'Max'))-max(getattr(aa,k+'Min'),getattr(bb,k+'Min'))>1e-6 for k in 'XYZ'):return 0.
 return a.common(b).Volume
def bbox(s):b=s.BoundBox;return [round(n,2) for n in (b.XLength,b.YLength,b.ZLength)]
reports=[]
for side in 'LR':
 sg=1 if side=='L' else -1;cx=sg*78;a=V(sg,0,0);axis=V(cx,12,22)
 def pos(u,y,z):return V(cx+sg*u,y,z)
 def poly(u,pts,t):
  p=[pos(u,y,z) for y,z in pts];return Part.Face(Part.makePolygon(p+[p[0]])).extrude(a*t)
 def cyl(di,u,y,z,t):return Part.makeCylinder(di/2,t,pos(u,y,z),a)
 def rib(p,q,w):
  dy=q[0]-p[0];dz=q[1]-p[1];l=math.hypot(dy,dz);ny=-dz/l*w/2;nz=dy/l*w/2
  ps=[(p[0]+ny,p[1]+nz),(q[0]+ny,q[1]+nz),(q[0]-ny,q[1]-nz),(p[0]-ny,p[1]-nz)]
  return valid(poly(14.5,ps,5.5).fuse([cyl(w,14.5,*p,5.5),cyl(w,14.5,*q,5.5)]),side+' rounded web')
 foot=d.getObject(side+'Foot');sole=d.getObject(side+'TPUSole')
 old=foot.Shape.copy();oldpad=sole.Shape.copy()
 # Chamfered 46 x 70 footprint, centered at unchanged ankle axis.
 # Intersect the old geometry instead of building new hole shapes; all horn,
 # rear guide, pad interfaces and existing clearance reliefs survive.
 outline=[(-18,-23),(18,-23),(23,-18),(23,42),(18,47),(-18,47),(-23,42),(-23,-18)]
 def prism(z,h):
  vs=[pos(u,y,z) for u,y in outline];return Part.Face(Part.makePolygon(vs+[vs[0]])).extrude(Z*h)
 base=prism(3,3.2);ring=cyl(25,14.5,12,22,5.5)
 # Round-ended 8mm wide ribs, 5.5mm in the output-axis direction.
 keep=valid(base.fuse([ring,rib((-11,6.2),(5,16.2),8.0),rib((35,6.2),(19,16.2),8.0)]),side+' keep envelope')
 new=valid(old.common(keep),side+' compact foot')
 newpad=valid(oldpad.common(prism(0,3)),side+' compact TPU')
 # Noncoincident inspection envelope for reliable exact BRep comparison.
 ringprobe=cyl(24.9,14.51,12,22,5.48)
 ring_before=old.common(ringprobe).Volume;ring_after=new.common(ringprobe).Volume
 assert abs(ring_before-ring_after)<.05,(side,ring_before,ring_after)
 # Test access for four M3 holes, center hole and horn pocket, and sufficient
 # surrounding solid ring for the six vertical sole/guide fasteners.
 holes=[]
 for y,z,di in [(12,22,5.8)]+[(12+dy,22+dz,3.15) for dy in (-6.7/math.sqrt(2),6.7/math.sqrt(2)) for dz in (-6.7/math.sqrt(2),6.7/math.sqrt(2))]:
  probe=cyl(di,14.35,y,z,10)
  holes.append(dict(y_mm=y,z_mm=z,bore_dia_mm=di,blocked_mm3=round(coll(probe,new),6)))
 assert all(h['blocked_mm3']<.01 for h in holes),(side,holes)
 pocket=cyl(18.9,14.51,12,22,1.45)
 assert coll(pocket,new)<.01,(side,coll(pocket,new))
 supports=[]
 for u,y in [(-17.5,-6),(-17.5,30),(-13,-17),(-13,41),(13,-17),(13,41)]:
  ring0=Part.makeCylinder(3.25,.2,pos(u,y,5.9),Z).cut(Part.makeCylinder(1.65,.2,pos(u,y,5.9),Z))
  frac=coll(ring0,new)/ring0.Volume
  assert frac>.999,(side,u,y,frac)
  supports.append(dict(u_mm=u,y_mm=y,ring_area_fraction=round(frac,4)))
 # Fixed pieces versus foot, rear guide and hardware through ankle sweep.
 moving=[new,newpad,d.getObject(side+'AnkleRearGuide').Shape]+[d.getObject(side+'AnkleGuide'+suffix+str(i)).Shape for suffix in ('Bolt','Nut') for i in (1,2)]
 fixed=[d.getObject(side+n) for n in ('5_RS306MD','5_CaseScrews','5ServoCap','5CapScrewHead1','5CapScrewHead2','Shin')]
 sweeps=[]
 for ang in range(-45,46,5):
  hits=[]
  for i,shape in enumerate(moving):
   q=shape.copy();q.rotate(axis,a,ang)
   for f in fixed:
    v=coll(q,f.Shape)
    if v>.05:hits.append([i,f.Name,round(v,3)])
  sweeps.append(dict(angle=ang,intersections=hits))
 # Clearance for fitting by withdrawing foot along the driven axis with guide
 # removed, and moving the detachable guide inward after its bolts removed.
 guide=d.getObject(side+'AnkleRearGuide').Shape;horn=d.getObject(side+'5_AlHorn')
 path=[]
 for travel in (0,1,2,5,10,15,20,30):
  fs=new.translated(a*travel);gs=guide.translated(-a*travel)
  path.append(dict(travel_mm=travel,foot_vs_case_mm3=round(sum(coll(fs,f.Shape) for f in fixed+[horn]),3),guide_vs_foot_mm3=round(coll(gs,new)+sum(coll(gs,f.Shape) for f in fixed+[horn]),3)))
 assert all(not q['intersections'] for q in sweeps),(side,sweeps)
 assert all(q['foot_vs_case_mm3']<.05 and q['guide_vs_foot_mm3']<.05 for q in path),(side,path)
 assert coll(new,guide)<.05
 # Preserve seat height and all mount points. Confirm closed printable STL later.
 foot.Shape=new;sole.Shape=newpad
 report=dict(side=side,rigid_before_cm3=round(old.Volume/1000,3),rigid_after_cm3=round(new.Volume/1000,3),tpu_before_cm3=round(oldpad.Volume/1000,3),tpu_after_cm3=round(newpad.Volume/1000,3),foot_before_mm=bbox(old),foot_after_mm=bbox(new),sole_before_mm=bbox(oldpad),sole_after_mm=bbox(newpad),horn_probe_mm3=[round(ring_before,5),round(ring_after,5)],horn_access=holes,bolt_support=supports,sweep=sweeps,assembly=path,notes='8mm wide 5.5mm thick rounded ribs; sole reduced 48x82 to 46x70, footprint reduction requires actual balance test')
 reports.append(report);print('OK',side,report['rigid_before_cm3'],report['rigid_after_cm3'],report['tpu_before_cm3'],report['tpu_after_cm3'],flush=True)
d.recompute()
parts=[o for o in d.Objects if o.TypeId=='Part::Feature'];shells=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
changed={s+n for s in 'LR' for n in ('Foot','TPUSole')}
def export(shape,path):
 m=MeshPart.meshFromShape(Shape=shape,LinearDeflection=.12,AngularDeflection=.20,Relative=False)
 b=m.BoundBox;m.translate(-b.XMin,-b.YMin,-b.ZMin);assert m.isSolid(),path;m.write(str(path))
 return dict(file=path.name,size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(abs(m.Volume)/1000,3),closed=True)
exports={x['file']:x for x in br['parts']};models=[]
for o in parts+shells:
 if o.TypeId=='Part::Feature':
  assert o.Shape.isValid(),o.Name;vs,fs=o.Shape.tessellate(.28);role=o.MechanicalRole
  if o.Name in changed:exports[o.Name+'.stl']=export(o.Shape,P/(o.Name+'.stl'))
 else:vs,fs=o.Mesh.Topology;role='shell'
 models.append(dict(name=o.Name,role=role,label=o.Name,color=list(map(float,o.RGB.split(','))),v=[list(v) for v in vs],f=[list(f) for f in fs]))
d.save();Import.export([o for o in parts if o.MechanicalRole!='reference'],str(H/'Draft_Core.step'))
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
br.update(parts=list(exports.values()),volume_cm3=round(sum(x['volume_cm3'] for x in exports.values()),3),compact_foot=reports)
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',len(exports),br['volume_cm3'],flush=True)
