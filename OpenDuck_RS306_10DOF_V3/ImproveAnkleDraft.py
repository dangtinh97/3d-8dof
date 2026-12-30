"""Replace the distant decorative medial foot cheek with a removable cable-open
rear guide. Run after FinishDraft on the working Draft, not the archived V3.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, Import, math, json
H=Path(__file__).resolve().parent;P=H/'Print_Draft'
d=A.openDocument(str(H/'Draft.FCStd'));V=A.Vector;Z=V(0,0,1)
br=json.loads((H/'Draft_build.json').read_text())
assert not d.getObject('LAnkleRearGuide'), 'Already updated; rebuild working Draft before applying again'
def vol(s):return s.Volume if not s.isNull() else 0
def valid(s,name):
 s=s.removeSplitter();assert s.isValid() and len(s.Solids)==1,(name,s.isValid(),len(s.Solids));return s
def union(ss,name):return valid(ss[0].fuse(ss[1:]),name)
def cyl(di,h,p,a=Z):return Part.makeCylinder(di/2,h,p,a)
def part(g,name,s,role,link,rgb):
 o=d.addObject('Part::Feature',name);o.Label=name;g.addObject(o);o.Shape=valid(s,name)
 for k,v in [('MechanicalRole',role),('MotionLink',link),('RGB',rgb)]:
  o.addProperty('App::PropertyString',k,'Design');setattr(o,k,v)
 return o
def coll(a,b):
 aa=a.BoundBox;bb=b.BoundBox
 if not all(min(getattr(aa,k+'Max'),getattr(bb,k+'Max'))-max(getattr(aa,k+'Min'),getattr(bb,k+'Min'))>1e-6 for k in 'XYZ'):return 0.
 return vol(a.common(b))
report=[]
for side in 'LR':
 sg=1 if side=='L' else -1;cx=sg*78;link=side+'5'
 def pos(u,y,z):return V(cx+sg*u,y,z)
 def box(u1,u2,y1,y2,z1,z2):return Part.makeBox(u2-u1,y2-y1,z2-z1,V(min(cx+sg*u1,cx+sg*u2),y1,z1))
 def poly(u,points,t):
  vs=[pos(u,y,z) for y,z in points]
  return Part.Face(Part.makePolygon(vs+[vs[0]])).extrude(V(sg*t,0,0))
 def gusset(y):
  vs=[pos(u,y,z) for u,z in [(-20.8,8.9),(-14.85,8.9),(-14.85,17.5)]]
  f=Part.Face(Part.makePolygon(vs+[vs[0]]))
  return f.extrude(V(0,3,0))
 foot=d.getObject(side+'Foot');pad=d.getObject(side+'TPUSole');old=foot.Shape.Volume
 # Remove the far medial wall above the 3.2mm rigid sole, retaining its footprint.
 # Actual driven horn mounting plate and all existing sole holes are unchanged.
 s=valid(foot.Shape.cut(box(-25,-19.6,-35,60,6.2,45)),foot.Name)
 flange=box(-21,-11.5,-10,34,6.2,9.4)
 stem=poly(-15.1,[(-2,8.8),(26,8.8),(19.5,22),(4.5,22)],3.6)
 cheek=cyl(15,3.6,pos(-15.1,12,22),V(sg,0,0))
 guide=union([flange,stem,cheek,gusset(4),gusset(17)],side+' rear guide')
 # Open top to cable. Rounded bottom gives a no-contact 6.5mm center aperture.
 slot=box(-15.2,-11.4,8.75,15.25,22,32)
 slot=slot.fuse(cyl(6.5,3.8,pos(-15.2,12,22),V(sg,0,0)))
 guide=valid(guide.cut(slot),side+' cable open guide')
 hardware=[];ps=pad.Shape
 for i,y in enumerate((-6,30),1):
  # Two M3x10 from sole underside; nut on top. Recess in TPU is for head access.
  x=-17.5
  s=valid(s.cut(cyl(3.3,4.0,pos(x,y,5.9-3.1))),foot.Name+' bolt through')
  guide=valid(guide.cut(cyl(3.3,3.7,pos(x,y,6.0))),side+' guide bolt through')
  ps=valid(ps.cut(cyl(6.5,3.2,pos(x,y,-.1))),pad.Name+' head access')
  head=cyl(6,2.4,pos(x,y,0.6));shank=cyl(3,10,pos(x,y,3))
  bolt=union([head,shank],side+' M3 bolt envelope')
  pts=[pos(x+3.18*math.cos(i*math.pi/3),y+3.18*math.sin(i*math.pi/3),9.4) for i in range(6)]
  nut=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(Z*2.4).cut(cyl(3.2,2.6,pos(x,y,9.3)))
  hardware.extend([(side+'AnkleGuideBolt'+str(i),bolt),(side+'AnkleGuideNut'+str(i),nut)])
 foot.Shape=s;pad.Shape=ps
 g=d.getObject(side+'Leg')
 guide_o=part(g,side+'AnkleRearGuide',guide,'structure',link,'1.0,.65,.065')
 hard=[part(g,name,shape,'hardware',link,'.65,.67,.70') for name,shape in hardware]
 fixed=[d.getObject(side+n) for n in ('5_RS306MD','5_CaseScrews','5ServoCap','5CapScrewHead1','5CapScrewHead2','Shin','5_AlHorn')]
 sweep=[]
 for ang in range(-45,46,5):
  moving=[guide_o]+hard
  vals=[];dist=None
  for o in moving:
   q=o.Shape.copy();q.rotate(pos(0,12,22),V(sg,0,0),ang)
   if o==guide_o:dist=round(q.distToShape(fixed[0].Shape)[0],3)
   for f in fixed:
    # Horn rotates with foot and must not move relative to it.
    fshape=f.Shape.copy()
    if f.Name.endswith('_AlHorn'):fshape.rotate(pos(0,12,22),V(sg,0,0),ang)
    v=coll(q,fshape)
    if v>.05:vals.append([o.Name,f.Name,round(v,3)])
  sweep.append(dict(angle=ang,case_clearance_mm=dist,intersections=vals))
 # Assembly path with the guide and its bolts removed: foot can slide off horn
 # along the driven axis. Guide then withdraws inward separately after bolts removed.
 a=V(sg,0,0);assembly=[]
 for mm in (0,1,2,5,10,15,20,30):
  fs=s.translated(a*mm);gs=guide.translated(-a*mm)
  assembly.append(dict(travel_mm=mm,foot_vs_case=round(sum(coll(fs,f.Shape) for f in fixed),3),guide_vs_foot_and_case=round(coll(gs,s)+sum(coll(gs,f.Shape) for f in fixed),3)))
 assert all(not q['intersections'] for q in sweep),(side,sweep)
 assert all(q['foot_vs_case']<.05 and q['guide_vs_foot_and_case']<.05 for q in assembly),(side,assembly)
 assert coll(guide,s)<.05
 assert all(coll(guide,o.Shape)<.05 and coll(s,o.Shape)<.05 and coll(ps,o.Shape)<.05 for o in hard),[(o.Name,coll(guide,o.Shape),coll(s,o.Shape),coll(ps,o.Shape)) for o in hard]
 report.append(dict(side=side,old_nominal_gap_mm=8.8,new_nominal_gap_mm=.5,guide_thickness_mm=3.6,wire_slot_mm=6.5,guide_outer_diameter_mm=15,fasteners='2 M3 x10 + M3 nuts; check actual head and nut sizes',removed_foot_cm3=round((old-s.Volume)/1000,3),guide_cm3=round(guide.Volume/1000,3),sweep=sweep,assembly=assembly,load_note='rear guide is clearance stop against flat surface, not supported rotating bearing'))
 print('OK',side,'sweep',len(sweep),'clearance',min(x['case_clearance_mm'] for x in sweep),'assembly',assembly,flush=True)
d.recompute()
# Export changed assembly and all STL from CAD, preserving names of unchanged parts.
parts=[o for o in d.Objects if o.TypeId=='Part::Feature'];shells=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
changed={s+n for s in 'LR' for n in ('Foot','TPUSole','AnkleRearGuide')}
def export(shape,path):
 m=MeshPart.meshFromShape(Shape=shape,LinearDeflection=.15,AngularDeflection=.24,Relative=False)
 b=m.BoundBox;m.translate(-b.XMin,-b.YMin,-b.ZMin);assert m.isSolid(),path;m.write(str(path))
 return dict(file=path.name,size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(abs(m.Volume)/1000,3),closed=True)
reports={x['file']:x for x in br['parts']}
models=[]
for o in parts+shells:
 if o.TypeId=='Part::Feature':
  assert o.Shape.isValid(),o.Name;vs,fs=o.Shape.tessellate(.28);role=o.MechanicalRole
  if o.Name in changed:reports[o.Name+'.stl']=export(o.Shape,P/(o.Name+'.stl'))
 else:vs,fs=o.Mesh.Topology;role='shell'
 models.append(dict(name=o.Name,role=role,label=o.Name,color=list(map(float,o.RGB.split(','))),v=[list(v) for v in vs],f=[list(f) for f in fs]))
# save in place only after all local geometric tests pass
d.save()
Import.export([o for o in parts if o.MechanicalRole!='reference'],str(H/'Draft_Core.step'))
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
br.update(parts=list(reports.values()),volume_cm3=round(sum(x['volume_cm3'] for x in reports.values()),3),ankle_rear_guide=report)
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',len(reports),br['volume_cm3'],flush=True)
