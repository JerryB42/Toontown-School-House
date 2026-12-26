"""Owl toon head geometry. Pure python: every part is a list of
(name, verts, faces, uvs per vertex, material). +Y is the face, Z is up,
the origin is the neck joint, same as the other species."""
import math

S = math.sin; C = math.cos; R = math.radians

# z, half width, front depth, back depth
ROWS = {
    'short': [(-0.420, 0.30, 0.12, -0.34), (-0.290, 0.555, 0.345, -0.50), (-0.060, 0.735, 0.50, -0.63),
              (0.220, 0.785, 0.555, -0.68), (0.500, 0.730, 0.525, -0.625), (0.715, 0.570, 0.375, -0.455),
              (0.825, 0.330, 0.150, -0.235)],
    'long':  [(-0.420, 0.30, 0.12, -0.34), (-0.290, 0.555, 0.345, -0.50), (-0.060, 0.735, 0.50, -0.63),
              (0.220, 0.785, 0.555, -0.69), (0.590, 0.730, 0.525, -0.655), (0.930, 0.590, 0.375, -0.515),
              (1.115, 0.350, 0.150, -0.285)],
}
TOP = {'short': 0.850, 'long': 1.155}
# per level of detail: head columns, head rows used, eye columns, beak columns, beak profile steps, tuft sides
LODS = {
    '1000': dict(ang=[0, 26, 60, 98, 138, 180], rows=[0, 1, 2, 3, 4, 5, 6], eye=[-1, -0.64, 0, 0.64, 1],
                 us=[-1, -0.80, -0.52, -0.24, 0, 0.24, 0.52, 0.80, 1], ts=[0, 0.36, 0.70, 1], k=5, secs=(0, 1, 2)),
    '500': dict(ang=[0, 30, 60, 115, 180], rows=[0, 1, 3, 4, 5, 6], eye=[-1, 0, 1],
                us=[-1, -0.60, -0.24, 0, 0.24, 0.60, 1], ts=[0, 0.5, 1], k=4, secs=(0, 1)),
    '250': dict(ang=[0, 60, 120, 180], rows=[0, 1, 3, 5, 6], eye=[-1, 0, 1],
                us=[-1, -0.45, 0, 0.45, 1], ts=[0, 0.5, 1], k=3, secs=(0, 1)),
}
L = LODS['1000']
EYE = (0.505, -0.045, 0.745)          # half width, bottom, top of the eye decal


def ring_point(row, a):
    z, w, f, b = row
    c = C(R(a)); s = S(R(a))
    x = w * math.copysign(abs(s) ** 0.92, s)
    y = f * abs(c) ** 0.72 if c >= 0 else b * abs(c) ** 0.9
    return (x, y, z)


def head_uv(p, a):
    return (0.02 + 0.96 * abs(a) / 180.0, 0.02 + 0.96 * (p[2] + 0.45) / 1.65)


class Part:
    def __init__(self, name, mat, parent=None):
        self.name = name; self.mat = mat; self.parent = parent
        self.v = []; self.uv = []; self.f = []; self.ang = []

    def add(self, p, uv):
        self.v.append(tuple(p)); self.uv.append(uv); return len(self.v) - 1

    def grid(self, rows, flip=False):
        """rows: list of lists of vertex ids; quads with mirrored diagonals"""
        for r in range(len(rows) - 1):
            for c in range(len(rows[r]) - 1):
                q = [rows[r][c], rows[r][c + 1], rows[r + 1][c + 1], rows[r + 1][c]]
                self.f.append(list(reversed(q)) if flip else q)


