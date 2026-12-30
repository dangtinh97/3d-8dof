import FreeCAD as A,Part,Mesh,json
from pathlib import Path
H=Path(__file__).resolve().parent
d=A.openDocument(str(H/'OpenDuck_RS306_10DOF_V3.FCStd'))
parts=[o for o in d.Objects if o.TypeId=='Part::Feature']
shell=[o for o in d.Objects if o.TypeId=='Mesh::Feature']
stls=list((H/'STL').rglob('*.stl'))+list((H/'FitTests').glob('*.stl'))
step=Part.read(str(H/'Core_RS306_10DOF.step'))
r=dict(fcstd_objects=len(d.Objects),parts=len(parts),mesh_shell_parts=len(shell),servos=sum(o.MechanicalRole=='servo' for o in parts),horns=sum(o.MechanicalRole=='horn' for o in parts),all_brep_valid=all(o.Shape.isValid() for o in parts),all_shell_mesh_solid=all(o.Mesh.isSolid() for o in shell),stls=len(stls),all_stl_solid=all(Mesh.Mesh(str(x)).isSolid() for x in stls),step_solids=len(step.Solids),step_valid=step.isValid(),neutral_intersections=json.loads((H/'validation.json').read_text())['core_intersections_mm3'],shell_crossings=json.loads((H/'shell_crossings.json').read_text()),motion_samples=len(json.loads((H/'motion_samples.json').read_text())),motion_samples_clear=sum(not x['core'] and not x['shell'] for x in json.loads((H/'motion_samples.json').read_text())))
assert r['servos']==10 and r['horns']==10 and r['all_brep_valid'] and r['all_shell_mesh_solid'] and r['all_stl_solid'] and r['step_valid'] and not r['neutral_intersections'] and not r['shell_crossings'] and r['motion_samples']==r['motion_samples_clear']==60,r
(H/'export_verification.json').write_text(json.dumps(r,indent=2))
print(r)
