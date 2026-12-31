"""CAD draft verification. Sparse poses and assembly paths, not physical validation."""
import FreeCAD as A, Part, Mesh, MeshPart, json, hashlib
from pathlib import Path
H=Path(__file__).resolve().parent; P=H/'Print_Draft'
d=A.openDocument(str(H/'Draft.FCStd'))
js=json.loads((H/'validation.json').read_text())['joints']
br=json.loads((H/'Draft_build.json').read_text())
# Intended bearing-face contacts only, backed by exact local BRep checks of THIS saved CAD.
neck_path=H/'Draft_neck_verification.json'
neck_contacts=set()
if br.get('neck_direct_mount') and neck_path.is_file():
 nr=json.loads(neck_path.read_text())
 if nr.get('sha256')==hashlib.sha256((H/'Draft.FCStd').read_bytes()).hexdigest():
  neck_contacts={q['nut'] for q in nr.get('bolt_fit',[]) if q.get('ok') and q.get('nut_seat_overlap_mm3',1)<.01}
core=[o for o in d.Objects if o.TypeId=='Part::Feature' and o.MechanicalRole in ('structure','electronics','servo','horn','pad','cosmetic','hardware')]
shell=[o for o in d.Objects if o.TypeId=='Mesh::Feature' and getattr(o,'MechanicalRole','shell')!='visual_fastener']
V=A.Vector
def bb(a,b):return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-5 for k in 'XYZ')
def coll(a,b):return a.common(b).Volume if bb(a.BoundBox,b.BoundBox) else 0
def test_pose(name,l,r):
 shapes={}
 for o in core:
  s=o.Shape.copy()
  if o.MotionLink[0] in 'LR':
   side=o.MotionLink[0];k=int(o.MotionLink[1:]);angles=l if side=='L' else r
   for i in range(k-1,-1,-1):
    if angles[i]:s.rotate(V(*js[side][i]['center_mm']),V(*js[side][i]['axis']),angles[i])
  shapes[o.Name]=s
 hits=[]
 for i,o in enumerate(core):
  for f in core[i+1:]:
   if name!='neutral' and o.MotionLink==f.MotionLink:continue
   # Cap screw projections, case screw shapes are just reference proxies.
   ov=coll(shapes[o.Name],shapes[f.Name])
   if ov>.15:hits.append([o.Name,f.Name,round(ov,2)])
 sh=[];intentional=[]
 for o in core:
  if name!='neutral' and (o.MotionLink=='Torso' or not any(l if o.MotionLink[0]=='L' else r)):continue
  s=shapes[o.Name];c=[f for f in shell if bb(s.BoundBox,f.Mesh.BoundBox)]
  if not c:continue
  m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.27,AngularDeflection=.35,Relative=False)
  for f in c:
   sections=m.section(f.Mesh)
   if sections:
    # The four nuts intentionally sit on the floor of their captive pockets.
    # Only ignore a purely coplanar section at the exact verified bearing plane,
    # never a sidewall crossing, mismatched CAD, or any other part.
    if name=='neutral' and o.Name in neck_contacts and f.Name=='ODM_head_bot_sheet' and all(abs(v.z-s.BoundBox.ZMin)<.01 for q in sections for v in q):
     intentional.append([o.Name,f.Name,'verified nut bearing face'])
    else:sh.append([o.Name,f.Name])
 soles=[[x,round(shapes[x].BoundBox.ZMin,1),round(shapes[x].BoundBox.ZMax,1)] for x in ('LTPUSole','RTPUSole')]
 print(name,'core',hits,'shell',sh,flush=True)
 return dict(name=name,left_deg=l,right_deg=r,core=hits,shell=sh,soles=soles,intended_contacts=intentional)
