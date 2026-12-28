"""Check added V4 electronics/guards against leg CAD at configured motion samples."""
import json,random,math
from pathlib import Path
import FreeCAD as A
V=A.Vector
HERE=Path(__file__).resolve().parent
V2=HERE.parent/'Robot8DOF_RS306_V2'
js=json.loads((V2/'validation.json').read_text())['parameters']['joint_centers']
limits=json.loads((V2/'simulation/config.json').read_text())['joint_limits_deg']
home=json.loads((V2/'home_pose.json').read_text())['selected']['angles_deg']
def overlap(a,b):
    aa,bb=a.BoundBox,b.BoundBox
    if any(min(getattr(aa,k+'Max'),getattr(bb,k+'Max'))-max(getattr(aa,k+'Min'),getattr(bb,k+'Min'))<1e-5 for k in 'XYZ'):return 0.
    return a.common(b).Volume
def check(name):
    folder=HERE/name;doc=A.openDocument(str(folder/f'Robot8DOF_RS306_V4_{name}.FCStd'))
    fixed=[(o.Name,o.Shape.copy()) for o in doc.Objects if o.TypeId=='Part::Feature' and (o.Name.startswith('Skid_') or o.Name in ('ESP32Carrier','ESP32S3Envelope'))]
    parts=[o for o in doc.Objects if o.TypeId=='Part::Feature' and getattr(o,'MechanicalRole','') in ('body','structure','horn','shaft','hardware','pad','axle') and getattr(o,'MotionLink','Torso')!='Torso']
    def pose(q):
        tfs={}
        for side in 'LR':
            t=A.Placement()
            for i,j in enumerate(js[side]):
                p=V(*j['world_mm']);axis=V(*j['axis'])
                ang=q[(0 if side=='L' else 4)+i]*(-1 if side=='R' and i>0 else 1)
                r=A.Rotation(axis,ang);t=t.multiply(A.Placement(p-r.multVec(p),r));tfs[side+str(i+1)]=t
        out=[]
        for o in parts:
            s=o.Shape.copy();s.Placement=tfs[o.MotionLink].multiply(s.Placement)
            for n,f in fixed:
                vol=overlap(s,f)
                if vol>.05:out.append([o.Name,n,round(vol,3)])
        return out
    tests=[('neutral',[0]*8),('home',home)]
    for i,(lo,hi) in enumerate(limits):
        for ang in sorted(set([lo,hi,0,*range(math.ceil(lo/10)*10,hi,10)])):
            if ang==0:continue
            q=home.copy();q[i]=ang;tests.append((f'joint{i+1}_{ang}',q))
    rng=random.Random(42)
    for i in range(24):tests.append((f'combined_{i}',[rng.uniform(lo,hi) for lo,hi in limits]))
    hits=[]
    for label,q in tests:
        res=pose(q)
        if res:hits.append({'pose':label,'angles_deg':q,'overlaps':res})
    (folder/'clearance_report.json').write_text(json.dumps(dict(poses=len(tests),collision_poses=hits,note='Added parts vs moving legs, discrete samples; not continuous whole-robot sweep or cable/load test'),indent=2))
    print(name,len(tests),'poses;',len(hits),'added-part collisions',flush=True);A.closeDocument(doc.Name)
for n in ('compact','skid'):check(n)
