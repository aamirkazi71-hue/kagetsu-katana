"""Shared katana dimensions and analytic blade section.

Used by both the geometry builder and the texture generator so the hamon,
shinogi and kissaki zones in the textures line up exactly with the mesh.

Units: metres. Blender axes (straight, pre-bend space):
  +X  along the sword, munemachi at x=0, kissaki tip at x=L, tsuka at x<0
  +Z  towards the mune (spine); the cutting edge (ha) faces -Z
  +Y  thickness; +Y is the omote side
"""
import numpy as np

# --- Blade (shinogi-zukuri, torii-zori) -----------------------------------
L = 0.712            # nagasa: munemachi -> kissaki tip
SORI = 0.0175        # curvature measured on the mune
A = 4.0 * SORI / L ** 2
K = 0.037            # kissaki length (yokote -> tip)
XY = L - K           # yokote position
W0 = 0.0318          # motohaba
WS = 0.0226          # sakihaba
T0 = 0.0074          # motokasane
TS = 0.0053          # sakikasane
ETA_S = 0.70         # shinogi height as a fraction of the section (edge=0, mune=1)
ETA_SH = 0.915       # mune shoulder
TIP_Z = -0.20 * WS   # tip sits slightly below the mune line
EDGE_HALF = 0.00006  # half width of the honed edge flat
NIKU = 0.38          # hamaguri-ba convexity

# --- Nakago ---------------------------------------------------------------
NAKAGO_LEN = 0.214
HAMACHI = 0.0042
MUNEMACHI = 0.0026
NAKAGO_T0 = 0.0069
NAKAGO_T1 = 0.0047
NAKAGO_W1 = 0.0196
MEKUGI_X = None      # filled from the ito layout (diamond centre)

# --- Koshirae layout (x ranges) ------------------------------------------
X_HABAKI = (0.0, 0.0345)
X_SEPPA1 = (-0.0018, 0.0)
X_TSUBA = (-0.0070, -0.0018)
X_SEPPA2 = (-0.0088, -0.0070)
X_FUCHI = (-0.0232, -0.0088)
X_TSUKA = (-0.2700, -0.0110)
X_KASHIRA = (-0.2840, -0.2605)
X_ITO = (-0.0218, -0.2625)

ZC = -0.0155         # centre height of the handle / fittings
TSUKA_RY = 0.0121
TSUKA_RZ = 0.0157


def curve_z(x):
    return A * np.asarray(x) ** 2


def curve_slope(x):
    return 2.0 * A * np.asarray(x)


def bend(P):
    """Map straight-space points (...,3) onto the curved sword (sori)."""
    P = np.asarray(P, dtype=np.float64)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    s = curve_slope(x)
    n = 1.0 / np.sqrt(1.0 + s * s)
    X = x - z * s * n
    Z = curve_z(x) + z * n
    return np.stack([X, y, Z], axis=-1)


def bend_frame(x):
    """Rotation angle (about -Y) of the sword axis at x, radians."""
    return np.arctan(curve_slope(x))


def blade_section(x):
    """Returns (top, bottom, thickness, eta_shinogi, eta_shoulder) at x (array ok)."""
    x = np.asarray(x, dtype=np.float64)
    u = np.clip((x - XY) / K, 0.0, 1.0)
    xb = np.clip(x, 0.0, XY)
    fb = xb / XY
    w_body = W0 + (WS - W0) * fb + 0.0007 * np.exp(-xb / 0.035)
    t_body = T0 + (TS - T0) * fb ** 0.9
    in_k = x > XY
    top = np.where(in_k, TIP_Z * u ** 2, 0.0)
    fuk = TIP_Z + (-WS - TIP_Z) * np.sqrt(np.clip(1.0 - u ** 2.15, 0.0, 1.0))
    bottom = np.where(in_k, fuk, -w_body)
    t = np.where(in_k, TS * np.clip(1.0 - u, 0.0, 1.0) ** 0.58, t_body)
    etas = ETA_S + (0.955 - ETA_S) * u ** 1.5
    etash = ETA_SH + (0.99 - ETA_SH) * u ** 1.5
    return top, bottom, t, etas, etash


def blade_half_profile(t, etas, etash, ji_s):
    """Half section from mune peak to edge: list of (eta, half_thickness, sharp)."""
    edge = min(EDGE_HALF, 0.3 * t + 1e-7)
    pts = [(1.0, 0.0, True), (etash, 0.355 * t, True)]
    for f in (0.34, 0.67):
        pts.append((etash + (etas - etash) * f, (0.355 + (0.5 - 0.355) * f) * t, False))
    pts.append((etas, 0.5 * t, True))
    for s in ji_s:
        pts.append((etas * s, max(0.5 * t * s * (1.0 + NIKU * (1.0 - s)), edge * 1.2), False))
    pts.append((0.0, edge, True))
    return pts


