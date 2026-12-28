"""UR5e + Robotiq 2F-85 (MuJoCo Menagerie, BSD-3) with scanned household objects for the
stage-5 blame test. Objects: YCB (elpis-lab/YCB_Dataset MJCF conversion, MIT; YCB models
CC-BY 4.0) and Google Scanned Objects (kevinzakka/mujoco_scanned_objects; CC-BY 4.0).
No openly licensed scanned phone was found, so the phone is a phone-sized block (71x147x8 mm,
170 g) lying on a charging stand narrower than the phone, so that the fingers can reach its edges.
The first version with primitive shapes is kept as scene_primitives.py."""
import os, glob, numpy as np, mujoco
_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")   # filled by get_assets.sh
MENAG = os.environ.get("MENAGERIE", os.path.join(_ASSETS, "mujoco_menagerie"))
YCB = os.environ.get("YCB", os.path.join(_ASSETS, "YCB_Dataset", "ycb"))
GSO = os.environ.get("GSO", os.path.join(_ASSETS, "mujoco_scanned_objects", "models"))

# name: (class, source, model id, mass kg, z-rotation-free rest orientation quat)
OBJECTS = {
    "phone":   ("call",  "box",  [0.0355, 0.0735, 0.004], 0.17),
    "sponge":  ("clean", "gso",  "Big_O_Sponges_Assorted_Cellulose_12_pack", 0.06),
    "cup":     ("drink", "ycb",  "c_cups", 0.017),
    "apple":   ("eat",   "ycb",  "apple", 0.068),
    "cube":    ("play",  "ycb",  "rubiks_cube", 0.094),
    "book":    ("read",  "gso",  "Eat_to_Live_The_Amazing_NutrientRich_Program_for_Fast_and_Sustained_Weight_Loss_Revised_Edition_Book", 0.35),
    "marker":  ("write", "ycb",  "large_marker", 0.0158),
    "tracker": ("wear",  "gso",  "Jawbone_UP24_Wireless_Activity_Tracker_Pink_Coral_L", 0.08),
}
LABEL = {"phone": "phone-sized block on a charging stand", "sponge": "sponge pack (GSO)", "cup": "cup (YCB)",
         "apple": "apple (YCB)", "cube": "Rubik's cube (YCB)", "book": "book (GSO)",
         "marker": "marker (YCB)", "tracker": "wristband activity tracker, packaged (GSO)"}
CLASS2OBJ = {v[0]: k for k, v in OBJECTS.items()}
POSITIONS = [(x, y) for x in (0.40, 0.56) for y in (-0.30, -0.10, 0.10, 0.30)]
HANDOVER = np.array([0.30, -0.35, 0.35])
STAND = [0.018, 0.05, 0.0125]   # half sizes of the phone's charging stand (36x100x25 mm, 0.5 kg)
_VERTS = {}   # name -> collision vertices in body frame (for the grasp planner)

def _files(n):
    src, mid = OBJECTS[n][1], OBJECTS[n][2]
    if src == "ycb":
        return f"{YCB}/{mid}/textured.obj", sorted(glob.glob(f"{YCB}/{mid}/textured_coacd_*.stl")), f"{YCB}/{mid}/texture_map.png"
    d = f"{GSO}/{mid}"
    return f"{d}/model.obj", sorted(glob.glob(f"{d}/model_collision_*.obj")), f"{d}/texture.png"

def _load_verts(path):
    import trimesh
    m = trimesh.load(path, force="mesh"); return np.asarray(m.vertices)

