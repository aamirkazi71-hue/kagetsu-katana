"""Texture sets for the koshirae (mounts). See ktex.py for conventions."""
import os
import numpy as np
from ktex import (VNoise, voronoi, smoothstep, height_to_normal, cavity_ao, save_png,
                  blade_textures, nakago_textures)


def _grid(W, H=None):
    H = H or W
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    return np.meshgrid(u, v)


def _write(outdir, name, base, rough, metal, h, du, dv, ao_strength):
    nrm = height_to_normal(h, du, dv)
    ao = cavity_ao(h, ao_strength, 3) if ao_strength else np.ones_like(rough)
    if np.ndim(metal) == 0:
        metal = np.full_like(rough, metal)
    orm = np.stack([ao, np.clip(rough, 0.02, 1), np.clip(metal, 0, 1)], -1)
    return {
        "base": save_png(base, os.path.join(outdir, f"{name}_basecolor.png"), True),
        "orm": save_png(orm, os.path.join(outdir, f"{name}_orm.png"), False),
        "normal": save_png(nrm, os.path.join(outdir, f"{name}_normal.png"), False),
    }


GOLD = np.array([1.0, 0.74, 0.32])


def habaki_textures(outdir, W=1024):
    """Gold-foiled copper habaki with diagonal neko-gaki file strokes.
    UV: u around the section (1 tile), v along x over 34.5 mm."""
    N = VNoise(41)
    U, V = _grid(W)
    phase = U * 96 + V * 40          # integer freqs keep it tileable
    saw = phase - np.floor(phase)
    depth = 0.6 + 0.4 * N(U * 16, V * 16, (16, 16))
    h = (np.abs(saw - 0.5) * 2) ** 1.5 * 6e-6 * depth
    f = N.fbm(U * 8, V * 8, 4, period=(8, 8))
    base = GOLD[None, None, :] * (0.80 + 0.12 * f)[..., None]
    rough = 0.20 + 0.12 * f + 0.1 * (1 - depth)
    return _write(outdir, "habaki", base, rough, 1.0, h, 0.09 / W, 0.0345 / W, 0)


def gold_textures(outdir, W=1024):
    """Hand-chased gold (seppa, menuki, shitodome). ~30 mm tile."""
    N = VNoise(43)
    U, V = _grid(W)
    f = N.fbm(U * 24, V * 24, 5, period=(24, 24))
    dist, cid, _ = voronoi(U * 40, V * 40, 5, period=(40, 40))
    chase = np.clip(1 - dist / 0.55, 0, 1) ** 2
    h = 1.2e-5 * chase + 6e-6 * f
    base = GOLD[None, None, :] * (0.78 + 0.18 * f)[..., None]
    rough = 0.24 + 0.15 * (1 - chase) * f
    return _write(outdir, "gold", base, rough, 1.0, h, 0.03 / W, 0.03 / W, 1.5e4)


def shakudo_textures(outdir, W=1024):
    """Shakudo (black-purple patinated copper-gold) with nanako fish-roe ground.
    Tile ~ 88 mm (one wrap around the fuchi)."""
    N = VNoise(47)
    U, V = _grid(W)
    rows = 128
    yy = V * rows
    row = np.floor(yy)
    xx = U * rows + 0.5 * (row % 2)
    fx = xx - np.floor(xx) - 0.5
    fy = yy - row - 0.5
    rr = np.sqrt(fx ** 2 + fy ** 2)
    dome = np.sqrt(np.clip(0.36 ** 2 - rr ** 2, 0, None)) / 0.36
    ring = np.exp(-((rr - 0.38) / 0.05) ** 2)   # punched ring around each grain
    f = N.fbm(U * 6, V * 6, 4, period=(6, 6))
    h = 2.2e-5 * dome - 6e-6 * ring
    base = np.stack([0.020 + 0.012 * f, 0.017 + 0.008 * f, 0.026 + 0.012 * f], -1)
    base = base + dome[..., None] ** 4 * np.array([0.010, 0.008, 0.012])
    rough = 0.38 - 0.16 * dome ** 2 + 0.08 * f
    return _write(outdir, "shakudo", base, rough, 0.88, h, 0.088 / W, 0.088 / W, 2.5e4)


