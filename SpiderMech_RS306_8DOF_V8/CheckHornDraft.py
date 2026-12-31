"""Reopen final live spider CAD, verify all resized interfaces and pose sweep."""
import FreeCAD as A,Part,Mesh,math,json,hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector;Z=V(0,0,1)
d=A.openDocument(str(H/'Draft.FCStd'));prev=A.openDocument(str(Path(sys.argv[1])/'Draft.FCStd'));v=json.loads((H/'validation.json').read_text());J=v['joints']
br=json.loads((H/'Draft_horn_build.json').read_text())
def bb(s,t):
 a=s.BoundBox;b=t.BoundBox
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ')
def coll(s,t):return s.common(t).Volume if bb(s,t) else 0.
def cyl(r,h,p,a):return Part.makeCylinder(r,h,p,a)
def stlwall(mesh,pc,a):
 vs,fs=mesh.Topology;ring={};hs=[]
 for k,w in enumerate(vs):
  t=w-pc;h=t.dot(a);r=t-a*h
  if -.002<=h<=2.002 and abs(r.Length-10.5)<.002:ring[k]=r;hs.append(h)
 assert len(ring)>50 and abs(min(hs))<.002 and abs(max(hs)-2.)<.002,(len(ring),min(hs),max(hs))
 rr=10.5;edges=0
 for f in fs:
  if not all(k in ring for k in f):continue
  for i,k in enumerate(f):
   u=ring[k];v=ring[f[(i+1)%3]];w=v-u; t=max(0,min(1,-u.dot(w)/w.dot(w))) if w.Length>1e-8 else 0
   rr=min(rr,(u+w*t).Length);edges+=1
 assert edges>50 and rr*2>=20.97,(edges,rr*2)
 return round(rr*2,5)