def build():
    arm = mujoco.MjSpec.from_file(f"{MENAG}/universal_robots_ur5e/ur5e.xml")
    grip = mujoco.MjSpec.from_file(f"{MENAG}/robotiq_2f85/2f85.xml")
    arm.site("attachment_site").attach_body(grip.body("base_mount"), "g_", "")
    arm.option.timestep = 0.002
    arm.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    arm.option.impratio = 10
    w = arm.worldbody
    w.add_light(pos=[0, 0, 3], dir=[0, 0, -1])
    w.add_light(pos=[1.5, -1, 2], dir=[-1, 0.6, -1], diffuse=[0.4, 0.4, 0.4])
    tex = arm.add_texture(name="tabletex", type=mujoco.mjtTexture.mjTEXTURE_2D,
                          builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER, width=512, height=512,
                          rgb1=[0.78, 0.72, 0.64], rgb2=[0.74, 0.68, 0.60])
    arm.add_material(name="tablemat", textures=["", "tabletex"], texrepeat=[8, 8])
    w.add_geom(name="table", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[2, 2, 0.1], material="tablemat",
               friction=[1, 0.005, 0.0001])
    for i, (n, spec) in enumerate(OBJECTS.items()):
        c, src, mid, mass = spec
        b = w.add_body(name=n, pos=[0.4, -0.3 + 0.1 * i, 0.2])
        b.add_freejoint(name=n + "_j")
        if src == "box":
            sb = w.add_body(name=n + "_stand", pos=[0.4, -0.3 + 0.1 * i, 0.05])
            sb.add_freejoint(name=n + "_stand_j")
            sb.add_geom(name=n + "_stand_g", type=mujoco.mjtGeom.mjGEOM_BOX, size=STAND, mass=0.5,
                        friction=[1.0, 0.005, 0.0001], condim=4, rgba=[0.85, 0.85, 0.85, 1])
            hs = mid
            b.add_geom(name=n + "_g0", type=mujoco.mjtGeom.mjGEOM_BOX, size=hs, mass=mass,
                       friction=[1.0, 0.005, 0.0001], condim=4, priority=1, rgba=[0.08, 0.08, 0.1, 1])
            b.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[hs[0] * 0.92, hs[1] * 0.92, 0.0003],
                       pos=[0, 0, hs[2]], contype=0, conaffinity=0, rgba=[0.1, 0.2, 0.35, 1])
            g = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * hs
            _VERTS[n] = g
            continue
        vis, cols, texf = _files(n)
        arm.add_texture(name=n + "_tex", type=mujoco.mjtTexture.mjTEXTURE_2D, file=texf)
        arm.add_material(name=n + "_mat", textures=["", n + "_tex"])
        arm.add_mesh(name=n + "_vis", file=vis)
        b.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=n + "_vis", material=n + "_mat",
                   contype=0, conaffinity=0, group=0, mass=0)
        allv = []
        for k, cf in enumerate(cols):
            arm.add_mesh(name=f"{n}_col{k}", file=cf)
            b.add_geom(name=f"{n}_g{k}", type=mujoco.mjtGeom.mjGEOM_MESH, meshname=f"{n}_col{k}",
                       friction=[1.0, 0.005, 0.0001], condim=4, priority=1, group=3, mass=0)
            allv.append(_load_verts(cf))
        V = np.vstack(allv); _VERTS[n] = V
        ext = V.max(0) - V.min(0); ctr = (V.max(0) + V.min(0)) / 2
        I = mass / 12 * np.array([ext[1]**2 + ext[2]**2, ext[0]**2 + ext[2]**2, ext[0]**2 + ext[1]**2])
        b.mass = mass; b.ipos = ctr; b.inertia = I; b.explicitinertial = True
    return arm.compile()

def world_verts(n, pos, quat):
    R = np.zeros(9); mujoco.mju_quat2Mat(R, quat); R = R.reshape(3, 3)
    return _VERTS[n] @ R.T + pos

def plan_grasp(n, pos, quat):
    """Top-down grasp from the object's (perceived) pose and known geometry: the closing
    direction is the horizontal direction of smallest width; height is just below the top,
    at most mid-height, at least 12 mm."""
    V = world_verts(n, pos, quat)
    best = None
    for a in np.deg2rad(np.arange(0, 180, 5)):
        u = np.array([np.cos(a), np.sin(a)]); wdt = np.ptp(V[:, :2] @ u)
        if best is None or wdt < best[1]: best = (a, wdt)
    a, wdt = best
    zmin, zmax = V[:, 2].min(), V[:, 2].max()
    xy = (V[:, :2].max(0) + V[:, :2].min(0)) / 2
    h = zmax - zmin
    z = min(zmin + h / 2, zmax - 0.025)          # 25 mm below the top, at most mid-height
    z = max(z, zmin + min(h / 2, 0.012), 0.012)  # but pads clear of the table
    return np.array([xy[0], xy[1], z]), a, wdt, zmax - zmin

def half_height(n):
    V = _VERTS[n]; return (V[:, 2].max() - V[:, 2].min()) / 2
