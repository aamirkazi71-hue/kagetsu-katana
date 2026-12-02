"""Component builders: each returns a bpy object with its origin at the
assembly contact point (in curved space) so exploded-view tweens can slide it
along the sword axis."""
import math
import numpy as np
import bpy
import kprofile as KP
import kgeo as G

DETAIL = {
    "high": dict(nb=300, nk=64, ji=[0.88, 0.76, 0.64, 0.53, 0.43, 0.34, 0.26, 0.19, 0.13, 0.085, 0.05, 0.025, 0.01],
                 nn=90, ring=64, tsuka_rings=110, ito_steps=56, ito_across=9, saya=220, tsuba_res=4),
    "low": dict(nb=90, nk=20, ji=[0.78, 0.55, 0.34, 0.17, 0.06, 0.015],
                nn=30, ring=28, tsuka_rings=40, ito_steps=22, ito_across=5, saya=70, tsuba_res=1),
}


def _place(verts, pivot_straight):
    """Bend verts and shift so the object origin sits at the bent pivot."""
    Vb = KP.bend(verts)
    pv = KP.bend(np.asarray(pivot_straight, dtype=np.float64))
    return Vb - pv, tuple(pv)


# ---------------------------------------------------------------------------
# Blade
# ---------------------------------------------------------------------------
def blade_rings(detail):
    d = DETAIL[detail]
    xb = KP.XY * np.linspace(0.0, 1.0, d["nb"]) ** 1.0
    uk = 1.0 - (1.0 - np.linspace(0.0, 1.0, d["nk"] + 1)[1:-1]) ** 1.2
    xs = np.concatenate([xb, KP.XY + KP.K * uk])
    rings, V, sharp_cols, ji_cols = [], [], None, None
    for x in xs:
        top, bot, t, etas, etash = (float(a) for a in KP.blade_section(x))
        prof = KP.blade_half_profile(t, etas, etash, d["ji"])
        ring = [(x, 0.0, top)]
        vrow = [0.02 + 0.46 * 1.0]
        right = prof[1:]
        for eta, yh, _ in right:
            ring.append((x, yh, bot + eta * (top - bot)))
            vrow.append(0.02 + 0.46 * eta)
        for eta, yh, _ in reversed(right):
            ring.append((x, -yh, bot + eta * (top - bot)))
            vrow.append(0.52 + 0.46 * eta)
        vrow.append(0.52 + 0.46 * 1.0)
        rings.append(ring)
        V.append(vrow)
        if sharp_cols is None:
            m = len(right)
            flags = [p[2] for p in right]
            sharp_cols = [0] + [1 + i for i in range(m) if flags[i]] + [1 + m + (m - 1 - i) for i in range(m) if flags[i]]
            shin = 1 + 3  # index of shinogi in right list (shoulder, 2 mid, shinogi)
            ji_cols = list(range(shin, m + 1)) + list(range(m + 1, 2 * m - shin + 1))
    return xs, np.array(rings), np.array(V), sharp_cols, ji_cols


def build_blade(coll, mat, detail="high"):
    xs, rings, V, sharp_cols, ji_cols = blade_rings(detail)
    R, n = rings.shape[:2]
    top0, bot0 = KP.blade_section(0.0)[:2]
    start_pole = np.array([0.0, 0.0, 0.5 * (float(top0) + float(bot0))])
    tip = np.array([KP.L, 0.0, KP.TIP_Z])
    verts = np.vstack([rings.reshape(-1, 3), start_pole, tip])
    faces, corners = G.loft_faces(R, n, closed=True, pole_start=True, pole_end=True)
    U = xs / KP.L

    def pole_uv(i, j):
        if i == -1:
            return (0.0, 0.5)
        return (1.0, V[-1, j])
    uv = G.corners_to_uv(corners, U, V, pole_uv)
    sharp = []
    for i in range(R - 1):
        for c in sharp_cols:
            sharp.append((i * n + c, (i + 1) * n + c))
    iy = int(np.argmin(np.abs(xs - KP.XY)))
    for c in ji_cols:
        sharp.append((iy * n + c, iy * n + (c + 1) % n))
    for j in range(n):  # tip fan
        sharp.append(((R - 1) * n + j, R * n + 1))
    Vb, loc = _place(verts, (0, 0, 0))
    me = G.make_mesh("Blade", Vb, faces, uv, sharp, materials=[mat])
    return G.new_object("Blade", me, coll, loc)


