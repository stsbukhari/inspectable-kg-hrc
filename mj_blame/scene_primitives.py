"""UR5e + Robotiq 2F-85 (MuJoCo Menagerie, BSD-3) table-top scene for the stage-5 blame test."""
import os, numpy as np, mujoco
MENAG = os.environ.get("MENAGERIE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "mujoco_menagerie"))

# name: (class, geom type, size, mass)  sizes are MuJoCo half-sizes / radius
OBJECTS = {
    "phone":  ("call",  "box",      [0.018, 0.035, 0.04], 0.17),
    "sponge": ("clean", "box",      [0.022, 0.045, 0.025], 0.03),
    "cup":    ("drink", "cylinder", [0.028, 0.045], 0.15),
    "apple":  ("eat",   "sphere",   [0.032], 0.15),
    "block":  ("play",  "box",      [0.022, 0.022, 0.022], 0.05),
    "book":   ("read",  "box",      [0.02, 0.05, 0.045], 0.30),
    "pen":    ("write", "box",      [0.008, 0.06, 0.008], 0.015),
    "watch":  ("wear",  "box",      [0.016, 0.025, 0.018], 0.05),
}
CLASS2OBJ = {v[0]: k for k, v in OBJECTS.items()}
TABLE_Z = 0.0
POSITIONS = [(x, y) for x in (0.40, 0.55) for y in (-0.30, -0.10, 0.10, 0.30)]
HANDOVER = np.array([0.30, -0.35, 0.35])

def build():
    arm = mujoco.MjSpec.from_file(f"{MENAG}/universal_robots_ur5e/ur5e.xml")
    grip = mujoco.MjSpec.from_file(f"{MENAG}/robotiq_2f85/2f85.xml")
    site = arm.site("attachment_site")
    site.attach_body(grip.body("base_mount"), "g_", "")
    w = arm.worldbody
    arm.option.timestep = 0.002
    arm.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    arm.option.impratio = 10
    w.add_light(pos=[0, 0, 3], dir=[0, 0, -1])
    w.add_geom(name="table", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[2, 2, 0.1],
               rgba=[0.8, 0.75, 0.7, 1], friction=[1, 0.005, 0.0001])
    types = {"box": mujoco.mjtGeom.mjGEOM_BOX, "cylinder": mujoco.mjtGeom.mjGEOM_CYLINDER,
             "sphere": mujoco.mjtGeom.mjGEOM_SPHERE}
    for i, (n, (c, t, s, m)) in enumerate(OBJECTS.items()):
        b = w.add_body(name=n, pos=[0.4, -0.3 + 0.1 * i, 0.1])
        b.add_freejoint(name=n + "_j")
        sz = list(s) + [0] * (3 - len(s))
        b.add_geom(name=n + "_g", type=types[t], size=sz, mass=m,
                   friction=[1.0, 0.005, 0.0001], condim=4, priority=1,
                   rgba=list(np.random.RandomState(i).uniform(0.2, 0.9, 3)) + [1])
    return arm.compile()

def half_height(n):
    c, t, s, m = OBJECTS[n]
    return s[2] if t == "box" else (s[1] if t == "cylinder" else s[0])
