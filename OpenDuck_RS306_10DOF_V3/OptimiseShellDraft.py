"""Pocket eight actual working-Draft decorative shells, from inside only.

Plan is derived from 0.5 mm orthographic ray sampling of the placed CAD
tessellation. Each pocket follows a fitted planar outer/inner face, with
at least 3 mm distance from sampled surface discontinuities. Local ribs,
mounting holes, neck clamp band, servo clips and the original outer profile
are kept. The plan is not generic for other geometries.
"""
from pathlib import Path
import FreeCAD as A, Part, Mesh, MeshPart, math, json, hashlib, shutil
H=Path(__file__).resolve().parent; P=H/'Print_Draft'; V=A.Vector
path=H/'Draft.FCStd'
br=json.loads((H/'Draft_build.json').read_text())
assert not br.get('decorative_shell_optimization'), 'Already applied to this Draft'
plans=json.loads((H/'ShellLighteningPlan.json').read_text())
before_hash=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path))
models=json.loads((H/'Draft_mesh.json').read_text())
prepared=[]
# Construct a rounded projected rectangle on the offset exterior plane. A
# short inward extrusion ends only 0.3 mm beyond the measured inner plane.
# Using a shallow cutter prevents cutting an opposing panel.
def cutter(q):
    a,b,c,e=q['bounds']; ax=q['axis']; sg=q['sign']; u,v=[k for k in range(3) if k!=ax]
    oa,ob,oc=q['outer']; ia,ib,ic=q['inner']
    scale=math.sqrt(1+oa*oa+ob*ob)
    assert abs(oa-ia)<.004 and abs(ob-ib)<.004
    r=min(3.0,(b-a)/4,(e-c)/4)
    # Keep slight margin above the design minimum; 12 segments per corner
    # approximate R3 with <0.01mm sag on the plane.
    zoff=(q['target']+.025)*scale
    def pt(x,y):
        vals=[0.,0.,0.];vals[u]=x;vals[v]=y;vals[ax]=sg*(oa*x+ob*y+oc+zoff)
        return V(*vals)
    vs=[]
    for cx,cy,start in ((b-r,c+r,-90),(b-r,e-r,0),(a+r,e-r,90),(a+r,c+r,180)):
        for k in range(13):
            phi=math.radians(start+90*k/12)
            vs.append(pt(cx+r*math.cos(phi),cy+r*math.sin(phi)))
    inner_max=max((ia-oa)*x+(ib-ob)*y+ic-oc-zoff for x in (a,b) for y in (c,e))
    assert inner_max>.1
    dv=[0.,0.,0.];dv[ax]=sg*(inner_max+.30)
    t=Part.Face(Part.makePolygon(vs+[vs[0]])).extrude(V(*dv))
    assert t.isValid() and len(t.Solids)==1
    return t

for name,qs in plans.items():
    o=d.getObject(name); ismesh=o.TypeId=='Mesh::Feature'
    m=o.Mesh if ismesh else None
    if ismesh:
        s=Part.Shape();s.makeShapeFromMesh(m.Topology,.001)
        assert len(s.Shells)==1
        s=Part.makeSolid(s.Shells[0])
        if name != 'ODM_head':
            refined=s.removeSplitter(); s=refined if refined.isValid() else s
    else:s=o.Shape.copy()
    assert s.isValid() and len(s.Solids)==1
    original=s; bb=s.BoundBox; initial=s.Volume
    print('START',name,round(initial,2),len(s.Faces),flush=True)
    tools=[cutter(q) for q in qs]
    # Simultaneous boolean avoids repeatedly refining the complex head mesh.
    s=s.cut(tuple(tools),.0001)
    if name != 'ODM_head':
        refined=s.removeSplitter()
        if refined.isValid():s=refined
    removed=initial-s.Volume
    assert s.isValid() and len(s.Solids)==1 and removed>10, (name,s.isValid(),len(s.Solids),removed)
    assert removed<sum(t.Volume for t in tools)+.1
    pockets=[dict(axis=q['axis'],sign=q['sign'],bounds_mm=q['bounds'],target_skin_mm=q['target'],fit_min_skin_mm=round(q['min_normal_thickness'],3)) for q in qs]
    print(' CUT',name,len(pockets),round(removed,3),flush=True)
    b=s.BoundBox
    assert max(abs(getattr(bb,k)-getattr(b,k)) for k in ['XMin','XMax','YMin','YMax','ZMin','ZMax'])<.015
    mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.16,Relative=False)
    assert mesh.isSolid() and len(mesh.getSeparateComponents())==1
    mc=mesh.copy(); mb=mc.BoundBox; mc.translate(-mb.XMin,-mb.YMin,-mb.ZMin)
    assert abs(mc.Volume-s.Volume)<max(5,s.Volume*.0005),(name,mc.Volume,s.Volume)
    vs,fs=mesh.Topology
    oldrow=next(r for r in br['parts'] if r['file']==name+'.stl')
    row=dict(part=name,old_cm3=oldrow['volume_cm3'],new_cm3=round(mc.Volume/1000,3),removed_cm3=round(oldrow['volume_cm3']-mc.Volume/1000,3),brep_valid=True,connected_solid=True,closed_mesh=True,bounds_unchanged=True,pockets=pockets)
    assert row['removed_cm3']>0
    prepared.append((o,ismesh,s,mesh,vs,fs,row))
    print('READY',name,row['removed_cm3'],flush=True)
# All eight parts validated before modifying the document and exports.
for o,ismesh,s,mesh,vs,fs,row in prepared:
    if ismesh:o.Mesh=mesh
    else:o.Shape=s
    next(m for m in models if m['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
    m=mesh.copy();b=m.BoundBox;m.translate(-b.XMin,-b.YMin,-b.ZMin)
    f=P/(o.Name+'.stl');m.write(str(f))
    assert Mesh.Mesh(str(f)).isSolid()
    next(r for r in br['parts'] if r['file']==f.name).update(volume_cm3=row['new_cm3'],size_mm=[round(b.XLength,2),round(b.YLength,2),round(b.ZLength,2)],closed=True)
br['decorative_shell_optimization']=dict(prior_cad_sha256=before_hash,method='shallow rounded interior pockets on measured planar regions; no external profile change',parts=[q[-1] for q in prepared],total_removed_cm3=round(sum(q[-1]['removed_cm3'] for q in prepared),3))
br['volume_cm3']=round(sum(q['volume_cm3'] for q in br['parts']),3)
d.recompute()
d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')))
(H/'Draft_build.json').write_text(json.dumps(br,indent=2))
print('DONE',br['decorative_shell_optimization']['total_removed_cm3'],flush=True)
