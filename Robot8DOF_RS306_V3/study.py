"""V3 passive anti-fall guard concept study. No V2 files are overwritten.

Generate real collision capsules and recompute torso inertia for candidate
printed rails; try recovery using unchanged servo limits and model torque.
All geometry is preliminary; actual CAD fit and fasteners still require checks.
"""
import argparse,json,math,sys,hashlib,os
from pathlib import Path
import xml.etree.ElementTree as E
import numpy as np
HERE=Path(__file__).resolve().parent
V2=HERE.parent/'Robot8DOF_RS306_V2'/'simulation'
sys.path.insert(0,str(V2))
from recovery_check import Probe, search
from biped_env import BipedEnv
import mujoco
OUT=HERE/'concepts';OUT.mkdir(exist_ok=True)
DENSITY=1080. # estimated effective PETG/PLA printed material kg/m3
RADIUS=.004

def rails(depth,width,mode):
    """All coordinates SI, V2 root (hip roll) frame; +X front, +Y left."""
    a=[]
    def chain(pts):
        a.extend(zip(pts,pts[1:]))
    # On both sides of panel, outside its side edges. Ends reach deck at
    # x= +/-34 mm; curves protrude fore/aft. Top joins beyond upper glass.
    for y in (-.052,.052):
        if mode=='low':
            # Two shallow U supports close to hip: no transverse beam in
            # display viewing window, open front/back above 57 mm.
            pts=[(-.033,y,.035),(-depth*.72,y,.013),(-depth,y,.026),
                 (-depth*.93,y,.055),(-.033,y,.084),(0,y,.097),
                 (.033,y,.084),(depth*.93,y,.055),(depth,y,.026),
                 (depth*.72,y,.013),(.033,y,.035)]
        else:
            pts=[(-.033,y,.035),(-depth*.92,y,.022),(-depth,y,.049),
                 (-depth*.72,y,.078),(0,y,.099),
                 (depth*.72,y,.078),(depth,y,.049),(depth*.92,y,.022),(.033,y,.035)]
        chain(pts)
    # Transverse rear and front guards under the glass (when depth > 41 mm).
    for x in (-depth*.94,depth*.94):
        chain([(x,-.052,.038),(x,-width,.047),(x,-width*.94,.065)])
        chain([(x,.052,.038),(x,width,.047),(x,width*.94,.065)])
    # A top cross rail protects the upper panel edge and ties sagittal guards.
    chain([(0,-.052,.099),(0,.052,.099)])
    return a

def inertia_with_rods(inertial,segs,r=RADIUS):
    def vec(s):return np.array(list(map(float,s.split())))
    m0=float(inertial.get('mass'));c0=vec(inertial.get('pos'))
    v=vec(inertial.get('fullinertia'))
    I0=np.array([[v[0],v[3],v[4]],[v[3],v[1],v[5]],[v[4],v[5],v[2]]])
    rows=[(m0,c0,I0)]
    # Approximate a capsule rail by a cylinder. Shared rounded ends overlap,
    # so summing individual cylinder masses avoids double-counting endcaps.
    for a,b in segs:
        a,b=np.array(a),np.array(b)
        d=b-a;L=np.linalg.norm(d);axis=d/L
        mass=DENSITY*math.pi*r*r*L
        i_axis=.5*mass*r*r; i_perp=mass*(3*r*r+L*L)/12
        I=i_perp*np.eye(3)+(i_axis-i_perp)*np.outer(axis,axis)
        rows.append((mass,(a+b)/2,I))
    mass=sum(m for m,c,I in rows)
    c=sum(m*p for m,p,I in rows)/mass
    I=sum(I+m*(np.dot(p-c,p-c)*np.eye(3)-np.outer(p-c,p-c)) for m,p,I in rows)
    f=lambda x:' '.join(f'{v:.11g}' for v in x)
    inertial.set('mass',str(mass));inertial.set('pos',f(c))
    inertial.set('fullinertia',f([I[0,0],I[1,1],I[2,2],I[0,1],I[0,2],I[1,2]]))
    return mass-m0,c.tolist()

CANDIDATES={
 'compact':(.055,.061,'high'),
 'mid':(.075,.073,'high'),
 'low':(.075,.073,'low'),
 'deep':(.100,.082,'low'),
}
def make(name):
    depth,width,mode=CANDIDATES[name]
    tree=E.parse(V2/'scene.xml');root=tree.getroot()
    root.set('model','RS306_V3_'+name)
    for mesh in root.findall('asset/mesh'):
        mesh.set('file',os.path.relpath((V2/mesh.get('file')).resolve(),OUT))
    body=root.find("worldbody/body[@name='base_link']")
    segs=rails(depth,width,mode)
    mass,com=inertia_with_rods(body.find('inertial'),segs)
    for i,(a,b) in enumerate(segs):
        E.SubElement(body,'geom',name=f'guard_{i:02d}',type='capsule',
           fromto=' '.join(f'{v:.8g}' for v in (*a,*b)),size=str(RADIUS),
           rgba='0.88 0.49 0.16 1',group='2',friction='0.65 0.01 0.0001')
    output=OUT/(name+'.xml')
    tree.write(output,encoding='utf-8',xml_declaration=True)
    cfg={'name':name,'model':output.name,'radius_mm':RADIUS*1000,'rail_segments_m':[[list(a),list(b)] for a,b in segs],
         'added_mass_g':mass*1000,'modified_torso_com_m':com,'size_mm':[2*(depth+RADIUS)*1000,2*(width+RADIUS)*1000, (0.099+RADIUS)*1000]}
    (OUT/(name+'.json')).write_text(json.dumps(cfg,indent=2))
    return output,cfg

def upright_check(path):
    e=BipedEnv('stand',model_path=path,max_seconds=3)
    obs,_=e.reset(seed=42)
    n=0;reason=''
    for i in range(150):
        o,r,done,cut,info=e.step(np.zeros(8));n+=1
        reason=info['reason']
        if done or cut:break
    # Determine actual overlapping contacts at home, excluding floor.
    bad=[(mujoco.mj_id2name(e.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom1),
          mujoco.mj_id2name(e.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom2),float(c.dist))
         for c in e.data.contact[:e.data.ncon] if e.floor not in (c.geom1,c.geom2) and c.dist<-.0005]
    e.close()
    return {'stand_seconds':n/50,'reason':reason,'deep_nonfloor_contacts':bad}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--trials',type=int,default=64)
    p.add_argument('--concept',choices=[*CANDIDATES,'all'],default='all')
    p.add_argument('--variant',choices=['v2','wide'],default='v2')
    p.add_argument('--pose',choices=['all','prone','supine','left','right'],default='all')
    p.add_argument('--output',type=Path,default=HERE/'study_report.json')
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--durations',nargs=3,type=float,default=[.35,.45,.5])
    a=p.parse_args()
    report={'status':'concept only; no CAD clearance or load validation','range_variant':a.variant,'seed':a.seed,'candidates':[]}
    for name in (CANDIDATES if a.concept=='all' else [a.concept]):
        path,cfg=make(name)
        cfg['stand']=upright_check(path);cfg['results']=[]
        report['candidates'].append(cfg)
        print(f"Concept {name}: +{cfg['added_mass_g']:.1f} g; stand {cfg['stand']['stand_seconds']:.2f} s",flush=True)
        for pose in (['prone','supine','left','right'] if a.pose=='all' else [a.pose]):
            cfg['results'].append(search(pose,a.trials,a.seed,a.variant,a.durations,path))
            a.output.write_text(json.dumps(report,indent=2))
    print('Saved',a.output,flush=True)
if __name__=='__main__':main()