pockets=[];slides=[];thin_checks=[];coxa_checks=[];cap_checks=[];reinforced_checks=[]
final=br.get('final_leg_thickness')
for j in J:
 tag=j['name'][:2];hip=j['name'].endswith('yaw');p=V(*j['p']);a=V(*j['axis']);l=next(l for l in v['legs'] if l['leg']==tag)
 r=V(*l['knee'])-V(*l['hip']);r.normalize();u=r.cross(a);n=tag+('Coxa' if hip else 'Tibia')
 s=d.getObject(n).Shape;old=prev.getObject(n).Shape;assert s.isValid() and len(s.Solids)==1
 wall=[]
 for f in s.Faces:
  c=f.Surface
  if isinstance(c,Part.Cylinder) and abs(c.Radius-10.5)<1e-5 and abs(c.Axis.dot(a))>.9999 and (c.Center-p).cross(a).Length<1e-5:
   zz=[(e.Point-p).dot(a) for e in f.Vertexes];wall.append([round(min(zz),5),round(max(zz),5)])
 assert wall==[[14.,16.]],(n,wall)
 if final and hip:
  # Compare only material below the new outer plane: the mounting plane and
  # all original hole voids are unchanged, not the intentionally cut floor.
  tool=cyl(13,1.5,p+a*16,a)
 else:tool=cyl(13.01 if br.get("tibia_web_35mm") and not hip else 40,10,p+a*16,a)
 assert abs(coll(s,tool)-coll(old,tool))<.005
 for x in (-1,1):
  for y in (-1,1):
   assert coll(s,cyl(1.649,(1.5 if final else 3.6) if hip else 5,p+a*16+(r*x+u*y)*7./math.sqrt(2),a))<.001
 # Exact radial slot arc centers: nominal radius 7mm, ends ±0.35.
 arc_radii=[]
 for f in s.Faces:
  g=f.Surface
  if isinstance(g,Part.Cylinder) and abs(g.Radius-1.65)<1e-5 and abs(g.Axis.dot(a))>.99999:
   off=(g.Center-p).cross(a).Length
   if 5.8<off<8.0:
    assert min(abs(off-z) for z in (6.65,7.,7.35))<1e-5,(n,off)
    arc_radii.append(round(off,5))
 assert len(arc_radii)>=8,(n,arc_radii)
 assert coll(s,cyl(2.999,(1.5 if final else 3.6) if hip else 5,p+a*16,a))<.001
 # Recover exact print coordinate transform.
 t=s.copy();pc=p+a*14.;ax=a
 if not hip:
  rot=A.Rotation(a.cross(Z),-90); t.rotate(V(),a.cross(Z),-90);pc=rot.multVec(pc);ax=rot.multVec(ax)
 b=t.BoundBox;pc-=V(b.XMin,b.YMin,b.ZMin)
 file=next(q['file'] for q in br['stl_parts'] if q['file'].endswith('_'+n+'.stl'))
 m=Mesh.Mesh(str(P/file));md=stlwall(m,pc,ax);assert m.isSolid() and len(m.getSeparateComponents())==1
 pockets.append(dict(part=n,diameter_mm=21.0,depth_mm=2.0,pcd_mm=14.0,floor_thickness_mm=(1.5 if final else 3.6) if hip else 5.0,mesh_diameter_min_mm=md))
 if br.get('tibia_web_35mm') and not hip:
  old_disk=cyl(14.499,7.2,p+a*13.9,a)
  assert abs(coll(old,old_disk)-coll(s,old_disk))<.001,(n,'root')
  if final:assert old.cut(s).Volume<.001
  else:assert s.cut(old).Volume<.001
  centered=cyl(100,3.5,p+a*16,a)
  assert abs(coll(old,centered)-coll(s,centered))<.001
  assert abs(s.BoundBox.ZMin-old.BoundBox.ZMin)<.001
  # Actual exported STL thickness away from the taper.
  vv,ff=m.Topology;hh=[]
  for w in vv:
   u0=w-pc;h=u0.dot(ax);rad=(u0-ax*h).Length
   if rad>25.01:hh.append(h)
  lo,hi=(1.95,5.55) if final else (2.,5.5)
  assert len(hh)>100 and abs(min(hh)-lo)<.002 and abs(max(hh)-hi)<.002,(n,len(hh),min(hh),max(hh))
  thin_checks.append(dict(part=n,mesh_body_thickness_mm=round(max(hh)-min(hh),5),horn_disk_preserved=True,center_slab_preserved=True,volume_difference_from_prior_cm3=round((s.Volume-old.Volume)/1000,5)))
  print('web',n,thin_checks[-1],flush=True)
 if hip and final:
  # Reopen exact saved BRep and measure the upper web, rear cheek and disk.
  cross=r.cross(Z)
  def prism(xl,xh,yl,yh,zl,zh):
   vv=[p+r*x+cross*y+Z*zl for x,y in ((xl,yl),(xh,yl),(xh,yh),(xl,yh))]
   return Part.Face(Part.makePolygon(vv+[vv[0]])).extrude(Z*(zh-zl))
  web=s.common(prism(16.8,17.2,4,5,14.,19.6))
  rear=s.common(prism(7.8,8.2,4,5,-15.2,-11.4))
  disk=s.common(cyl(13,10,p+Z*13,Z))
  assert abs(web.BoundBox.ZLength-3.6)<1e-5 and abs(web.BoundBox.ZMin-p.z-14.5)<1e-5
  assert abs(rear.BoundBox.ZLength-2.8)<1e-5 and abs(rear.BoundBox.ZMax-p.z+11.5)<1e-5
  assert abs(disk.BoundBox.ZLength-3.5)<1e-5 and abs(disk.BoundBox.ZMin-p.z-14.)<1e-5
  tip=s.common(prism(-15,-.001,-20,20,-14.31,-11.49))
  assert tip.Volume>0. and all((vx.Point-p).dot(r)**2+(vx.Point-p).dot(cross)**2<=36.0002 for vx in tip.Vertexes)
  # Mesh measurements with same model-origin normalization as export.
  origin=V(b.XMin,b.YMin,b.ZMin)
  vs,_=m.Topology
  point=[w+origin-p for w in vs]
  # Tip's rounded curve vertices bound the retained radius.
  rr=[math.hypot(w.dot(r),w.dot(cross)) for w in point if w.dot(r)<-.05 and -14.31<=w.z<=-11.49]
  assert rr and max(rr)<=6.002
  assert any(abs(w.z-18.1)<.002 for w in point) and any(abs(w.z-14.5)<.002 for w in point)
  assert any(abs(w.z+14.3)<.002 for w in point) and any(abs(w.z+11.5)<.002 for w in point)
  coxa_checks.append(dict(part=n,web_mm=round(web.BoundBox.ZLength,5),disk_mm=round(disk.BoundBox.ZLength,5),floor_mm=1.5,rear_mm=round(rear.BoundBox.ZLength,5),rear_tip_outer_diameter_mm=round(max(rr)*2,5),rear_inner_datum_mm=-11.5))
  # Cap uses the same screw axis, 3.2mm thickness and paired Ø2.2 holes.
  cap=d.getObject(tag+'CoxaNoseCap').Shape;oldcap=prev.getObject(tag+'CoxaNoseCap').Shape
  side=Z.cross(r)
  if (cap.Solids[0].CenterOfMass-p).dot(side)<0:side=-side
  assert cap.isValid() and len(cap.Solids)==1 and oldcap.cut(cap).Volume<.001
  vcap=[vx.Point-p for vx in cap.Vertexes]
  lo0,hi0=min(w.z for w in vcap),max(w.z for w in vcap)
  alo,ahi=min(w.dot(side) for w in vcap),max(w.dot(side) for w in vcap)
  assert abs(lo0+15)<1e-5 and abs(hi0-15)<1e-5 and abs(ahi-alo-3.2)<1e-5
  for zz in (-11.6,11.6):
   base=p+r*28.6+side*12.4+Z*zz
   assert coll(cap,cyl(1.099,3.4,base,side))<.001
   at=p+r*28.6+side*15.65+Z*zz
   ann=cyl(2.1,.05,at,side).cut(cyl(1.1001,.05,at,side))
   assert ann.cut(cap).Volume<.001
  if br.get('coxa_tab_root_reinforcement'):
   # Exact tip and crown measurements from reopened BRep and exported STL.
   tips=[]
   for sign in (-1,1):
    fs=[f for f in s.Faces if all(abs((vx.Point-p).dot(r)-36.5)<1e-5 for vx in f.Vertexes) and all(1.99<=(vx.Point-p).dot(side)<=10.01 and 10.99<=sign*(vx.Point-p).z<=13.51 for vx in f.Vertexes)]
    spans=[max(sign*(vx.Point-p).z for vx in f.Vertexes)-min(sign*(vx.Point-p).z for vx in f.Vertexes) for f in fs]
    assert spans and abs(max(spans)-2.5)<1e-5,(tag,sign,spans)
    vals=[sign*w.z for w in point if abs(w.dot(r)-36.5)<.002 and 1.99<=w.dot(side)<=10.01 and 10.99<=sign*w.z<=13.51]
    assert vals and abs(max(vals)-min(vals)-2.5)<.002,(tag,sign,vals)
    tips.append(round(max(vals)-min(vals),5))
   for y in (-8,0,8):
    support=prism(24,25.4,y-.1,y+.1,12.9,14.5)
    assert support.cut(s).Volume<.001
   delta=s.cut(old);assert delta.Volume>0 and old.cut(s).Volume<.001
   fixed=[o for o in d.Objects if o.TypeId=='Part::Feature' and o.Name!=n]
   assert all(coll(delta,o.Shape)<.001 for o in fixed)
   servoslide=[]
   for travel in (0,.5,1,2,4,6,8,10,15,20,25,30):
    hits=[]
    for suf in ('2Body','2CaseScrews'):
     ov=coll(delta,d.getObject(tag+suf).Shape.translated(side*travel))
     if ov>.001:hits.append([suf,round(ov,5)])
    assert not hits,(tag,travel,hits)
    servoslide.append(dict(offset_mm=travel,new_material_overlaps=hits))
   reinforced_checks.append(dict(part=n,tab_tip_mesh_mm=tips,crown_gap_mm=0,root_radial_coverage_mm=5.5,new_material_mm3=round(delta.Volume,5),knee_slide=servoslide))
   print('reinforced',reinforced_checks[-1],flush=True)
  # Print STL thickness and length transform, measured directly.
  capfile=next(q['file'] for q in br['stl_parts'] if q['file'].endswith('_'+tag+'CoxaNoseCap.stl'))
  cm=Mesh.Mesh(str(P/capfile));rot=A.Rotation(side.cross(Z),-90)
  vv,ff=cm.Topology;ls=[w.dot(rot.multVec(Z)) for w in vv]
  assert abs(cm.BoundBox.ZLength-3.2)<.002 and abs(max(ls)-min(ls)-30)<.002
  # Check outward cap removal path, after its two M2 screws are removed.
  fixed=[o for o in d.Objects if o.TypeId=='Part::Feature' and o.Name!=tag+'CoxaNoseCap' and not o.Name.startswith(tag+'CoxaCapM2x8')]
  capslide=[]
  for travel in (0,.5,1,2,4,6,10):
   moved=cap.translated(side*travel)
   hits=[[o.Name,round(coll(moved,o.Shape),5)] for o in fixed if coll(moved,o.Shape)>.001]
   assert not hits,(tag,travel,hits)
   capslide.append(dict(offset_mm=travel,overlaps=hits))
  cap_checks.append(dict(part=tag+'CoxaNoseCap',mesh_length_mm=round(max(ls)-min(ls),5),mesh_thickness_mm=round(cm.BoundBox.ZLength,5),end_ligament_mm=2.3,full_flat_head_bearing_mm=4.2,removal_samples=capslide))
  print('coxa and cap',coxa_checks[-1],cap_checks[-1],flush=True)
 if hip:
  # Full slide after removing the center screw and cap as in prior assembly.
  h=d.getObject(tag+'1DriveHorn').Shape;fixed=[d.getObject(k).Shape for k in (tag+'1Body','BaseChassis')]+[h]
  path=[]
  for mm in (30,25,20,15,10,8,6,4,2,1,0):
   q=s.translated(r*mm);hits=[round(coll(q,f),5) for f in fixed]
   path.append(dict(offset_mm=mm,overlaps_mm3=hits))
   probe=cyl(10.,1.998,p+a*14.001-r*mm,a);assert coll(probe,s)<.001
  slides.append(dict(part=n,samples=path))
 print('verified',n,md,flush=True)
