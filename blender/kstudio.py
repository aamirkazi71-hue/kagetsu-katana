"""Dark product-photography studio: softboxes, reflection cards, rim light."""
import math
import bpy
from mathutils import Vector
import kmat


def _aim(ob, target, up_axis=(0, 0, -1)):
    d = Vector(target) - ob.location
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector(up_axis).rotation_difference(d.normalized())


def area(coll, name, size, size_y, loc, target, energy, color=(1, 1, 1), spread=180):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size, size_y
    ld.energy = energy
    ld.color = color
    try:
        ld.spread = math.radians(spread)
    except Exception:
        pass
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = loc
    _aim(ob, target)
    return ob


def card(coll, name, w, h, loc, target, strength, color=(1, 1, 1)):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(kmat.emission_card(name + "_mat", strength, color))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = loc
    _aim(ob, target, (0, 0, 1))
    ob.visible_camera = False
    ob.visible_shadow = False
    return ob


def build_studio(scene, coll, focus=(0.21, 0.0, -0.01)):
    w = bpy.data.worlds.new("StudioBlack")
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1)
    bg.inputs["Strength"].default_value = 0.0
    scene.world = w
    fx, fy, fz = focus
    # broad low-front softbox: outside the mirror angle of the polished ji but
    # inside the wider lobe of the frosted hamon -> hamon glows, ji stays dark
    area(coll, "Softbox_Hamon", 2.2, 0.9, (fx, 1.05, -1.15), focus, 75)
    # long strip card at the ji mirror angle: the narrow travelling highlight
    card(coll, "Card_JiStrip", 2.8, 0.035, (fx, 1.25, -0.43), focus, 9.0)
    # upper card for the shinogi-ji / mune burnish
    card(coll, "Card_ShinogiStrip", 2.8, 0.06, (fx, 1.25, 0.47), focus, 3.5)
    # overhead softbox (mune line, fittings)
    area(coll, "Softbox_Top", 2.0, 0.6, (fx, 0.25, 1.4), focus, 70)
    # rim light from behind for the silhouette
    area(coll, "Rim_Back", 2.4, 0.12, (fx, -1.3, 0.55), focus, 160, (0.92, 0.95, 1.0))
    # warm kicker for the fittings
    area(coll, "Kicker_Warm", 0.6, 0.6, (fx - 0.55, 0.9, 0.25), (fx - 0.4, 0, -0.01), 22, (1.0, 0.86, 0.7))
    return coll


def camera(scene, coll, name, loc, target, lens=50, fstop=None, focus_dist=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.005
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus_dist or (Vector(target) - Vector(loc)).length
    ob = bpy.data.objects.new(name, cd)
    coll.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("-Z", "Y")
    return ob


def setup_cycles(scene, samples=128, res=(1920, 1080)):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
            for dv in prefs.devices:
                dv.use = dv.type == t
            break
        except Exception:
            continue
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 12
    scene.cycles.glossy_bounces = 8
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.render.image_settings.file_format = "PNG"
