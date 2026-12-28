"""Run with FreeCAD Python. Export V2 BRep-derived links, inertias and collision proxies.
The model uses +X forward,+Y left,+Z up, metres/kg/radians. All masses are provisional.
"""
import json, math, csv, re
from pathlib import Path
import FreeCAD as App
import Part, MeshPart, Mesh
V=App.Vector
HERE=Path(__file__).resolve().parent
OUT=HERE/'simulation'; (OUT/'meshes').mkdir(parents=True,exist_ok=True)
doc=App.openDocument(str(HERE/'Robot8DOF_RS306_V2.FCStd'))
params=json.loads((HERE/'validation.json').read_text())['parameters']
# CAD to simulation: (-y, x, z) proper right-handed rotation.
R=App.Rotation(V(0,0,1),90)
rot=lambda v:R.multVec(v)
vec=lambda v:[v.x,v.y,v.z]
root=V(0,0,190)
origins={'Torso':root}
names={'Torso':'base_link'}
joints=[]
suffixes=['hip_roll','hip_pitch','knee','ankle']
for s in 'LR':
    word={'L':'left','R':'right'}[s]
    for i,j in enumerate(params['joint_centers'][s]):
        k=s+str(i+1); par='Torso' if i==0 else s+str(i)
        org=V(*j['world_mm']); origins[k]=org
        names[k]=word+'_'+['hip','thigh','shin','foot'][i]+'_link'
        joints.append(dict(name=word+'_'+suffixes[i],parent=par,child=k,origin_m=vec(rot(org-origins[par])*.001),axis=vec(rot(V(*j['axis']))*( -1 if s=='R' and i>0 else 1)),cad_sign=(-1 if s=='R' and i>0 else 1),side=s,index=i))
parts=[o for o in doc.Objects if o.TypeId=='Part::Feature' and hasattr(o,'MotionLink')]
assert all(o.MotionLink in origins for o in parts)
# Estimated measured-equivalent mass per component.
# 21g family secondary source; split across case and moving shaft, not double-count.
explicit={'Battery':.065,'IMUEnvelope':.002,'ServoPowerEnvelope':.008,'LogicPowerEnvelope':.006,
          'ES3C28P':.014,'TouchGlass':.023,'PCBRearClearance':.008}
dens={'structure':.00000082,'horn':.00000124,'pad':.00000110,'strap':.00000105}
servo_weights={'Body':.0199,'Screws':.00035,'FreeAxle':.00035,'Shaft':.0004,'Retainer':.00016}
def guess(o):
    n=o.Name; r=o.MechanicalRole
    if n in explicit:return explicit[n]
    if r in dens:return o.Shape.Volume*dens[r]
    if r=='cable':return .0014
    if r=='display':return 0.
    for tag,m in servo_weights.items():
        if re.fullmatch('[LR][1-4]'+tag,n):return m
    raise ValueError(n)
mass_table=OUT/'mass_parts.csv'
old={}
if mass_table.exists():
    with mass_table.open() as f:
        for row in csv.DictReader(f):
            if row.get('measured_g','').strip():old[row['part']]=float(row['measured_g'])
records=[]
links={}
def mat3(m):return [[m.A11,m.A12,m.A13],[m.A21,m.A22,m.A23],[m.A31,m.A32,m.A33]]
def local(o,org):
    s=o.Shape.copy();s.translate(-org);s.rotate(V(),V(0,0,1),90);return s
def matrix_comb(shapes):
    m=sum(m for s,m in shapes)
    c=sum((s.CenterOfMass*mass for s,mass in shapes),V())/m
    I=[[0.]*3 for _ in range(3)]
    for s,mass in shapes:
        d=vec((s.CenterOfMass-c)*.001); norm=sum(t*t for t in d)
        a=mat3(s.MatrixOfInertia)
        for i in range(3):
            for j in range(3):
                I[i][j]+=a[i][j]*mass/s.Volume*1e-6 + mass*((norm if i==j else 0)-d[i]*d[j])
    return m,vec(c*.001),[I[0][0],I[1][1],I[2][2],I[0][1],I[0][2],I[1][2]]
def cuboid(bb):
    return {'pos_m':[(bb.XMin+bb.XMax)*.0005,(bb.YMin+bb.YMax)*.0005,(bb.ZMin+bb.ZMax)*.0005],
            'size_m':[bb.XLength*.001,bb.YLength*.001,bb.ZLength*.001]}
def proxy(s,tag,lo,hi):
    # conservative AABB of the actual intersection with a slab
    if any(b-a<=1e-5 for a,b in zip(lo,hi)):return None
    c=s.common(Part.makeBox(*(b-a for a,b in zip(lo,hi)),V(*lo)))
    if c.Volume<.05:return None
    return dict(name=tag,**cuboid(c.BoundBox))