def nakago_section(x):
    """Tang section at x<=0: (top, bottom, thickness). Kurijiri rounded end."""
    x = np.asarray(x, dtype=np.float64)
    f = np.clip(-x / NAKAGO_LEN, 0.0, 1.0)
    top0, bot0 = -MUNEMACHI, -(W0 + 0.0007) + HAMACHI
    w0 = top0 - bot0
    w = w0 + (NAKAGO_W1 - w0) * f ** 1.1
    mid0 = 0.5 * (top0 + bot0)
    mid = mid0 + 0.0012 * f            # tang drifts slightly towards the mune
    # rounded kurijiri over the last 11 mm
    r = 0.011
    e = np.clip((x + NAKAGO_LEN - r) / r, -1.0, 0.0)  # -1 at end, 0 before rounding
    k = np.sqrt(np.clip(1.0 - e ** 2, 0.0, 1.0))
    w = w * np.maximum(k, 0.0)
    t = NAKAGO_T0 + (NAKAGO_T1 - NAKAGO_T0) * f
    t = t * np.maximum(k, 0.0) ** 0.5
    return mid + 0.5 * w, mid - 0.5 * w, t


def ito_layout(n_cross=9):
    """Crossing pitch for the tsukamaki: returns (x_start, pitch, n_half_turns)."""
    x0, x1 = X_ITO
    length = x0 - x1
    pitch = length / (n_cross + 0.25)
    return x0, pitch


def tsuka_scale(x):
    """Hourglass waist of the handle (1 at ends, ~0.955 at the middle)."""
    x0, x1 = X_TSUKA
    t = np.clip((np.asarray(x) - x1) / (x0 - x1), 0.0, 1.0)
    return 1.0 - 0.045 * np.sin(np.pi * t) ** 1.3 + 0.012 * t


def hamon_height(x, side, rng_seed=7):
    """Distance (m) of the hamon boundary from the edge along x for side 0/1.

    Choji-midare over a gentle notare, straight yakidashi near the machi and a
    komaru boshi in the kissaki. Deterministic.
    """
    x = np.asarray(x, dtype=np.float64)
    rng = np.random.default_rng(rng_seed)
    base = 0.0064 + 0.0011 * np.sin(x / L * 2 * np.pi * 2.3 + 0.7) + 0.0006 * np.sin(x / L * 2 * np.pi * 5.1 + 2.1)
    # choji heads: clusters of rounded clove-like bumps
    h = np.zeros_like(x)
    c = 0.028
    while c < XY - 0.012:
        step = rng.uniform(0.0065, 0.0170)
        amp = rng.uniform(0.0010, 0.0040)
        wid = rng.uniform(0.0016, 0.0046)
        twin = rng.random() < 0.45
        jitter_side = rng.normal(0, 0.0006, size=2)
        cc = c + jitter_side[side]
        # clove head (choji) on a narrower neck; shape, skew and size vary
        skew = rng.uniform(-0.45, 0.45)
        expo = rng.uniform(0.28, 0.85)
        xx = (x - cc) / wid
        xx = xx * np.where(xx > 0, 1.0 + skew, 1.0 - skew)
        q = np.clip(1.0 - xx ** 2, 0.0, 1.0)
        bump = amp * q ** expo
        if twin:
            q2 = np.clip(1.0 - ((x - cc - wid * rng.uniform(0.8, 1.4)) / (wid * rng.uniform(0.45, 0.8))) ** 2, 0.0, 1.0)
            bump = np.maximum(bump, rng.uniform(0.5, 0.9) * amp * q2 ** expo)
        if rng.random() < 0.3:  # small bud on top of a head
            q3 = np.clip(1.0 - ((x - cc - rng.uniform(-0.5, 0.5) * wid) / (wid * 0.35)) ** 2, 0.0, 1.0)
            bump = np.maximum(bump, amp * (1.0 + rng.uniform(0.15, 0.35)) * q3 ** 0.5)
        h = np.maximum(h, bump)
        c += step
    body = base + h
    # yakidashi: straight, low near the machi
    yk = np.clip(x / 0.032, 0.0, 1.0)
    yk = yk * yk * (3 - 2 * yk)
    body = 0.0052 * (1 - yk) + body * yk
    # boshi: settle to a calm line parallel to the fukura
    boshi = 0.0046 + 0.0004 * np.sin(x * 900.0 + side)
    bk = np.clip((x - (XY - 0.016)) / 0.016, 0.0, 1.0)
    bk = bk * bk * (3 - 2 * bk)
    return body * (1 - bk) + boshi * bk
