"""Compare 0.5 mm ray samples in new pockets to the saved pre-edit tessellation.
Usage: FreeCAD Python CheckOptimisedShellDraft.py <directory with old Draft_mesh.json>.
Checks local skin thickness and outer-face shift; not a global thickness certification.
"""
from pathlib import Path
import numpy as np,json,hashlib,sys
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

H=Path(__file__).resolve().parent; B=Path(sys.argv[1]).resolve()
old=json.loads((B/'Draft_mesh.json').read_text());new=json.loads((H/'Draft_mesh.json').read_text())
br=json.loads((H/'Draft_build.json').read_text());plans=json.loads((H/'ShellLighteningPlan.json').read_text())
previous={m['name']:m for m in old};current={m['name']:m for m in new}
up=br.get('antenna_fastener_update',{})
neck=br.get('neck_direct_mount',{})
allowed_removed=set(up.get('removed_objects',[])+up.get('hidden_proxies',[])+neck.get('removed_objects',[]))
allowed_added={m['name'] for m in new if m.get('role')=='fastener_visual'}
assert set(previous)-set(current)==allowed_removed
assert set(current)-set(previous)==allowed_added
foot_changes={'LFoot','RFoot','LTPUSole','RTPUSole'} if br.get('smooth_foot') else set()
neck_changes={'FixedNeck'} if neck else set()
horn_changes={x['part'] for x in br.get('horn_pocket_205mm',{}).get('parts',[])}
horn_changes|={n for n in previous if n.endswith('_AlHorn')}
unchanged=[n for n in previous if n in current and n not in plans and n not in foot_changes and n not in neck_changes and n not in horn_changes]
assert all(previous[n]==current[n] for n in unchanged)
tests=[]
for n,pockets in plans.items():
 for axis,sign in sorted({(q['axis'],q['sign']) for q in pockets}):
  x,y,t0,o0,i0,l0=project(previous[n],axis,sign,.5)
  xx,yy,t1,o1,i1,l1=project(current[n],axis,sign,.5,grid=(x,y))
  assert np.array_equal(x,xx) and np.array_equal(y,yy)
  X,Y=np.meshgrid(x,y)
  patches=[]
  # Surface in projected pocket area (with 0.5 mm margin) must not shift
  # and first solid segment must stay above specified target.
  for p in pockets:
   if (axis,sign)!=(p['axis'],p['sign']):continue
   a,b,c,d=p['bounds'];region=(X>=a+.5)&(X<=b-.5)&(Y>=c+.5)&(Y<=d-.5)
   assert region.any() and np.isfinite(t0[region]).all() and np.isfinite(t1[region]).all(),n
   oa,ob,oc=p['outer'];scale=np.sqrt(1+oa**2+ob**2)
   outer_dev=float(np.max(abs(o1[region]-o0[region])))
   skin=float(np.min(t1[region])/scale)
   assert outer_dev<.05 and skin>=p['target']-.035,(n,outer_dev,skin,p['target'])
   patches.append(dict(bounds_mm=p['bounds'],samples=int(region.sum()),outer_shift_max_mm=round(outer_dev,4),minimum_sampled_normal_skin_mm=round(skin,4),target_skin_mm=p['target']))
  tests.append(dict(part=n,axis=axis,sign=sign,pockets=patches))
  print(n,axis,sign,'pocket sample min',min(q['minimum_sampled_normal_skin_mm'] for q in patches),flush=True)
out=dict(source='Draft.FCStd',sha256=hashlib.sha256((H/'Draft.FCStd').read_bytes()).hexdigest(),unchanged_mesh_models=len(unchanged),changed_mesh_models=len(plans),grid_step_mm=.5,checks=tests)
(H/'Draft_lightening_checks.json').write_text(json.dumps(out,indent=2))
print('PASS',len(tests),'projections',len(unchanged),'untouched models',flush=True)
