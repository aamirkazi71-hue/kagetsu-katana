"""Tsuba design: 'moon over autumn grass' openwork (sukashi).

Coordinates are tsuba-local (p, q) in metres: p = sword Y (omote right),
q = sword Z relative to the handle centre ZC. Shared by the geometry (cut-outs)
and the texture (engraved stems, gold nunome inlay, wear) so they register.
"""
import numpy as np
import kprofile as KP

RY, RZ, PEXP = 0.0372, 0.0396, 2.15     # nagamaru outline
RIM_W = 0.0026                          # mimi width (radial)
D_TEX = 0.086                           # texture covers [-D/2, D/2]^2


def outline(n=256):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    return np.stack([RY * np.sign(c) * np.abs(c) ** (2 / PEXP), RZ * np.sign(s) * np.abs(s) ** (2 / PEXP)], 1)


def _circle(c, r, n=64, a0=0, a1=2 * np.pi):
    a = np.linspace(a0, a1, n)
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)


def crescent(n=72):
    c1, r1 = np.array([-0.0128, 0.0228]), 0.0074
    c2, r2 = c1 + np.array([0.0034, 0.0021]), 0.0064
    dv = c2 - c1
    d = np.linalg.norm(dv)
    phi = np.arctan2(dv[1], dv[0])
    al = np.arccos((r1 ** 2 + d ** 2 - r2 ** 2) / (2 * r1 * d))
    a = np.linspace(phi + al, phi + 2 * np.pi - al, n)
    A = c1 + r1 * np.stack([np.cos(a), np.sin(a)], 1)
    psi = phi + np.pi
    be = np.arccos((r2 ** 2 + d ** 2 - r1 ** 2) / (2 * r2 * d))
    b = np.linspace(psi - be, psi + be, n // 2)
    B = c2 + r2 * np.stack([np.cos(b), np.sin(b)], 1)
    if np.linalg.norm(A[-1] - B[0]) > np.linalg.norm(A[-1] - B[-1]):
        B = B[::-1]
    return np.vstack([A, B[1:-1]])


def grass_curves():
    """Centre lines + max widths of the cut-through susuki grass blades."""
    out = []
    angs = np.radians(np.linspace(226, 314, 7))
    rng = np.random.default_rng(3)
    for i, a in enumerate(angs):
        r0 = 0.0212 + 0.0008 * rng.random()
        base = np.array([r0 * np.cos(a) * RY / RZ * 1.02, r0 * np.sin(a)])
        r1 = 0.0335 - 0.001 * rng.random()
        lean = np.radians(16 + 6 * rng.random())          # wind from the left
        tip = np.array([r1 * np.cos(a + lean) * RY / RZ * 1.02, r1 * np.sin(a + lean)])
        ctrl = 0.5 * (base + tip) + np.array([0.0045, 0.0]) * (0.6 + 0.4 * rng.random())
        out.append((base, ctrl, tip, 0.0024 + 0.0011 * rng.random()))
    return out


def _bezier(b, c, t_, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * b + 2 * (1 - t) * t * c + t * t * t_


def grass_blade_poly(base, ctrl, tip, wmax, n=48):
    C = _bezier(base, ctrl, tip, n)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    Nn = np.stack([-T[:, 1], T[:, 0]], 1)
    t = np.linspace(0, 1, n)
    w = wmax * 0.5 * np.sin(np.pi * np.clip(t * 0.92 + 0.04, 0, 1)) ** 0.75 * (1 - 0.35 * t)
    L = C + Nn * w[:, None]
    R = C - Nn * w[:, None]
    return np.vstack([L, R[::-1]])


def hitsu_ana():
    """Kozuka-hitsu (omote, +p) and kogai-hitsu (ura, -p)."""
    # kozuka: half-moon (flat side towards the centre)
    a = np.linspace(-np.pi / 2, np.pi / 2, 40)
    arc = np.stack([0.0205 + 0.0042 * np.cos(a), 0.0082 * np.sin(a)], 1)
    koz = np.vstack([arc, np.array([[0.0201, 0.0080], [0.0201, -0.0080]])])
    # kogai: trefoil-ish pinched stadium
    t = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    rr = 1 - 0.18 * np.cos(2 * t) ** 8
    kog = np.stack([-0.0222 + 0.0034 * rr * np.cos(t), 0.0090 * rr * np.sin(t)], 1)
    return [koz, kog]


def nakago_ana(n=64):
    import kgeo as G
    x = KP.X_TSUBA[0] * 0.5 + KP.X_TSUBA[1] * 0.5
    top, bot, t = (float(a) for a in KP.nakago_section(x))
    pts = []
    for s in np.linspace(0, 1, n // 2, endpoint=False):
        pts.append((0.5 * t + 0.00025, top - s * (top - bot)))
    for s in np.linspace(0, 1, n // 2, endpoint=False):
        pts.append((-0.5 * t - 0.00025, bot + s * (top - bot)))
    P = np.array(pts)
    P[:, 1] -= KP.ZC
    P[:, 1] = np.clip(P[:, 1], bot - KP.ZC - 0.0003, top - KP.ZC + 0.0003)
    return P


def holes():
    hs = [crescent()]
    for g in grass_curves():
        hs.append(grass_blade_poly(*g))
    hs += hitsu_ana()
    hs.append(nakago_ana())
    return hs


def engraved_stems():
    """Thin kebori stems between the cut grass (not cut through)."""
    out = []
    rng = np.random.default_rng(9)
    for (b, c, t, w) in grass_curves()[:-1]:
        off = np.array([0.0026, -0.0004]) * (0.7 + 0.6 * rng.random())
        tip = t + np.array([-0.0015, -0.0035 * rng.random()])
        out.append(_bezier(b + off, c + off * 1.2, tip + off, 40))
    return out
