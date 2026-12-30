"""Subtract cavities from actual source STL solids. Never replace exterior
with a generated lookalike. Original input mesh preserved under Reference."""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, math, json, time, itertools
H=Path(__file__).resolve().parent
P=H/'Reference/ODM/print'; OUT=H/'Reference/ODM/light'
OUT.mkdir(exist_ok=True)
V=A.Vector
X=V(1,0,0);Y=V(0,1,0);Z=V(0,0,1)
def solid(m):
 s=Part.Shape()
 s.makeShapeFromMesh(m.Topology,.035)
 assert len(s.Shells)==1
 s=Part.makeSolid(s.Shells[0]).removeSplitter()
 assert s.isValid() and len(s.Solids)==1
 return s
def planes(m):
 v,fs=m.Topology; bins={}
 for a,b,c in fs:
  p,q,r=v[a],v[b],v[c]
  n=(q-p).cross(r-p);area=n.Length
  if area<1e-7:continue
  n=n/area;d=n.dot(p)
  k=tuple(round(x,3) for x in n)+(round(d,1),)
  if k in bins:bins[k][0]+=area
  else:bins[k]=[area,n,d]
 out=[]
 for area,n,d in sorted(bins.values(),key=lambda x:-x[0])[:90]:
  ma=max(n.dot(x) for x in v)
  if ma-d<.28 and not any(n.dot(a)>.99998 for a,b in out):out.append((n,ma))
 for n in (X,-X,Y,-Y,Z,-Z):
  if not any(n.dot(a)>.99998 for a,b in out):out.append((n,max(n.dot(x) for x in v)))
 return out
def polytope(ps):
 pts=[]
 for (a,da),(b,db),(c,dc) in itertools.combinations(ps,3):
  det=a.dot(b.cross(c))
  if abs(det)<1e-7:continue
  p=(b.cross(c)*da+c.cross(a)*db+a.cross(b)*dc)/det
  if all(n.dot(p)<=d+.0002 for n,d in ps) and not any((p-q).Length<.0003 for q in pts):pts.append(p)
 faces=[]
 for n,d in ps:
  vv=[p for p in pts if abs(n.dot(p)-d)<.001]
  if len(vv)<3:continue
  ce=sum(vv,V())/len(vv);u=(vv[0]-ce);u.normalize();w=n.cross(u)
  vv.sort(key=lambda p:math.atan2((p-ce).dot(w),(p-ce).dot(u)))
  try: f=Part.Face(Part.makePolygon(vv+[vv[0]]))
  except Exception:continue
  if f.Area>.00001:faces.append(f)
 s=Part.makeSolid(Part.makeShell(faces))
 if s.Volume<0:s.reverse()
 assert s.isValid() and len(s.Solids)==1,(len(pts),len(faces),s.isValid())
 return s
def inner(m,opendir,t,margin=0):
 ps=planes(m)
 pp=[]
 for n,d in ps:
  if n.dot(opendir)>.92:off=-8
  else:off=t
  # front/back perimeter and bolt islands; thicker return flange than exterior skin
  if margin and abs(n.dot(opendir))<.25:off=max(off,margin)
  pp.append((n,d-off))
 return polytope(pp)
def pockets(n,m):
 if n=='body_front':
  # The original panel occupies x55..65. Keep front skin 2.4mm pre-scale
  # and edge fasteners, cut central pocket from interior.
  return Part.makeBox(12,91,122,V(49,-45.5,-90)).common(inner(m,-X,2.5,5))
 if n=='body_back':
  # Open towards internal trunk; preserve outside skin and seam perimeter.
  return inner(m,X,3.1,3.6)
 if n=='body_middle_bottom':
  c=inner(m,Z,2.7)
  # Keep four exact mounting bosses and front/back seam ribs.
  for x in (-10,10):
   for y in (-10,10):c=c.cut(Part.makeCylinder(6.6,40,V(x,y,-105),Z))
  return c
 if n=='body_middle_top':
  return inner(m,-Z,2.7)
 if n=='head':
  # Keep eye front plate (~4mm); roof and side interior only.
  c=inner(m,-Z,2.6)
  c=c.cut(Part.makeBox(45,245,95,V(114,-122,-10+109.71)))
  return c
 raise ValueError(n)
report=[]
for n in ['body_front','body_back','body_middle_bottom','body_middle_top','head']:
 t=time.time();m=Mesh.Mesh(str(P/(n+'.stl')));before=m.Volume
 try:
  print('Start',n,'volume',before,flush=True)
  cutter=pockets(n,m);s=solid(m)
  print('BRep',n,len(s.Faces),'cut start',flush=True)
  s=s.cut(cutter).removeSplitter()
  assert s.isValid() and len(s.Solids)==1 and s.Volume<before*.99
  out=MeshPart.meshFromShape(Shape=s,LinearDeflection=.10,AngularDeflection=.2,Relative=False)
  assert out.isSolid()
  out.write(str(OUT/(n+'.stl')))
  report.append(dict(part=n,original_cm3=before*.8**3/1000,light_cm3=out.Volume*.8**3/1000,percent_reduced=round(100*(1-out.Volume/before),2),status='lightened'))
  print('DONE',n,report[-1],round(time.time()-t,1),flush=True)
 except Exception as ex:
  print('FALLBACK',n,str(ex),flush=True)
  m.write(str(OUT/(n+'.stl')));report.append(dict(part=n,original_cm3=before*.8**3/1000,light_cm3=before*.8**3/1000,percent_reduced=0,status='original_fallback',reason=str(ex)))
 (H/'shell_lightening.json').write_text(json.dumps(report,indent=2))
