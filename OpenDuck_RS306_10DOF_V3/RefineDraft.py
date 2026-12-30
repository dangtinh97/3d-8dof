"""Final clearance refinement of the working Draft (never modifies V3)."""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, Import, json
H=Path(__file__).resolve().parent; P=H/'Print_Draft'
d=A.openDocument(str(H/'Draft.FCStd'));V=A.Vector
br=json.loads((H/'Draft_build.json').read_text());js=json.loads((H/'validation.json').read_text())['joints']
def box(x,y,z,w,dd,h):return Part.makeBox(w,dd,h,V(x,y,z))
def tr(s,t):s=s.copy();s.Placement=t.multiply(s.Placement);return s
def common(a,b):
 aa=a.BoundBox;bb=b.BoundBox
 if not all(min(getattr(aa,k+'Max'),getattr(bb,k+'Max'))-max(getattr(aa,k+'Min'),getattr(bb,k+'Min'))>1e-5 for k in 'XYZ'):return Part.Shape()
 return a.common(b)
def bbox(s,m):
 b=s.BoundBox;return box(b.XMin-m,b.YMin-m,b.ZMin-m,b.XLength+2*m,b.YLength+2*m,b.ZLength+2*m)
def vol(s):return s.Volume if not s.isNull() else 0
def cut(o,tool,tag,m=.45):
 c=common(o.Shape,tool)
 if vol(c)<.002:return
 b=o.Shape.Volume;s=o.Shape.cut(bbox(c,m)).removeSplitter()
 if not s.isValid() or len(s.Solids)!=1:
  print('SKIP',o.Name,tag,flush=True);return
 o.Shape=s
 changes.append(dict(part=o.Name,reason=tag,removed_mm3=round(b-s.Volume,2)))
def pose(s,side,index,a):
 j=js[side][index-1];s=s.copy();s.rotate(V(*j['center_mm']),V(*j['axis']),a);return s
def mount(side,k):
 sg=1 if side=='L' else -1;a=V(*js[side][k-1]['axis']);n=V(*[(0,-1,0),(-sg,0,0),(0,0,-1),(0,0,-1),(0,0,-1)][k-1])
 return A.Placement(V(*js[side][k-1]['center_mm']),A.Rotation(a,n.cross(a),n,'ZXY')),n.cross(a)*sg
changes=[]
for m in br['mounts']:
 side=m['servo'][0];k=int(m['servo'][1]);t,out=mount(side,k);p=d.getObject(m['parent']);c=d.getObject(m['cap'])
 for q in (0,.5,1,2,5):
  cut(p,c.Shape.translated(out*q),'cap side removal',.25)
 # Open 5 x 2 ribbon proxy path +0.7mm margin, only non-interfering parent-near
 # structures, not the servo or horn. This is neutral exit, not full flex harness.
 ribbon=tr(box(-19,-2.5,-1,8,5,2),t)
 for o in d.Objects:
  if o.TypeId=='Part::Feature' and hasattr(o,'MechanicalRole') and o.MechanicalRole=='structure' and o.Name not in [m['cap']]:
   cut(o,ribbon,'flat rear wire exit '+m['servo'],.6)
# Trim moving brackets around fixed cap and bracket in sampled poses.
for side in 'LR':
 for angle in range(-45,46,5):
  moving=d.getObject(side+'YawRoll');fixed=d.getObject(side+'1ServoCap')
  cut(moving,pose(fixed.Shape,side,1,-angle),'yaw cap clearance',.45)
 for angle in range(-25,26,5):
  moving=d.getObject(side+'RollPitch')
  for name in (side+'YawRoll',side+'2ServoCap'):
   fixed=d.getObject(name);cut(moving,pose(fixed.Shape,side,2,-angle),'roll bracket clearance',.45)
# Model M2 screw heads as hardware envelopes for motion clearance checks.
g=d.addObject('App::DocumentObjectGroup','DraftCapHardware');g.Label='M2 screw head envelope (20 screws, shanks not modelled)'
for m in br['mounts']:
 tag=m['servo'];side=tag[0];k=int(tag[1]);sg=1 if side=='L' else -1;t,_=mount(side,k)
 for i,x in enumerate((-14.4,14.4),1):
  s=tr(Part.makeCylinder(2,1.8,V(x,sg*13.1,-20.5),V(0,sg,0)),t)
  o=d.addObject('Part::Feature',tag+'CapScrewHead'+str(i));g.addObject(o);o.Shape=s
  for n,v in [('MechanicalRole','hardware'),('MotionLink',d.getObject(m['cap']).MotionLink),('RGB','.65,.67,.70')]:o.addProperty('App::PropertyString',n,'Design');setattr(o,n,v)
# Remove local interference from physical screw heads in roll/yaw, only in moving link.
for side in 'LR':
 for k,link in [(1,side+'YawRoll'),(2,side+'RollPitch')]:
  for angle in range(-40 if k==1 else -25,41 if k==1 else 26,5):
   for i in (1,2):
    fixed=d.getObject(side+str(k)+'CapScrewHead'+str(i))
    cut(d.getObject(link),pose(fixed.Shape,side,k,-angle),'cap screw head moving clearance',.4)
d.recompute()
parts=[o for o in d.Objects if o.TypeId=='Part::Feature']
shells=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
models=[]; reports=[]
def export(s,path):
 m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.15,AngularDeflection=.24,Relative=False) if not isinstance(s,Mesh.Mesh) else s.copy()
 b=m.BoundBox;m.translate(-b.XMin,-b.YMin,-b.ZMin);assert m.isSolid(),str(path);m.write(str(path))
 return dict(file=str(path.relative_to(P)),size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(abs(m.Volume)/1000,3),closed=True)
for o in parts+shells:
 if o.TypeId=='Part::Feature':
  assert o.Shape.isValid(),o.Name;vs,fs=o.Shape.tessellate(.28);role=o.MechanicalRole
  if role in ('structure','cosmetic','pad'):reports.append(export(o.Shape,P/(o.Name+'.stl')))
 else:
  assert o.Mesh.isSolid(),o.Name;vs,fs=o.Mesh.Topology;role='shell';reports.append(export(o.Mesh,P/(o.Name+'.stl')))
 models.append(dict(name=o.Name,role=role,label=o.Name,color=list(map(float,o.RGB.split(','))),v=[list(v) for v in vs],f=[list(f) for f in fs]))
# Refresh fit coupon from final left hip clamp geometry.
t,_=mount('L',1);local=tr(d.getObject('TrunkFrame').Shape,t.inverse())
coupon=local.common(box(-18,-13.3,-30,36,26.6,16)).removeSplitter()
assert coupon.isValid() and len(coupon.Solids)==1
export(coupon,P/'FitTests'/'01_ServoCradle.stl');export(tr(d.getObject('L1ServoCap').Shape,t.inverse()),P/'FitTests'/'02_ServoCap.stl')
d.save()
Import.export([o for o in parts if o.MechanicalRole!='reference'],str(H/'Draft_Core.step'))
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
br.update(parts=reports,refinements=changes,volume_cm3=round(sum(o['volume_cm3'] for o in reports),3))
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',len(changes),len(reports),flush=True)