def split_struct(s,n,j):
    bb=s.BoundBox; lo=[bb.XMin-.01,bb.YMin-.01,bb.ZMin-.01];hi=[bb.XMax+.01,bb.YMax+.01,bb.ZMax+.01]
    bins=[]
    if n.endswith('Foot'):
        # split foot at sole top; upper fork then inboard/outboard cheeks.
        l=lo.copy();h=hi.copy();h[2]=6.5-28
        a=proxy(s,n+'_plate',l,h)
        if a:bins.append(a)
        lo[2]=h[2]
    # partition along hinge axis. Exact joint positions zero in each link.
    k=0 if abs(j['axis'][0])>.5 else 1
    b=[lo[k],-14.9,14.9,hi[k]]
    b=sorted(set(max(lo[k],min(hi[k],x)) for x in b))
    for i,(a,z) in enumerate(zip(b,b[1:])):
        l=lo.copy();h=hi.copy();l[k]=a;h[k]=z
        res=proxy(s,n+'_'+str(i),l,h)
        if res:bins.append(res)
    return bins
cad=App.newDocument('V2_motion_links')
for k,org in origins.items():
    grp=cad.addObject('App::Part',names[k]); grp.Label=names[k]
    grp.Placement=App.Placement(rot(org),App.Rotation())
    if k!='Torso':
        j=next(j for j in joints if j['child']==k)
        grp.addProperty('App::PropertyString','JointAxis','Kinematics');grp.JointAxis=str(j['axis'])
        grp.addProperty('App::PropertyString','ParentLink','Kinematics');grp.ParentLink=names[j['parent']]
    shapes=[]; visual={}; coll=[]
    for o in [x for x in parts if x.MotionLink==k]:
        n=o.Name;r=o.MechanicalRole
        s=local(o,org)
        m0=guess(o);m=old.get(n,m0*1000)*.001
        if m<0 or (m0>0 and m==0):raise ValueError('Invalid mass '+n)
        records.append([n,names[k],r,round(m0*1000,5),old.get(n,''),round(m*1000,5),round(o.Shape.Volume,4)])
        if m>0:shapes.extend((solid,m*solid.Volume/s.Volume) for solid in s.Solids)
        a=cad.addObject('Part::Feature',n);a.Shape=s;grp.addObject(a);a.Label=o.Label
        # graphical role-based colors, source color unavailable in console
        col={'structure':(.53,.66,.77),'body':(.15,.16,.19),'horn':(.20,.49,.73),'hardware':(.62,.65,.7),'pad':(.13,.15,.17),'electronics':(.18,.39,.30),'display':(.1,.7,.8),'cable':(.1,.1,.1),'strap':(.1,.1,.1),'axle':(.2,.2,.2),'shaft':(.6,.6,.6)}[r]
        if n in ('DisplayBack','DisplayBezel'):col=(.15,.22,.30)
        if n=='Battery':col=(.25,.35,.60)
        if n=='TouchGlass':col=(.07,.1,.15)
        if a.ViewObject:a.ViewObject.ShapeColor=col
        # omit cable visualization (flexible) and microscopic active/eye graphics from MJCF
        if r not in ('cable','display'):
            visual.setdefault(col,[]).append(s)
        if r=='pad':
            coll.append(dict(name=n,sole=True,**cuboid(s.BoundBox)))
        elif r=='body':
            coll.append(dict(name=n,**cuboid(s.BoundBox)))
        elif r=='structure':
            if k!='Torso':
                coll+=split_struct(s,n,next(j for j in joints if j['child']==k))
            elif n=='Pelvis':
                bb=s.BoundBox
                # deck excluding hollow hip sockets; the servo bodies approximate socket load envelope.
                a=proxy(s,n+'_deck',[bb.XMin-.01,bb.YMin-.01,.0+29.05],[bb.XMax+.01,bb.YMax+.01,bb.ZMax+.01])
                if a:coll.append(a)
            elif n in ('DisplayBezel','DisplayBack','HeadStand'):
                coll.append(dict(name=n,**cuboid(s.BoundBox)))
        elif n=='Battery':coll.append(dict(name=n,**cuboid(s.BoundBox)))
    m,c,I=matrix_comb(shapes)
    assets=[]
    for i,(col,ss) in enumerate(visual.items()):
        mesh=Mesh.Mesh()
        for s in ss:
            mesh.addMesh(MeshPart.meshFromShape(Shape=s,LinearDeflection=.23,AngularDeflection=.30,Relative=False))
        nm=names[k]+'_'+str(i)+'.stl';mesh.write(str(OUT/'meshes'/nm))
        assets.append({'file':'meshes/'+nm,'rgba':[*col,1.]})
    links[k]={'name':names[k],'world_m':vec(rot(org)*.001),'mass_kg':m,'com_m':c,'inertia_kg_m2':I,'visual':assets,'collision':coll}
cad.recompute();cad.saveAs(str(HERE/'Robot8DOF_RS306_V2_Links.FCStd'))
with mass_table.open('w') as f:
    w=csv.writer(f);w.writerow(['part','link','role','estimate_g','measured_g','used_g','volume_mm3']);w.writerows(records)
imu=next(o for o in parts if o.Name=='IMUEnvelope')
data={'status':'CAD-derived geometry/inertia, masses and collision proxy dimensions provisional','links':links,'joints':joints,
      'imu_pos_m':vec(rot(imu.Shape.CenterOfMass-root)*.001)}
(OUT/'model_data.json').write_text(json.dumps(data,indent=2))
print('Exported',len(links),'links',len(joints),'joints;',sum(x['mass_kg'] for x in links.values()),'kg')
