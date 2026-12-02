"""Iteration harness: blade + nakago only, quick Cycles renders."""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import importlib
import kprofile, kgeo, ktex, kmat, kparts, kstudio
for m in (kprofile, kgeo, ktex, kmat, kparts, kstudio):
    importlib.reload(m)

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "textures")
OUT = os.path.join(ROOT, "renders", "iter")
os.makedirs(TEX, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
regen = "regen" in argv

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
coll = bpy.data.collections.new("Katana")
scene.collection.children.link(coll)
studio = bpy.data.collections.new("Studio")
scene.collection.children.link(studio)

t0 = time.time()
bt = {k: os.path.join(TEX, f"blade_{k}.png".replace("_base.", "_basecolor.")) for k in ("base", "orm", "normal")}
bt["base"] = os.path.join(TEX, "blade_basecolor.png")
if regen or not os.path.exists(bt["base"]):
    bt = ktex.blade_textures(TEX)
    ktex.nakago_textures(TEX)
print("textures", time.time() - t0)
nt = {"base": os.path.join(TEX, "nakago_basecolor.png"), "orm": os.path.join(TEX, "nakago_orm.png"),
      "normal": os.path.join(TEX, "nakago_normal.png")}
mb = kmat.pbr("M_Blade", bt, normal_strength=1.0)
mn = kmat.pbr("M_Nakago", nt)
blade = kparts.build_blade(coll, mb, "high")
nak = kparts.build_nakago(coll, mn, "high")
print("verts", len(blade.data.vertices), len(nak.data.vertices))

kstudio.build_studio(scene, studio)
kstudio.setup_cycles(scene, samples=int(argv[1]) if len(argv) > 1 else 64, res=(1600, 700))
import numpy as np
B = lambda x, y, z: tuple(kprofile.bend(np.array([x, y, z])))
shots = {
    "side": ((0.21, 1.5, 0.02), (0.21, 0.0, 0.012), 50, None),
    "kissaki": (B(0.63, 0.20, 0.02), B(0.685, 0.0, -0.01), 85, 4.0),
    "hamon": (B(0.35, 0.20, -0.03), B(0.36, 0.0, -0.014), 85, 5.6),
}
for name, (loc, tgt, lens, fs) in shots.items():
    cam = kstudio.camera(scene, studio, "Cam_" + name, loc, tgt, lens, fs)
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, f"{name}.png")
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    print("render", name, time.time() - t1)
