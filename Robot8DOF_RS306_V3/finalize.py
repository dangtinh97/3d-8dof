"""Create runnable V3 scene from verified CAD BRep mass, add saved GUI metadata."""
import copy,json,os,struct,sys,zipfile
from pathlib import Path
import xml.etree.ElementTree as E
import numpy as np
HERE=Path(__file__).resolve().parent
V2=HERE.parent/'Robot8DOF_RS306_V2'
sys.path.insert(0,str(V2/'simulation'))
from biped_env import BipedEnv

def gui_view(path):
    with zipfile.ZipFile(path) as src,zipfile.ZipFile(V2/'Robot8DOF_RS306_V2.FCStd') as ref:
        if 'GuiDocument.xml' in src.namelist():return
        root=E.fromstring(ref.read('GuiDocument.xml'));provs=root.find('ViewProviderData')
        vp=copy.deepcopy(provs.find("ViewProvider[@name='Pelvis']"));vp.set('name','V3Guard')
        mat=vp.find("Properties/Property[@name='ShapeAppearance']/MaterialList")
        b=bytearray(ref.read(mat.get('file')));b[8:12]=bytes([255,41,125,232]);mat.set('file','V3_GuardMaterial')
        provs.append(vp);provs.set('Count',str(len(provs)))
        doc=E.fromstring(src.read('Document.xml'));names={x.get('name') for x in doc.find('Objects') if x.get('type')}
        assert names=={x.get('name') for x in provs}
        cam=root.find('Camera');cam.set('settings',cam.get('settings').replace('height 360','height 420'))
        tmp=path.with_suffix('.tmp')
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for i in src.infolist():z.writestr(copy.copy(i),src.read(i.filename))
            z.writestr('GuiDocument.xml',E.tostring(root,encoding='utf-8',xml_declaration=True))
            for n in {x.get('file') for x in root.iter() if x.get('file') and x.get('file')!='V3_GuardMaterial'}:
                z.writestr(n,ref.read(n))
            z.writestr('V3_GuardMaterial',b)
        with zipfile.ZipFile(tmp) as z:
            assert z.testzip() is None and all(z.read(n)==src.read(n) for n in src.namelist())
    os.replace(tmp,path)

def matrix(v):
    return np.array([[v[0],v[3],v[4]],[v[3],v[1],v[5]],[v[4],v[5],v[2]]])
def create(name):
    folder=HERE/name
    rep=json.loads((folder/'mechanical_report.json').read_text())
    cfg=json.loads((HERE/'concepts'/f'{name}.json').read_text())
    gui_view(folder/rep['assembly'])
    root=E.parse(V2/'simulation'/'scene.xml').getroot();root.set('model','RS306_V3_'+name+'_CAD')
    fmt=lambda x:' '.join(f'{v:.11g}' for v in x)
    for mesh in root.findall('asset/mesh'):
        mesh.set('file',os.path.relpath(V2/'simulation'/'meshes'/Path(mesh.get('file')).name,folder))
        if mesh.get('name')=='base_link_3':mesh.set('file','meshes/base_structure.stl')
    E.SubElement(root.find('asset'),'mesh',name='guard_visual',file='meshes/guard.stl',scale='.001 .001 .001')
    body=root.find("worldbody/body[@name='base_link']")
    inert=body.find('inertial')
    m0=float(inert.get('mass'));c0=np.fromstring(inert.get('pos'),sep=' ');I0=matrix(np.fromstring(inert.get('fullinertia'),sep=' '))
    g=rep['guard'];r=rep['pelvis_removed']
    rows=[(m0,c0,I0),(g['mass_kg'],np.array(g['com_m']),matrix(g['inertia_kg_m2'])),(-r['mass_kg'],np.array(r['com_m']),-matrix(r['inertia_kg_m2']))]
    mass=sum(m for m,c,I in rows);c=sum(m*p for m,p,I in rows)/mass
    I=sum(I+m*(np.dot(p-c,p-c)*np.eye(3)-np.outer(p-c,p-c)) for m,p,I in rows)
    assert np.min(np.linalg.eigvalsh(I))>0
    inert.set('mass',str(mass));inert.set('pos',fmt(c));inert.set('fullinertia',fmt([I[0,0],I[1,1],I[2,2],I[0,1],I[0,2],I[1,2]]))
    E.SubElement(body,'geom',type='mesh',mesh='guard_visual',rgba='.91 .49 .16 1',contype='0',conaffinity='0',group='2')
    for i,(a,b) in enumerate(cfg['rail_segments_m']):
        E.SubElement(body,'geom',name=f'guard_{i:02d}',type='capsule',fromto=fmt([*a,*b]),size=str(cfg['radius_mm']/1000),group='3',rgba='.91 .49 .16 .2',friction='.65 .01 .0001')
    for i,(x,y,z) in enumerate(rep['mount_points_cad_mm']):
        E.SubElement(body,'geom',name=f'guard_mount_{i}',type='cylinder',pos=fmt([-y/1000,x/1000,(z+2.25-190)/1000]),size='.007 .00225',group='3',rgba='.91 .49 .16 .2')
    scene=folder/'scene.xml';E.ElementTree(root).write(scene,encoding='utf-8',xml_declaration=True)
    # Physics stand smoke test with actual CAD mass and collision proxies.
    e=BipedEnv('stand',model_path=scene,max_seconds=3)
    e.reset(seed=42)
    for i in range(150):
        _,_,done,trunc,info=e.step(np.zeros(8))
        if done or trunc:break
    result={'model':str(scene.relative_to(HERE)),'mass_total_g':float(sum(e.model.body_mass)*1000),
            'stand_seconds':(i+1)/50,'stand_reason':info['reason'],'nq':e.model.nq,'nu':e.model.nu,
            'joint_limits':'unchanged V2','torso_com_m':c.tolist()}
    e.close();(folder/'simulation_check.json').write_text(json.dumps(result,indent=2))
    print(name,result,flush=True)
if __name__=='__main__':
    for n in ('compact','mid','deep'):
        if (HERE/n/'mechanical_report.json').is_file():create(n)
