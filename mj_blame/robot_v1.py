"""Pick-and-hand-over routine for the UR5e + 2F-85 scene (damped least-squares IK)."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, mujoco
import scene

class Robot:
    def __init__(self):
        self.m = scene.build(); self.d = mujoco.MjData(self.m)
        self.arm_q = np.arange(6)                  # first 6 qpos are arm joints
        self.pinch = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_SITE, "g_pinch")
        self.home = np.array([-1.5708, -1.5708, 1.5708, -1.5708, -1.5708, 0])
        self.obj_j = {n: self.m.jnt_qposadr[mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_JOINT, n + "_j")]
                      for n in scene.OBJECTS}
        self.obj_g = {n: mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_GEOM, n + "_g") for n in scene.OBJECTS}
        self.obj_b = {n: mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, n) for n in scene.OBJECTS}
        self.base_fric = self.m.geom_friction.copy(); self.base_mass = self.m.body_mass.copy()
        self.base_inertia = self.m.body_inertia.copy()

    # ---------- scene ----------
    def reset(self, placement, physics=None):
        """placement: {obj: (x, y, yaw)}; physics: (obj, 'friction'|'mass', factor) or None"""
        m, d = self.m, self.d
        m.geom_friction[:] = self.base_fric; m.body_mass[:] = self.base_mass
        m.body_inertia[:] = self.base_inertia
        if physics:
            o, kind, f = physics
            if kind == "friction": m.geom_friction[self.obj_g[o], 0] *= f
            else:
                m.body_mass[self.obj_b[o]] *= f; m.body_inertia[self.obj_b[o]] *= f
        mujoco.mj_resetData(m, d)
        mujoco.mj_setConst(m, d)          # refresh derived constants after mass/friction changes
        mujoco.mj_resetData(m, d)
        d.qpos[:6] = self.home; d.ctrl[:6] = self.home; d.ctrl[6] = 0
        for n, (x, y, yaw) in placement.items():
            a = self.obj_j[n]
            d.qpos[a:a + 3] = [x, y, scene.half_height(n) + 0.001]
            d.qpos[a + 3:a + 7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
        mujoco.mj_forward(m, d)
        self.settle(300)

    def settle(self, n):
        for _ in range(n): mujoco.mj_step(self.m, self.d)

    def obj_pose(self, n):
        a = self.obj_j[n]; q = self.d.qpos[a + 3:a + 7]
        yaw = 2 * np.arctan2(q[3], q[0]); return self.d.qpos[a:a + 3].copy(), yaw

    # ---------- IK ----------
    def ik(self, pos, yaw, q0):
        best = None
        seeds = [q0] + [np.r_[pan, self.home[1:]] for pan in np.linspace(-np.pi, np.pi, 9)]
        for s in seeds:
            q, err = self._ik(pos, yaw, s)
            if best is None or err < best[1] - 1e-6:
                best = (q, err)
            if s is q0 and err < 1e-3:
                return q
        q = best[0]
        q = q0 + (q - q0 + np.pi) % (2 * np.pi) - np.pi   # nearest equivalent angles to q0
        return np.clip(q, -2 * np.pi, 2 * np.pi)

    def _ik(self, pos, yaw, q0):
        m = self.m; d = mujoco.MjData(m); d.qpos[:] = self.d.qpos; d.qpos[:6] = q0
        R_t = np.array([[np.cos(yaw), np.sin(yaw), 0], [np.sin(yaw), -np.cos(yaw), 0], [0, 0, -1]]).T
        for _ in range(200):
            mujoco.mj_kinematics(m, d); mujoco.mj_comPos(m, d)
            p = d.site_xpos[self.pinch]; R = d.site_xmat[self.pinch].reshape(3, 3)
            ep = pos - p
            er = 0.5 * (np.cross(R[:, 0], R_t[:, 0]) + np.cross(R[:, 1], R_t[:, 1]) + np.cross(R[:, 2], R_t[:, 2]))
            e = np.concatenate([ep, er])
            if np.linalg.norm(ep) < 5e-4 and np.linalg.norm(er) < 5e-3: break
            jp = np.zeros((3, m.nv)); jr = np.zeros((3, m.nv))
            mujoco.mj_jacSite(m, d, jp, jr, self.pinch)
            J = np.vstack([jp, jr])[:, :6]
            dq = J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), e)
            d.qpos[:6] = np.clip(d.qpos[:6] + np.clip(dq, -0.2, 0.2), -2 * np.pi, 2 * np.pi)
        mujoco.mj_kinematics(m, d)
        err = np.linalg.norm(pos - d.site_xpos[self.pinch]) + 0.05 * np.linalg.norm(er)
        return d.qpos[:6].copy(), err

    def move(self, q_target, secs, grip):
        q_start = self.d.ctrl[:6].copy(); n = int(secs / self.m.opt.timestep)
        for i in range(n):
            s = (i + 1) / n; s = s * s * (3 - 2 * s)
            self.d.ctrl[:6] = q_start + s * (q_target - q_start); self.d.ctrl[6] = grip
            mujoco.mj_step(self.m, self.d)

    # ---------- pick and hand over ----------
    def pick(self, n, perceived_xyz, yaw, slow=False, force=255):
        """Returns True if object n is held at the hand-over point after 1 s."""
        sp = 2.0 if slow else 1.0
        x, y, z = perceived_xyz
        gz = max(z, 0.012)
        q = self.d.qpos[:6].copy()
        yaw = yaw + np.pi / 2  # fingers close across the object's local x (narrow) axis
        qa = self.ik(np.array([x, y, gz + 0.15]), yaw, q); self.move(qa, 1.5, 0)
        qg = self.ik(np.array([x, y, gz]), yaw, qa); self.move(qg, 1.0 * sp, 0)
        self.move(qg, 0.8, force)
        ql = self.ik(np.array([x, y, gz + 0.2]), yaw, qg); self.move(ql, 1.0 * sp, force)
        qh = self.ik(scene.HANDOVER, 0.0, ql); self.move(qh, 1.5 * sp, force)
        self.move(qh, 1.0, force)
        return self.held(n)

    def held(self, n):
        p, _ = self.obj_pose(n)
        return bool(np.linalg.norm(p - self.d.site_xpos[self.pinch]) < 0.04 and p[2] > 0.10)

    def release_home(self, n=None):
        self.move(self.d.ctrl[:6].copy(), 0.6, 0)
        self.move(self.home, 1.5, 0)

    def place_back(self, n, xy):
        """Put a held object back down at xy (used after the person rejects it)."""
        p, yaw = self.obj_pose(n)
        q = self.d.ctrl[:6].copy(); g = self.d.ctrl[6]
        z = scene.half_height(n) + 0.01
        qa = self.ik(np.array([xy[0], xy[1], z + 0.15]), 0.0 + np.pi / 2, q); self.move(qa, 1.5, g)
        qd = self.ik(np.array([xy[0], xy[1], z]), 0.0 + np.pi / 2, qa); self.move(qd, 1.0, g)
        self.move(qd, 0.5, 0)
        qu = self.ik(np.array([xy[0], xy[1], z + 0.15]), np.pi / 2, qd); self.move(qu, 0.8, 0)
        self.move(self.home, 1.5, 0)
