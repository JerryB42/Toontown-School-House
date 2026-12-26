"""Low-poly modelling + object-space texture painting (numpy + Pillow, run with C:/Python314).

A Part is verts + faces + a hand-placed UV island (in 128-pixel atlas units, y down) + a
paint function. The painter hands each paint function the 3D position, smooth normal and
atlas pixel of every texel, so shading is painted the way the original textures were:
soft gradients, dark creases and highlights baked in the picture, no lights in the engine.
"""
import json
import math
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SS = 6


def vec(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


class Part:
    def __init__(self, name, V, F, UV, paint=None, smooth=True):
        self.name, self.V, self.F, self.UV = name, [vec(*v) for v in V], [tuple(f) for f in F], [list(map(tuple, u)) for u in UV]
        self.paint, self.smooth = paint, smooth
        self.W = None

    def mirrored(self, name=None):
        p = Part(name or self.name + '_R', [v * vec(-1, 1, 1) for v in self.V],
                 [tuple(reversed(f)) for f in self.F], [list(reversed(u)) for u in self.UV], None, self.smooth)
        p.W = self.W
        return p

    def xform(self, fn):
        self.V = [vec(*fn(v)) for v in self.V]
        return self


def frame(axis, ref):
    A = unit(axis)
    X = np.asarray(ref, float)
    X = unit(X - A * X.dot(A))
    return X, np.cross(A, X), A


def lathe(name, profile, n, rect, paint, origin=(0, 0, 0), axis=(0, 0, 1), ref=(0, -1, 0), mirror=True,
          cap0=None, cap1=None, squash=(1, 1), phase=0.0, smooth=True, radial=None):
    """profile = [(radius, height)...]; rect = island px (x0,y0,x1,y1); last profile row sits at y0.
    cap0/cap1 = px disc (cx, cy, r) for closing the ends with a flat fan."""
    if n % 2:
        mirror = False                              # an odd ring has a side lying across the fold: it would get no texels
    O = vec(*origin)
    X, Y, A = frame(axis, ref)
    V, F, UV, idx = [], [], [], []
    L = [0]
    for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
        L.append(L[-1] + math.hypot(r1 - r0, h1 - h0))
    x0, y0, x1, y1 = rect

    def ang(i):
        return 2 * math.pi * (i + phase) / n

    for r, h in profile:
        if r < 1e-6:
            V.append(O + A * h)
            idx.append([len(V) - 1] * n)
        else:
            row = []
            for i in range(n):
                k = radial(i, h) if radial else 1
                V.append(O + A * h + r * k * (math.cos(ang(i)) * squash[0] * X + math.sin(ang(i)) * squash[1] * Y))
                row.append(len(V) - 1)
            idx.append(row)

    def uv(i, j):
        f = i / n
        if mirror:
            f = 1 - abs(2 * f - 1)
        return (x0 + (x1 - x0) * f, y1 + (y0 - y1) * L[j] / L[-1])

    for j in range(len(profile) - 1):
        for i in range(n):
            a, b = idx[j][i], idx[j][(i + 1) % n]
            c, d = idx[j + 1][(i + 1) % n], idx[j + 1][i]
            if a == b:
                F.append((a, c, d)); UV.append([uv(i + .5, j), uv(i + 1, j + 1), uv(i, j + 1)])
            elif c == d:
                F.append((a, b, c)); UV.append([uv(i, j), uv(i + 1, j), uv(i + .5, j + 1)])
            else:
                F.append((a, b, c, d)); UV.append([uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)])
    for cap, j, flip in ((cap0, 0, True), (cap1, len(profile) - 1, False)):
        if cap:
            cx, cy, cr = cap
            f = idx[j]
            sg = 1 if flip else -1
            u = [(cx + sg * cr * math.sin(ang(i)), cy - cr * math.cos(ang(i))) for i in range(n)]
            F.append(tuple(reversed(f)) if flip else tuple(f))
            UV.append(list(reversed(u)) if flip else u)
    return Part(name, V, F, UV, paint, smooth)


