"""Render the MuJoCo scene for the paper: (a) table-top start, (b) hand-over. MUJOCO_GL=egl python fig_scene.py out.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, mujoco, robot, scene
from PIL import Image, ImageDraw
r = robot.Robot(); rng = np.random.default_rng(3)
names = list(scene.OBJECTS); pos = list(scene.POSITIONS); rng.shuffle(pos)
pl = {n: (pos[i][0], pos[i][1], rng.uniform(-0.3, 0.3)) for i, n in enumerate(names)}
r.reset(pl)
r.m.vis.global_.offwidth = 1600; r.m.vis.global_.offheight = 1200
ren = mujoco.Renderer(r.m, 900, 1200)
cam = mujoco.MjvCamera(); cam.lookat[:] = [0.4, 0, 0.1]; cam.distance = 1.35; cam.azimuth = 160; cam.elevation = -32
ren.update_scene(r.d, cam); a = ren.render().copy()
p, y = r.obj_pose("sponge"); r.pick("sponge", p, y)
ren.update_scene(r.d, cam); b = ren.render().copy()
im = Image.new("RGB", (2400 + 20, 900), "white"); im.paste(Image.fromarray(a), (0, 0)); im.paste(Image.fromarray(b), (1220, 0))
dr = ImageDraw.Draw(im)
for x, t in ((20, "(a)"), (1240, "(b)")): dr.text((x, 15), t, fill="white")
im.save(sys.argv[1])
