"""Narrow the removable rear-guide cable entrance to 3.2 mm.
A 6 mm round cavity at the shaft keeps the flat 5 x 2 mm proxy clear.
Run after CompactFootDraft; edits only the working Draft and its exports.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, Import, json
H=Path(__file__).resolve().parent;P=H/'Print_Draft'
d=A.openDocument(str(H/'Draft.FCStd'));V=A.Vector
br=json.loads((H/'Draft_build.json').read_text())
def coll(a,b):
 aa=a.BoundBox;bb=b.BoundBox
 if not all(min(getattr(aa,k+'Max'),getattr(bb,k+'Max'))-max(getattr(aa,k+'Min'),getattr(bb,k+'Min'))>1e-6 for k in 'XYZ'):return 0.
 return a.common(b).Volume
def valid(s,name):
 s=s.removeSplitter();assert s.isValid() and len(s.Solids)==1,(name,s.isValid(),len(s.Solids));return s
reports=[]
for side in 'LR':
 sg=1 if side=='L' else -1;cx=sg*78;a=V(sg,0,0);axis=V(cx,12,22)
 def pos(u,y,z):return V(cx+sg*u,y,z)
 def box(u1,u2,y1,y2,z1,z2):return Part.makeBox(u2-u1,y2-y1,z2-z1,V(min(cx+sg*u1,cx+sg*u2),y1,z1))
 o=d.getObject(side+'AnkleRearGuide');old=o.Shape.copy()
 cheek=Part.makeCylinder(7.5,3.6,pos(-15.1,12,22),a)
 # 3.2 mm mouth; round pocket 6.0 mm. Keep screw points, rear-face plane,
 # outer radius, bottom flange and all gussets unchanged.
 neck=box(-15.2,-11.4,10.4,13.6,22,32)
 pocket=Part.makeCylinder(3,3.8,pos(-15.2,12,22),a)
 slot=neck.fuse(pocket).removeSplitter()
 replacement=valid(cheek.cut(slot),side+' narrow ring')
 new=valid(old.fuse(replacement),side+' guide')
 assert coll(new,slot)<.01,(side,coll(new,slot))
 # Flat cable envelope is an estimated 5 x 2 profile, through the plate.
 # Edgewise insertion: 2mm in narrow direction, 5mm in vertical direction.
 cable=box(-15.2,-11.4,11,13,19.5,24.5)
 insertion=[]
 for z in range(0,13):
  v=coll(new,cable.translated(V(0,0,z)))
  insertion.append(dict(travel_mm=z,overlap_mm3=round(v,5)))
 assert all(x['overlap_mm3']<.01 for x in insertion),(side,insertion)
 # In use the 5 x 2 cable rectangle can turn relative to the guide
 # inside the nominal circular pocket; no connector size or flex claim.
 fixed=[d.getObject(side+n) for n in ('5_RS306MD','5_CaseScrews','5ServoCap','5CapScrewHead1','5CapScrewHead2','Shin')]
 sweeps=[]
 for ang in range(-45,46,5):
  q=new.copy();q.rotate(axis,a,ang)
  c=coll(q,cable)
  hits=[[x.Name,round(v,4)] for x in fixed if (v:=coll(q,x.Shape))>.05]
  gap=round(q.distToShape(fixed[0].Shape)[0],3)
  sweeps.append(dict(angle=ang,wire_proxy_overlap_mm3=round(c,5),case_clearance_mm=gap,intersections=hits))
 assert all(not x['intersections'] and x['wire_proxy_overlap_mm3']<.01 for x in sweeps),(side,sweeps)
 foot=d.getObject(side+'Foot').Shape
 assembly=[]
 for mm in (0,1,2,5,10,15,20,30):
  g=new.translated(-a*mm)
  assembly.append(dict(travel_mm=mm,interference_mm3=round(coll(g,foot)+sum(coll(g,x.Shape) for x in fixed),5)))
 assert all(x['interference_mm3']<.01 for x in assembly),(side,assembly)
 o.Shape=new
 reports.append(dict(side=side,mouth_width_mm=3.2,center_pocket_dia_mm=6.0,cable_proxy_mm=[5,2],old_guide_cm3=round(old.Volume/1000,4),new_guide_cm3=round(new.Volume/1000,4),added_mm3=round(new.Volume-old.Volume,2),edgewise_insertion=insertion,sweep=sweeps,assembly=assembly,notes='nominal cable proxy only: measure actual ribbon thickness and connector; separate guide for assembly'))
 print(side,'PASS narrow mouth 3.2 center 6.0','added mm3',round(new.Volume-old.Volume,2),'clearance',min(x['case_clearance_mm'] for x in sweeps),flush=True)
d.recompute()
parts=[o for o in d.Objects if o.TypeId=='Part::Feature'];shells=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
changed={s+'AnkleRearGuide' for s in 'LR'}
models=[];exports={x['file']:x for x in br['parts']}
for o in parts+shells:
 if o.TypeId=='Part::Feature':
  assert o.Shape.isValid(),o.Name;vs,fs=o.Shape.tessellate(.28);role=o.MechanicalRole
  if o.Name in changed:
   m=MeshPart.meshFromShape(Shape=o.Shape,LinearDeflection=.10,AngularDeflection=.18,Relative=False)
   b=m.BoundBox;m.translate(-b.XMin,-b.YMin,-b.ZMin);assert m.isSolid(),o.Name
   path=P/(o.Name+'.stl');m.write(str(path))
   exports[path.name]=dict(file=path.name,size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(abs(m.Volume)/1000,3),closed=True)
 else:vs,fs=o.Mesh.Topology;role='shell'
 models.append(dict(name=o.Name,role=role,label=o.Name,color=list(map(float,o.RGB.split(','))),v=[list(v) for v in vs],f=[list(f) for f in fs]))
d.save();Import.export([o for o in parts if o.MechanicalRole!='reference'],str(H/'Draft_Core.step'))
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
for x,r in zip(br['ankle_rear_guide'],reports):
 x.update(wire_slot_mm=3.2,wire_center_dia_mm=6.0,guide_cm3=r['new_guide_cm3'],sweep=[dict(angle=s['angle'],case_clearance_mm=s['case_clearance_mm'],intersections=s['intersections']) for s in r['sweep']])
br.update(parts=list(exports.values()),volume_cm3=round(sum(x['volume_cm3'] for x in exports.values()),3),ankle_narrow_slot=reports)
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',br['volume_cm3'],flush=True)