def make_head(kind):
    rows = [ROWS[kind][i] for i in L['rows']]
    ANGLES = L['ang'] + [-a for a in reversed(L['ang'][1:-1])]
    n = len(ANGLES); top = L['rows'].index(5)
    front = Part('head-front-' + kind, 'head')
    head = Part('head-' + kind, 'head')
    # front panel: angles -60..60, rows 1..5
    cols = sorted(a for a in ANGLES if abs(a) <= 60)
    ids = []
    for r in range(1, top + 1):
        line = []
        for a in cols:
            p = ring_point(rows[r], a); line.append(front.add(p, head_uv(p, a))); front.ang.append(a)
        ids.append(line)
    front.grid(ids)
    # everything else
    ids = []
    for r in range(len(rows)):
        line = []
        for a in ANGLES:
            p = ring_point(rows[r], a); line.append(head.add(p, head_uv(p, a)))
        ids.append(line)
    for r in range(len(rows) - 1):
        for c in range(n):
            a0 = ANGLES[c]; a1 = ANGLES[(c + 1) % n]
            if 1 <= r < top and abs(a0) <= 60 and abs(a1) <= 60:
                continue
            head.f.append([ids[r][c], ids[r][(c + 1) % n], ids[r + 1][(c + 1) % n], ids[r + 1][c]])
    pt = (0, -0.03, TOP[kind]); t = head.add(pt, (0.3, head_uv(pt, 0)[1]))
    pb = (0, -0.10, -0.445); b = head.add(pb, (0.5, 0.02))
    for c in range(n):
        head.f.append([ids[-1][c], ids[-1][(c + 1) % n], t])
        head.f.append([ids[0][(c + 1) % n], ids[0][c], b])
    used = sorted({i for f in head.f for i in f}); m = {o: k for k, o in enumerate(used)}
    head.v = [head.v[i] for i in used]; head.uv = [head.uv[i] for i in used]
    head.f = [[m[i] for i in f] for f in head.f]
    return front, head


def tris(part):
    out = []
    for f in part.f:
        if len(f) == 3: out.append(tuple(f)); continue
        cx = sum(part.v[i][0] for i in f)
        out += [(f[0], f[1], f[2]), (f[0], f[2], f[3])] if cx >= 0 else [(f[0], f[1], f[3]), (f[1], f[2], f[3])]
    return out


def snap(part, x, z):
    """nearest (x, y) on the face panel at this height"""
    for _ in range(60):
        y = _surf(part, x, z)
        if y is not None: return x, y
        x *= 0.985
    raise ValueError((x, z))


def surf_y(part, x, z): return snap(part, x, z)[1]


def _surf(part, x, z):
    best = None
    for t in tris(part):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (part.v[i] for i in t)
        d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        if abs(d) < 1e-9: continue
        l1 = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d
        l2 = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d
        l3 = 1 - l1 - l2
        if min(l1, l2, l3) > -1e-3:
            y = l1 * ay + l2 * by + l3 * cy
            if best is None or y > best: best = y
    return best


# outline of the pale face disc, right half, notch at the top and chin at the bottom
DISC = [(0, 0.415), (0.105, 0.545), (0.255, 0.622), (0.425, 0.603), (0.560, 0.500), (0.632, 0.330),
        (0.636, 0.150), (0.582, -0.030), (0.465, -0.160), (0.290, -0.232), (0, -0.252)]


