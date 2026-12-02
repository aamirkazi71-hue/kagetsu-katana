"""Procedural PBR texture synthesis (numpy) for the katana.

Every map is generated directly in the UV space of the mesh it belongs to, so
features such as the hamon, shinogi-ji burnish and kissaki polish follow the
real geometry. Outputs are 8-bit PNGs:
  *_basecolor.png  sRGB
  *_orm.png        R = ambient occlusion, G = roughness, B = metallic (glTF)
  *_normal.png     tangent space, OpenGL/glTF convention (+Y = +V)
"""
import os
import numpy as np
import bpy
import kprofile as KP


# ---------------------------------------------------------------------------
# noise
# ---------------------------------------------------------------------------
class VNoise:
    def __init__(self, seed, size=512):
        self.t = np.random.default_rng(seed).random((size, size)).astype(np.float32)
        self.n = size

    def __call__(self, x, y, period=None):
        n = self.n
        xf, yf = np.floor(x), np.floor(y)
        fx, fy = (x - xf).astype(np.float32), (y - yf).astype(np.float32)
        xi, yi = xf.astype(np.int64), yf.astype(np.int64)
        if period is not None:
            px, py = int(period[0]), int(period[1])
            x0, x1 = xi % px, (xi + 1) % px
            y0, y1 = yi % py, (yi + 1) % py
        else:
            x0, x1, y0, y1 = xi, xi + 1, yi, yi + 1
        x0, x1, y0, y1 = x0 % n, x1 % n, y0 % n, y1 % n
        sx = fx * fx * (3 - 2 * fx)
        sy = fy * fy * (3 - 2 * fy)
        t = self.t
        a = t[y0, x0] + (t[y0, x1] - t[y0, x0]) * sx
        b = t[y1, x0] + (t[y1, x1] - t[y1, x0]) * sx
        return a + (b - a) * sy

    def fbm(self, x, y, octaves=5, gain=0.5, period=None):
        acc, amp, norm, f = 0.0, 1.0, 0.0, 1.0
        for o in range(octaves):
            p = None if period is None else (period[0] * f, period[1] * f)
            acc = acc + amp * self(x * f + 17.3 * o, y * f + 31.7 * o, p)
            norm += amp
            amp *= gain
            f *= 2.0
        return acc / norm


