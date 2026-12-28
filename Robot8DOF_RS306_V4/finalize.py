"""Assemble MuJoCo V4 scene from the FreeCAD geometry and the verified V2 joint chain."""
from pathlib import Path
import copy,json,os,sys,zipfile,xml.etree.ElementTree as E
import math
HERE=Path(__file__).resolve().parent
V2=HERE.parent/'Robot8DOF_RS306_V2'
sys.path.insert(0,str(V2/'simulation'))
from biped_env import BipedEnv
import numpy as np
import mujoco

def gui_view(path):
    with zipfile.ZipFile(path) as src,zipfile.ZipFile(V2/'Robot8DOF_RS306_V2.FCStd') as ref:
        if 'GuiDocument.xml' in src.namelist():return
        root=E.fromstring(ref.read('GuiDocument.xml'));provs=root.find('ViewProviderData')
        names={x.get('name') for x in E.fromstring(src.read('Document.xml')).find('Objects') if x.get('type')}
        lookup={x.get('name'):x for x in provs}
        assets={}
        for x in list(provs):
            if x.get('name') not in names:provs.remove(x)
        for n in sorted(names-lookup.keys()):
            vp=copy.deepcopy(lookup['Pelvis']);vp.set('name',n)
            mat=vp.find("Properties/Property[@name='ShapeAppearance']/MaterialList")
            b=bytearray(ref.read(mat.get('file')))
            if n.startswith('Skid_'):b[8:12]=bytes([255,41,125,232])
            elif n=='ESP32S3Envelope':b[8:12]=bytes([255,77,110,36])
            mat.set('file','V4_Material_'+n);assets[mat.get('file')]=bytes(b);provs.append(vp)
        provs.set('Count',str(len(provs)))
        assert names=={x.get('name') for x in provs}
        cam=root.find('Camera');cam.set('settings',cam.get('settings').replace('height 360','height 330'))
        tmp=path.with_suffix('.tmp')
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for i in src.infolist():z.writestr(copy.copy(i),src.read(i.filename))
            z.writestr('GuiDocument.xml',E.tostring(root,encoding='utf-8',xml_declaration=True))
            for n in {x.get('file') for x in root.iter() if x.get('file')}:
                z.writestr(n,assets[n] if n in assets else ref.read(n))
        with zipfile.ZipFile(tmp) as z:
            assert z.testzip() is None and all(z.read(n)==src.read(n) for n in src.namelist())
    os.replace(tmp,path)
def create(name):
    folder=HERE/name;rep=json.loads((folder/'mechanical_report.json').read_text())
    gui_view(folder/rep['assembly'])
    root=E.parse(V2/'simulation'/'scene.xml').getroot();root.set('model','RS306_V4_'+name)
    fmt=lambda x:' '.join(f'{v:.11g}' for v in x)
    asset=root.find('asset');body=root.find("worldbody/body[@name='base_link']")
    for mesh in list(asset.findall('mesh')):
        if mesh.get('name').startswith('base_link_'):asset.remove(mesh)
        else:mesh.set('file',os.path.relpath(V2/'simulation'/mesh.get('file'),folder))
    for geom in list(body.findall('geom')):
        if geom.get('type')=='mesh' or geom.get('name') in ('HeadStand','DisplayBezel','DisplayBack'):body.remove(geom)
    for i,a in enumerate(rep['torso_assets']):
        mesh=f'V4_torso_{i}';E.SubElement(asset,'mesh',name=mesh,file=a['file'],scale='.001 .001 .001')
        E.SubElement(body,'geom',type='mesh',mesh=mesh,rgba=fmt(a['rgba']),contype='0',conaffinity='0',group='2')
    t=rep['torso'];inert=body.find('inertial');inert.set('mass',str(t['mass_kg']));inert.set('pos',fmt(t['com_m']));inert.set('fullinertia',fmt(t['inertia_kg_m2']))
    # Power and IMU envelopes are exact provisional V2 box dimensions.
    for n,xyz,dim in [('ServoPowerEnvelope',(0.,-.0485,.0389),(.024,.018,.009)),
                      ('LogicPowerEnvelope',(0.,.0485,.0389),(.024,.018,.009)),
                      ('IMUEnvelope',(-.029,0.,.0369),(.015,.020,.005))]:
        E.SubElement(body,'geom',name=n,type='box',pos=fmt(xyz),size=fmt(np.array(dim)/2),group='3',rgba='.55 .7 .85 .2')
    for b in rep['added_box_proxies']:
        E.SubElement(body,'geom',name=b['name'],type='box',pos=fmt(b['pos_m']),size=fmt(np.array(b['size_m'])/2),group='3',rgba='.55 .7 .85 .2')
    for b in rep['capsule_proxies']:
        E.SubElement(body,'geom',name=b['name'],type='capsule',fromto=fmt(b['fromto']),size=str(b['radius_m']),group='3',rgba='.91 .49 .16 .2',friction='.65 .01 .0001')
    for b in rep['skid_mount_proxies']:
        E.SubElement(body,'geom',name=b['name']+'_mount',type='cylinder',pos=fmt(b['pos_m']),size=fmt([b['radius_m'],b['halfheight_m']]),group='3',rgba='.91 .49 .16 .2')
    scene=folder/'scene.xml';E.ElementTree(root).write(scene,encoding='utf-8',xml_declaration=True)
    e=BipedEnv('stand',model_path=scene,max_seconds=5)
    e.reset(seed=42);jitter=[];bad=[]
    for i in range(250):
        _,_,done,trunc,info=e.step(np.zeros(8))
        if i>=100:jitter.append(float(np.mean(e.data.qvel[e.vaddr]**2)))
        for c in e.data.contact[:e.data.ncon]:
            if e.floor not in (c.geom1,c.geom2) and c.dist<-.0005:
                pair=(mujoco.mj_id2name(e.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom1),mujoco.mj_id2name(e.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom2))
                if pair not in bad:bad.append(pair)
        if done or trunc:break
    result=dict(model=str(scene.relative_to(HERE)),mass_total_g=float(sum(e.model.body_mass)*1000),stand_seconds=(i+1)/50,
        reason=info['reason'],nq=e.model.nq,nu=e.model.nu,torso_com_m=t['com_m'],joint_rms_rad_s=math.sqrt(np.mean(jitter)) if jitter else None,
        nonfloor_proxy_contacts=bad,limits='unchanged V2')
    e.close();(folder/'simulation_check.json').write_text(json.dumps(result,indent=2));print(name,result,flush=True)
if __name__=='__main__':
    for n in ('compact','skid'):create(n)
