"""Cycles reference renders from the master project.

  blender -b katana_master.blend --python render_refs.py -- [--samples 256] [--scale 100] [--only CAM_x,...]
Writes renders/<camera>.png plus renders/exploded.png.
"""
import argparse
import os
import sys
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--samples", type=int, default=256)
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--only", default="")
ap.add_argument("--outdir", default=os.path.join(HERE, "renders"))
a = ap.parse_args(argv)
a.outdir = os.path.abspath(os.path.join(HERE, a.outdir)) if not os.path.isabs(a.outdir) else a.outdir
os.makedirs(a.outdir, exist_ok=True)

scene = bpy.context.scene
scene.cycles.samples = a.samples
scene.render.resolution_percentage = a.scale
prefs = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = t
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == t
        break
    except Exception:
        continue
scene.cycles.device = "GPU"

# the master keeps the saya in its sheathed pose (for the web); move it aside
# for the blade shots and render it on its own in CAM_Saya
saya = bpy.data.objects["Saya"]
saya_home = saya.location.copy()
saya.location = saya_home + Vector((0, 0, -0.14))
only = [s for s in a.only.split(",") if s]
cams = [o for o in scene.objects if o.type == "CAMERA" and (not only or o.name in only)]
for cam in cams:
    scene.camera = cam
    saya.hide_render = cam.name not in ("CAM_Saya", "CAM_Hero_Side")
    scene.render.filepath = os.path.join(a.outdir, cam.name + ".png")
    bpy.ops.render.render(write_still=True)
    print("[render]", cam.name)

saya.hide_render = False
saya.location = saya_home
if not only or "exploded" in only:
    # exploded view: slide each component along the sword axis (+ a little lift)
    offsets = {"Blade": (0.20, 0, 0), "Habaki": (0.13, 0, 0), "Seppa_Front": (0.075, 0, 0), "Tsuba": (0.035, 0, 0),
               "Seppa_Rear": (0.0, 0, 0), "Fuchi": (-0.04, 0, 0), "Nakago": (0.20, 0, -0.065),
               "Tsuka": (-0.11, 0, 0), "Menuki_Omote": (-0.11, 0.035, 0.05), "Menuki_Ura": (-0.11, -0.035, 0.05),
               "Kashira": (-0.18, 0, 0), "Saya": (0.0, 0, -0.16)}
    for name, off in offsets.items():
        ob = bpy.data.objects.get(name)
        if ob:
            ob.location = ob.location + Vector(off)
    cd = bpy.data.cameras.new("CAM_Exploded")
    cd.lens = 40
    cam = bpy.data.objects.new("CAM_Exploded", cd)
    scene.collection.objects.link(cam)
    cam.location = (0.22, 1.85, 0.05)
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (Vector((0.22, 0, -0.04)) - cam.location).to_track_quat("-Z", "Y")
    scene.camera = cam
    scene.render.filepath = os.path.join(a.outdir, "exploded.png")
    bpy.ops.render.render(write_still=True)
    print("[render] exploded")
