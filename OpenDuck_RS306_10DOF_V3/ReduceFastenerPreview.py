"""Decimate only the external preview mesh of each repeated detailed fastener.
FCStd retains the complete library geometry. Use after RemoveAntennaeAndSyncFasteners.
"""
import FreeCAD as A,Part,Mesh,MeshPart,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'Components'))
from load_component import _document
d=A.openDocument(str(H/'Draft.FCStd'));br=json.load(open('Draft_build.json'));update=br['antenna_fastener_update']
models=json.load(open('Draft_mesh.json'));by={m['name']:m for m in models};V=A.Vector
cache={}
for q in update['visuals']+br.get('neck_direct_mount',{}).get('visuals',[]):
 ident=q['component_id'];doc=None
 if ident not in cache:
  doc,opened=_document(ident)
  data={}
  for o in doc.Objects:
   if o.Name=='SocketHead':
    # Use the library's analytic head with real blind hex socket, trimmed
    # from CollisionEnvelope. Generic mesh decimation can collapse/fill the
    # small hex recess; never decimate a socket head this way.
    body=doc.getObject('CollisionEnvelope').Shape
    h=body.common(Part.makeBox(20,20,10,A.Vector(-10,-10,-.15)))
    assert h.isValid() and len(h.Solids)==1
    ht=2. if ident.startswith('Screw_M2') else 3.
    assert h.common(Part.makeCylinder(.35,.3,A.Vector(0,0,ht-.3))).Volume<1e-7
    m=MeshPart.meshFromShape(Shape=h,LinearDeflection=.045,AngularDeflection=.20,Relative=False);name='head'
   elif o.Name in ('DetailedHexNut','HelicalThread'):
    m=o.Mesh.copy();name='thread' if o.Name=='HelicalThread' else 'nut'
   else:continue
   cnt=m.CountFacets
   for err in (() if name=='head' else (.025,.04,.055)):
    candidate=m.copy();candidate.decimate(err,.95)
    if candidate.isSolid() and candidate.CountFacets<cnt:
     m=candidate;cnt=m.CountFacets
    if cnt<3500:break
   assert m.isSolid()
   print(ident,name,cnt,flush=True);data[name]=m
  if opened:A.closeDocument(doc.Name)
  cache[ident]=data
 t=A.Placement(V(*q['seat_mm']),A.Rotation(V(0,0,1),V(*q['axis'])))
 data=cache[ident]
 items=[(q['head'],'nut' if ident.startswith('Nut') else 'head')]
 if q['thread'] and not ident.startswith('Nut'):items.append((q['proxy']+'_Thread','thread'))
 for name,key in items:
  m=data[key].copy();m.Placement=t.multiply(m.Placement);vs,fs=m.Topology
  by[name].update(v=[list(v) for v in vs],f=[list(f) for f in fs])
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
print('PREVIEW',sum(len(m['f']) for m in models),flush=True)
