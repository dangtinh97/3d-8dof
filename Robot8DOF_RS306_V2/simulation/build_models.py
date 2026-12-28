"""Generate MJCF and URDF from the FreeCAD export, without third-party packages."""
from pathlib import Path
import json, math, xml.etree.ElementTree as E
P=Path(__file__).resolve().parent
def f(v):
    if isinstance(v,(list,tuple)):return ' '.join(f(x) for x in v)
    return format(v,'.10g')
d=json.loads((P/'model_data.json').read_text()); L=d['links']; J=d['joints']
sweep=json.loads((P.parent/'motion_check.json').read_text())['result']
for j in J:
    lo,hi=sweep[j['side']][str(j['index']+1)]['contiguous_clear_sample_range_deg']
    if j.get('cad_sign',1)<0:lo,hi=-hi,-lo
    # margins on sampled clearance (5 deg except small inward roll).
    margin=3 if j['index']==0 else 5
    j['range_rad']=[math.radians(lo+margin),math.radians(hi-margin)]
    j['range_deg']=[lo+margin,hi-margin]
def add(parent,tag,**kw):
    return E.SubElement(parent,tag,{k:f(v) if isinstance(v,(float,int,list,tuple)) else str(v) for k,v in kw.items()})
def save(e,path):E.indent(e);E.ElementTree(e).write(path,encoding='utf-8',xml_declaration=True)
m=E.Element('mujoco',model='RS306_V2_Juan_style')
add(m,'compiler',angle='radian',inertiafromgeom='false',autolimits='true')
add(m,'option',timestep=.002,gravity=[0,0,-9.81],integrator='implicitfast',iterations=60)
default=add(m,'default');add(default,'joint',damping=.018,armature=.000035,frictionloss=.008)
add(default,'geom',friction=[.65,.01,.0001],condim=3,solref=[.008,1],solimp=[.9,.95,.001])
ass=add(m,'asset')
for link in L.values():
    for v in link['visual']:
        v['mesh']=Path(v['file']).stem
        add(ass,'mesh',name=v['mesh'],file=v['file'],scale=[.001]*3)
add(ass,'texture',name='grid',type='2d',builtin='checker',rgb1=[.17,.20,.24],rgb2=[.24,.28,.33],width=256,height=256)
add(ass,'material',name='floor_mat',texture='grid',texrepeat=[8,8],reflectance=.05)
w=add(m,'worldbody')
add(w,'light',pos=[-1,-1,2],dir=[.4,.4,-1],diffuse=[.7,.7,.7])
add(w,'geom',name='floor',type='plane',size=[2,2,.1],material='floor_mat',friction=[.85,.01,.0001])
def body(p,k,ij=None):
    l=L[k]; b=add(p,'body',name=l['name'],pos=ij['origin_m'] if ij else [0,0,.192])
    if ij:add(b,'joint',name=ij['name'],type='hinge',axis=ij['axis'],range=ij['range_rad'],limited='true')
    else:
        add(b,'freejoint',name='root')
        add(b,'site',name='imu',pos=d['imu_pos_m'],size=.003,rgba=[1,.5,.1,1])
        add(b,'camera',name='follow',mode='trackcom',pos=[.55,-.65,.30],xyaxes=[.78,.625,0,-.22,.28,.93])
    add(b,'inertial',pos=l['com_m'],mass=l['mass_kg'],fullinertia=l['inertia_kg_m2'])
    for v in l['visual']:add(b,'geom',type='mesh',mesh=v['mesh'],rgba=v['rgba'],contype=0,conaffinity=0,group=2)
    for c in l['collision']:
        kw=dict(name=c['name'],type='box',pos=c['pos_m'],size=[x/2 for x in c['size_m']],group=3,rgba=[.55,.7,.85,.20])
        if c.get('sole'):kw.update(friction=[1,.01,.0001],priority=1)
        add(b,'geom',**kw)
        if c.get('sole'):
            add(b,'site',name=l['name']+'_sole',pos=c['pos_m'],size=[x/2 for x in c['size_m']],type='box',rgba=[0,0,0,0])
    for j in J:
        if j['parent']==k:body(b,j['child'],j)