def grid(name, rows, rect, paint, close=False, us=None, vs=None, smooth=True):
    """rows[j][i] = point. Outward normal = (i direction) x (j direction)."""
    x0, y0, x1, y1 = rect
    m, n = len(rows), len(rows[0])
    us = us or [i / (n - 1) for i in range(n)]
    vs = vs or [j / (m - 1) for j in range(m)]
    V = [p for r in rows for p in r]
    F, UV = [], []
    uv = lambda i, j: (x0 + (x1 - x0) * us[i], y1 + (y0 - y1) * vs[j])
    for j in range(m - 1):
        for i in range(n - 1):
            F.append((j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i))
            UV.append([uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)])
    return Part(name, V, F, UV, paint, smooth)


def slab(name, outline, d0, d1, rect_front, paint, plane='xz', edge_rect=None, back_rect=None, bevel=0.0, smooth=False):
    """Extrude a 2D outline (counter-clockwise seen from the d0 side) between depths d0 (front) and d1."""
    pts = [vec(*p) for p in outline]
    n = len(pts)
    lo, hi = np.min(pts, 0), np.max(pts, 0)

    def P(p, d):
        return (p[0], d, p[1]) if plane == 'xz' else (d, p[0], p[1])

    V = [P(p, d0) for p in pts] + ([P(p, d1) for p in pts] if d1 is not None else [])

    def uv(p, r):
        f = (p - lo) / (hi - lo)
        return (r[0] + (r[2] - r[0]) * f[0], r[3] + (r[1] - r[3]) * f[1])

    F = [tuple(range(n))]
    UV = [[uv(p, rect_front) for p in pts]]
    if d1 is not None:
        if back_rect:
            F.append(tuple(range(2 * n - 1, n - 1, -1)))
            UV.append([uv(p, back_rect) for p in reversed(pts)])
        er = edge_rect
        for i in range(n):
            k = (i + 1) % n
            F.append((k, i, n + i, n + k))
            f0, f1 = i / n, (i + 1) / n
            UV.append([(er[0] + (er[2] - er[0]) * f1, er[1]), (er[0] + (er[2] - er[0]) * f0, er[1]),
                       (er[0] + (er[2] - er[0]) * f0, er[3]), (er[0] + (er[2] - er[0]) * f1, er[3])])
    return Part(name, V, F, UV, paint, smooth)


def tri_list(part):
    for f, u in zip(part.F, part.UV):
        for k in range(1, len(f) - 1):
            yield (f[0], f[k], f[k + 1]), (u[0], u[k], u[k + 1])


def count_tris(parts):
    return sum(len(f) - 2 for p in parts for f in p.F)


def normals(part):
    key = {}
    acc = {}
    for (a, b, c), _ in tri_list(part):
        n = np.cross(part.V[b] - part.V[a], part.V[c] - part.V[a])
        for i in (a, b, c):
            k = tuple(np.round(part.V[i], 4))
            key[i] = k
            acc[k] = acc.get(k, 0) + n
    return {i: unit(acc[k]) if np.linalg.norm(acc[k]) > 1e-9 else vec(0, 0, 1) for i, k in key.items()}


# ---------------------------------------------------------------- painting

class Tex:
    """What a paint function sees: per-texel arrays."""

    def __init__(self, P, N, px, py):
        self.P, self.N, self.px, self.py = P, N, px, py
        self.x, self.y, self.z = P[:, 0], P[:, 1], P[:, 2]


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(c, col, m):
    m = np.clip(m, 0, 1)[:, None]
    return c * (1 - m) + np.asarray(col) * m


def ramp(t, stops):
    """stops = [(t, '#hex')...] smooth colour ramp"""
    out = np.zeros((len(t), 3))
    ts = [s[0] for s in stops]
    cs = np.array([hexc(s[1]) for s in stops])
    for k in range(3):
        out[:, k] = np.interp(t, ts, cs[:, k])
    return out


def light(t, L=(0.0, -0.45, 0.9)):
    return t.N.dot(unit(L)) * 0.5 + 0.5


def wob(t, s=1.0, seed=0):
    """very soft brush unevenness, value about -1..1, no grain"""
    return (np.sin(t.px * .21 * s + seed) * np.sin(t.py * .17 * s + 1.7 * seed + 1) +
            np.sin(t.px * .11 * s - t.py * .13 * s + 2.3 * seed)) * .5


