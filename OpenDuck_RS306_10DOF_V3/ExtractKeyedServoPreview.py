"""Generate CAD-derived local exploded preview data from the actual keyed hip cup."""
from pathlib import Path
import FreeCAD as A,Part,json
H=Path(__file__).resolve().parent;V=A.Vector
d=A.openDocument(str(H/'Draft.FCStd'));j=json.load(open(H/'validation.json'))['joints']['L'][0]
a=V(*j['axis']);n=V(0,-1,0);t=A.Placement(V(*j['center_mm']),A.Rotation(a,n.cross(a),n,'ZXY'))
def tr(s,t):s=s.copy();s.Placement=t.multiply(s.Placement);return s
def box(x,y,z,w,dd,h):return Part.makeBox(w,dd,h,V(x,y,z))
local=tr(d.getObject('TrunkFrame').Shape,t.inverse())
coupon=local.common(box(-18,-13.3,-30,36,26.6,20)).removeSplitter()
cap=tr(d.getObject('L1ServoCap').Shape,t.inverse())
rear=box(-13.2,-10.3,-27.0,1.8,20.6,13.0).fuse(box(-15.8,-10.3,-14.8,4.4,20.6,4.0)).cut(box(-13.05,-13,-23.15,1.65,26,9.4))
front=box(11.4,-10.3,-27.0,1.8,20.6,13.0).cut(box(11.39,-13,-23.15,1.66,26,16.6))
# Use actual intersection; separate display colors highlight locating strips.
rail=coupon.common(rear.fuse(front)).removeSplitter();body=coupon.cut(rail).removeSplitter()
ref=A.openDocument(str(H/'Reference/RS306MD_Reference_RevB.FCStd'))
models=[]
def add(name,s,color,role):
 vs,fs=s.tessellate(.16);models.append(dict(name=name,role=role,label=name,color=color,v=[list(v) for v in vs],f=[list(f) for f in fs]))
add('Cradle',body,[.22,.26,.30],'mount');add('KeyedPocket',rail,[.14,.59,.75],'key');add('Cap',cap,[.43,.48,.54],'cap')
for name in ['MotorCase','OutputCover','RearCover','FrontRaised','RearRaised']:
 add(name,ref.getObject(name).Shape,[1,.61,.09] if 'Raised' in name else [.13,.16,.20],'raised' if 'Raised' in name else 'servo')
(H/'Draft_KeyPreviewMesh.json').write_text(json.dumps(models,separators=(',',':')))