body(w,'Torso')
act=add(m,'actuator')
for j in J:add(act,'motor',name=j['name'],joint=j['name'],gear=1,ctrllimited='true',ctrlrange=[-.49,.49],forcelimited='true',forcerange=[-.49,.49])
sensor=add(m,'sensor')
add(sensor,'framequat',name='imu_quat',objtype='site',objname='imu')
add(sensor,'gyro',name='imu_gyro',site='imu')
add(sensor,'accelerometer',name='imu_accel',site='imu')
for j in J:
    add(sensor,'jointpos',name=j['name']+'_pos',joint=j['name'])
    add(sensor,'jointvel',name=j['name']+'_vel',joint=j['name'])
for k in ('L4','R4'):
    add(sensor,'touch',name=L[k]['name']+'_touch',site=L[k]['name']+'_sole')
key=add(m,'keyframe');add(key,'key',name='neutral',qpos=[0,0,.192,1,0,0,0]+[0]*8)
home=json.loads((P.parent/'home_pose.json').read_text())['selected']
assert not home['intersections'], 'No clear home pose'
home_q=[math.radians(q) for q in home['angles_deg']]
assert all(j['range_rad'][0]<=q<=j['range_rad'][1] for j,q in zip(J,home_q))
add(key,'key',name='home',qpos=[0,0,home['base_height_m'],1,0,0,0]+home_q)
save(m,P/'scene.xml')
u=E.Element('robot',name='RS306_V2_Juan_style')
for k,l in L.items():
    b=add(u,'link',name=l['name'])
    a=add(b,'inertial');add(a,'origin',xyz=l['com_m'],rpy=[0]*3);add(a,'mass',value=l['mass_kg'])
    add(a,'inertia',**dict(zip(['ixx','iyy','izz','ixy','ixz','iyz'],l['inertia_kg_m2'])))
    for v in l['visual']:
        a=add(b,'visual');add(a,'origin',xyz=[0]*3,rpy=[0]*3);add(add(a,'geometry'),'mesh',filename=v['file'],scale=[.001]*3)
        add(add(a,'material',name=v['mesh']),'color',rgba=v['rgba'])
    for c in l['collision']:
        a=add(b,'collision',name=c['name']);add(a,'origin',xyz=c['pos_m'],rpy=[0]*3);add(add(a,'geometry'),'box',size=c['size_m'])
for j in J:
    b=add(u,'joint',name=j['name'],type='revolute')
    add(b,'parent',link=L[j['parent']]['name']);add(b,'child',link=L[j['child']]['name'])
    add(b,'origin',xyz=j['origin_m'],rpy=[0]*3);add(b,'axis',xyz=j['axis'])
    add(b,'limit',lower=j['range_rad'][0],upper=j['range_rad'][1],effort=.49,velocity=6.0)
    add(b,'dynamics',damping=.018,friction=.008)
save(u,P/'robot.urdf')
conf={'model':'scene.xml','joint_order':[j['name'] for j in J],'joint_limits_rad':[j['range_rad'] for j in J],
      'joint_limits_deg':[j['range_deg'] for j in J],'servo_id_suggestions':list(range(1,9)),
      'physical_servo_zero_offsets_rad':[None]*8,'physical_servo_directions':[None]*8,
      'sim_dt':.002,'control_hz':50,'kp':2.5,'kd':.055,'torque_limit_nm':.32,'stall_reference_nm':.49,
      'no_load_speed_rad_s':6.,'delay_control_ticks':1,'motor_caution':'Estimated; identify on actual hardware. No real servo command mapping calibrated.',
      'observation_schema':'rs306-v2-phase-34-v1','obs_fields':{'projected_gravity':3,'gyro_div5':3,'q_minus_home_times2':8,'qd_div6':8,'previous_action':8,'command_scaled':2,'gait_phase_sin_cos':2},
      'home_rad':home_q,'action':'8 normalized residual joint targets, bounded around home or gait reference; see control.py'}
(P/'config.json').write_text(json.dumps(conf,indent=2))
print('Wrote scene.xml, robot.urdf, config.json')
