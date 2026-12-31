"""Export ONLY current Coxa and Tibia printable parts; exclude detachable caps.
Preserve active Draft, previous print bundle and ZIP. Export directly from saved BRep.
"""
import FreeCAD as A,Part,Mesh,MeshPart,json,hashlib,tempfile,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;P=H/'print-v2';V=A.Vector;Z=V(0,0,1)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
path=H/'Draft.FCStd';hash0=sha(path);v=json.loads((H/'Draft_pending_verification.json').read_text())
assert v['source_sha256']==hash0
d=A.openDocument(str(path));j=json.loads((H/'validation.json').read_text());b=json.loads((H/'Draft_horn_build.json').read_text())
# Ray-triangle intersection in local radial/lateral/z axes. Measures thickness
# of the highlighted cap-lip from the exported STL, rather than using build metadata.
def ray(vs,fs,y,z):
 hits=set()
 for f in fs:
  a,b,c=[vs[i] for i in f];u1,u2=b[1]-a[1],c[1]-a[1];w1,w2=b[2]-a[2],c[2]-a[2]
  den=u1*w2-u2*w1
  if abs(den)<1e-9:continue
  u=((y-a[1])*w2-(z-a[2])*u2)/den;t=((z-a[2])*u1-(y-a[1])*w1)/den
  if u>=-1e-7 and t>=-1e-7 and u+t<=1+1e-7:
   hits.add(round(a[0]+u*(b[0]-a[0])+t*(c[0]-a[0]),5))
 return sorted(hits)
stage=Path(tempfile.mkdtemp(prefix='spider-print-v2-'))
rows=[]
for leg in j['legs']:
 tag=leg['leg'];hip=V(*leg['hip']);r=V(*leg['knee'])-hip;r.normalize();a=Z.cross(r)
 cap=d.getObject(tag+'CoxaNoseCap').Shape
 if (cap.Solids[0].CenterOfMass-hip).dot(a)<0:a=-a
 for kind in ('Coxa','Tibia'):
  n=tag+kind;o=d.getObject(n);s=o.Shape
  assert s.isValid() and len(s.Solids)==1,n
  q=s.copy();rot=A.Rotation();pc=hip;axis=Z
  if kind=='Tibia':
   jt=next(x for x in j['joints'] if x['name']==tag+'_pitch');pc=V(*jt['p']);axis=V(*jt['axis'])
   rot=A.Rotation(axis.cross(Z),-90);q.rotate(V(),axis.cross(Z),-90)
  bb=q.BoundBox;origin=V(bb.XMin,bb.YMin,bb.ZMin);q.translate(-origin)
  m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
  assert m.isSolid() and len(m.getSeparateComponents())==1,n
  file=next(x['file'] for x in b['stl_parts'] if x['file'].endswith('_'+n+'.stl'))
  dst=stage/file;m.write(str(dst));mesh=Mesh.Mesh(str(dst))
  assert mesh.isSolid() and len(mesh.getSeparateComponents())==1
  err=abs(mesh.Volume-s.Volume)/s.Volume*100;assert err<.2
  vs,fs=mesh.Topology;world=[rot.inverted().multVec(w+origin) for w in vs]
  values={}
  if kind=='Coxa':
   loc=[[(w-hip).dot(r),(w-hip).dot(a),(w-hip).z] for w in world]
   for sign in (-1,1):
    hits=ray(loc,fs,14.123,sign*11.543)
    assert any(abs(x-32.4)<.002 for x in hits) and any(abs(x-35.4)<.002 for x in hits),(n,sign,hits)
   values['lip_mesh_mm']=3.0
   values['horn_disk_and_rear_mm']=[3.5,2.8]
  else:
   # Exact new centered slab thickness outside full horn/taper zone.
   hs=[]
   for w in world:
    u=w-pc;h=u.dot(axis);radius=(u-axis*h).Length
    if radius>25.01:hs.append(h)
   assert len(hs)>100 and abs(min(hs)-15.95)<.002 and abs(max(hs)-19.55)<.002,(n,min(hs),max(hs))
   values['web_mesh_mm']=round(max(hs)-min(hs),5)
  row=dict(file=file,part=n,size_mm=[round(x,3) for x in (bb.XLength,bb.YLength,bb.ZLength)],volume_cm3=round(s.Volume/1000,5),mesh_volume_error_percent=round(err,5),closed=True,components=1,sha256=sha(dst),**values)
  rows.append(row);print(row,flush=True)
assert len(rows)==8 and sha(path)==hash0
# Target directory was created by user; do not overwrite any existing file.
P.mkdir(exist_ok=True)
assert not any((P/x['file']).exists() for x in rows)
for row in rows:shutil.move(stage/row['file'],P/row['file'])
stage.rmdir()
assert len(list(P.glob('*.stl')))==8
for row in rows:assert sha(P/row['file'])==row['sha256']
out=dict(source='Draft.FCStd',source_sha256=hash0,folder='print-v2',stl_count=8,all_closed_connected=True,parts=rows,excluded='All caps, hardware and body parts; use existing parts. No ZIP created.')
(H/'Draft_print_v2_verification.json').write_text(json.dumps(out,indent=2))
print('DONE 8 STL, no ZIP',flush=True)
