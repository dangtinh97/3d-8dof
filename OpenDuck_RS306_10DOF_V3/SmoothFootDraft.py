"""Rounded 46 x 70 feet and a continuous horn-to-base web.
Preserve horn disk, through holes, recess, TPU/guide geometry and all joint axes.
"""
from pathlib import Path
import FreeCAD as A,Part,Mesh,MeshPart,math,json,hashlib
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector;Z=V(0,0,1)
path=H/'Draft.FCStd';prior=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path));br=json.loads((H/'Draft_build.json').read_text());models=json.loads((H/'Draft_mesh.json').read_text())
assert not br.get('smooth_foot')
def valid(s,name):
 s=s.removeSplitter();assert s.isValid() and len(s.Solids)==1,(name,s.isValid(),len(s.Solids));return s
def coll(a,b):
 aa=a.BoundBox;bb=b.BoundBox
 if not all(min(getattr(aa,k+'Max'),getattr(bb,k+'Max'))-max(getattr(aa,k+'Min'),getattr(bb,k+'Min'))>1e-6 for k in 'XYZ'):return 0.
 return a.common(b).Volume
prepared=[];reports=[]
for side in 'LR':
 sg=1 if side=='L' else -1;cx=sg*78;a=V(sg,0,0);axis=V(cx,12,22)
 def pos(u,y,z):return V(cx+sg*u,y,z)
 def cyl(di,u,y,z,t):return Part.makeCylinder(di/2,t,pos(u,y,z),a)
 def plate_wire(z,inset=0):
  # R11 rounded rectangular outline with the same X/Y dimensions as before.
  hx,hy,r=23-inset,35-inset,11-inset
  corners=[(hx-r,12-hy+r,-90),(hx-r,12+hy-r,0),(-hx+r,12+hy-r,90),(-hx+r,12-hy+r,180)]
  arcpts=[]
  for u,y,angle in corners:
   pts=[pos(u+r*math.cos(math.radians(angle+j)),y+r*math.sin(math.radians(angle+j)),z) for j in (0,45,90)]
   arcpts.append(pts)
  edges=[]
  for i,(v,m,w) in enumerate(arcpts):
   edges += [Part.makeLine(arcpts[i-1][2],v),Part.Arc(v,m,w).toShape()]
  return Part.Wire(edges)
 foot=d.getObject(side+'Foot');sole=d.getObject(side+'TPUSole')
 old=foot.Shape.copy();oldpad=sole.Shape.copy()
 # Remove only outer corner material and the small top perimeter bevel; never
 # fillet load-bearing rib faces by subtracting their section.
 base=Part.Face(plate_wire(3)).extrude(Z*2.6)
 bevel=Part.makeLoft([plate_wire(5.6),plate_wire(6.2,.6)],True,False)
 upper=Part.makeBox(60,100,40,V(cx-30,-38,6.2))
 keep=valid(base.fuse([bevel,upper]),side+' perimeter tools')
 rounded=valid(old.common(keep),side+' rounded perimeter')
 newpad=valid(oldpad.common(Part.Face(plate_wire(0)).extrude(Z*3)),side+' rounded TPU')
 above=Part.makeBox(60,100,30,V(cx-30,-38,6.201))
 assert abs(coll(old,above)-coll(rounded,above))<.02,(side,'upper changed')
 # Fill the existing triangular void, not the whole historic bulky plate.
 # Upper edge overlaps lower portion of disk; continuous full 5.5mm web.
 outline=[(-4.2,6.05),(28.2,6.05),(20.0,15.4),(4.0,15.4)]
 pts=[pos(14.5,y,z) for y,z in outline]
 web=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(a*5.5)
 # Re-cut all actual interface holes and the 1.5mm horn recess in added region.
 web=web.cut(cyl(19.1,14.499,12,22,1.501)).cut(cyl(6.,14.499,12,22,5.502))
 for dy in (-6.7/math.sqrt(2),6.7/math.sqrt(2)):
  for dz in (-6.7/math.sqrt(2),6.7/math.sqrt(2)):
   web=web.cut(cyl(3.3,14.499,12+dy,22+dz,5.502))
 new=valid(rounded.fuse(web),side+' continuous load web')
 added=new.Volume-rounded.Volume
 assert added>200 and new.cut(rounded).Volume>200
 # Optional concave root fillet increases rather than reduces the old section.
 chosen=0.
 es=[]
 for e in new.Edges:
  b=e.BoundBox
  lo=min(cx+sg*14.5,cx+sg*20);hi=max(cx+sg*14.5,cx+sg*20)
  if abs(b.ZMin-6.2)<.015 and abs(b.ZMax-6.2)<.015 and isinstance(e.Curve,Part.Line) and b.XMin>=lo-.01 and b.XMax<=hi+.01 and b.YMin>-16 and b.YMax<40:es.append(e)
 for radius in (.9,.6):
  if not es:break
  try:
   q=new.makeFillet(radius,es)
   if q.isValid() and len(q.Solids)==1 and q.Volume>new.Volume and new.cut(q).Volume<.02:
    new=q;chosen=radius;break
  except Exception:pass
 # Restore the six sole/guide fastener clearances in any added material.
 for u,y in [(-17.5,-6),(-17.5,30),(-13,-17),(-13,41),(13,-17),(13,41)]:
  probe=Part.makeCylinder(3.2/2,10,pos(u,y,2.9),Z)
  if coll(probe,new)>.001:new=valid(new.cut(Part.makeCylinder(3.3/2,10,pos(u,y,2.9),Z)),side+' fastener access')
 # Verify exact preservation of horn interface via unobstructed hole probes,
 # ring support and recess. Additional solid may exist below the disk only.
 holes=[]
 for y,z,di in [(12,22,5.8)]+[(12+dy,22+dz,3.15) for dy in (-6.7/math.sqrt(2),6.7/math.sqrt(2)) for dz in (-6.7/math.sqrt(2),6.7/math.sqrt(2))]:
  probe=cyl(di,14.35,y,z,10)
  holes.append(round(coll(probe,new),6))
 assert max(holes)<.01,(side,holes)
 assert coll(cyl(18.9,14.51,12,22,1.45),new)<.01
 ringprobe=cyl(24.9,14.51,12,22,5.48)
 assert coll(ringprobe,new)>=coll(ringprobe,old)-.01
 supports=[]
 for u,y in [(-17.5,-6),(-17.5,30),(-13,-17),(-13,41),(13,-17),(13,41)]:
  ring0=Part.makeCylinder(3.25,.2,pos(u,y,5.9),Z).cut(Part.makeCylinder(1.65,.2,pos(u,y,5.9),Z))
  frac=coll(ring0,new)/ring0.Volume
  assert frac>.999,(side,u,y,frac)
  supports.append(round(frac,4))
 guide=d.getObject(side+'AnkleRearGuide').Shape;horn=d.getObject(side+'5_AlHorn')
 fixed=[d.getObject(side+n) for n in ('5_RS306MD','5_CaseScrews','5ServoCap','5CapScrewHead1','5CapScrewHead2','Shin')]
 moving=[new,newpad,guide]+[d.getObject(side+'AnkleGuide'+typ+str(i)).Shape for typ in ('Bolt','Nut') for i in (1,2)]
 sweep=[]
 for ang in range(-45,46,5):
  hits=[]
  for i,shape in enumerate(moving):
   q=shape.copy();q.rotate(axis,a,ang)
   for f in fixed:
    v=coll(q,f.Shape)
    if v>.05:hits.append([i,f.Name,round(v,3)])
  sweep.append(dict(angle=ang,intersections=hits))
 assert all(not q['intersections'] for q in sweep),(side,sweep)
 assert coll(new,guide)<.05
 # Ankle assembly path with horn/bolts removed, guide separates inward.
 pathcheck=[]
 for travel in (0,1,2,5,10,15,20,30):
  fs=new.translated(a*travel);gs=guide.translated(-a*travel)
  pathcheck.append(dict(travel_mm=travel,foot_vs_case_mm3=round(sum(coll(fs,f.Shape) for f in fixed+[horn]),3),guide_vs_foot_mm3=round(coll(gs,new)+sum(coll(gs,f.Shape) for f in fixed+[horn]),3)))
 assert all(q['foot_vs_case_mm3']<.05 and q['guide_vs_foot_mm3']<.05 for q in pathcheck),(side,pathcheck)
 # Full ground-plane area retains at least 97% of old sole; bounds unchanged.
 testplane=Part.makeBox(60,100,.1,V(cx-30,-38,0))
 area0=coll(testplane,oldpad)/.1;area1=coll(testplane,newpad)/.1
 assert area1/area0>.97,(side,area0,area1)
 for s,prev in ((new,old),(newpad,oldpad)):
  assert all(abs(getattr(s.BoundBox,k)-getattr(prev.BoundBox,k))<.01 for k in ('XMin','XMax','YMin','YMax','ZMin','ZMax'))
 reports.append(dict(side=side,foot_before_cm3=round(old.Volume/1000,3),foot_after_cm3=round(new.Volume/1000,3),sole_before_cm3=round(oldpad.Volume/1000,3),sole_after_cm3=round(newpad.Volume/1000,3),web_added_mm3=round(added,3),web_thickness_mm=5.5,root_fillet_mm=chosen,outline_radius_mm=11,perimeter_bevel_mm=.6,original_ground_area_mm2=round(area0,2),new_ground_area_mm2=round(area1,2),seat_support=supports,sweep=sweep,assembly=pathcheck))
 prepared.extend([(foot,new),(sole,newpad)])
 print('FOOT OK',side,'web volume',added,'root fillet',chosen,'contact area',area1/area0,'net volume',new.Volume-old.Volume,flush=True)
for o,s in prepared:
 o.Shape=s;mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.16,Relative=False)
 assert mesh.isSolid() and len(mesh.getSeparateComponents())==1
 vs,fs=mesh.Topology
 next(m for m in models if m['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
 b=mesh.BoundBox;mesh.translate(-b.XMin,-b.YMin,-b.ZMin)
 f=P/(o.Name+'.stl');mesh.write(str(f));assert Mesh.Mesh(str(f)).isSolid()
 next(p for p in br['parts'] if p['file']==f.name).update(size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(mesh.Volume/1000,3),closed=True)
br['smooth_foot']=dict(prior_cad_sha256=prior,parts=reports,notes='Continuous 5.5 mm full-thickness web increases load path section; no load test. R11 outline and bevel add aesthetic curvature; retained >97% sample ground area.')
br['volume_cm3']=round(sum(p['volume_cm3'] for p in br['parts']),3)
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',br['volume_cm3'],flush=True)
