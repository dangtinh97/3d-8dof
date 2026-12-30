"""Clean the two hip openings of the working Draft (subtractive, no new version).

Keep the center floor and bosses, front/rear joining ribs, upper shell and all
mechanical objects. Local tangent R2 arcs in the YZ aperture and XY plan;
the latter follows the sloping lower skin rather than cutting a squared step.
The original asymmetric rear screw-relief remains only on the required side.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, math, json, hashlib

H=Path(__file__).resolve().parent
P=H/'Print_Draft'; V=A.Vector
path=H/'Draft.FCStd'
br=json.loads((H/'Draft_build.json').read_text())
assert not br.get('shell_aperture_refinement'), 'Already applied; use the one working Draft'
before_hash=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path))
o=d.getObject('ODM_body_middle_bottom')
m=o.Mesh
s=Part.Shape();s.makeShapeFromMesh(m.Topology,.035)
s=Part.makeSolid(s.Shells[0]).removeSplitter()
assert s.isValid() and len(s.Solids)==1
initial=s.Volume

def rounded_wire(points,radius=2):
    corners=[]
    for i,p in enumerate(points):
        u=points[i-1]-p;v=points[(i+1)%len(points)]-p
        lu,lv=u.Length,v.Length;u=u/lu;v=v/lv
        a=math.acos(max(-1,min(1,u.dot(v))))
        dist=min(radius/math.tan(a/2),lu*.44,lv*.44)
        rad=dist*math.tan(a/2)
        bis=u+v;bis.normalize();c=p+bis*rad/math.sin(a/2)
        corners.append((p+u*dist,c-bis*rad,p+v*dist))
    es=[]
    for i,(p0,mid,p1) in enumerate(corners):
        es.extend([Part.makeLine(corners[i-1][2],p0),Part.Arc(p0,mid,p1).toShape()])
    return Part.Wire(es)

def side_tool(sign,points,xmin):
    return Part.Face(rounded_wire([V(sign*xmin,y,z) for y,z in points])).extrude(V(sign*(46-xmin),0,0))

def plan_tool(sign,points):
    return Part.Face(rounded_wire([V(sign*x,y,89) for x,y in points])).extrude(V(0,0,76))

# Existing rear/front stair-step reliefs are joined into local tapered cuts.
# Front ridge remains at y=-28.8..-26.05; rear seam & center bosses untouched.
front=[(-26,150.2),(8,150.2),(8,96),(-24.25,96),(-24.25,114),(-26,134)]
rear=[(20,164),(43.65,164),(43.65,143.8),(61,124.5),(61,96),(20,96)]
notch=[(69.9,127.9),(78.1,127.9),(78.1,96),(69.9,96)]
front_plan=[(49,-27.2),(49,15),(34.5,15),(34.5,-12.8),(37.25,-24.5),(40,-27.2)]
rear_plan=[(34.5,17),(49,17),(49,66),(44,66),(40.2,59.7),(37.2,47.2),(34.5,42.3)]
reliefs=[]
for sign in (1,-1):
    specs=[('front',front,34.5,front_plan),('rear',rear,34.5,rear_plan)]
    if sign>0:specs.append(('rear_screw_notch',notch,38.0,None))
    for name,pts,x,plan in specs:
        t=side_tool(sign,pts,x)
        if plan:t=t.common(plan_tool(sign,plan))
        assert t.isValid() and len(t.Solids)==1
        b=t.BoundBox
        # Protected center, joining ribs and four center bosses are outside all tools.
        assert (b.XMin>=34.49 if sign>0 else b.XMax<=-34.49)
        assert b.YMin>=-26.01 and b.YMax<=78.11
        new=s.cut(t).removeSplitter()
        assert new.isValid() and len(new.Solids)==1 and new.Volume<s.Volume,(sign,name)
        reliefs.append(dict(side='L' if sign>0 else 'R',region=name,removed_mm3=round(s.Volume-new.Volume,3)))
        print('CUT',reliefs[-1],flush=True)
        s=new

# Extra yaw sweep caught a tiny contact with RThighCover at +45 degrees.
# Shallow spherical relief on the outer bevel, not another rectangular notch.
# Offset the sphere outward so a broad clearance is obtained with ~1 mm depth.
p=V(-39.2486,71.8756,108.3235)
n=V(-2.143,0,-1);n.normalize()
tool=Part.makeSphere(2.2,p+n*1.2)
b=tool.BoundBox
assert b.XMax<=-34.49 and b.YMin>=-26.01 and b.YMax<=78.11
new=s.cut(tool).removeSplitter()
assert new.isValid() and len(new.Solids)==1
js=json.loads((H/'validation.json').read_text())['joints']['R'][0]
q=d.getObject('RThighCover').Shape.copy()
q.rotate(V(*js['center_mm']),V(*js['axis']),45)
clearance=q.distToShape(new)[0]
assert q.common(new).Volume<1e-6 and clearance>.6
reliefs.append(dict(side='R',region='lower_bevel_yaw45_relief',radius_mm=2.2,nominal_depth_mm=1,removed_mm3=round(s.Volume-new.Volume,3),cover_clearance_mm=round(clearance,3)))
s=new
print('CUT',reliefs[-1],flush=True)

mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.16,Relative=False)
assert mesh.isSolid() and len(mesh.getSeparateComponents())==1
assert abs(mesh.Volume-s.Volume)<3
assert all(abs(a-b)<.01 for a,b in zip((mesh.BoundBox.XLength,mesh.BoundBox.YLength,mesh.BoundBox.ZLength),(m.BoundBox.XLength,m.BoundBox.YLength,m.BoundBox.ZLength)))
o.Mesh=mesh
vs,fs=mesh.Topology
models=json.loads((H/'Draft_mesh.json').read_text())
next(q for q in models if q['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
mc=mesh.copy();b=mc.BoundBox;mc.translate(-b.XMin,-b.YMin,-b.ZMin)
mc.write(str(P/(o.Name+'.stl')))
assert Mesh.Mesh(str(P/(o.Name+'.stl'))).isSolid()
row=next(q for q in br['parts'] if q['file']==o.Name+'.stl')
row.update(size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],volume_cm3=round(abs(mc.Volume)/1000,3),closed=True)
br['shell_aperture_refinement']=dict(part=o.Name,prior_cad_sha256=before_hash,method='subtractive YZ rounded profile and tapered XY boundary',nominal_corner_radius_mm=2,old_solid_mm3=round(initial,3),new_solid_mm3=round(s.Volume,3),removed_mm3=round(initial-s.Volume,3),solid_brep_valid=True,mesh_closed=True,mesh_connected=True,protected_center_abs_x_mm=34.49,protected_front_y_below_mm=-26.01,protected_rear_y_above_mm=78.11,reliefs=reliefs)
br['volume_cm3']=round(sum(q['volume_cm3'] for q in br['parts']),3)
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',br['shell_aperture_refinement'],flush=True)