def cut_disc(kind, front):
    """splits the face panel along the disc outline, both pieces stay in head-front"""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    n = len(L['ang'])
    line = DISC if n == 6 else (DISC[:1] + DISC[2:-1:2] + DISC[-1:] if n == 5 else [DISC[0], DISC[2], DISC[4], DISC[7], DISC[10]])
    # panel outline, right half, bottom to top, exactly the vertices the back of the head uses
    pts = sorted({(round(p[0], 6), round(p[2], 6)) for p in front.v if p[0] > -1e-6}, key=lambda p: (p[1], p[0]))
    zs = sorted({p[1] for p in pts})
    side = [max(p for p in pts if p[1] == z) for z in zs]
    low = [p for p in pts if p[1] == zs[0]][:-1]; high = [p for p in pts if p[1] == zs[-1]][:-1][::-1]
    loop = low + side + high
    V = [Vector(p) for p in loop]; E = [(i, i + 1) for i in range(len(loop) - 1)]
    k = len(V); V += [Vector(p) for p in line]; E += [(k + i, k + i + 1) for i in range(len(line) - 1)]
    # centre line
    top0, bot0, t, b = len(loop) - 1, 0, k, k + len(line) - 1
    inner = [p for p in pts if p[0] == 0 and line[-1][1] + 0.05 < p[1] < line[0][1] - 0.05]
    mid = [b] + list(range(len(V), len(V) + len(inner))) + [t]
    V += [Vector(p) for p in inner]
    E += [(bot0, b), (t, top0)] + list(zip(mid, mid[1:]))
    # keep the inner grid lines as edges, so the surface stays exactly the one the eyes were fitted to
    cols = {}
    for p, a in zip(front.v, front.ang):
        if a >= 0: cols.setdefault(a, {})[round(p[2], 6)] = (round(p[0], 6), round(p[2], 6))
    keep = {p: i for i, p in enumerate(loop + list(line) + inner)}
    angs = sorted(cols)
    def vid(p):
        if p not in keep: keep[p] = len(V); V.append(Vector(p))
        return keep[p]
    for a in angs[1:-1]:
        for z0, z1 in zip(zs, zs[1:]): E.append((vid(cols[a][z0]), vid(cols[a][z1])))
    for z in zs[1:-1]:
        for a0, a1 in zip(angs, angs[1:]): E.append((vid(cols[a0][z]), vid(cols[a1][z])))
    verts, _, faces, *_ = delaunay_2d_cdt(V, E, [], 1, 1e-6)
    old = {(round(p[0], 6), round(p[2], 6)): p for p in front.v}
    pos = []
    for v in verts:
        key = min(old, key=lambda q: (q[0] - v.x) ** 2 + (q[1] - v.y) ** 2)
        if (key[0] - v.x) ** 2 + (key[1] - v.y) ** 2 < 1e-9: pos.append(old[key])
        else: pos.append((v.x, surf_y(front, v.x, v.y), v.y))
    fr = Part(front.name, 'head'); dc = Part(front.name, 'disc')
    ids = {}

    def inside(x, z):
        c = False; poly = line
        for (x1, z1), (x2, z2) in zip(poly, poly[1:] + poly[:1]):
            if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1: c = not c
        return c
    for sx in (1, -1):
        for f in faces:
            p = [pos[i] for i in f]
            cx = sum(q[0] for q in p) / 3; cz = sum(q[2] for q in p) / 3
            isd = inside(cx, cz); tgt = dc if isd else fr; out = []
            area = (p[1][0] - p[0][0]) * (p[2][2] - p[0][2]) - (p[2][0] - p[0][0]) * (p[1][2] - p[0][2])
            if abs(area) < 1e-7: continue
            for q in p:
                key = (isd, round(sx * q[0], 5), round(q[2], 5))
                if key not in ids:
                    P = (sx * q[0], q[1], q[2])
                    ids[key] = tgt.add(P, disc_uv(P[0], P[2]) if isd else head_uv(P, panel_angle(kind, P)))
                out.append(ids[key])
            # final winding is reversed in build_all, so store clockwise seen from the front
            tgt.f.append(out if (area > 0) == (sx > 0) else out[::-1])
    return fr, dc


def panel_angle(kind, p):
    """angle on the head for a point of the face panel (inverse of ring_point)"""
    rows = ROWS[kind]
    for r0, r1 in zip(rows, rows[1:]):
        if r0[0] <= p[2] + 1e-6 and p[2] <= r1[0] + 1e-6:
            t = (p[2] - r0[0]) / (r1[0] - r0[0]); w = r0[1] + (r1[1] - r0[1]) * t
            return math.degrees(math.asin(min(1, abs(p[0]) / w) ** (1 / 0.92)))
    return 60


def disc_uv(x, z):
    return (min(abs(x) / 0.75, 1), (z + 0.32) / 1.28)


def make_eyes(kind, front):
    hw, z0, z1 = EYE
    e = Part('eyes-' + kind, 'eyes')
    xs = [hw * f for f in L['eye']]
    zs = [z0, 0.22, ROWS[kind][4][0] if kind == 'short' else 0.5, z1]
    ids = []
    for z in zs:
        line = []
        zz = min(z, ROWS[kind][5][0] - 1e-4)
        rr = [r for r in ROWS[kind] if r[0] >= zz][0], [r for r in ROWS[kind] if r[0] < zz][-1]
        kx = [ring_point(r, L['ang'][1])[0] for r in rr]; f = (zz - rr[1][0]) / (rr[0][0] - rr[1][0])
        kx = min(kx[1] + (kx[0] - kx[1]) * f, 0.42)
        for x in ([-hw, -kx, 0, kx, hw] if len(xs) == 5 else xs):
            xx, y = snap(front, x, zz)
            line.append(e.add((xx, y + 0.006, zz), (0.5 - xx / hw * 0.5, (zz - z0) / (z1 - z0))))
        ids.append(line)
    e.grid(ids)
    # the eye decal has fewer vertices than the face, so lift it until no face vertex pokes through
    top = zs[-1] if zs[-1] < ROWS[kind][5][0] else ROWS[kind][5][0] - 1e-3
    for _ in range(12):
        for i in range(25):
            for j in range(17):
                z = z0 + (top - z0) * j / 16.0; x = -hw + 2 * hw * i / 24.0
                ye = _surf(e, x, z); yf = _surf(front, x, z)
                if ye is None or yf is None or ye >= yf + 0.004: continue
                near = sorted(range(len(e.v)), key=lambda q: (e.v[q][0] - x) ** 2 + (e.v[q][2] - z) ** 2)[:3]
                for q in near: e.v[q] = (e.v[q][0], e.v[q][1] + (yf + 0.004 - ye) * 0.6, e.v[q][2])
    for q, p in enumerate(e.v):     # keep both halves identical
        m = min(range(len(e.v)), key=lambda k: (e.v[k][0] + p[0]) ** 2 + (e.v[k][2] - p[2]) ** 2)
        y = max(p[1], e.v[m][1]); e.v[q] = (p[0], y, p[2]); e.v[m] = (e.v[m][0], y, e.v[m][2])
    print(kind, 'eye lift', max(p[1] - surf_y(front, *p[::2]) for p in e.v))
    out = [e]
    # pupils: same placement inside the eye white as the mouse/cat
    for side, sx in (('L', -1), ('R', 1)):
        p = Part('joint_pupil%s_%s' % (side, kind), 'pupils')
        q = []
        for x, z, u, v in ((0.060, 0.115, 0, 0), (0.365, 0.115, 1, 0), (0.365, 0.445, 1, 1), (0.060, 0.445, 0, 1)):
            y = surf_y(e, x, 0.27) + 0.020
            q.append(p.add((sx * x, y, z), (u, v)))
        p.f = [q if sx > 0 else q[::-1]]
        out.append(p)
    return out


