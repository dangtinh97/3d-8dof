"""Create the 9-link 8-hinge MuJoCo model from CAD-derived mass and meshes."""
from pathlib import Path
import json,xml.etree.ElementTree as E
import numpy as np
import mujoco
H=Path(__file__).resolve().parent
data=json.loads((H/'model_data.json').read_text())
legs=('fl','fr','rl','rr')
# Wide enough for low-speed straight gait, subject to later CAD motion checks.
# These are not calibrated physical servo angles.
limits_deg=[[-45,45],[-70,70]]*4
home_deg=data['home_deg']
outward_deg=[-18,18,-18,18,18,-18,18,-18]
fmt=lambda a:' '.join(f'{float(x):.11g}' for x in a)
root=E.Element('mujoco',model='RS306MD_Quad8')
E.SubElement(root,'compiler',angle='radian',inertiafromgeom='false',autolimits='true')
E.SubElement(root,'option',timestep='.002',gravity='0 0 -9.81',integrator='implicitfast',iterations='60')
default=E.SubElement(root,'default')
E.SubElement(default,'joint',damping='.018',armature='3.5e-05',frictionloss='.008')
E.SubElement(default,'geom',friction='.65 .01 .0001',condim='3',solref='.008 1',solimp='.9 .95 .001')
assets=E.SubElement(root,'asset')
E.SubElement(assets,'texture',name='grid',type='2d',builtin='checker',rgb1='.17 .20 .24',rgb2='.24 .28 .33',width='256',height='256')
E.SubElement(assets,'material',name='floor_mat',texture='grid',texrepeat='8 8',reflectance='.03')
wb=E.SubElement(root,'worldbody');E.SubElement(wb,'light',pos='-.7 -.7 2',dir='.4 .4 -1',diffuse='.75 .75 .75')
E.SubElement(wb,'geom',name='floor',type='plane',size='3 3 .1',material='floor_mat',friction='.85 .01 .0001')
bodies={};js={j['child']:j for j in data['joints']}
for name,link in data['links'].items():
    parent=wb if name=='base' else bodies[js[name]['parent']]
    loc=[0,0,.103] if name=='base' else (np.array(link['origin_mm'])-np.array(data['links'][js[name]['parent']]['origin_mm']))*.001
    b=E.SubElement(parent,'body',name=name,pos=fmt(loc));bodies[name]=b
    if name=='base':
        E.SubElement(b,'freejoint',name='root')
        E.SubElement(b,'site',name='imu',pos=fmt(data['imu_pos_m']),size='.0025',rgba='1 .5 .1 1')
        E.SubElement(b,'camera',name='follow',mode='trackcom',pos='.55 -.65 .38',xyaxes='.763 .646 0 -.298 .352 .887')
    else:
        j=js[name];k=data['joints'].index(j)
        E.SubElement(b,'joint',name=j['name'],axis=fmt(j['axis']),range=fmt(np.deg2rad(limits_deg[k])),limited='true',type='hinge')
    E.SubElement(b,'inertial',pos=fmt(link['com_m']),mass=str(link['mass_kg']),fullinertia=fmt(link['inertia_kg_m2']))
    for i,v in enumerate(link['visual']):
        mesh=f'{name}_mesh_{i}';E.SubElement(assets,'mesh',name=mesh,file=v['file'],scale='.001 .001 .001')
        E.SubElement(b,'geom',type='mesh',mesh=mesh,rgba=fmt(v['rgba']),contype='0',conaffinity='0',group='2')
    for c in link['collision']:
        is_toe=c['name'].endswith('Toe')
        E.SubElement(b,'geom',name=c['name'],type='box',pos=fmt(c['pos_m']),size=fmt(np.array(c['size_m'])/2),group='3',
            rgba='.45 .7 .85 .25',**({'friction':'1 .01 .0001','priority':'1'} if is_toe else {}))
        if is_toe:E.SubElement(b,'site',name=name+'_contact',type='box',pos=fmt(c['pos_m']),size=fmt(np.array(c['size_m'])/2),rgba='0 0 0 0')
act=E.SubElement(root,'actuator')
for j in data['joints']:E.SubElement(act,'motor',name=j['name'],joint=j['name'],gear='1',ctrlrange='-.32 .32',ctrllimited='true')
sens=E.SubElement(root,'sensor')
E.SubElement(sens,'gyro',name='imu_gyro',site='imu')
E.SubElement(sens,'accelerometer',name='imu_acc',site='imu')
E.SubElement(sens,'framequat',name='imu_quat',objtype='site',objname='imu')
for l in legs:E.SubElement(sens,'touch',name=l+'_touch',site=l.upper()+'_lower_contact')
key=E.SubElement(root,'keyframe')
path=H/'scene.xml'
# First compile to derive initial floor-aligned root height from the physical toes
# and other collision boxes rather than assuming a theoretical length.
E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
m=mujoco.MjModel.from_xml_path(str(path));d=mujoco.MjData(m)
names=[j['name'] for j in data['joints']]
qaddr=[m.jnt_qposadr[m.joint(n).id] for n in names]
for tag,qs in [('home',home_deg),('outward',outward_deg)]:
    mujoco.mj_resetData(m,d);d.qpos[:3]=0;d.qpos[3:7]=[1,0,0,0];d.qpos[qaddr]=np.deg2rad(qs)
    mujoco.mj_forward(m,d)
    mins=[d.geom_xpos[i,2]-np.abs(d.geom_xmat[i].reshape(3,3)[2])@m.geom_size[i]
          for i in range(m.ngeom) if m.geom_contype[i] and m.geom_type[i]==mujoco.mjtGeom.mjGEOM_BOX]
    d.qpos[2]=.0006-min(mins);E.SubElement(key,'key',name=tag,qpos=fmt(d.qpos))
    print(tag,'initial height',d.qpos[2],flush=True)
E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
cfg=dict(joint_order=names,limits_deg=limits_deg,home_deg=home_deg,outward_deg=outward_deg,servo_torque_nm=.32,servo_speed_rad_s=6,control_hz=50,sim_dt=.002,kp=2.5,kd=.055,delay_ticks=1,
         warning='Provisional motor, mass and contacts; no measured calibration. Do not send actions directly to hardware.')
(H/'config.json').write_text(json.dumps(cfg,indent=2))
print('model',m.nbody,m.nq,m.nu,'mass',sum(m.body_mass))
