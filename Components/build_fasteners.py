"""M2/M3 standard-size fasteners with actual helical visual mesh.
Envelope BRep (hidden by default) provides accurate nominal mating/head geometry;
thread mesh is visual reference, not a thread manufacturing tool.
"""
import json,math
from pathlib import Path
import FreeCAD as A,Part,Mesh
from build_library import H,OUT,C,V,Z,cyl,metadata
import Import
M=60
metal=(.68,.70,.74)
def polygon(r,z,n=6):
 pts=[V(r*math.cos(2*math.pi*i/n+math.pi/6),r*math.sin(2*math.pi*i/n+math.pi/6),z) for i in range(n)]
 return Part.Face(Part.makePolygon(pts+[pts[0]]))
def hexprism(af,h,z=0):
 return polygon(af/math.sqrt(3),z).extrude(V(0,0,h))
def revolve_profile(points, arcs=None):
 # points in the radial/axial section; explicit tangent arcs where provided.
 p=[V(x,0,z) for x,z in points];arcs=arcs or {}
 edges=[]
 for i,(u,v) in enumerate(zip(p,p[1:]+p[:1])):
  edges.append(Part.Arc(u,V(arcs[i][0],0,arcs[i][1]),v).toShape() if i in arcs else Part.makeLine(u,v))
 return Part.Face(Part.Wire(edges)).revolve(V(),Z,360).removeSplitter()
def hexwire(af,z):
 r=af/math.sqrt(3);pts=[V(r*math.cos(2*math.pi*i/6+math.pi/6),r*math.sin(2*math.pi*i/6+math.pi/6),z) for i in range(6)]
 return Part.makePolygon(pts+[pts[0]])
def shoulder(c):
 r=c['diameter']/2;f=.10 if c['diameter']==2 else .15
 return revolve_profile([(0,-f),(r,-f),(r+f,0),(0,0)],{1:(r+f*(1-math.sqrt(.5)),-f+f*math.sqrt(.5))})
def head(c,detail=False):
 r=c['head_diameter']/2;k=c['head_height'];s=c['hex_socket'];depth=c['socket_depth'];q=math.sqrt(.5)
 if not detail:
  # Analytic nominal envelope, no costly micro-grooves or lofted faces.
  # Full diameter at the contact face is deliberately conservative.
  h=Part.makeCylinder(r,k)
  rh=c['diameter']/2;f=.10 if c['diameter']==2 else .15
  h=h.fuse(Part.makeCone(rh,rh+f,f,V(0,0,-f)))
  return h.cut(hexprism(s,depth+.03,k-depth)).removeSplitter()
 if c['head_type']=='socket_cap':
  top=.16 if c['diameter']==2 else .22;bot=.08 if c['diameter']==2 else .12
  # Rounded rim instead of flat, sharp edge; nominal OD and height preserved.
  h=revolve_profile([(0,0),(r-bot,0),(r,bot),(r,k-top),(r-top,k),(0,k)],
    {1:(r-bot+bot*q,bot-bot*q),3:(r-top+top*q,k-top+top*q)})
  if detail:
   # Optional straight grip knurl, cut shallow and never expand OD.
   # Representative of a knurled socket cap screw, not a measured finish.
   count=32 if c['diameter']==2 else 40;d=.14 if c['diameter']==2 else .18
   offset=.018;bottom=bot+.10;topz=k-top-.10
   tools=[]
   for i in range(count):
    theta=2*math.pi*(i+.5)/count
    tools.append(Part.makeCylinder(d/2,topz-bottom,V((r+offset)*math.cos(theta),(r+offset)*math.sin(theta),bottom)))
   h=h.cut(Part.makeCompound(tools)).removeSplitter()
 else:
  # Button head with a gently rounded bottom rim and domed top profile.
  bot=.09
  h=revolve_profile([(0,0),(r-bot,0),(r,bot),(r,.25),(r*.43,k),(0,k)],
    {1:(r-bot+bot*q,bot-bot*q),3:(r*.86,k*.64)})
 # Recess has real six flats, blind bottom and a small mouth chamfer.
 blind=hexprism(s,depth+.03,k-depth)
 v=.10 if c['diameter']==2 else .14
 bevel=Part.makeLoft([hexwire(s,k-v),hexwire(s+2*v,k+.015)],True,False)
 h=h.cut(blind.fuse(bevel)).removeSplitter()
 # Round shoulder/under-head fillet enters the clearance-hole region.
 return h.fuse(shoulder(c)).removeSplitter()
def thread_r(d,p,phase,internal=False):
 # Truncated 60°-class metric profile, cosmetic only. A continuous helix, not rings.
 # For external: flat crest P/8, root flat around 1/4. Internal: opposing grooves.
 v=abs((phase+.5)%1-.5)*2
 f=1 if v<=.125 else 0 if v>=.75 else (0.75-v)/.625
 r=d/2
 return (r-.54*p+(.56*p)*f) if internal else (r-.60*p+(.60*p)*f)
def tris_for_rings(rings,reverse=False):
 fs=[]
 for a,b in zip(rings,rings[1:]):
  for i in range(M):
   j=(i+1)%M
   faces=[(a[i],a[j],b[j]),(a[i],b[j],b[i])]
   fs.extend([(u,w,v) for u,v,w in faces] if reverse else faces)
 return fs