tests=[('neutral',[0]*5,[0]*5),
 ('squat_20_40',[0,0,-20,40,-20],[0,0,20,-40,20]),
 ('squat_reverse',[0,0,20,-40,20],[0,0,-20,40,-20]),
 ('squat_30_60',[0,0,-30,60,-30],[0,0,30,-60,30]),
 ('lift_one',[0,0,-25,50,-25],[0]*5),
 ('stride',[0,0,-25,30,-5],[0,0,-25,-5,30]),
 ('roll_20',[0,20,0,0,0],[0,20,0,0,0]),
 ('yaw_40',[40,0,0,0,0],[0]*5),
 ('hip_40',[0,0,40,0,0],[0]*5),
 ('knee_60',[0,0,0,60,0],[0]*5),
 ('ankle_35',[0,0,0,0,35],[0]*5),
 ('yaw_neg40',[-40,0,0,0,0],[0]*5),
 ('ankle_neg35',[0,0,0,0,-35],[0]*5),
 ('mirror_lift',[0]*5,[0,0,25,-50,25]),('roll_neg20',[0,-20,0,0,0],[0,-20,0,0,0]),('mirror_yaw_40',[0]*5,[40,0,0,0,0]),('mirror_yaw_neg40',[0]*5,[-40,0,0,0,0]),('mirror_ankle_35',[0]*5,[0,0,0,0,35]),('mirror_ankle_neg35',[0]*5,[0,0,0,0,-35])]
data=[test_pose(*t) for t in tests]
# Case insertion with cover removed: axial path vs fixed printed mount,
# cap removal along side normal vs parent and motor case.
assembly=[]
for m in br['mounts']:
 tag=m['servo'];side=tag[0];k=int(tag[1]);sg=1 if side=='L' else -1
 a=V(*js[side][k-1]['axis']);n=V(*[(0,-1,0),(-sg,0,0),(0,0,-1),(0,0,-1),(0,0,-1)][k-1])
 out=n.cross(a)*m['cap_side']
 p=d.getObject(m['parent']).Shape; s=d.getObject(tag+'_RS306MD').Shape;c=d.getObject(m['cap']).Shape
 vals=[round(coll(s.translated(n*q),p),3) for q in (0,2,5,10,15,20,30,40)]
 caps=[round(coll(c.translated(out*q),p)+coll(c.translated(out*q),s),3) for q in (0,1,2,5,10,15,20)]
 case_screws=d.getObject(tag+'_CaseScrews').Shape
 side_travel=(0,.25,.5,1,2,3,5,7,10,12,15,20,25,30)
 side_vals=[round(coll(s.translated(out*q),p)+coll(case_screws.translated(out*q),p),4) for q in side_travel]
 axial_stop=round(coll(s.translated(n*1),p),4)
 side_block=round(coll(s.translated(out*2),c),4)
 # Screw head fit and rear exit flat-ribbon proxy, checked only in neutral.
 t=A.Placement(V(*js[side][k-1]['center_mm']),A.Rotation(a,n.cross(a),n,'ZXY'))
 def tr(s):s.Placement=t.multiply(s.Placement);return s
 head=[]
 for x in [-14.4,14.4]:
  h=tr(Part.makeCylinder(2,1.8,V(x,sg*13.1,-20.5),V(0,sg,0)))
  head.extend([o.Name for o in core if o.Name!=m['cap'] and not o.Name.startswith(tag+'CapScrewHead') and coll(h,o.Shape)>.15])
 # Rear cable exit near shaft: flat 5 x 2 mm rectangular envelope,
 # 8 mm beyond nominal flat rear, no routing claim.
 ribbon=tr(Part.makeBox(8,5,2,V(-19,-2.5,-1)))
 wire=[o.Name for o in core if o.MechanicalRole=='structure' and coll(ribbon,o.Shape)>.15]
 item=dict(servo=tag,keyed=bool(m.get('keyed')),body_axial_overlap_mm3=vals,body_side_travel_mm=list(side_travel),body_side_overlap_mm3=side_vals,axial_stop_overlap_mm3_at_1mm=axial_stop,closed_cap_side_block_mm3_at_2mm=side_block,cap_removal_overlap_mm3=caps,head_interference=head,rear_exit_proxy_interference=wire)
 print('ASSEMBLY',item,flush=True);assembly.append(item)
parts=[o for o in d.Objects if o.TypeId=='Part::Feature']
files=list(P.rglob('*.stl'))
r=dict(source='Draft.FCStd',sha256=hashlib.sha256((H/'Draft.FCStd').read_bytes()).hexdigest(),objects=len(d.Objects),servos=sum(o.MechanicalRole=='servo' for o in parts),caps=len(br['mounts']),valid_brep=all(o.Shape.isValid() for o in parts),valid_shell=all(o.Mesh.isSolid() for o in shell),stl_count=len(files),closed_stl_count=sum(Mesh.Mesh(str(f)).isSolid() for f in files),poses=data,assembly=assembly)
(H/'Draft_verification.json').write_text(json.dumps(r,indent=2))
print('SUMMARY',len(data),sum(not x['core'] and not x['shell'] for x in data),flush=True)
