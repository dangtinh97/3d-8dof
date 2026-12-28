"""FreeCAD bench collision sweep; discrete isolated joint poses, no floor/loads.
Run with FreeCAD Python, e.g. runpy.run_path(..., run_name="__main__").
"""
from pathlib import Path
import json, math
import FreeCAD as App
import Part
V=App.Vector
HERE=Path(__file__).resolve().parent
data=json.loads((HERE.parent/'Robot8DOF_RS306_V2'/'validation.json').read_text())
import os
variant=os.environ.get('V4_DESIGN','compact')
doc=App.openDocument(str(HERE/variant/('Robot8DOF_RS306_V4_'+variant+'.FCStd')))
roles={'structure','body','horn','electronics','pad'}
parts=[(o.Name,o.MotionLink,o.Shape.copy()) for o in doc.Objects if o.TypeId=='Part::Feature' and getattr(o,'MechanicalRole','') in roles]
joints=data['parameters']['joint_centers']
def ov(a,b):
    aa,bb=a.BoundBox,b.BoundBox
    if min(aa.XMax,bb.XMax)-max(aa.XMin,bb.XMin)<1e-5 or min(aa.YMax,bb.YMax)-max(aa.YMin,bb.YMin)<1e-5 or min(aa.ZMax,bb.ZMax)-max(aa.ZMin,bb.ZMin)<1e-5:return 0.
    return a.common(b).Volume
def rotate(s,p,axis,angle):
    r=s.copy();r.rotate(p,axis,angle);return r
def test(side,k,angle):
    j=joints[side][k]
    p=V(*j['world_mm']); axis=V(*j['axis'])
    move_set={side+str(i) for i in range(k+1,5)}
    moving=[(n,rotate(s,p,axis,angle)) for n,l,s in parts if l in move_set]
    fixed=[(n,s) for n,l,s in parts if l not in move_set]
    out=[]
    for n,s in moving:
        for m,t in fixed:
            vol=ov(s,t)
            if vol>.05:out.append({'a':n,'b':m,'volume_mm3':round(vol,3)})
    return out
# Discrete test increments, no claim for unsampled angles.
ranges=[(-50,50),(-110,110),(-135,135),(-100,100)]
result={}
for side in 'LR':
    result[side]={}
    for k,(a,b) in enumerate(ranges):
        tests={}
        for deg in range(a,b+1,5):
            if deg==0:continue
            hit=test(side,k,deg)
            tests[str(deg)]=hit
        # Contiguous checked samples outward from zero, until first clash.
        low=high=0
        for t in range(-5,a-1,-5):
            if tests[str(t)]:break
            low=t
        for t in range(5,b+1,5):
            if tests[str(t)]:break
            high=t
        result[side][str(k+1)]={'tested_samples_deg':[a,b,5],
            'contiguous_clear_sample_range_deg':[low,high],
            'first_clash_negative':None if low==a else {'angle':low-5,'pairs':tests[str(low-5)]},
            'first_clash_positive':None if high==b else {'angle':high+5,'pairs':tests[str(high+5)]}}
        print(side,k+1,low,high,flush=True)
    # other side is included as a fixed collision target
out={'status':'Discrete CAD collision sweep, isolated joints around neutral. No continuous sweep, load, cable, ground, multijoint gait, stability or actual servo sweep validation.',
     'roles_checked':sorted(roles),'joint_order':['Hip roll','Hip pitch','Knee pitch','Ankle pitch'],'result':result}
(HERE/variant/'motion_check.json').write_text(json.dumps(out,indent=2))
App.closeDocument(doc.Name)