def thread_mesh(c):
 d,p,l=c['diameter'],c['pitch'],c['length'];n=math.ceil(l/p*16);r=d/2
 rings=[]
 for k in range(n+1):
  z=-l+k*l/n;row=[]
  for i in range(M):
   th=2*math.pi*i/M;rr=thread_r(d,p,z/p-i/M)
   # Lead-in chamfer and short thread runout under head.
   rr=min(rr,r-.48*p+(z+l)*1.1) if z+l<p*.48 else rr
   if z>-.28*p:rr=max(rr,r-.6*p+(.6*p)*(1+z/(.28*p)))
   row.append(V(rr*math.cos(th),rr*math.sin(th),z))
  rings.append(row)
 f=tris_for_rings(rings)
 for i in range(M):
  j=(i+1)%M;f.extend([(V(0,0,-l),rings[0][j],rings[0][i]),(V(),rings[-1][i],rings[-1][j])])
 m=Mesh.Mesh(f);assert m.isSolid(),('thread mesh',c['label']);return m
def nuc(c):
 a,h,d,p=c['across_flats'],c['height'],c['diameter'],c['pitch'];r=a/math.sqrt(3);b=a/2;ch=.24 if d==2 else .34
 # Outer hex chamfer + real opening, simplified minor bore for collision.
 prism=hexprism(a,h)
 clip=Part.makeCone(b,r,ch).fuse(Part.makeCylinder(r,h-2*ch,V(0,0,ch))).fuse(Part.makeCone(r,b,ch,V(0,0,h-ch)))
 ri=d/2-.54*p
 solid=prism.common(clip).cut(Part.makeCylinder(ri,h+.1,V(0,0,-.05))).removeSplitter()
 # Nut detailed outer surface and internal thread, connected to top/bottom annuli.
 outer=[];inner=[];n=math.ceil(h/p*18)
 # Include the exact cone/hex intersections, reducing sawtooth edges.
 zs={round(k*h/n,8) for k in range(n+1)}|{round(ch,8),round(h-ch,8)}
 for i in range(M):
  th=2*math.pi*i/M;delta=(th+math.pi/6)%(math.pi/3)-math.pi/6
  zc=ch*(b/math.cos(delta)-b)/(r-b)
  zs.add(round(max(0,min(ch,zc)),8));zs.add(round(h-max(0,min(ch,zc)),8))
 for z in sorted(zs):
  ro=[];rn=[]
  for i in range(M):
   th=2*math.pi*i/M
   # Prism vertex angles 30°+60°k => face normals 0°,60°...
   delta=(th+math.pi/6)%(math.pi/3)-math.pi/6
   rr=min(b/math.cos(delta),b+(r-b)*min(1,z/ch,(h-z)/ch))
   ir=thread_r(d,p,z/p-i/M,True)
   ir=max(ir,d/2+0.12-min(z,h-z)*1.25)
   ro.append(V(rr*math.cos(th),rr*math.sin(th),z));rn.append(V(ir*math.cos(th),ir*math.sin(th),z))
  outer.append(ro);inner.append(rn)
 fs=tris_for_rings(outer)+tris_for_rings(inner,True)
 for i in range(M):
  j=(i+1)%M
  a0,b0=outer[0],inner[0];at,bt=outer[-1],inner[-1]
  fs.extend([(a0[i],b0[i],b0[j]),(a0[i],b0[j],a0[j]),(at[i],at[j],bt[j]),(at[i],bt[j],bt[i])])
 m=Mesh.Mesh(fs);assert m.isSolid(),c['label'];return solid,m
def prop(o,id,c,role):
 metadata(o,id,c,role);o.RGB=','.join(map(str,metal))
def build(id,c):
 d=A.newDocument(id);d.Label=c['label'];g=d.addObject('App::Part','Component');g.Label=c['label'];prop(g,id,c,'component')
 def feat(name,shape,role):
  o=d.addObject('Part::Feature',name);g.addObject(o);o.Shape=shape;assert shape.isValid() and len(shape.Solids)==1,(id,name)
  prop(o,id,c,role);return o
 def mesh(name,m):
  o=d.addObject('Mesh::Feature',name);g.addObject(o);o.Mesh=m;prop(o,id,c,'visual');return o
 if c['kind']=='screw':
  h=head(c);l=c['length'];r=c['diameter']/2
  sh=Part.makeCylinder(r,l,V(0,0,-l))
  # Head and full major-diameter shaft, deliberate conservative collision envelope.
  envelope=feat('CollisionEnvelope',h.fuse(sh).removeSplitter(),'hardware')
  feat('SocketHead',head(c,True),'visual');detail=mesh('HelicalThread',thread_mesh(c))
 else:
  s,m=nuc(c);envelope=feat('CollisionEnvelope',s,'hardware');detail=mesh('DetailedHexNut',m)
 d.recompute()
 p=OUT/(id+'.FCStd');d.saveAs(str(p));Import.export([envelope],str(p.with_suffix('.step')))
 bb=envelope.Shape.BoundBox
 r=dict(id=id,status=c['status'],files=[str(p.relative_to(H)),str(p.with_suffix('.step').relative_to(H))],size_xyz_mm=[round(bb.XLength,3),round(bb.YLength,3),round(bb.ZLength,3)],features=2 if c['kind']=='screw' else 1,detailed_mesh=True,mesh_facets=detail.Mesh.CountFacets,step_role='nominal collision envelope; no helical thread')
 if c['kind']=='screw':
  assert abs(bb.ZLength-(c['length']+c['head_height']))<1e-4 and abs(bb.XLength-c['head_diameter'])<1e-4
 else:assert abs(bb.ZLength-c['height'])<1e-4
 A.closeDocument(d.Name)
 print(id,r['size_xyz_mm'],r['mesh_facets'],flush=True);return r
if __name__=='__main__':
 path=H/'verification.json';j=json.loads(path.read_text());prior=[r for r in j['components'] if not C[r['id']].get('kind')]
 fs=[build(id,c) for id,c in C.items() if c.get('kind') in ('screw','nut')]
 j['components']=prior+fs;path.write_text(json.dumps(j,indent=2))
