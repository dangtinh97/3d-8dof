"""Always run static checks; optionally compile and run physics with installed dependencies."""
import argparse, math, json, struct, sys
from pathlib import Path
import xml.etree.ElementTree as E
P=Path(__file__).resolve().parent
def static():
    d=json.loads((P/'model_data.json').read_text());c=json.loads((P/'config.json').read_text())
    links=d['links']; joints=d['joints']; m=E.parse(P/'scene.xml').getroot();u=E.parse(P/'robot.urdf').getroot()
    assert len(links)==len(u.findall('link'))==9
    assert len(joints)==len(u.findall('joint'))==len(m.findall('.//worldbody//joint'))==8
    assert len(m.findall('actuator/motor'))==8
    assert len(m.findall('.//worldbody//freejoint'))==1
    assert c['joint_order']==[j['name'] for j in joints]
    assert len(c['home_rad'])==8
    assert sum(c['obs_fields'].values())==34
    assert c['observation_schema']=='rs306-v2-phase-34-v1'
    total=sum(l['mass_kg'] for l in links.values())
    assert .2<total<1.0
    triangles=0
    assert len({v['file'] for l in links.values() for v in l['visual']})==len(m.findall('asset/mesh'))
    def positive(a,b,c,x,y,z):
        # Sylvester criterion for symmetric inertia or second moment matrix.
        return a>0 and a*b-x*x>0 and a*b*c+2*x*y*z-a*z*z-b*y*y-c*x*x>0
    for l in links.values():
        a,b,c0,x,y,z=l['inertia_kg_m2']
        assert positive(a,b,c0,x,y,z),l['name']
        t=(a+b+c0)/2
        assert positive(t-a,t-b,t-c0,-x,-y,-z),l['name']+' invalid inertia triangle'
        assert l['mass_kg']>0
        for v in l['visual']:
            data=(P/v['file']).read_bytes()
            count=struct.unpack_from('<I',data,80)[0]
            assert len(data)==84+50*count and count>=4,(v['file'],count)
            triangles+=count
        for a in l['collision']:assert min(a['size_m'])>0,a['name']
    # all axes unit and link relative offsets reconstruct the CAD positions exactly.
    for j,lim,q in zip(joints,c['joint_limits_rad'],c['home_rad']):
        assert abs(sum(x*x for x in j['axis'])-1)<1e-10
        assert lim[0]<q<lim[1],j['name']
        for p,dx,t in zip(links[j['parent']]['world_m'],j['origin_m'],links[j['child']]['world_m']):assert abs(p+dx-t)<1e-8
    # Static zero-pose nonadjacent proxy boxes must not overlap by positive volume.
    pairs={(j['parent'],j['child']) for j in joints}
    for i,(a,l) in enumerate(links.items()):
        for b,r in list(links.items())[i+1:]:
            if (a,b) in pairs or (b,a) in pairs:continue
            for x in l['collision']:
                for y in r['collision']:
                    ol=[min(p+v+h/2,q+w+k/2)-max(p+v-h/2,q+w-k/2)
                        for p,v,h,q,w,k in zip(l['world_m'],x['pos_m'],x['size_m'],r['world_m'],y['pos_m'],y['size_m'])]
                    assert min(ol)<=1e-6,(x['name'],y['name'],ol)
    home=json.loads((P.parent/'home_pose.json').read_text())['selected']
    assert not home['intersections']
    print(f'Static OK: 9 links, 8 hinges, {total*1000:.1f} g provisional, {triangles} visual triangles, no nonadjacent proxy box overlap in CAD neutral.')
    return {'static':'passed','link_count':9,'hinges':8,'mass_kg_estimated':total,'visual_triangles':triangles,
            'home_angles_deg':home['angles_deg'],'home_cad_intersections':home['intersections']}
def physics():
    import numpy as np
    import mujoco
    from biped_env import BipedEnv, OBS_DIM
    from stable_baselines3.common.env_checker import check_env
    from stable_baselines3 import PPO
    import torch
    env=BipedEnv()
    try:
        assert (env.model.nq,env.model.nv,env.model.nu)==(15,14,8)
        check_env(env,warn=True)
        obs,_=env.reset(seed=42,options={'exact_home':True})
        assert obs.shape==(OBS_DIM,) and np.isfinite(obs).all()
        survived=0;last={}
        for i in range(150):
            obs,r,done,trunc,last=env.step(np.zeros(8))
            assert np.isfinite(obs).all() and np.isfinite(r)
            survived=i+1
            if done or trunc:break
        print(f'MuJoCo compiled; Gym check passed; home hold {survived/50:.2f} s of 3 s, reason={last.get("reason","")}.')
    finally:env.close()
    # Check a few random actions in a randomized walk env + actual PPO update.
    wenv=BipedEnv('walk',True,max_seconds=1.,reset_noise=.08)
    try:
        check_env(wenv,warn=True)
        obs,_=wenv.reset(seed=5)
        for _ in range(30):
            obs,r,done,trunc,info=wenv.step(wenv.action_space.sample())
            assert obs.shape==(OBS_DIM,) and np.isfinite(obs).all() and np.isfinite(r)
            assert np.all(wenv.target>=wenv.low-1e-8) and np.all(wenv.target<=wenv.high+1e-8)
            if done or trunc:obs,_=wenv.reset()
        torch.set_num_threads(1)
        model=PPO('MlpPolicy',wenv,n_steps=32,batch_size=16,n_epochs=1,device='cpu',seed=17,verbose=0)
        model.learn(total_timesteps=32)
        print('PPO smoke: 32 actual simulated steps + one optimization update.')
    finally:wenv.close()
    return {'physics':'passed API smoke','ppo_smoke_steps':32,'home_hold_s':survived/50,
            'home_hold_3s':survived==150,'home_hold_reason':last.get('reason','')}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--static',action='store_true');p.add_argument('--report',action='store_true');args=p.parse_args()
    import unittest
    from test_control import ControlTests
    tests=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(ControlTests))
    if not tests.wasSuccessful():sys.exit(1)
    result=static();result['control_tests']=tests.testsRun
    if not args.static:
        try:result.update(physics())
        except ModuleNotFoundError as e:
            result['physics']='not run: '+str(e)
            if args.report:(P/'test_report.json').write_text(json.dumps(result,indent=2))
            print('Install requirements in Python 3.11/3.12, then rerun.',file=sys.stderr);sys.exit(2)
        except Exception as e:
            result['physics']='failed: '+str(e)
            if args.report:(P/'test_report.json').write_text(json.dumps(result,indent=2))
            raise
    else:result['physics']='not run (--static)'
    if args.report:(P/'test_report.json').write_text(json.dumps(result,indent=2))