# Existing motion check methodology; include new caps with their corresponding links.
parts=[]
for o in d.Objects:
 if o.TypeId!='Part::Feature':continue
 role=getattr(o,'MechanicalRole','');link=getattr(o,'MotionLink','')
 if role in ('structure','body','horn','electronics'):parts.append((o.Name,o.Shape,prev.getObject(o.Name).Shape,link))
 elif o.Name.endswith('HipServoCap'):parts.append((o.Name,o.Shape,prev.getObject(o.Name).Shape,'base'))
 elif o.Name.endswith('CoxaNoseCap'):parts.append((o.Name,o.Shape,prev.getObject(o.Name).Shape,o.Name[:2]+'_coxa'))
def motion(angles):
 ts={'base':A.Placement()}
 for j,deg in zip(J,angles):
  p=V(*j['p']);axis=V(*j['axis']);rot=A.Rotation(axis,deg)
  ts[j['child']]=ts[j['parent']].multiply(A.Placement(p-rot.multVec(p),rot))
 arr=[]
 for n,s,old,link in parts:
  q=s.copy();q.Placement=ts[link].multiply(q.Placement)
  arr.append((n,q,old,link))
 hits=[];new=[]
 for i,(n,s,os,ln) in enumerate(arr):
  for n2,t,ot,lt in arr[i+1:]:
   ov=coll(s,t)
   if ov<=.15:continue
   a=os.copy();b=ot.copy();a.Placement=ts[ln].multiply(a.Placement);b.Placement=ts[lt].multiply(b.Placement);prev_ov=coll(a,b)
   hit=[n,n2,round(ov,5),round(prev_ov,5)];hits.append(hit)
   if ov>prev_ov+.05:new.append(hit)
 return hits,new