def ell(t, cx, cy, rx, ry, rot=0.0):
    """signed distance-ish in px, negative inside"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    dx, dy = t.px - cx, t.py - cy
    u, v = dx * c + dy * s, -dx * s + dy * c
    k = np.sqrt((u / rx) ** 2 + (v / ry) ** 2)
    return (k - 1) * min(rx, ry)


def cap(t, ax, ay, bx, by, ra, rb=None):
    rb = ra if rb is None else rb
    dx, dy = bx - ax, by - ay
    h = np.clip(((t.px - ax) * dx + (t.py - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    return np.hypot(t.px - ax - h * dx, t.py - ay - h * dy) - (ra + (rb - ra) * h)


def arc(t, cx, cy, r, a0, a1, w):
    """stroke along a circle arc, angles in degrees, 0 = right, 90 = down (image)"""
    d = 1e9
    N = 14
    pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / N)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / N))) for i in range(N + 1)]
    for i in range(N):
        d = np.minimum(d, cap(t, *pts[i], *pts[i + 1], w))
    return d


def m_(d, soft=.6):
    return 1 - ss(-soft, soft, d)


def blob(t, cx, cy, rx, ry, rot=0):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    dx, dy = t.px - cx, t.py - cy
    u, v = dx * c + dy * s, -dx * s + dy * c
    return np.exp(-((u / rx) ** 2 + (v / ry) ** 2))


def bake(parts, out, size=128, bg='#444444', quality=95):
    S = size * SS // 1
    k = S / 128.0
    img = np.zeros((S, S, 3)) + hexc(bg)
    done = np.zeros((S, S), bool)
    for part in parts:
        if part.paint is None:
            continue
        nm = normals(part)
        ys, xs, Ps, Ns = [], [], [], []
        for (a, b, c), (ua, ub, uc) in tri_list(part):
            A, B, C = (np.array(q) * k for q in (ua, ub, uc))
            lo = np.floor(np.minimum(np.minimum(A, B), C) - 1).astype(int).clip(0, S - 1)
            hi = np.ceil(np.maximum(np.maximum(A, B), C) + 1).astype(int).clip(0, S - 1)
            X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
            X, Y = X.ravel(), Y.ravel()
            den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(den) < 1e-9:
                continue
            fx, fy = X + .5, Y + .5
            w0 = ((B[1] - C[1]) * (fx - C[0]) + (C[0] - B[0]) * (fy - C[1])) / den
            w1 = ((C[1] - A[1]) * (fx - C[0]) + (A[0] - C[0]) * (fy - C[1])) / den
            w2 = 1 - w0 - w1
            ok = (w0 > -.004) & (w1 > -.004) & (w2 > -.004)
            w = np.stack([w0, w1, w2], 1)[ok]
            tri = np.array([part.V[a], part.V[b], part.V[c]])
            if part.smooth:
                nn = np.array([nm[a], nm[b], nm[c]])
                N = w @ nn
            else:
                N = np.repeat(unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))[None], len(w), 0)
            N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            xs.append(X[ok]); ys.append(Y[ok]); Ps.append(w @ tri); Ns.append(N)
        xs, ys = np.concatenate(xs), np.concatenate(ys)
        t = Tex(np.concatenate(Ps), np.concatenate(Ns), (xs + .5) / k, (ys + .5) / k)
        img[ys, xs] = np.clip(part.paint(t), 0, 1)
        done[ys, xs] = True
    for _ in range(int(SS * 3)):
        acc = np.zeros_like(img)
        cnt = np.zeros((S, S))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            d = np.roll(done, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * d[..., None]
            cnt += d
        new = (~done) & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        done |= new
    im = Image.fromarray((img * 255 + .5).astype(np.uint8)).resize((size, size), Image.BOX)
    im.save(out, quality=quality, subsampling=0)
    return im


def save(name, parts, tex):
    data = dict(name=name, texture=tex, parts=[dict(
        name=p.name, V=[[float(c) for c in v] for v in p.V], F=[list(map(int, f)) for f in p.F],
        UV=[[(float(u[0]) / 128, 1 - float(u[1]) / 128) for u in f] for f in p.UV], W=p.W) for p in parts])
    os.makedirs(HERE + '/build', exist_ok=True)
    with open(HERE + '/build/' + name + '.json', 'w') as f:
        json.dump(data, f)
    print(name, 'tris', count_tris(parts), 'verts', sum(len(p.V) for p in parts))