def make_ears(kind):
    """horn tufts: a big swept feather tuft with a smaller one behind it"""
    e = Part('ears-' + kind, 'ears')
    dz = 0.0 if kind == 'short' else 0.27
    pinch = 0.0 if kind == 'short' else 0.02
    for sx in (-1, 1):
        for tuft in (0, 1):
            if tuft == 0:
                secs = [((0.400, 0.120, 0.560), 0.245, 0.170, 0), ((0.570, 0.040, 0.790), 0.195, 0.125, 0.42),
                        ((0.720, -0.045, 0.975), 0.125, 0.075, 0.75)]
                tip = (0.855, -0.130, 1.120)
            else:
                secs = [((0.510, -0.085, 0.520), 0.160, 0.130, 0), ((0.720, -0.140, 0.700), 0.110, 0.075, 0.5)]
                tip = (0.905, -0.220, 0.800)
            rings = []
            k = L['k']; secs = [secs[i] for i in L['secs'] if i < len(secs)]
            for (cx, cy, cz), wide, deep, v in secs:
                # section plane is perpendicular to the sweep, roughly up and out
                ux, uz = 0.76, -0.65
                ring = []
                for j in range(k + 1):
                    a = R(90 + 360.0 * j / k)
                    o = C(a) * wide; f = S(a) * deep
                    p = (sx * (cx - pinch + ux * o), cy + f, cz + dz + uz * o)
                    ring.append(e.add(p, (j / float(k), 0.03 + v * 0.94)))
                rings.append(ring)
            t = e.add((sx * (tip[0] - pinch), tip[1], tip[2] + dz), (0.5, 0.97))
            for a, b in zip(rings, rings[1:]):
                for j in range(k):
                    q = [a[j], a[j + 1], b[j + 1], b[j]]
                    e.f.append(q if sx < 0 else q[::-1])
            for j in range(k):
                q = [rings[-1][j], rings[-1][j + 1], t]
                e.f.append(q if sx < 0 else q[::-1])
    return e


# corner half width, corner z, lip z at the middle of each side, tip z, gap, jaw drop
EXPR = {
    #            w      zc     zlip   ztip   gap    drop   ytip
    'neutral':  (0.345, -0.115, -0.175, -0.300, 0.012, 0.115, 0.0),
    'smile':    (0.430, -0.020, -0.120, -0.205, 0.235, 0.120, 0.0),
    'laugh':    (0.385, -0.045, -0.115, -0.205, 0.200, 0.115, 0.0),
    'angry':    (0.375, -0.195, -0.150, -0.270, 0.060, 0.100, 0.0),
    'sad':      (0.335, -0.275, -0.150, -0.220, 0.055, 0.090, -0.01),
    'surprise': (0.195, -0.185, -0.060, -0.085, 0.235, 0.085, -0.04),
}


def lerp(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))