def samegawa_textures(outdir, W=2048, H=1024):
    """Ray skin over the tsuka core. u = length (0.259 m), v = around (wraps).
    v = 0 / 0.5 are the omote / ura face centres where the big nodules sit."""
    N = VNoise(53)
    U, V = _grid(W, H)
    Lm, Cm = 0.259, 0.0885
    xu, yv = U * Lm, V * Cm
    cs = Cm / 96.0                                  # small nodule cell (~0.92 mm)
    d1, id1, j1 = voronoi(xu / cs, yv / cs, 61, period=(10 ** 6, 96))
    r1 = 0.40 + 0.10 * id1
    h1 = np.sqrt(np.clip(r1 ** 2 - d1 ** 2, 0, None)) * cs
    cb = Cm / 28.0                                  # big nodules (oyatsubu)
    d2, id2, _ = voronoi(xu / cb, yv / cb, 67, period=(10 ** 6, 28))
    dv = np.minimum.reduce([np.abs(V - 0.0), np.abs(V - 0.5), np.abs(V - 1.0)])
    band = np.exp(-(dv / 0.045) ** 2)
    r2 = (0.30 + 0.12 * id2) * band
    h2 = np.sqrt(np.clip(r2 ** 2 - d2 ** 2, 0, None)) * cb
    big = (h2 > 0).astype(np.float32)
    h = np.where(big > 0, h2 * 0.55, h1 * 0.7)
    top = np.clip(h / (0.45 * cs), 0, 1)
    f = N.fbm(U * 60, V * 20, 4)
    ivory = np.array([0.64, 0.60, 0.49])
    grout = np.array([0.16, 0.13, 0.10])
    m = np.clip(np.where(big > 0, 1.0, top * 1.6), 0, 1)
    base = grout * (1 - m[..., None]) + ivory * m[..., None]
    base = base * (0.9 + 0.15 * f)[..., None]
    rough = 0.78 - 0.42 * m + 0.06 * f
    return _write(outdir, "samegawa", base, rough, 0.0, h, Lm / W, Cm / H, 3.0e3)


def ito_textures(outdir, W=1024, H=256):
    """Silk tsuka-ito, twill weave. u along the ribbon (20 mm tile), v across."""
    N = VNoise(59)
    U, V = _grid(W, H)
    ph = U * 160 + V * 26
    twill = 0.5 + 0.5 * np.sin(2 * np.pi * ph)
    fib = N(U * 512, V * 40, (512, 10 ** 6))
    edge = np.clip(np.minimum(V, 1 - V) / 0.08, 0, 1)
    h = 5e-6 * twill ** 1.5 + 2e-6 * fib - 2.5e-5 * (1 - edge) ** 2
    lum = 0.78 + 0.16 * twill + 0.08 * fib
    kon = np.array([0.020, 0.024, 0.050])
    base = lum[..., None] * kon * (0.55 + 0.45 * edge[..., None])
    rough = 0.58 + 0.1 * (1 - twill)
    return _write(outdir, "ito", base, rough, 0.0, h, 0.02 / W, 0.0118 / H, 0)


def lacquer_textures(outdir, W=1024):
    """Roiro black urushi with sparse nashiji gold flakes. 75 mm tile."""
    N = VNoise(61)
    U, V = _grid(W)
    f = N.fbm(U * 5, V * 5, 5, period=(5, 5))
    d, cid, j = voronoi(U * 260, V * 260, 71, period=(260, 260), jitter=0.95)
    flake = ((cid < 0.028) & (d < 0.16 + 0.10 * j)).astype(np.float32)
    peel = N.fbm(U * 40, V * 40, 3, period=(40, 40))
    base = np.stack([0.0075 + 0.004 * f, 0.0052 + 0.002 * f, 0.0050 + 0.002 * f], -1)
    base = base * (1 - flake[..., None]) + np.array([0.55, 0.38, 0.13]) * flake[..., None]
    rough = 0.16 + 0.05 * peel - 0.02 * flake
    h = 1.5e-6 * peel + 1.5e-6 * flake
    return _write(outdir, "lacquer", base, rough, flake, h, 0.075 / W, 0.075 / W, 0)


def horn_textures(outdir, W=512):
    """Buffalo horn (koiguchi, kojiri, kurikata): fibrous striations."""
    N = VNoise(67)
    U, V = _grid(W)
    s = N.fbm(U * 3, V * 64, 5, period=(3, 64))
    base = np.stack([0.020 + 0.05 * s ** 3, 0.015 + 0.03 * s ** 3, 0.012 + 0.02 * s ** 3], -1)
    rough = 0.22 + 0.06 * s
    h = 2e-6 * s
    return _write(outdir, "horn", base, rough, 0.0, h, 0.05 / W, 0.05 / W, 0)


