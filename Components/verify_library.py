"""Read all generated native and STEP files, verify mating shapes and API."""
import json,math
from pathlib import Path
import FreeCAD as A,Part
from load_component import dimensions,read_shapes,servo_case,link_component
H=Path(__file__).resolve().parent;V=A.Vector
report=json.loads((H/'verification.json').read_text());checks=[]
for r in report['components']:
 id=r['id'];path=H/r['files'][0]
 d=A.openDocument(str(path))
 shapes=[o.Shape for o in d.Objects if o.TypeId=='Part::Feature']
 assert len(shapes)==r['features'] and all(s.isValid() and s.Solids for s in shapes)
 assert d.getObject('Component').TypeId=='App::Part'
 if r.get('detailed_mesh'):
  ms=[o.Mesh for o in d.Objects if o.TypeId=='Mesh::Feature'];assert len(ms)==1 and ms[0].isSolid() and ms[0].CountFacets==r['mesh_facets'],id
 step=Part.Shape();step.read(str(H/r['files'][1]))
 assert step.isValid() and step.Solids,(id,'step')
 A.closeDocument(d.Name)
 checks.append(dict(id=id,fcstd_valid=True,step_valid=True,step_solids=len(step.Solids),detailed_mesh_closed=True if r.get('detailed_mesh') else None))
# Reuse exact original nominal body; confirm not silently changing the current robots' mating reference.
src=A.openDocument(str(H.parent/'OpenDuck_RS306_10DOF_V3/Reference/RS306MD_Reference_RevB.FCStd'))
b,sc=servo_case()
prior=Part.makeCompound([src.getObject(n).Shape for n in ('MotorCase','OutputCover','RearCover','FrontRaised','RearRaised')])
assert abs(b.Volume-prior.Volume)<.001
for n,s in read_shapes('RS306MD').items():
 old=src.getObject(n).Shape
 assert abs(s.Volume-old.Volume)<.001 and abs(s.common(old).Volume-s.Volume)<.001,n
A.closeDocument(src.Name)
horn=read_shapes('Horn_Aluminum_25T')['AluminumHorn']
assert b.common(horn).Volume<.001
# Native link with a joint transform; no geometry changes in the library source.
import tempfile
work=tempfile.TemporaryDirectory();linked_path=str(Path(work.name)/'ComponentLinkTest.FCStd')
a=A.newDocument('ComponentLinkTest');a.saveAs(linked_path);link=link_component(a,'Horn_Aluminum_25T','SampleHorn',A.Placement(V(10,20,30),A.Rotation()))
assert link.LinkedObject.Name=='Component' and (link.LinkPlacement.Base-V(10,20,30)).Length<.001
a.save();A.closeDocument(a.Name)
a=A.openDocument(linked_path);assert a.getObject('SampleHorn').LinkedObject.Name=='Component'
A.closeDocument(a.Name);work.cleanup()
for d in list(A.listDocuments().values()):A.closeDocument(d.Name)
report['readback']=checks;report['prior_servo_geometry_matches']=True;report['servo_horn_overlap_mm3']=round(b.common(horn).Volume,6);report['native_link_test']=True
(H/'verification.json').write_text(json.dumps(report,indent=2));print('PASS',len(checks),'FCStd+STEP; old body match; native link')