def make_muzzle(kind, expr, front):
    w, zc, zlip, ztip, gap, drop, dy = EXPR[expr]
    long_ = kind == 'long'
    if long_:
        w *= 1.16
    reach = (1.130 if long_ else 0.865) + dy
    zb = 0.150 if long_ else 0.135
    if long_: ztip -= 0.03
    m = Part('muzzle-%s-%s' % (kind, expr), 'muzzle_' + expr)
    ts = L['ts']; VR = [0.98 - 0.42 * t for t in ts] + [0.36, 0.20, 0.03]
    rows = [[] for _ in VR]
    for u in L['us']:
        au = abs(u); c = C(R(90 * au)); s = S(R(90 * au)) * (1 if u >= 0 else -1)
        x = w * s
        ycorner = surf_y(front, w, max(zc, -0.27)) + 0.005
        zbase = zc + (zb - zc) * c ** 1.15
        base = (x * 0.98, (surf_y(front, x * 0.98, zbase) or ycorner) - 0.012, zbase)
        # lip: corners -> side lip -> hooked tip in the middle
        zl = zc + (zlip - zc) * min(1, c * 1.35)
        hook = max(0, 1 - au / 0.30)
        zl += (ztip - zlip) * hook
        yl = ycorner + (reach - ycorner) * c ** 0.80
        lip = (x, yl, zl)
        ctl = (x * 1.02, yl + 0.055 * c, zbase - 0.01)
        def bez(t):
            return tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * d for a, b, d in zip(base, ctl, lip))
        pts = [base] + [bez(t) for t in ts[1:-1]] + [lip]
        # lower beak sits a little inside the upper one
        zlow = zc + (zlip - zc) * min(1, c * 1.35) - gap * c ** (0.4 if expr == 'angry' else 0.75) - 0.004
        inset = 0.075 if gap < 0.1 else 0.045
        ylow = ycorner + (reach - inset - ycorner) * c ** 0.80 - gap * 0.28 * c
        low = (x * (0.97 if au < 1 else 1), ylow, zlow)
        zjaw = zlow - drop * c ** 0.8
        jaw = (x * 0.93, ylow - (0.075 if not long_ else 0.12) * c, zlow - drop * 0.72 * c ** 0.8)
        # the underside always runs back into the head, also when the jaw hangs below it
        zchin = max(zjaw - 0.030 * c, -0.280)
        chin = (x * 0.84, min(surf_y(front, x * 0.84, zchin) - 0.05, ylow - 0.1 * c - 0.02), zchin)
        pts += [low, jaw, chin]
        for r, p in enumerate(pts):
            rows[r].append(m.add(p, (0.02 + 0.96 * au, VR[r])))
    m.grid(rows, flip=True)
    return m


def make_lashes(kind, front, closed):
    name = ('closed-' if closed else 'open-') + kind
    l = Part(name, 'lashes')
    if closed:   # follows the lid line of eyesClosed, pointing down and out
        pin = [(0.230, 0.288), (0.300, 0.270), (0.360, 0.242), (0.402, 0.215)]
        pout = [(0.270, 0.175), (0.372, 0.140), (0.468, 0.128), (0.535, 0.140)]
    else:        # follows the upper lid of the eyes texture, pointing up and out
        pin = [(0.275, 0.486), (0.350, 0.458), (0.408, 0.392), (0.440, 0.300)]
        pout = [(0.335, 0.606), (0.455, 0.575), (0.550, 0.480), (0.585, 0.352)]
    for sx in (-1, 1):
        a = []; b = []
        for i, (p, q) in enumerate(zip(pin, pout)):
            y = surf_y(front, min(p[0], 0.6), p[1]) + 0.012
            a.append(l.add((sx * p[0], y, p[1]), (i / 3.0, 0.02)))
            b.append(l.add((sx * q[0], y + 0.085, q[1]), (i / 3.0, 0.98)))
        l.grid([a, b], flip=sx < 0)
    return l


def build_all(lod='1000'):
    global L
    L = LODS[lod]
    heads = []; lashes = []
    for kind in ('short', 'long'):
        front, head = make_head(kind)
        front, disc = cut_disc(kind, front)
        whole = Part('whole', 'head'); whole.v = front.v + disc.v; whole.f = front.f + [[i + len(front.v) for i in f] for f in disc.f]
        for e in ('neutral', 'surprise', 'sad', 'smile', 'angry', 'laugh')[:1 if lod == '250' else 6]:
            heads.append(make_muzzle(kind, e, whole))
        heads += [front, disc, head, make_ears(kind)] + make_eyes(kind, whole)
        lashes += [make_lashes(kind, whole, True), make_lashes(kind, whole, False)]
    for p in heads + lashes:
        p.f = [f[::-1] for f in p.f]
    return heads, lashes