def tsuba_textures(outdir, W=2048):
    """Iron tsuba: tsuchime hammering, patina, rim wear, engraved grass stems and
    gold nunome-zogan wind lines. Planar UV over D_TEX."""
    import ktsuba as TS
    N = VNoise(71)
    U, V = _grid(W)
    D = TS.D_TEX
    p = (U - 0.5) * D
    q = (V - 0.5) * D
    dist, cid, _ = voronoi(p / 0.0022, q / 0.0022, 79, jitter=0.95)
    dimple = -(np.clip(1 - dist / 0.75, 0, 1) ** 2) * (0.6 + 0.4 * cid)
    f = N.fbm(p / 0.006, q / 0.006, 5)
    f2 = N.fbm(p / 0.0015, q / 0.0015, 4)
    er = np.sqrt((p / TS.RY) ** 2 + (q / TS.RZ) ** 2)
    rimwear = smoothstep(0.88, 0.97, er)
    eng = np.zeros_like(p)
    for C in TS.engraved_stems():
        n = len(C)
        for k in range(n - 1):
            a, b = C[k], C[k + 1]
            ab = b - a
            t = np.clip(((p - a[0]) * ab[0] + (q - a[1]) * ab[1]) / (ab @ ab), 0, 1)
            dd = np.hypot(p - (a[0] + t * ab[0]), q - (a[1] + t * ab[1]))
            wdt = 0.00020 * (1 - 0.6 * (k / n))
            eng = np.maximum(eng, np.clip(1 - dd / wdt, 0, 1))
    wind_phase = (q / 0.0042) + 1.6 * N.fbm(p / 0.02, q / 0.02 + 9, 3) + p / 0.03
    wind = np.clip(1 - np.abs(wind_phase - np.round(wind_phase)) / 0.07, 0, 1)
    region = smoothstep(0.004, 0.009, q) * smoothstep(0.86, 0.80, er) * smoothstep(0.55, 0.65, er)
    region = region * (np.hypot(p + 0.0128, q - 0.0228) > 0.0095)
    seg = (N(p / 0.004, q / 0.002 + 3) > 0.42).astype(np.float32)
    gold = wind * region * seg
    rimline = np.clip(1 - np.abs(er - 0.905) / 0.006, 0, 1) * (N(p / 0.003, q / 0.003) > 0.25)
    gold = np.maximum(gold, rimline)
    h = 1.6e-5 * dimple + 8e-6 * f2 - 4e-5 * eng + 6e-6 * gold
    iron = np.stack([0.030 + 0.020 * f, 0.025 + 0.014 * f, 0.022 + 0.010 * f], -1)
    rustm = smoothstep(0.62, 0.78, N.fbm(p / 0.003, q / 0.003 + 40, 5)) * (1 - rimwear)
    iron = iron * (1 - rustm[..., None]) + np.array([0.075, 0.032, 0.014]) * rustm[..., None]
    worn = np.array([0.048, 0.044, 0.040])
    iron = iron * (1 - 0.5 * rimwear[..., None]) + worn * 0.5 * rimwear[..., None]
    base = iron * (1 - gold[..., None]) + GOLD * 0.85 * gold[..., None]
    base = base * (1 - 0.5 * eng[..., None])
    rough = 0.60 + 0.12 * f - 0.08 * rimwear + 0.1 * rustm
    rough = rough * (1 - gold) + 0.26 * gold
    metal = 0.40 + 0.08 * rimwear
    metal = metal * (1 - gold) + gold
    return _write(outdir, "tsuba", base, rough, metal, h, D / W, D / W, 1.2e4)


NAMES = ["blade", "nakago", "habaki", "gold", "shakudo", "samegawa", "ito", "lacquer", "horn", "tsuba"]


def all_textures(outdir):
    fns = dict(blade=blade_textures, nakago=nakago_textures, habaki=habaki_textures, gold=gold_textures,
               shakudo=shakudo_textures, samegawa=samegawa_textures, ito=ito_textures,
               lacquer=lacquer_textures, horn=horn_textures, tsuba=tsuba_textures)
    return {k: fn(outdir) for k, fn in fns.items()}


def texture_paths(outdir):
    return {n: {"base": os.path.join(outdir, f"{n}_basecolor.png"),
                "orm": os.path.join(outdir, f"{n}_orm.png"),
                "normal": os.path.join(outdir, f"{n}_normal.png")} for n in NAMES}
