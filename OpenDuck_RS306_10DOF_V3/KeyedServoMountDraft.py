"""Add shoulder-indexing pockets to all ten servo cradles in the working Draft.
The reference raised features are provisional; the user reported 1–1.5 mm.
Side entry through removable cap is intentional; axial extraction is blocked.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, Import, json
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector
d=A.openDocument(str(H/'Draft.FCStd'));br=json.loads((H/'Draft_build.json').read_text());js=json.loads((H/'validation.json').read_text())['joints']
assert not br.get('keyed_mounts'),'Already edited; rebuild the initial Draft before applying'
def box(x,y,z,w,dd,h):return Part.makeBox(w,dd,h,V(x,y,z))
def tr(s,t):s=s.copy();s.Placement=t.multiply(s.Placement);return s
def valid(s,name):
 s=s.removeSplitter();assert s.isValid() and len(s.Solids)==1,(name,s.isValid(),len(s.Solids));return s
def coll(a,b):
 aa=a.BoundBox;bb=b.BoundBox
 if not all(min(getattr(aa,k+'Max'),getattr(bb,k+'Max'))-max(getattr(aa,k+'Min'),getattr(bb,k+'Min'))>1e-5 for k in 'XYZ'):return 0.
 return a.common(b).Volume
def mount(side,k):
 sg=1 if side=='L' else -1;a=V(*js[side][k-1]['axis']);n=V(*[(0,-1,0),(-sg,0,0),(0,0,-1),(0,0,-1),(0,0,-1)][k-1])
 return A.Placement(V(*js[side][k-1]['center_mm']),A.Rotation(a,n.cross(a),n,'ZXY')),n.cross(a)*sg,n
report=[];changed=set()
# All ten sockets use the same reference motor envelope. Each local case is:
# body thickness 22 mm; maximum raised thickness 25 mm; raised planes 1.5 mm.
# Rear raised length 8.5 mm (-22.7..-14.2); front continues to -7 near horn.
for m in br['mounts']:
 tag=m['servo'];side=tag[0];k=int(tag[1]);sg=1 if side=='L' else -1;t,out,n=mount(side,k);p=d.getObject(m['parent']);c=d.getObject(m['cap'])
 base=tr(p.Shape,t.inverse());s=tr(d.getObject(tag+'_RS306MD').Shape,t.inverse());sc=tr(d.getObject(tag+'_CaseScrews').Shape,t.inverse())
 # nominal flat body x=+-11, inboard locating faces x=+-11.4 (0.4 mm clearance).
 # The through-Y relief lets the raised feature enter sideways with cap removed.
 # Avoid the drive-horn zone: front locator has no extended stopping shoulder.
 rear=box(-13.2,-10.3,-27.0,1.8,20.6,13.0)
 rear=valid(rear.fuse(box(-15.8,-10.3,-14.8,4.4,20.6,4.0)),tag+' rear shoulder')
 rear=valid(rear.cut(box(-13.05,-13,-23.15,1.65,26,9.4)),tag+' rear pocket')
 front=valid(box(11.4,-10.3,-27.0,1.8,20.6,13.0).cut(box(11.39,-13,-23.15,1.66,26,16.6)),tag+' front relief')
 new=valid(base.fuse([rear,front]),tag+' keyed cradle')
 # Do not change screw holes and cap geometry. Test body plus case screws.
 side_path=[]
 for q in (0,.25,.5,1,2,3,5,7,10,12,15,20,25,30):
  v=V(0,sg*q,0);side_path.append(dict(travel_mm=q,overlap_mm3=round(coll(s.translated(v),new)+coll(sc.translated(v),new),5)))
 positive=[]
 for q in (0,.25,.4,.5,.75,1,2,5,10,20):
  v=V(0,0,q);positive.append(dict(travel_mm=q,overlap_mm3=round(coll(s.translated(v),new),5)))
 negative=[]
 for q in (0,.25,.5,1,2):
  v=V(0,0,-q);negative.append(dict(travel_mm=q,overlap_mm3=round(coll(s.translated(v),new),5)))
 assert all(x['overlap_mm3']<.05 for x in side_path),(tag,side_path)
 assert positive[0]['overlap_mm3']<.05 and positive[2]['overlap_mm3']<.05 and positive[5]['overlap_mm3']>1,(tag,positive)
 assert negative[3]['overlap_mm3']>1,(tag,negative)
 caplocal=tr(c.Shape,t.inverse())
 assert coll(caplocal,new)<.05,(tag,coll(caplocal,new))
 # Cap must still be removable along side, while the installed cap blocks sideways release.
 assert all(coll(caplocal.translated(V(0,sg*q,0)),new)<.05 for q in (0,.5,1,2,5,10,20)),tag
 sideblock=coll(s.translated(V(0,sg*2,0)),caplocal)
 assert sideblock>1,(tag,sideblock)
 delta=new.Volume-base.Volume
 p.Shape=tr(new,t);changed.add(p.Name)
 # Add metadata to audit fit. Dimensions of raised detail transferred from
 # family drawing; verify against user's actual 1–1.5 mm feature by coupon.
 values={'PocketDepthNominal':'1.65 mm; 0.4 mm flat face clearance',
         'ServoAssembly':'Remove cap and insert sideways; do not force axial insertion'}
 # parent shared between yaw servos; one property suffices.
 for name,val in values.items():
  if not hasattr(p,name):p.addProperty('App::PropertyString',name,'Design')
  setattr(p,name,val)
 m.update(insertion_axis='cap_side',keyed=True,flat_side_clearance_mm=.4,rear_pocket_depth_mm=1.65,rear_pocket_axial_length_mm=9.4,rear_stop_nominal_axial_clearance_mm=.45)
 report.append(dict(servo=tag,parent=p.Name,reference_raised_height_mm=1.5,pocket_depth_mm=1.65,flat_face_clearance_mm=.4,axial_clearance_each_end_mm=.45,rear_shoulder_extension_mm=3.2,added_volume_mm3=round(delta,3),side_entry=side_path,axial_positive=positive,axial_negative=negative,cap_blocks_side_overlap_mm3_at_2=round(sideblock,4)))
 print(tag,'OK side path clear; rigid stop @1 mm',positive[5]['overlap_mm3'],'added',round(delta,2),flush=True)
d.recompute()
parts=[o for o in d.Objects if o.TypeId=='Part::Feature'];shells=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
def export(s,path):
 m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.10,AngularDeflection=.18,Relative=False)
 b=m.BoundBox;m.translate(-b.XMin,-b.YMin,-b.ZMin);assert m.isSolid(),path;m.write(str(path))
 return dict(file=path.name,size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(abs(m.Volume)/1000,3),closed=True)
exports={x['file']:x for x in br['parts']};models=[]
for o in parts+shells:
 if o.TypeId=='Part::Feature':
  assert o.Shape.isValid(),o.Name;vs,fs=o.Shape.tessellate(.28);role=o.MechanicalRole
  if o.Name in changed:exports[o.Name+'.stl']=export(o.Shape,P/(o.Name+'.stl'))
 else:vs,fs=o.Mesh.Topology;role='shell'
 models.append(dict(name=o.Name,role=role,label=o.Name,color=list(map(float,o.RGB.split(','))),v=[list(v) for v in vs],f=[list(f) for f in fs]))
# Final real hip cradle coupon includes new anti-pull lip, exact cap unchanged.
t,_,_=mount('L',1);local=tr(d.getObject('TrunkFrame').Shape,t.inverse())
coupon=valid(local.common(box(-18,-13.3,-30,36,26.6,20)), 'keyed fit coupon')
export(coupon,P/'FitTests'/'01_ServoCradle.stl')
export(tr(d.getObject('L1ServoCap').Shape,t.inverse()),P/'FitTests'/'02_ServoCap.stl')
d.save();Import.export([o for o in parts if o.MechanicalRole!='reference'],str(H/'Draft_Core.step'))
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
br.update(parts=list(exports.values()),volume_cm3=round(sum(x['volume_cm3'] for x in exports.values()),3),keyed_mounts=report)
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',len(changed),'parent parts',br['volume_cm3'],flush=True)
