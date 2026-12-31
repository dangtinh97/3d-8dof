"""Verify the saved direct head mount, not the pre-export CAD in memory."""
from pathlib import Path
import FreeCAD as A,Part,Mesh,json,hashlib,math,sys
H=Path(__file__).resolve().parent
d=A.openDocument(str(H/'Draft.FCStd'));r=json.loads((H/'Draft_build.json').read_text())['neck_direct_mount']
V=A.Vector;Z=V(0,0,1);n=d.getObject('FixedNeck').Shape;pm=d.getObject('ODM_head_bot_sheet').Mesh
assert n.isValid() and len(n.Solids)==1 and pm.isSolid() and len(pm.getSeparateComponents())==1
assert all(d.getObject(name) is None for name in r['removed_objects'])
assert abs(n.BoundBox.XLength-44)<.01 and abs(n.BoundBox.YLength-41)<.01
p=Part.Shape();p.makeShapeFromMesh(pm.Topology,.001)
# The saved plate is a closed mesh; use a re-sewn BRep for local probes if
# valid, else use exact validated source BRep during build + mesh checks here.
assert len(p.Shells)==1
p=Part.makeSolid(p.Shells[0]);assert p.isValid(), 'Re-sewn reinforced plate invalid'
assert abs(n.BoundBox.ZMax-p.BoundBox.ZMin)<.005
zf=n.BoundBox.ZMax;zp=p.BoundBox.ZMin
contact=n.translated(V(0,0,zp-zf+.05)).common(p)
assert len(contact.Solids)==4 and abs(contact.Volume/.05-r['bearing_area_mm2'])<1.0
tests=[]
for i,(x,y) in enumerate([(x,y) for x in (-16,16) for y in (-14.5,14.5)],1):
 probe=Part.makeCylinder(1.6,10,V(x,y,224.1))
 assert probe.common(n).Volume<.001 and probe.common(p).Volume<.001
 bolt=d.getObject('NeckMount'+str(i)+'Bolt').Shape
 nut=d.getObject('NeckMount'+str(i)+'Nut').Shape
 nut_overlap=nut.common(p).Volume
 assert bolt.common(n).Volume<.01 and bolt.common(p).Volume<.01 and nut_overlap<.01
 assert bolt.common(nut).Volume<.005
 assert d.getObject('NeckMount'+str(i)+'Bolt_Visual').Shape.isValid()
 assert d.getObject('NeckMount'+str(i)+'Bolt_Thread').Mesh.isSolid()
 assert d.getObject('NeckMount'+str(i)+'Nut_Visual').Mesh.isSolid()
 tests.append(dict(x=x,y=y,ok=True,nut='NeckMount'+str(i)+'Nut',nut_seat_overlap_mm3=round(nut_overlap,7)))
for name in ['FixedNeck.stl','ODM_head_bot_sheet.stl']:
 m=Mesh.Mesh(str(H/'Print_Draft'/name));assert m.isSolid() and len(m.getSeparateComponents())==1
base=[]
for x in (-9.5,9.5):
 for y in (-9.5,9.5):
  tool=Part.makeCylinder(1.5,60,V(x,y,175.81))
  overlap=tool.common(n).Volume;assert overlap<.01
  base.append(round(overlap,5))
cable=Part.makeBox(12,8,33,V(-6,13,203))
assert cable.common(n).Volume<.001 and cable.common(p).Volume<.001
out=dict(source='Draft.FCStd',sha256=hashlib.sha256((H/'Draft.FCStd').read_bytes()).hexdigest(),valid_single_neck_brep=True,valid_closed_connected_head_plate=True,neck_bounds_mm=[round(v,3) for v in (n.BoundBox.XLength,n.BoundBox.YLength,n.BoundBox.ZLength)],bearing_area_probe_mm2=round(contact.Volume/.05,2),bolt_fit=tests,base_driver_overlap_mm3=base,cable_proxy_mm=[12,8],new_stls_closed_connected=True)
(H/'Draft_neck_verification.json').write_text(json.dumps(out,indent=2))
print('PASS',out,flush=True)
