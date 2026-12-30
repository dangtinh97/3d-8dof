"""Finish shell clearance for M2 screw heads (run after RefineDraft)."""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, json
H=Path(__file__).resolve().parent;P=H/'Print_Draft'
d=A.openDocument(str(H/'Draft.FCStd'));V=A.Vector
js=json.loads((H/'validation.json').read_text())['joints'];br=json.loads((H/'Draft_build.json').read_text())
models=json.loads((H/'Draft_mesh.json').read_text())
def bbox(a,b):
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-5 for k in 'XYZ')
heads=[o for o in d.Objects if 'CapScrewHead' in o.Name]
for name in ['ODM_body_middle_top','ODM_body_middle_bottom']:
 o=d.getObject(name); old=o.Mesh
 s=Part.Shape();s.makeShapeFromMesh(old.Topology,.035);s=Part.makeSolid(s.Shells[0]).removeSplitter();assert s.isValid()
 initial=s.Volume
 # Test enlarged head envelope, 0.6 mm radial and axial clearance, sampled yaw.
 for ohead in heads:
  b=ohead.Shape.BoundBox; t=.65
  env=Part.makeBox(b.XLength+2*t,b.YLength+2*t,b.ZLength+2*t,V(b.XMin-t,b.YMin-t,b.ZMin-t))
  side=ohead.Name[0]
  angles=[0] if ohead.MotionLink=='Torso' else list(range(-45,46,5))
  for ang in angles:
   tool=env.copy();j=js[side][0]
   if ang:tool.rotate(V(*j['center_mm']),V(*j['axis']),ang)
   if not bbox(s.BoundBox,tool.BoundBox):continue
   c=s.common(tool)
   if c.Volume<.001:continue
   ss=s.cut(tool).removeSplitter()
   if len(ss.Solids)>1:
    main=max(ss.Solids,key=lambda x:x.Volume)
    if main.isValid() and main.Volume>ss.Volume*.999:
     ss=main.removeSplitter()
   if not ss.isValid() or len(ss.Solids)!=1:
    # A narrow surface sliver can split when a yawed box intersects a triangulated
    # rim. Use an axis-aligned local intersection envelope instead.
    cb=c.BoundBox; e=.4
    repair=Part.makeBox(cb.XLength+2*e,cb.YLength+2*e,cb.ZLength+2*e,V(cb.XMin-e,cb.YMin-e,cb.ZMin-e))
    ss=s.cut(repair).removeSplitter()
    if len(ss.Solids)>1:
     main=max(ss.Solids,key=lambda x:x.Volume)
     if main.isValid() and main.Volume>ss.Volume*.999: ss=main.removeSplitter()
   if not ss.isValid() or len(ss.Solids)!=1:
    print('Skipped non-single-solid relief',name,ohead.Name,ang,flush=True);continue
   s=ss
 if initial-s.Volume<.001:continue
 m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.15,AngularDeflection=.24,Relative=False);assert m.isSolid()
 o.Mesh=m
 vs,fs=m.Topology
 next(x for x in models if x['name']==name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
 mc=m.copy(); b=mc.BoundBox;mc.translate(-b.XMin,-b.YMin,-b.ZMin);mc.write(str(P/(name+'.stl')))
 next(x for x in br['parts'] if x['file']==name+'.stl').update(size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(abs(mc.Volume)/1000,3))
 br['refinements'].append(dict(part=name,reason='M2 screw head shell clearance',removed_mm3=round(initial-s.Volume,2)))
 print(name,'removed',round(initial-s.Volume,2),'mm3',flush=True)
d.recompute();d.save()
br.update(volume_cm3=round(sum(o['volume_cm3'] for o in br['parts']),3))
(H/'Draft_build.json').write_text(json.dumps(br,indent=2));(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