def voronoi(x, y, seed, period=None, jitter=0.9):
    """F1 distance (cell units) + per-cell random id in [0,1)."""
    T = np.random.default_rng(seed).random((512, 512, 3)).astype(np.float32)
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    best = np.full(x.shape, 9.0, dtype=np.float32)
    bid = np.zeros(x.shape, dtype=np.float32)
    bid2 = np.zeros(x.shape, dtype=np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = xi + dx, yi + dy
            if period is not None:
                kx, ky = cx % int(period[0]), cy % int(period[1])
            else:
                kx, ky = cx, cy
            r = T[ky % 512, kx % 512]
            px = cx + 0.5 + (r[..., 0] - 0.5) * jitter
            py = cy + 0.5 + (r[..., 1] - 0.5) * jitter
            d = np.hypot(x - px, y - py).astype(np.float32)
            m = d < best
            best = np.where(m, d, best)
            bid = np.where(m, r[..., 2], bid)
            bid2 = np.where(m, r[..., 0], bid2)
    return best, bid, bid2


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def blur(a, r=2, axis_wrap=True):
    out = a.copy()
    for _ in range(r):
        out = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5.0
    return out


def height_to_normal(h, du, dv):
    """h: (H,W) height in metres; du, dv: metres per pixel (scalars or broadcastable)."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2.0 * du)
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2.0 * dv)
    n = np.stack([-dx, -dy, np.ones_like(h)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def cavity_ao(h, strength, r=4):
    hb = blur(h, r)
    return np.clip(1.0 - strength * np.maximum(hb - h, 0.0), 0.0, 1.0)


def save_png(arr, path, srgb):
    arr = np.asarray(arr, dtype=np.float32)
    if arr.ndim == 2:
        arr = np.stack([arr] * 3, axis=-1)
    H, W = arr.shape[:2]
    if srgb:
        arr = to_srgb(arr)
    rgba = np.concatenate([np.clip(arr, 0, 1), np.ones((H, W, 1), np.float32)], axis=-1)
    name = os.path.splitext(os.path.basename(path))[0]
    img = bpy.data.images.new(name + "_tmp", W, H, alpha=False)
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path


def save_set(outdir, name, base, rough, metal, normal, ao=None):
    H, W = rough.shape
    if ao is None:
        ao = np.ones_like(rough)
    orm = np.stack([ao, rough, metal * np.ones_like(rough)], axis=-1)
    paths = {
        "base": save_png(base, os.path.join(outdir, f"{name}_basecolor.png"), True),
        "orm": save_png(orm, os.path.join(outdir, f"{name}_orm.png"), False),
        "normal": save_png(normal, os.path.join(outdir, f"{name}_normal.png"), False),
    }
    return paths


def tint(gray, rgb):
    return gray[..., None] * np.asarray(rgb, dtype=np.float32)[None, None, :]


# ---------------------------------------------------------------------------
# blade
# ---------------------------------------------------------------------------
V_SIDE = (0.02, 0.52)   # v offset of omote / ura
V_SPAN = 0.46


def blade_textures(outdir, W=4096, H=1024):
    N = VNoise(11)
    N2 = VNoise(23)
    rng = np.random.default_rng(5)
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    U, V = np.meshgrid(u, v)
    x = U * KP.L
    side = (V >= 0.5).astype(np.int64)
    eta = np.clip(np.where(side == 1, (V - V_SIDE[1]) / V_SPAN, (V - V_SIDE[0]) / V_SPAN), 0.0, 1.0)
    top, bottom, t, etas, etash = KP.blade_section(u * KP.L)
    wl = (top - bottom)[None, :]
    d = eta * wl                                  # distance from the edge (m)
    Hh = np.stack([KP.hamon_height(u * KP.L, 0), KP.hamon_height(u * KP.L, 1)])
    Hm = Hh[side, np.broadcast_to(np.arange(W)[None, :], (H, W))]
    # nie-deki irregularity of the boundary
    Hm = Hm + 0.00030 * (N.fbm(x / 0.0021, d / 0.0011 + side * 37.0, 4) - 0.5) * 2.0
    Hm = Hm + 0.00012 * (N2(x / 0.0006, d / 0.0004 + side * 9.0) - 0.5) * 2.0

    # soft nioi transition with internal misty variation (not a hard stripe)
    mist = N.fbm(x / 0.0016, d / 0.0007 + side * 3.0, 4)
    hard = 1.0 - smoothstep(Hm - 0.00055, Hm + 0.00045, d + 0.0003 * (mist - 0.5))
    nioi = np.exp(-((d - Hm) / 0.0007) ** 2) * (0.6 + 0.8 * mist)
    rnd = rng.random((H, W)).astype(np.float32)
    nie_zone = np.exp(-((d - Hm - 0.0002) / 0.00045) ** 2)
    nie = rnd > (1.0 - 0.10 * nie_zone)
    # sunagashi / kinsuji: brushed streaks inside the hamon running along the blade
    suna = smoothstep(0.62, 0.8, N2.fbm(x / 0.012, d / 0.00025 + side * 21.0, 3)) * smoothstep(Hm + 0.0004, Hm - 0.0015, d)
    # ashi: short lines running from the hamon towards the edge
    pitch = 0.0049
    cell = np.floor(x / pitch)
    cj = VNoise(77)(cell * 0.5, side * 5.0 + 0.5)
    centre = (cell + 0.5 + (cj - 0.5) * 0.6) * pitch
    ashi_on = (VNoise(78)(cell * 0.5, side * 5.0 + 3.5) > 0.38).astype(np.float32)
    ashi = np.exp(-((x - centre) / 0.00020) ** 2) * smoothstep(Hm - 0.0030, Hm - 0.0007, d) * (d < Hm) * ashi_on
    # hada: itame grain warped wood pattern
    # itame: contour lines of a stretched noise field -> elongated burl loops
    field = 11.0 * N.fbm(x / 0.034, d / 0.0085 + side * 11.0, 5) + 2.6 * N2.fbm(x / 0.0075, d / 0.0021, 4) + d / 0.0045
    grain = 0.5 + 0.5 * np.sin(2 * np.pi * field)
    grain = grain ** 2.4
    # utsuri: faint misty reflection band in the ji
    utsuri = np.exp(-((d - Hm - 0.0076) / 0.0019) ** 2) * N.fbm(x / 0.02, d / 0.004 + 3.0, 3)
    shino = eta >= (etas[None, :] - 0.0025)
    kis = smoothstep(KP.XY - 0.0004, KP.XY + 0.0004, x)
    edge = smoothstep(0.00045, 0.00015, d)
    fA = N.fbm(x / 0.004, d / 0.002 + 50, 4)
    fB = N2.fbm(x / 0.0025, d / 0.0015 + 80, 4)
    streak = N2(x / 0.03, d / 0.00018 + 120)
    scratch = N(x / 0.08, d / 0.00014 + 200)
    pits = (rng.random((H, W)) > 0.99994).astype(np.float32)
    pits = blur(pits, 1) * 4.0

    b = 0.50 + 0.04 * (grain - 0.5) + 0.05 * utsuri
    b = b + (0.56 + 0.05 * fA - b) * hard
    b = b + 0.05 * nioi + 0.05 * ashi + 0.04 * suna
    b = np.where(nie, 0.74, b)
    b = b + (0.60 - b) * 0.55 * kis * (1 - hard)
    b = np.where(shino, 0.43 + 0.025 * streak, b)
    b = b + (0.70 - b) * edge
    b = b * (1 - 0.5 * np.clip(pits, 0, 1))

    r = 0.072 + 0.032 * grain + 0.02 * fA
    r = r + (0.24 + 0.09 * fB - r) * hard
    r = r - 0.05 * nioi * (1 - hard) - 0.08 * ashi - 0.08 * suna
    r = np.where(nie, 0.13, r)
    r = r + (0.23 - r) * kis * (1 - hard) * 0.8
    r = np.where(shino, 0.030 + 0.012 * streak, r)
    r = r + (0.22 - r) * edge
    r = np.clip(r, 0.02, 1.0)

    h = 2.2e-6 * grain + 1.6e-7 * scratch + 1.4e-6 * nie - 7e-6 * np.clip(pits, 0, 1)
    h = h + np.where(shino, 3.5e-7 * streak, 0.0)
    h = h + 4e-7 * hard * fB
    du = KP.L / W
    dv = (wl / V_SPAN) / H
    nrm = height_to_normal(h, du, np.maximum(dv, 1e-6))
    base = tint(b, (0.965, 0.98, 1.0))
    return save_set(outdir, "blade", base, r, 1.0, nrm)


# ---------------------------------------------------------------------------
# nakago (tang): oxidised patina + yasurime file marks
# ---------------------------------------------------------------------------
def nakago_textures(outdir, W=2048, H=512):
    N = VNoise(31)
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    U, V = np.meshgrid(u, v)
    x = -KP.NAKAGO_LEN * (1 - U)
    side = (V >= 0.5)
    eta = np.clip(np.where(side, (V - 0.52) / 0.46, (V - 0.02) / 0.46), 0, 1)
    top, bot, t = KP.nakago_section(x[0])
    d = eta * np.maximum(top - bot, 1e-4)[None, :]
    phase = (x + 0.30 * d) / 0.00115
    saw = phase - np.floor(phase)
    file_h = (np.abs(saw - 0.5) * 2.0) * 1.6e-5
    f1 = N.fbm(x / 0.01, d / 0.006 + side * 9, 5)
    f2 = N.fbm(x / 0.0025, d / 0.0025 + 40, 4)
    rust = smoothstep(0.55, 0.75, N.fbm(x / 0.006, d / 0.004 + 77, 5))
    near_machi = smoothstep(-0.006, -0.001, x)
    base = np.stack([0.030 + 0.03 * f1, 0.022 + 0.018 * f1, 0.017 + 0.01 * f1], -1)
    rustc = np.array([0.10, 0.042, 0.018])
    base = base * (1 - rust[..., None]) + rustc * rust[..., None]
    base = base * (1 - near_machi[..., None]) + np.array([0.38, 0.38, 0.39]) * near_machi[..., None]
    file_h = file_h * (1 - near_machi)
    h = file_h + 2.5e-5 * f2 + 1.5e-5 * rust
    rough = np.clip(0.72 + 0.12 * f2 - 0.1 * rust, 0, 1) * (1 - near_machi) + 0.12 * near_machi
    metal = np.clip(0.35 + 0.1 * f1, 0, 1) * (1 - near_machi) + near_machi
    du = KP.NAKAGO_LEN / W
    dv = (np.maximum(top - bot, 1e-3)[None, :] / 0.46) / H
    nrm = height_to_normal(h, du, dv)
    ao = cavity_ao(h, 2.0e4, 3)
    H_, W_ = rough.shape
    orm = np.stack([ao, rough, metal], -1)
    return {
        "base": save_png(base, os.path.join(outdir, "nakago_basecolor.png"), True),
        "orm": save_png(orm, os.path.join(outdir, "nakago_orm.png"), False),
        "normal": save_png(nrm, os.path.join(outdir, "nakago_normal.png"), False),
    }
