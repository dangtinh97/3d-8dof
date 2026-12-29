"""Sample the modified rear cheek against the fixed hip servo across yaw."""
import FreeCAD as A,Part,json,math
from pathlib import Path
H=Path(__file__).resolve().parent
V=A.Vector;Z=V(0,0,1)
d=A.openDocument(str(H/(H.name+'.FCStd')))
data=[]
for tag,sx,sy in (('FL',1,1),('FR',1,-1),('RL',-1,1),('RR',-1,-1)):
    p=V(40*sx,29*sy,60);r=V(sx,sy,0);r.normalize();a=Z.cross(r)
    base=d.getObject(tag+'Coxa').Shape
    motor=d.getObject(tag+'1Body').Shape
    screw=d.getObject(tag+'1CaseScrews').Shape
    # Isolate the entire near-axis portion of the moved cheek, excluding
    # the bridge and knee socket, to measure the rear clearance itself.
    o=p-Z*15.1
    pts=[o+r*x+a*y for x,y in ((-16,-13),(19,-13),(19,13),(-16,13))]
    slab=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(Z*3.6)
    cheek=base.common(slab)
    assert cheek.Solids and cheek.isValid()
    results=[]
    for deg in range(-90,91,10):
        t=cheek.copy();t.rotate(p,Z,deg)
        vol=t.common(motor).Volume+t.common(screw).Volume
        distance=t.distToShape(motor)[0]
        results.append(dict(yaw_deg=deg,rear_intersection_mm3=round(vol,5),rear_gap_mm=round(distance,4)))
    data.append(dict(leg=tag,samples=results))
    print(tag,'minimum gap  ±90°',min(x['rear_gap_mm'] for x in results),'nonzero intersections',[x for x in results if x['rear_intersection_mm3']>.01],flush=True)
(H/'rear_clearance_check.json').write_text(json.dumps(data,indent=2))
A.closeDocument(d.Name)
