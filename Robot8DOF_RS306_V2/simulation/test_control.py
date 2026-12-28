"""Dependency-free unit tests for the policy/joint contract.
Run: python -m unittest -v test_control.py
"""
import math,random,unittest
from control import HOME,LIMITS,CONFIG,OBSERVATION_VERSION,RESIDUAL_SCALE,phase_rate,phase_features,nominal_pose,targets

class ControlTests(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(CONFIG['observation_schema'],OBSERVATION_VERSION)
        self.assertEqual(sum(CONFIG['obs_fields'].values()),34)
        self.assertEqual(len(HOME),8)
        self.assertEqual(len(LIMITS),8)
    def test_stand(self):
        self.assertEqual(nominal_pose(.5,0,0),HOME)
        self.assertEqual(targets([0]*8,.5,[0,0],1),HOME)
        self.assertEqual(phase_features(.5,0,0),(0,1))
        self.assertEqual(phase_rate(0,0),0)
    def test_disabled_gait(self):
        self.assertEqual(targets([0]*8,.5,[.1,.2],0),HOME)
    def test_limits(self):
        rng=random.Random(42)
        for _ in range(5000):
            phase=rng.uniform(-5,5)
            pose=targets([rng.uniform(-4,4) for _ in range(8)],phase,[rng.uniform(-.2,.2),rng.uniform(-.5,.5)],rng.random())
            self.assertTrue(all(lo<=q<=hi for q,(lo,hi) in zip(pose,LIMITS)))
            self.assertTrue(all(math.isfinite(q) for q in pose))
    def test_oscillator_continuity(self):
        a=nominal_pose(.999999,.08,0);b=nominal_pose(0,.08,0)
        self.assertLess(max(abs(x-y) for x,y in zip(a,b)),.00001)
        s,c=phase_features(.123,.08,0)
        self.assertAlmostEqual(s*s+c*c,1.)
    def test_residual_local(self):
        a=targets([1,0,0,0,0,0,0,0],0,[0,0],0)
        self.assertAlmostEqual(a[0],min(HOME[0]+RESIDUAL_SCALE[0],LIMITS[0][1]))
        self.assertEqual(a[1:],HOME[1:])
    def test_reject_bad_action(self):
        with self.assertRaises(ValueError):targets([0]*7,0,[0,0],0)
        with self.assertRaises(ValueError):targets([float('nan')]*8,0,[0,0],0)
if __name__=='__main__':unittest.main()
