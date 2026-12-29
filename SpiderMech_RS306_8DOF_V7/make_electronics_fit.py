"""Generate printed screw-pattern coupons and a CAD cropped detail for the preview."""
import FreeCAD as A,Part,MeshPart,json
from pathlib import Path
H=Path(__file__).resolve().parent
V=A.Vector;z=V(0,0,1)
d=A.openDocument(str(H/(H.name+'.FCStd')))
def rounded(x,y,h,w,l,t,r):
    s=Part.makeBox(w,l,t,V(x,y,h))
    ed=[e for e in s.Edges if (e.Vertexes[-1].Point-e.Vertexes[0].Point).cross(z).Length<1e-5]
    return s.makeFillet(r,ed)
def mesh(s,name):
    s=s.removeSplitter();assert s.isValid() and len(s.Solids)==1
    b=s.BoundBox;s.translate(V(-b.XMin,-b.YMin,-b.ZMin))
    m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.18,Relative=False)
    assert m.isSolid();m.write(str(H/'FitTests'/(name+'.stl')))
# Same exact clearance slots as chassis, and same support heights.
g=rounded(-4,-11.4,0,19,22.8,2.7,1.0)
for yy in (-7.62,7.62):
    g=g.fuse(Part.makeCylinder(3.5,4.1,V(0,yy,2.6)))
    g=g.cut(rounded(-1.65,yy-2.05,-.1,3.3,4.1,7,1.5))
mesh(g,'GY521_Mount')
g=rounded(-43,-25,0,86,50,2.5,3.5)
g=g.cut(rounded(-34,-16,-.1,68,32,2.7,2.5))
for xx in (-39,39):
    for yy in (-21,21):
        g=g.cut(Part.makeCylinder(1.65,2.7,V(xx,yy,-.1)))
mesh(g,'ES3C28P_M3_Pattern')
# Real cropped region of V7 chassis (only for an isolated inspection view).
s=d.BaseChassis.Shape.common(Part.makeBox(30,27,11,V(-14,-13.5,57)))
s=max(s.Solids,key=lambda solid:solid.Volume)
assert s.isValid()
vs,fs=s.tessellate(.16)
Path('/tmp/spider_v7_imu_detail.json').write_text(json.dumps({'name':'IMU_ChassisSection','color':[.11,.48,.69],'v':[[v.x,v.y,v.z] for v in vs],'f':[list(f) for f in fs]}))
print('Electronics-fit coupons generated')
A.closeDocument(d.Name)
