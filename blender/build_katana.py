"""Build the katana in Blender and export web GLBs.

Usage (headless):
  blender -b --factory-startup --python build_katana.py -- --lod high [--regen] [--no-export]
  blender -b --factory-startup --python build_katana.py -- --lod low

The high run also saves the master project (katana_master.blend) with the
studio lighting rig and cameras. Exports go to ../public/models/.
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
import kprofile as KP
import kmat
import kparts
import kmounts as KM
import kstudio
import ktex_parts as KT

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--lod", default="high")
ap.add_argument("--regen", action="store_true")
ap.add_argument("--no-export", action="store_true")
args = ap.parse_args(argv)

TEX = os.path.join(HERE, "textures")
TEX_LOW = os.path.join(HERE, "textures_low")
OUT = os.path.join(HERE, "export")   # raw exports; scripts/optimize-glb.mjs -> public/models
os.makedirs(TEX, exist_ok=True)
os.makedirs(TEX_LOW, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
coll = bpy.data.collections.new("Katana")
scene.collection.children.link(coll)

# --- textures -------------------------------------------------------------
paths = KT.texture_paths(TEX)
if args.regen or not all(os.path.exists(p["base"]) for p in paths.values()):
    KT.all_textures(TEX)
print(f"[build] textures ready {time.time() - t0:.1f}s")

if args.lod == "low":
    # half-resolution copies for the mobile / distance LOD
    low = KT.texture_paths(TEX_LOW)
    for k, d in paths.items():
        for ch, src in d.items():
            img = bpy.data.images.load(src)
            w, h = img.size
            img.scale(max(64, w // 2), max(64, h // 2))
            img.filepath_raw = low[k][ch]
            img.file_format = "PNG"
            img.save()
            bpy.data.images.remove(img)
    paths = low

# --- materials ------------------------------------------------------------
M = {
    "blade": kmat.pbr("M_Blade_Tamahagane", paths["blade"]),
    "nakago": kmat.pbr("M_Nakago_Patina", paths["nakago"]),
    "habaki": kmat.pbr("M_Habaki_GoldFoil", paths["habaki"]),
    "gold": kmat.pbr("M_Gold_Chased", paths["gold"]),
    "shakudo": kmat.pbr("M_Shakudo_Nanako", paths["shakudo"]),
    "tsuba": kmat.pbr("M_Tsuba_Iron", paths["tsuba"]),
    "samegawa": kmat.pbr("M_Samegawa", paths["samegawa"]),
    "ito": kmat.pbr("M_Ito_Silk", paths["ito"], sheen=(0.32, (0.05, 0.06, 0.11), 0.4), spec=0.28),
    "lacquer": kmat.pbr("M_Saya_Urushi", paths["lacquer"], coat=(1.0, 0.035)),
    "horn": kmat.pbr("M_Buffalo_Horn", paths["horn"], coat=(0.6, 0.08)),
    "bamboo": kmat.pbr("M_Mekugi_Bamboo", None, base=(0.42, 0.30, 0.16), rough=0.55),
    "dark": kmat.pbr("M_Saya_Interior", None, base=(0.004, 0.003, 0.003), rough=0.9),
}

# --- components -----------------------------------------------------------
lod = args.lod
O = {}
O["Blade"] = kparts.build_blade(coll, M["blade"], lod)
O["Nakago"] = kparts.build_nakago(coll, M["nakago"], lod, mekugi_x=KM.mekugi_x())
O["Habaki"] = KM.build_habaki(coll, M["habaki"], lod)
O["Seppa_Front"] = KM.build_seppa(coll, "Seppa_Front", M["gold"], KP.X_SEPPA1, lod)
O["Seppa_Rear"] = KM.build_seppa(coll, "Seppa_Rear", M["gold"], KP.X_SEPPA2, lod)
O["Tsuba"] = KM.build_tsuba(coll, M["tsuba"], lod)
O["Fuchi"] = KM.build_fuchi(coll, M["shakudo"], lod)
O["Tsuka"] = KM.build_tsuka_core(coll, M["samegawa"], lod)
O["Tsuka_Ito"] = KM.build_ito(coll, M["ito"], lod)
O["Mekugi"] = KM.build_mekugi(coll, M["bamboo"], lod)
O["Menuki_Omote"] = KM.build_menuki(coll, "Menuki_Omote", M["gold"], M["shakudo"], lod)
O["Menuki_Ura"] = KM.build_menuki(coll, "Menuki_Ura", M["gold"], M["shakudo"], lod)
O["Kashira"] = KM.build_kashira(coll, M["shakudo"], M["gold"], lod)
O["Saya"], O["Koiguchi"], O["Kojiri"], O["Kurikata"] = KM.build_saya(coll, M["lacquer"], M["horn"], M["dark"], lod)
print(f"[build] geometry {time.time() - t0:.1f}s")


def empty(name, loc):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.02
    coll.objects.link(e)
    e.location = loc
    return e


def parent(child, par):
    w = child.location.copy()
    child.parent = par
    child.location = w - par.location


root = empty("Katana", (0, 0, 0))
seppa = empty("Seppa", tuple((np.array(O["Seppa_Front"].location) + np.array(O["Seppa_Rear"].location)) / 2))
menuki = empty("Menuki", tuple((np.array(O["Menuki_Omote"].location) + np.array(O["Menuki_Ura"].location)) / 2))
for k in ("Seppa_Front", "Seppa_Rear"):
    parent(O[k], seppa)
for k in ("Menuki_Omote", "Menuki_Ura"):
    parent(O[k], menuki)
for k in ("Tsuka_Ito", "Mekugi"):
    parent(O[k], O["Tsuka"])
for k in ("Koiguchi", "Kojiri", "Kurikata"):
    parent(O[k], O["Saya"])
for ob in [O["Blade"], O["Nakago"], O["Habaki"], seppa, O["Tsuba"], O["Fuchi"], O["Tsuka"], menuki,
           O["Kashira"], O["Saya"]]:
    parent(ob, root)
    ob["component"] = ob.name

stats = {}
for ob in coll.objects:
    if ob.type == "MESH":
        stats[ob.name] = (len(ob.data.vertices), len(ob.data.polygons))
tv = sum(v for v, _ in stats.values())
tf = sum(f for _, f in stats.values())
print(f"[build] {lod}: {tv} verts / {tf} faces")
for k, (v, f) in sorted(stats.items()):
    print(f"   {k:14s} {v:7d} v {f:7d} f")

# --- master project -------------------------------------------------------
if lod == "high":
    studio = bpy.data.collections.new("Studio")
    scene.collection.children.link(studio)
    kstudio.build_studio(scene, studio)
    kstudio.setup_cycles(scene, samples=256, res=(1920, 1080))
    B = lambda x, y, z: tuple(KP.bend(np.array([x, y, z])))
    cams = {
        "CAM_Hero_Side": ((0.21, 1.62, -0.02), (0.21, 0.0, -0.035), 42, None),
        "CAM_Saya": ((0.05, 0.75, 0.25), (0.25, 0.0, -0.12), 50, 8.0),
        "CAM_Kissaki_Macro": (B(0.63, 0.20, 0.02), B(0.685, 0.0, -0.01), 85, 4.0),
        "CAM_Hamon_Macro": (B(0.35, 0.20, -0.03), B(0.36, 0.0, -0.014), 85, 5.6),
        "CAM_Koshirae": ((-0.05, 0.42, 0.10), (-0.12, 0.0, -0.012), 60, 5.6),
        "CAM_Tsuba": ((0.09, 0.16, 0.06), (-0.005, 0.0, -0.014), 70, 8.0),
    }
    for name, (loc, tgt, lens, fs) in cams.items():
        c = kstudio.camera(scene, studio, name, loc, tgt, lens, fs)
    scene.camera = bpy.data.objects["CAM_Hero_Side"]
    for img in bpy.data.images:
        if img.filepath:
            img.filepath = bpy.path.relpath(img.filepath, start=HERE)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "katana_master.blend"), relative_remap=True)
    print("[build] saved katana_master.blend")

# --- export ---------------------------------------------------------------
if not args.no_export:
    bpy.ops.object.select_all(action="DESELECT")
    for ob in coll.objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = root
    out = os.path.join(OUT, f"katana_{lod}.glb")
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", use_selection=True, export_apply=True,
        export_yup=True, export_texcoords=True, export_normals=True, export_tangents=True,
        export_materials="EXPORT", export_extras=True, export_cameras=False, export_lights=False,
        export_animations=False, export_image_format="AUTO",
        export_image_add_compressed_images=True, export_compressed_images_type="KTX2",
        export_compressed_images_fallback=False, export_use_ktx_compression=True,
        export_meshopt_compression_enable=False,
    )
    print(f"[build] exported {out} {os.path.getsize(out) / 1e6:.1f} MB")
print(f"[build] done {time.time() - t0:.1f}s")