poses=[]
for name,m in v['motions'].items():
 hits,new=motion(m['angles_deg']);poses.append(dict(name=name,angles_deg=m['angles_deg'],overlaps_with_prior_mm3=hits,new_or_increased_hits=new))
 print('pose',name,'hits',hits,'new',new,flush=True)
# STL check across all 20 current print parts and new coupon.
allstl=[]
for f in sorted(P.rglob('*.stl')):
 m=Mesh.Mesh(str(f));assert m.isSolid() and len(m.getSeparateComponents())==1
 allstl.append(str(f.relative_to(P)))
assert len(allstl)==21
coupon=Mesh.Mesh(str(P/'FitTests'/'DriveHorn_Face.stl'));cm=stlwall(coupon,V(13,13,0),Z)
out=dict(source='Draft.FCStd',source_sha256=hashlib.sha256((H/'Draft.FCStd').read_bytes()).hexdigest(),pockets=pockets,thin_tibia_checks=thin_checks,coxa_checks=coxa_checks,cap_checks=cap_checks,reinforced_checks=reinforced_checks,poses=poses,assembly_slide=slides,stl_count=len(allstl),all_closed_connected=True,fit_coupon_min_mesh_diameter_mm=cm,parts=br['stl_parts'])
(H/'Draft_verification.json').write_text(json.dumps(out,indent=2))
print('SUMMARY',len(poses),sum(not q['new_or_increased_hits'] for q in poses),'without new collision; pockets',len(pockets),'STLs',len(allstl),flush=True)
