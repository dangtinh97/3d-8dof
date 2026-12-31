"""Current CAD socket and patched antenna-hole spot checks."""
import FreeCAD as A,Part,Mesh,json,math
from pathlib import Path
import numpy as np
import hashlib
def project(m,axis,sign,step=.5,grid=None):
 v=np.array(m['v']); uv=[k for k in range(3) if k!=axis]; p=v[:,uv]; h=v[:,axis]*sign
 low=np.floor(p.min(0)); high=np.ceil(p.max(0)); xs=np.arange(low[0]+.173,high[0],step); ys=np.arange(low[1]+.289,high[1],step)
 if grid is not None:xs,ys=grid
 layers=np.full((len(ys),len(xs),16),np.nan)
 count=np.zeros(layers.shape[:2],int)
 for ids in m['f']:
  a,b,c=p[ids]; hb=h[ids]; den=np.cross(b-a,c-a)
  if abs(den)<1e-12:continue
  lo=np.minimum.reduce([a,b,c]); hi=np.maximum.reduce([a,b,c])
  ix=np.flatnonzero((xs>=lo[0])&(xs<=hi[0]));iy=np.flatnonzero((ys>=lo[1])&(ys<=hi[1]))
  if not len(ix) or not len(iy):continue
  X,Y=np.meshgrid(xs[ix]-a[0],ys[iy]-a[1]); u=(X*(c[1]-a[1])-Y*(c[0]-a[0]))/den;w=((b[0]-a[0])*Y-(b[1]-a[1])*X)/den
  ok=(u>=-1e-8)&(w>=-1e-8)&(u+w<=1+1e-8)
  i,j=np.where(ok); i=iy[i];j=ix[j];k=count[i,j];active=k<16
  layers[i[active],j[active],k[active]]= (hb[0]+u[ok]*(hb[1]-hb[0])+w[ok]*(hb[2]-hb[0]))[active];count[i,j]+=1
 layers.sort(axis=2)
 # exterior opposite sign, first segment as approached from exterior
 thick=layers[:,:,1]-layers[:,:,0]
 inner=np.nanmax(layers,axis=2)
 outer=layers[:,:,0]
 return xs,ys,thick,outer,inner,layers

H=Path(__file__).resolve().parent;d=A.openDocument(str(H/'Draft.FCStd'));br=json.load(open('Draft_build.json'));up=br['antenna_fastener_update'];V=A.Vector
assert all(d.getObject(n) is None for n in up['removed_objects'])
assert d.getObject('ODM_head').Mesh.isSolid()
assert len(d.getObject('ODM_head').Mesh.getSeparateComponents())==1
# Actual CAD head sockets must be open from the outward side, not solid discs.
socket_count=0
neck=br.get('neck_direct_mount',{})
all_visuals=up['visuals']+neck.get('visuals',[])
for q in all_visuals:
 if not q['component_id'].startswith('Screw'):continue
 o=d.getObject(q['head']);s=o.Shape;seat=V(*q['seat_mm']);axis=V(*q['axis'])
 ht=2 if q['component_id'].startswith('Screw_M2') else 3
 # Small axial probe into center of hex socket, last 0.3 mm of head.
 # Compare actual direction and recess, not just color/render.
 probe=Part.makeCylinder(.35,.3,seat+axis*(ht-.3),axis)
 outer=Part.makeCylinder(.15,.3,seat+axis*(ht-.3)+A.Rotation(V(0,0,1),axis).multVec(V(1.4 if ht==2 else 2.2,0,0)),axis)
 assert s.common(probe).Volume<1e-7,(o.Name,'socket solid')
 assert s.common(outer).Volume>0.01,(o.Name,'wrong axis or head location')
 socket_count+=1
assert socket_count==64+(4 if neck else 0)
print('verified',socket_count,'open sockets actual CAD',flush=True)
m=next(q for q in json.load(open('Draft_mesh.json')) if q['name']=='ODM_head')
patch_checks=[]
for sg in (-1,1):
 x,y,t,o,i,l=project(m,0,sg,.25)
 X,Y=np.meshgrid(x,y);mask=(X>=53.5)&(X<=62)&(Y>=239)&(Y<=246)
 assert np.isfinite(t[mask]).all() and np.min(t[mask])>2.05,(sg,np.min(t[mask]))
 expected=np.array([.28125,.2525252,-122.949924])
 dev=np.max(np.abs(o[mask]-(expected[0]*X[mask]+expected[1]*Y[mask]+expected[2])))
 print('antenna side',sg,'min sampled wall',np.min(t[mask])/math.sqrt(1+expected[0]**2+expected[1]**2),'outer max shift',dev,'mm',flush=True)
 assert dev<.08
 patch_checks.append(dict(side=sg,min_sampled_normal_wall_mm=float(np.min(t[mask])/math.sqrt(1+expected[0]**2+expected[1]**2)),outer_max_shift_mm=float(dev),samples=int(mask.sum())))
visuals=[o for o in d.Objects if o.TypeId=='Mesh::Feature' and getattr(o,'MechanicalRole','')=='visual_fastener']
assert len(visuals)==28+(8 if neck else 0) and all(o.Mesh.isSolid() for o in visuals)
all_hidden=up['hidden_proxies']+neck.get('hidden_proxies',[])
assert all(getattr(d.getObject(n),'VisualHidden','')=='true' for n in all_hidden)
out=dict(source='Draft.FCStd',sha256=hashlib.sha256((H/'Draft.FCStd').read_bytes()).hexdigest(),antennae_removed=up['removed_objects'],antenna_patches=patch_checks,actual_cad_open_hex_sockets=socket_count,closed_visual_thread_and_nut_meshes=len(visuals),hidden_collision_proxies=len(all_hidden))
(H/'Draft_antenna_fasteners_checks.json').write_text(json.dumps(out,indent=2))
print('PASS',flush=True)
