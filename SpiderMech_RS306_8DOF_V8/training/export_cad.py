"""Export the current Draft.FCStd to a standalone MuJoCo scene (FreeCAD Python)."""
import FreeCAD as App
import Part
import MeshPart
from pathlib import Path
import hashlib
import json
import os
import re
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
DRAFT = HERE.parent / "Draft.FCStd"
OUT = Path(os.environ.get("SPIDER_SIM_OUT", str(HERE))).resolve()
V = App.Vector
UP = V(0, 0, 1)
LEGS = (("FL", 1, 1), ("FR", 1, -1), ("RL", -1, 1), ("RR", -1, -1))


def fmt(values):
    return " ".join(f"{value:.8g}" for value in values)


def mass_for(obj):
    name = obj.Name
    if re.fullmatch(r"(FL|FR|RL|RR)[12]Body", name):
        return 0.0199
    if name.startswith("BatteryCell"):
        return 0.047
    if name.startswith("Hip") or "M2x8" in name or getattr(obj, "MechanicalRole", "") == "hardware":
        return max(0.00002, obj.Shape.Volume * 7.8e-6)
    if getattr(obj, "MechanicalRole", "") in {"shaft", "horn"}:
        return obj.Shape.Volume * 2.7e-6
    return max(0.00002, obj.Shape.Volume * 1.0e-6)


def centroid(shape):
    solids = shape.Solids
    return sum((solid.CenterOfMass * solid.Volume for solid in solids), V()) / sum(
        solid.Volume for solid in solids)


def add_link(doc, assets, node, link, origin):
    parts = []
    for obj in doc.Objects:
        if not getattr(obj, "Shape", None) or obj.Shape.isNull() or not obj.Shape.Solids:
            continue
        name = obj.Name
        role = getattr(obj, "MechanicalRole", "")
        if role == "cable_preview":
            continue
        owner = getattr(obj, "MotionLink", "")
        if "HipServoCap" in name or "HipCapM2x8" in name or name.startswith("Battery"):
            owner = "base"
        if "CoxaNoseCap" in name or "CoxaCapM2x8" in name:
            owner = name[:2] + "_coxa"
        if owner != link:
            continue
        shape = obj.Shape.copy()
        shape.translate(-origin)
        parts.append((shape, mass_for(obj), centroid(shape)))
    assert parts, link
    mass = sum(weight for _, weight, _ in parts)
    com = sum((center * weight for _, weight, center in parts), V()) / mass
    inertia = [0.0, 0.0, 0.0]
    for shape, weight, center in parts:
        box = shape.BoundBox
        dims = [box.XLength, box.YLength, box.ZLength]
        offset = center - com
        for axis in range(3):
            other = [index for index in range(3) if index != axis]
            inertia[axis] += weight * sum(dims[i] ** 2 / 12 + offset[i] ** 2 for i in other) * 1e-6
    ET.SubElement(node, "inertial", pos=fmt(com * .001), mass=f"{mass:.8g}", diaginertia=fmt(inertia))
    mesh = MeshPart.meshFromShape(Shape=Part.makeCompound([shape for shape, _, _ in parts]),
                                  LinearDeflection=.32, AngularDeflection=.45, Relative=False)
    path = OUT / "meshes" / f"{link}.stl"
    mesh.write(str(path))
    ET.SubElement(assets, "mesh", name=link, file=f"meshes/{path.name}", scale=".001 .001 .001")
    ET.SubElement(node, "geom", type="mesh", mesh=link, group="2", contype="0", conaffinity="0",
                  rgba=".18 .50 .70 1" if link == "base" or link.endswith("coxa") else ".28 .34 .41 1")
    return mass


def main():
    (OUT / "meshes").mkdir(parents=True,exist_ok=True)
    doc = App.openDocument(str(DRAFT))
    scene = ET.Element("mujoco", model="SpiderMech_V8_Draft")
    ET.SubElement(scene, "compiler", angle="radian", inertiafromgeom="false")
    ET.SubElement(scene, "option", timestep=".002", integrator="implicitfast")
    assets = ET.SubElement(scene, "asset")
    world = ET.SubElement(scene, "worldbody")
    ET.SubElement(world, "light", pos="0 -.6 1", dir="0 .3 -1")
    ET.SubElement(world, "geom", name="floor", type="plane", size="2 2 .1", rgba=".15 .18 .21 1",
                  friction=".95 .008 .0001", contype="1", conaffinity="2")
    base = ET.SubElement(world, "body", name="base", pos="0 0 .06")
    ET.SubElement(base, "freejoint", name="root")
    ET.SubElement(base, "site", name="imu", size=".002")
    ET.SubElement(base, "camera", name="follow", mode="trackcom", pos=".50 -.60 .32", xyaxes=".77 .64 0 -.23 .28 .93")
    actuator = ET.SubElement(scene, "actuator")
    sensor = ET.SubElement(scene, "sensor")
    ET.SubElement(sensor, "gyro", name="imu_gyro", site="imu")
    origin = V(0, 0, 60)
    total_mass = add_link(doc, assets, base, "base", origin)
    ET.SubElement(base, "geom", name="belly", type="box", size=".038 .022 .011", pos="0 0 -.031",
                  contype="2", conaffinity="1", group="3")
    joint_order = []
    for tag, sx, sy in LEGS:
        radial = V(sx, sy, 0)
        radial.normalize()
        hip = V(40 * sx, 29 * sy, 60)
        knee = hip + radial * 51
        pitch = UP.cross(radial) * (sx * sy)
        pitch.normalize()
        parent = base
        for name, link, anchor, rel, axis in (
            (tag+"_yaw", tag+"_coxa", hip, hip-origin, UP),
            (tag+"_pitch", tag+"_tibia", knee, knee-hip, pitch),
        ):
            node = ET.SubElement(parent, "body", name=link, pos=fmt(rel * .001))
            ET.SubElement(node, "joint", name=name, type="hinge", axis=fmt(axis),
                          range="-.52 .52", limited="true", damping=".018", armature=".000035")
            ET.SubElement(actuator, "position", name=name, joint=name, kp="2.5", kv=".05",
                          ctrlrange="-.52 .52", forcerange="-.32 .32")
            joint_order.append(name)
            total_mass += add_link(doc, assets, node, link, anchor)
            parent = node
        toe = radial * .044542 + UP * -.054 + pitch * .01775
        ET.SubElement(node, "geom", name=tag+"_toe", type="sphere", pos=fmt(toe), size=".0058",
                      friction="1 .008 .0001", contype="2", conaffinity="1", group="3")
        ET.SubElement(node, "geom", name=tag+"_shin", type="capsule", size=".004",
                      fromto=fmt([*list(toe*.18), *list(toe*.87)]), contype="2", conaffinity="1", group="3")
        ET.SubElement(node, "site", name=tag+"_toe_site", pos=fmt(toe), size=".001")
    ET.indent(scene)
    ET.ElementTree(scene).write(OUT/"scene.xml", encoding="utf-8", xml_declaration=True)
    (OUT/"model.json").write_text(json.dumps({
        "cad":DRAFT.name, "cad_sha256":hashlib.sha256(DRAFT.read_bytes()).hexdigest(),
        "joint_order":joint_order, "estimated_mass_kg":round(total_mass,4),
        "collision_model":"simplified toes, shins and belly against floor; no robot self-contact",
        "servo_model":"estimated; not calibrated to physical RS306MD-DF",
    }, indent=2)+"\n")
    print(f"Exported {len(joint_order)} joints, estimated mass {total_mass:.3f} kg")


if __name__ == "__main__":
    main()
