"""Create relief CAD-matched collision proxies; keep all actuators/joint bounds unchanged."""
from pathlib import Path
import sys,json,xml.etree.ElementTree as E,copy
import numpy as np
H=Path(__file__).resolve().parent;F=H/'skid_relief'
from finalize import gui_view
sys.path.insert(0,str(H.parent/'Robot8DOF_RS306_V2'/'simulation'))
from biped_env import BipedEnv
def matrix(v):return np.array([[v[0],v[3],v[4]],[v[3],v[1],v[5]],[v[4],v[5],v[2]]])
def fmt(a):return ' '.join(f'{x:.11g}' for x in a)
r=json.loads((F/'relief_report.json').read_text())
gui_view(F/'Robot8DOF_RS306_V4_skid_relief.FCStd')
root=E.parse(H/'skid'/'scene.xml').getroot();root.set('model','RS306_V4_skid_relief')
for m in root.findall('asset/mesh'):
    if m.get('name').startswith('V4_torso_'):m.set('file','../skid/'+m.get('file'))
    for side,n in [('L','left'),('R','right')]:
        if m.get('name')==n+'_foot_link_4':m.set('file','meshes/'+side+'Sole.stl')
for side,n in [('L','left'),('R','right')]:
    b=root.find(f".//body[@name='{n}_foot_link']")
    inert=b.find('inertial');m0=float(inert.get('mass'));c0=np.fromstring(inert.get('pos'),sep=' ');I0=matrix(np.fromstring(inert.get('fullinertia'),sep=' '))
    d=r['removed'][side];m1=d['mass_kg'];c1=np.array(d['com_m']);I1=matrix(d['inertia_kg_m2']);m=m0-m1;c=(m0*c0-m1*c1)/m
    def shift(m,x):y=x-c;return m*(np.dot(y,y)*np.eye(3)-np.outer(y,y))
    I=I0+shift(m0,c0)-I1-shift(m1,c1)
    assert np.linalg.eigvalsh(I).min()>0
    inert.set('mass',str(m));inert.set('pos',fmt(c));inert.set('fullinertia',fmt([I[0,0],I[1,1],I[2,2],I[0,1],I[0,2],I[1,2]]))
    sole=b.find(f"geom[@name='{side}Sole']");b.remove(sole)
    for p in r['soles'][side]:
        x=copy.deepcopy(sole);x.set('name',p['name']);x.set('pos',fmt(p['pos']));x.set('size',fmt(p['size']));b.append(x)
scene=F/'scene.xml';E.ElementTree(root).write(scene,encoding='utf-8',xml_declaration=True)
e=BipedEnv('stand',model_path=scene,max_seconds=5);e.reset(seed=42)
for i in range(250):
    _,_,done,trunc,info=e.step(np.zeros(8))
    if done or trunc:break
result=dict(mass_total_g=float(sum(e.model.body_mass)*1000),stand_seconds=(i+1)/50,reason=info['reason'],nq=e.model.nq,nu=e.model.nu)
(F/'simulation_check.json').write_text(json.dumps(result,indent=2));print(result)
e.close()
