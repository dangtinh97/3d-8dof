# RS306MD V4 — Electronics onboard, self-righting experiments

## Configuration

Retain 8 Futaba RS306MD, 2S battery, IMU rigidly mounted to chassis, servo power/bus and logic power converters. Remove ES3C28P display, bezel, cover, glass, rear electronics envelope and stand; install a low ESP32-S3 carrier and provisional 51 × 25 × 8 mm, 11 g board envelope. The exact board model, connector positions, cable routing, power supply ratings and actual weights must be confirmed before fabrication. No tether or external battery assumed. No hardware control or electrical design validated.

| Variant | Mass estimate | Dimensions (W × D × H) | CAD |
|---|---:|---:|---|
| compact | 421.5 g | 138 × 85 × 246.1 mm | minimal low electronics deck |
| skid | 434.2 g | 138 × 144 × 252 mm | four independent corner supports |
| skid_relief | 433.3 g | same overall bounds | replaceable TPU sole underside relief, experimental only |

V3 compact was 512.1 g. Linkages and servo parameters are inherited unchanged from V2; CAD mass/inertia recalculated for updated torso and relief sole. Normal scenes keep previous safe *simulation* angle limits, not physical device mapping. New carrier uses existing two deck rail holes and strap slots (not specific board fastener holes). Skid adds removable pads with four 2.8 mm through bores; check real screws, design stresses, retention, tool access.

The compact/skid new hard parts have zero neutral BRep volumetric overlaps; 0/92 sampled motion poses intersect added parts. All new carrier/skid/pelvis STL meshes checked watertight. Relief STL pads also watertight. Physical fit/continuous motion/cable/impact strength/fatigue are not verified.

Open FreeCAD files under `compact/`, `skid/`, and `skid_relief/`. Saved GUI metadata copied from working V2; GUI desktop not directly tested. If the assembly is invisible, run `RestoreV4View.FCMacro` or press 0 then V,F. Preview PNG is rendered from actual BRep geometry.

## MuJoCo

Uses existing V2 Python 3.12 virtual environment, keeps old runs untouched. Start from V4 folder:

```bash
python3 run.py simulate --design skid --task stand
python3 run.py simulate --design compact --task stand
python3 run.py simulate --design skid_relief --task stand
# after choosing the geometry, start a NEW run:
python3 run.py train --design skid --task stand --balance --steps 300000 --envs 4 --name v4_skid_balance --live
python3 run.py watch runs/v4_skid_balance --checkpoint best
```

I/K/J/L push, F strong topple, [ ] force, R manual reset, G retry. V4 normal viewer uses the conservative V2 joint limits and attempts bounded recovery after a fall. It does not teleport. No trained recovery actor is supplied for V4. New training run uses V4 scene hash; don't treat V3 checkpoints as validated V4 policies.

## Test evidence

- Normal home PD (no learned actor): all three designs stand for five seconds in headless MuJoCo. Compact/skid 20/20 survived 0.8 N; 10/20 at 1.2 N and 1.6 N, 0.15 s force, 4 directions and 5 seeds. `stability_report.json`.
- Original limits: compact and skid each 0/384 attempts from four settled horizontal fallen orientations, 1/1 from crouch. `*/recovery_report.json`.
- Compact isolated CAD sweep, 5° increments: left/right hip pitch ±110°, knee ±120°, ankle pitch ±100° clear at the tested individual angles; roll sampled -10..50° / -50..10°. These are **not** verified combined or servo travel limits.
- Wide trial (hip ±105°, knee ±115°, ankle ±95°, roll widened): each design 160 candidates per orientation. Skid left got near steady standing (0.86 s); extending home hold to 3 s yielded 6/6 from sampled noisy left starts. Right mirrored only 2/6, reoptimized trajectory 6/6. No raising the robot or external forces after initial placement, no increased torque. Max simulated drive torque 0.32 N m. Results in `skid/wide_verification.json`, `skid/refined_side.json`.
- **Not validated for fabrication or hardware:** interlink exact CAD trace check on successful skid trajectories found left 3/54 sampled collisions (TPU sole vs leg), right 5/56 (TPU sole vs pelvis/leg). Full motion and cables still need work. The experimental angles are NOT enabled in default training or interactive model. The original side recovery trajectories failed on `skid_relief` after explicitly changing contact geometry, 0/6 each direction. Recovery with a modified sole must be reoptimized and checked again. Local trajectory refinement on relief produced 1/6 left and 4/6 right, with nominal seed 42 passing only left; it is not an improvement in robust success and is not the selected baseline. See `skid_relief/refined_verification.json`. Its successful nominal left trace still has 4/54 sampled CAD overlaps (TPU only); no variant is cleared for wide hardware operation.
- Front/back refinement did not yield a stable stand, even with trial wide limits. Further redesign/training is needed. Do not claim successful getup from every fall direction.

### Replay the promising side trial (simulation only)

```bash
python3 run.py replay-wide --replay left
python3 run.py replay-wide --replay right
# alternative relief experiment, nominal left only:
python3 run.py replay-wide --design skid_relief --replay left
```

Initial settled fall, then real physics and bounded servo targets. No forced root pose changes during the attempt. This explicit replay uses hypothetical wide joint ranges and the original skid sole; the model/angles are not safe hardware commands. Do not infer behavior from K/F pushed falls, which may have different initial states. GUI not verified directly; replay trajectories tested headless.

```bash
python3 run.py check-recovery --design skid --trials 96
python3 run.py check-recovery --design skid --replay supine
python3 run.py train-recovery --design skid --stage near --steps 300000 --envs 4 --name v4_skid_near --live
```

Recovery training schema is independent of walk/stand and remains on the conservative range. Experimental broader angles require further CAD, mechanical servo/cable fit, calibrated feedback and actual load verification. No policy is approved for a real robot.

## Build/reproduce

`BuildV4.FCMacro`, `finalize.py`, `clearance_check.py`, `check_motion.py`, `BuildRelief.FCMacro`, `finalize_relief.py` generate CAD and physics. FreeCAD Python 3.12 from installed FreeCAD, V2 venv for Python simulations. For the V2 legs and TPU pad geometry use V2 STL and derived meshes; only new/changed parts are in V4 STL folders. Kit includes V2 dependency files, no virtual environment or run checkpoints.
