"""Principled BSDF materials wired so the glTF exporter maps every channel.

ORM texture: R -> occlusion (via the 'glTF Material Output' group),
G -> roughness, B -> metallic (Separate Color), normal via Normal Map node.
"""
import bpy


def gltf_output_group():
    g = bpy.data.node_groups.get("glTF Material Output")
    if g:
        return g
    g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    g.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    g.interface.new_socket(name="Thickness", in_out="INPUT", socket_type="NodeSocketFloat")
    return g


def load_img(path, noncolor):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "Non-Color" if noncolor else "sRGB"
    return img


def pbr(name, tex=None, base=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, normal_strength=1.0,
        coat=None, sheen=None, emission=None, alpha=None, spec=None):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes.get("Principled BSDF")
    out = nodes.get("Material Output")
    if bsdf is None:
        for n in list(nodes):
            nodes.remove(n)
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        out = nodes.new("ShaderNodeOutputMaterial")
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.location = (300, 0)
    I = bsdf.inputs
    I["Base Color"].default_value = (*base, 1.0)
    I["Roughness"].default_value = rough
    I["Metallic"].default_value = metal
    if tex:
        if tex.get("base"):
            nb = nodes.new("ShaderNodeTexImage")
            nb.image = load_img(tex["base"], False)
            nb.location = (-500, 300)
            links.new(nb.outputs["Color"], I["Base Color"])
        if tex.get("orm"):
            no = nodes.new("ShaderNodeTexImage")
            no.image = load_img(tex["orm"], True)
            no.location = (-500, 0)
            sep = nodes.new("ShaderNodeSeparateColor")
            sep.location = (-200, 0)
            links.new(no.outputs["Color"], sep.inputs["Color"])
            links.new(sep.outputs["Green"], I["Roughness"])
            links.new(sep.outputs["Blue"], I["Metallic"])
            grp = nodes.new("ShaderNodeGroup")
            grp.node_tree = gltf_output_group()
            grp.location = (300, -500)
            links.new(sep.outputs["Red"], grp.inputs["Occlusion"])
        if tex.get("normal"):
            nn = nodes.new("ShaderNodeTexImage")
            nn.image = load_img(tex["normal"], True)
            nn.location = (-500, -300)
            nm = nodes.new("ShaderNodeNormalMap")
            nm.location = (-200, -300)
            nm.inputs["Strength"].default_value = normal_strength
            links.new(nn.outputs["Color"], nm.inputs["Color"])
            links.new(nm.outputs["Normal"], I["Normal"])
    if spec is not None:
        I["Specular IOR Level"].default_value = spec
    if coat:
        I["Coat Weight"].default_value = coat[0]
        I["Coat Roughness"].default_value = coat[1]
        I["Coat IOR"].default_value = 1.5
    if sheen:
        I["Sheen Weight"].default_value = sheen[0]
        I["Sheen Tint"].default_value = (*sheen[1], 1.0)
        I["Sheen Roughness"].default_value = sheen[2]
    if emission:
        I["Emission Color"].default_value = (*emission[0], 1.0)
        I["Emission Strength"].default_value = emission[1]
    return m


def emission_card(name, strength, color=(1, 1, 1)):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    em.inputs["Color"].default_value = (*color, 1)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m
