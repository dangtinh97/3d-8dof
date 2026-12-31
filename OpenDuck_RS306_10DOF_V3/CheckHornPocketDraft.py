"""Reopen the delivered Draft and print meshes; measure nominal pocket and tessellation chords."""
import FreeCAD as A, Part, Mesh, math,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector
d=A.openDocument(str(H/'Draft.FCStd'));j=json.load(open(H/'validation.json'))['joints']
def wall_mesh(m,p,a):
 vs,fs=m.Topology
 # wall edges whose endpoints are on the actual 10.5 mm radius at z=0 or 2.0
 ring={}; hs=[]
 for idx,v in enumerate(vs):
  w=v-p;h=w.dot(a);r=w-a*h
  if -.002<=h<=2.002 and abs(r.Length-10.5)<.002:ring[idx]=r; hs.append(h)
 assert len(ring)>100 and abs(min(hs))<.002 and abs(max(hs)-2.)<.002,(len(ring),min(hs),max(hs))
 rmin=10.5;edges=0
 for f in fs:
  if not all(k in ring for k in f):continue
  for i,k in enumerate(f):
   u=ring[k];v=ring[f[(i+1)%3]];w=v-u
   t=max(0,min(1,-u.dot(w)/w.dot(w))) if w.Length>1e-8 else 0
   rmin=min(rmin,(u+w*t).Length);edges+=1
 assert edges>100 and 2*rmin>=20.97,(edges,2*rmin)
 return round(2*rmin,5)
res=[]
for side in 'LR':
 for i,n in enumerate(('YawRoll','RollPitch','Thigh','Shin','Foot')):
  o=d.getObject(side+n);s=o.Shape;p=V(*j[side][i]['center_mm']);a=V(*j[side][i]['axis'])
  assert s.isValid() and len(s.Solids)==1
  radii=[]
  for f in s.Faces:
   c=f.Surface
   if isinstance(c,Part.Cylinder) and abs(c.Axis.dot(a))>.9999 and (c.Center-p).cross(a).Length<1e-5:
    xs=[(v.Point-p).dot(a) for v in f.Vertexes]
    radii.append((round(c.Radius,5),round(min(xs),5),round(max(xs),5)))
  assert (10.5,14.,16.) in radii and (3.,16.,20.) in radii,(o.Name,radii)
  # Four true Ø3.3 bores through the entire remaining 4mm floor.
  sg=1 if side=='L' else -1;n=V(*[(0,-1,0),(-sg,0,0),(0,0,-1),(0,0,-1),(0,0,-1)][i]);u=a.cross(n)
  for x in (-1,1):
   for y in (-1,1):
    c=p+(n*x+u*y)*7./math.sqrt(2)+a*16
    bore=Part.makeCylinder(1.649,4,c,a)
    assert s.common(bore).Volume<.0001,o.Name
  hole_centres=[]
  for f in s.Faces:
   g=f.Surface
   if isinstance(g,Part.Cylinder) and abs(g.Radius-1.65)<1e-5 and abs(g.Axis.dot(a))>.99999:
    w=g.Center-p;off=w-a*w.dot(a)
    if 5<off.Length<9:
     assert abs(off.Length-7)<1e-5,(o.Name,off.Length)
     zz=[(v.Point-p).dot(a) for v in f.Vertexes]
     assert abs(min(zz)-16)<1e-5 and abs(max(zz)-20)<1e-5
     hole_centres.append(list(p+off))
  assert len(hole_centres)==4,(o.Name,len(hole_centres))
  b=s.BoundBox
  p0=p+a*14.-V(b.XMin,b.YMin,b.ZMin)
  m=Mesh.Mesh(str(P/(o.Name+'.stl')))
  assert m.isSolid() and len(m.getSeparateComponents())==1
  md=wall_mesh(m,p0,a)
  res.append(dict(part=o.Name,diameter_mm=21.0,depth_mm=2.0,pcd_mm=14.0,through_bores_mm=3.3,hole_centres_mm=hole_centres,outer_disk_mm=25.,stl_min_wall_chord_diameter_mm=md))
  print(o.Name,'exact Ø21.0 x 2.0, mesh min',md,flush=True)
coupon=Mesh.Mesh(str(P/'FitTests'/'03_HornFace.stl'));assert coupon.isSolid() and len(coupon.getSeparateComponents())==1
cm=wall_mesh(coupon,V(12.5,12.5,0),V(0,0,1))
out=dict(source='Draft.FCStd',sha256=hashlib.sha256((H/'Draft.FCStd').read_bytes()).hexdigest(),checked_pockets=res,fit_coupon_min_wall_chord_diameter_mm=cm,notes='Measured CAD and STL, not printed size; actual fit depends on printer/material.')
(H/'Draft_horn_pocket_verification.json').write_text(json.dumps(out,indent=2))
print('PASS',len(res),'pockets + coupon',cm,flush=True)
