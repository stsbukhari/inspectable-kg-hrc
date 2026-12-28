"""Pick-and-hand-over routine for the UR5e + 2F-85 scene (damped least-squares IK).
v1 (primitive objects) is kept as robot_v1.py."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, mujoco
import scene

class Robot:
    def __init__(self):
        self.m = scene.build(); self.d = mujoco.MjData(self.m)
        self.pinch = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_SITE, "g_pinch")
        self.home = np.array([-1.5708, -1.5708, 1.5708, -1.5708, -1.5708, 0])
        m = self.m
        self.obj_j = {n: m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n + "_j")] for n in scene.OBJECTS}
        self.obj_b = {n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n) for n in scene.OBJECTS}
        self.obj_g = {n: [g for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith(n + "_g")]
                      for n in scene.OBJECTS}
        self.stand_j = {n: m.jnt_qposadr[j] for n in scene.OBJECTS
                        for j in [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n + "_stand_j")] if j >= 0}
        self.base_fric = m.geom_friction.copy(); self.base_mass = m.body_mass.copy()
        self.base_inertia = m.body_inertia.copy()

    # ---------- scene ----------
    def reset(self, placement, physics=None):
        """placement: {obj: (x, y, yaw)}; physics: (obj, 'friction'|'mass', factor) or None"""
        m, d = self.m, self.d
        m.geom_friction[:] = self.base_fric; m.body_mass[:] = self.base_mass
        m.body_inertia[:] = self.base_inertia
        if physics:
            o, kind, f = physics
            if kind == "friction":
                for g in self.obj_g[o]: m.geom_friction[g, 0] *= f
            else:
                m.body_mass[self.obj_b[o]] *= f; m.body_inertia[self.obj_b[o]] *= f
        mujoco.mj_resetData(m, d); mujoco.mj_setConst(m, d); mujoco.mj_resetData(m, d)
        d.qpos[:6] = self.home; d.ctrl[:6] = self.home; d.ctrl[6] = 0
        for n, (x, y, yaw) in placement.items():
            a = self.obj_j[n]
            zmin = scene._VERTS[n][:, 2].min()
            d.qpos[a:a + 3] = [x, y, -zmin + 0.002]
            d.qpos[a + 3:a + 7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
            if n in self.stand_j:
                s = self.stand_j[n]; d.qpos[s:s + 3] = [x, y, scene.STAND[2] + 0.001]
                d.qpos[s + 3:s + 7] = d.qpos[a + 3:a + 7]; d.qpos[a + 2] += 2 * scene.STAND[2] + 0.001
        mujoco.mj_forward(m, d)
        self.settle(400)

    def settle(self, n):
        for _ in range(n): mujoco.mj_step(self.m, self.d)

    def obj_state(self, n):
        a = self.obj_j[n]; return self.d.qpos[a:a + 3].copy(), self.d.qpos[a + 3:a + 7].copy()

    def shift(self, n, dx, dy):
        """Move object n (and its stand, if any) by dx, dy, as a person would."""
        for a in [self.obj_j[n]] + ([self.stand_j[n]] if n in self.stand_j else []):
            self.d.qpos[a] += dx; self.d.qpos[a + 1] += dy
        mujoco.mj_forward(self.m, self.d); self.settle(200)

    def obj_pose(self, n):   # kept for compatibility: position and yaw
        p, q = self.obj_state(n); return p, 2 * np.arctan2(q[3], q[0])

    def grasp_plan(self, n):
        p, q = self.obj_state(n); return scene.plan_grasp(n, p, q)

    # ---------- IK ----------
    def ik(self, pos, yaw, q0):
        best = None
        seeds = [q0] + [np.r_[pan, self.home[1:]] for pan in np.linspace(-np.pi, np.pi, 9)]
        for s in seeds:
            q, err = self._ik(pos, yaw, s)
            if best is None or err < best[1] - 1e-6: best = (q, err)
            if s is q0 and err < 1e-3: return q
        q = best[0]
        q = q0 + (q - q0 + np.pi) % (2 * np.pi) - np.pi
        return np.clip(q, -2 * np.pi, 2 * np.pi)

    def _ik(self, pos, yaw, q0):
        m = self.m; d = mujoco.MjData(m); d.qpos[:] = self.d.qpos; d.qpos[:6] = q0
        R_t = np.array([[np.cos(yaw), np.sin(yaw), 0], [np.sin(yaw), -np.cos(yaw), 0], [0, 0, -1]]).T
        er = np.zeros(3)
        for _ in range(200):
            mujoco.mj_kinematics(m, d); mujoco.mj_comPos(m, d)
            p = d.site_xpos[self.pinch]; R = d.site_xmat[self.pinch].reshape(3, 3)
            ep = pos - p
            er = 0.5 * (np.cross(R[:, 0], R_t[:, 0]) + np.cross(R[:, 1], R_t[:, 1]) + np.cross(R[:, 2], R_t[:, 2]))
            if np.linalg.norm(ep) < 5e-4 and np.linalg.norm(er) < 5e-3: break
            jp = np.zeros((3, m.nv)); jr = np.zeros((3, m.nv))
            mujoco.mj_jacSite(m, d, jp, jr, self.pinch)
            J = np.vstack([jp, jr])[:, :6]
            dq = J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), np.concatenate([ep, er]))
            d.qpos[:6] = np.clip(d.qpos[:6] + np.clip(dq, -0.2, 0.2), -2 * np.pi, 2 * np.pi)
        mujoco.mj_kinematics(m, d)
        return d.qpos[:6].copy(), np.linalg.norm(pos - d.site_xpos[self.pinch]) + 0.05 * np.linalg.norm(er)

    def move(self, q_target, secs, grip):
        q_start = self.d.ctrl[:6].copy(); n = int(secs / self.m.opt.timestep)
        for i in range(n):
            s = (i + 1) / n; s = s * s * (3 - 2 * s)
            self.d.ctrl[:6] = q_start + s * (q_target - q_start); self.d.ctrl[6] = grip
            mujoco.mj_step(self.m, self.d)

    # ---------- pick and hand over ----------
    def pick(self, n, pos, yaw_obj, slow=False, force=255):
        """Pick object n given its perceived position and yaw (objects rest upright): the grasp
        is planned from the known geometry at that pose (scene.plan_grasp), top-down; carry to
        the hand-over point; returns True if object n is held there after 1 s."""
        sp = 2.0 if slow else 1.0
        quat = np.array([np.cos(yaw_obj / 2), 0, 0, np.sin(yaw_obj / 2)])
        g, close_yaw, _, _ = scene.plan_grasp(n, np.asarray(pos), quat)
        x, y, z = g; yaw = close_yaw + np.pi / 2
        q = self.d.qpos[:6].copy()
        za = max(z + 0.15, 0.30)   # approach from above the tallest object (book, 21 cm)
        qa = self.ik(np.array([x, y, za]), yaw, q); self.move(qa, 1.5, 0)
        tgt = np.array([x, y, z]); aim = tgt.copy()
        qg = self.ik(aim, yaw, qa); self.move(qg, 1.5 * sp, 0); self.move(qg, 0.4, 0)
        for _ in range(2):   # correct the steady tracking error of the position servos
            aim = aim + (tgt - self.d.site_xpos[self.pinch])
            qg = self.ik(aim, yaw, qg); self.move(qg, 0.3, 0)
        self.move(qg, 0.8, force)
        ql = self.ik(np.array([x, y, max(z + 0.2, 0.30)]), yaw, qg); self.move(ql, 1.0 * sp, force)
        qh = self.ik(scene.HANDOVER, 0.0, ql); self.move(qh, 1.5 * sp, force)
        self.move(qh, 1.0, force)
        return self.held(n)

    def held(self, n):
        p, q = self.obj_state(n)
        V = scene.world_verts(n, p, q)
        com = self.d.xipos[self.obj_b[n]]
        return bool(V[:, 2].min() > 0.05 and np.linalg.norm(com[:2] - self.d.site_xpos[self.pinch][:2]) < 0.08)

    def release_home(self):
        self.move(self.d.ctrl[:6].copy(), 0.6, 0)
        self.move(self.home, 1.5, 0)

    def place_back(self, n, xy):
        """Put a held object back down at xy (used after the person rejects it)."""
        p, q = self.obj_state(n)
        support = 2 * scene.STAND[2] if n in self.stand_j else 0.0   # table, or the phone's stand
        drop = scene.world_verts(n, p, q)[:, 2].min() - support - 0.01  # lower until 1 cm above it
        g = self.d.ctrl[6]; pin = self.d.site_xpos[self.pinch].copy(); yaw = np.pi / 2
        qa = self.ik(np.array([xy[0], xy[1], pin[2]]), yaw, self.d.ctrl[:6].copy()); self.move(qa, 1.5, g)
        qd = self.ik(np.array([xy[0], xy[1], pin[2] - drop]), yaw, qa); self.move(qd, 1.0, g)
        self.move(qd, 0.5, 0)
        qu = self.ik(np.array([xy[0], xy[1], max(pin[2] - drop + 0.15, 0.30)]), yaw, qd); self.move(qu, 1.0, 0)  # clear the book before going home
        self.move(self.home, 1.5, 0)