# ---------------------------------------------------------------------------
# Nakago (tang) with mekugi-ana
# ---------------------------------------------------------------------------
NAKAGO_PROFILE = [(1.0, 0.0, True), (0.915, 0.36, True), (0.70, 0.50, False), (0.47, 0.475, False),
                  (0.25, 0.41, False), (0.09, 0.32, False), (0.0, 0.20, True)]


def build_nakago(coll, mat, detail="high", mekugi_x=-0.075):
    d = DETAIL[detail]
    s = np.linspace(0.0, 1.0, d["nn"])
    xs = -KP.NAKAGO_LEN * (1 - (1 - s) ** 1.0)
    xs = xs[:-1]
    rings, V = [], []
    for x in xs:
        top, bot, t = (float(a) for a in KP.nakago_section(x))
        ring, vrow = [(x, 0.0, top)], [0.48]
        right = NAKAGO_PROFILE[1:]
        for eta, f, _ in right:
            ring.append((x, f * t * 0.5 * 2, bot + eta * (top - bot)))
            vrow.append(0.02 + 0.46 * eta)
        for eta, f, _ in reversed(right):
            ring.append((x, -f * t, bot + eta * (top - bot)))
            vrow.append(0.52 + 0.46 * eta)
        vrow.append(0.98)
        rings.append(ring)
        V.append(vrow)
    rings, V = np.array(rings), np.array(V)
    R, n = rings.shape[:2]
    top0, bot0, _ = KP.nakago_section(0.0)
    start_pole = np.array([0.0, 0.0, 0.5 * (float(top0) + float(bot0))])
    topE, botE, _ = KP.nakago_section(-KP.NAKAGO_LEN + 1e-5)
    end_pole = np.array([-KP.NAKAGO_LEN, 0.0, 0.5 * (float(topE) + float(botE))])
    verts = np.vstack([rings.reshape(-1, 3), start_pole, end_pole])
    faces, corners = G.loft_faces(R, n, closed=True, pole_start=True, pole_end=True)
    U = 1.0 + xs / KP.NAKAGO_LEN
    uv = G.corners_to_uv(corners, U, V, lambda i, j: (1.0, 0.5) if i == -1 else (0.0, V[-1, j]))
    sharp = []
    m = len(NAKAGO_PROFILE) - 1
    cols = [0, 1, m, m + 1, 2 * m]
    for i in range(R - 1):
        for c in cols:
            sharp.append((i * n + c, (i + 1) * n + c))
    Vb, loc = _place(verts, (0, 0, 0))
    me = G.make_mesh("Nakago", Vb, faces, uv, sharp, materials=[mat])
    ob = G.new_object("Nakago", me, coll, loc)
    # mekugi-ana: boolean through the tang
    top, bot, _ = KP.nakago_section(mekugi_x)
    zc = 0.5 * (float(top) + float(bot))
    hole_c = KP.bend(np.array([mekugi_x, 0.0, zc])) - np.array(loc)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.0031, depth=0.05,
                                        location=tuple(hole_c), rotation=(math.pi / 2, 0, 0))
    cyl = bpy.context.active_object
    for c in list(cyl.users_collection):
        c.objects.unlink(cyl)
    coll.objects.link(cyl)
    cyl.location = tuple(np.array(loc) + hole_c)
    mod = ob.modifiers.new("mekugi_ana", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cyl
    dg = bpy.context.evaluated_depsgraph_get()
    newme = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    old = ob.data
    ob.data = newme
    bpy.data.meshes.remove(old)
    newme.name = "Nakago"
    bpy.data.objects.remove(cyl)
    return ob
