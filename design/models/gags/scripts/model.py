"""Builds the seven gags as low polygon Blender meshes, saves gags.blend, writes one .egg per gag.
blender --background --factory-startup --python scripts/model.py"""
import bpy, os, json, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
TILES = json.load(open(os.path.join(ROOT, 'maps', 'tiles.json')))
pi, tau = math.pi, math.tau
V = Vector
SHADOW = V((.60, .56, .74))       # painted shadows in the game lean cool, never grey-black
LIGHT = V((-.45, .55, .75)).normalized()


class Part:
    """faces with their own uv and colour per corner"""

    def __init__(s, gag, name):
        s.gag, s.name, s.f = gag, name, []
        s.shade = .55
        s.two = False
        gag.parts.append(s)

    def uv(s, tile, u, v):
        a = TILES[s.gag.name][tile]
        u = min(max(u, 0), 1); v = min(max(v, 0), 1)
        return (a[0] + (a[2] - a[0]) * u, a[1] + (a[3] - a[1]) * v)

    def face(s, pts, uvs, tile, cols=None):
        """uvs are 0..1 inside the tile, v up. pts counter-clockwise seen from outside"""
        s.f.append(([V(p) for p in pts], [s.uv(tile, *q) for q in uvs], [V(c) if c is not None else V((1, 1, 1)) for c in (cols or [None] * len(pts))]))

    def bridge(s, A, B, tile, ua, v0, v1, ca=None, cb=None, flip=False):
        """closed ring A (lower v) to ring B; ua: list of n+1 u values"""
        n = len(A)
        for i in range(n):
            j = (i + 1) % n
            p = [A[i], A[j], B[j], B[i]]
            q = [(ua[i], v0), (ua[i + 1], v0), (ua[i + 1], v1), (ua[i], v1)]
            c = [ca, ca, cb, cb]
            if flip:
                p, q, c = p[::-1], q[::-1], c[::-1]
            s.quad(p, q, tile, c)

    def quad(s, p, q, tile, c=None):
        c = c or [None] * 4
        P = [V(x) for x in p]
        if (P[0] - P[1]).length < 1e-5:
            return s.face(P[1:], q[1:], tile, c[1:])
        if (P[2] - P[3]).length < 1e-5:
            return s.face(P[:3], q[:3], tile, c[:3])
        s.face(P, q, tile, c)

    def cap(s, ring, tile, up=1, col=None, box=(0, 0, 1, 1), axes=(0, 1)):
        """flat cap, planar mapped"""
        xs = [p[axes[0]] for p in ring]; ys = [p[axes[1]] for p in ring]
        w = max(xs) - min(xs) or 1; h = max(ys) - min(ys) or 1
        q = [(box[0] + (box[2] - box[0]) * (p[axes[0]] - min(xs)) / w, box[1] + (box[3] - box[1]) * (p[axes[1]] - min(ys)) / h) for p in ring]
        r = list(ring)
        if up < 0:
            r, q = r[::-1], q[::-1]
        s.face(r, q, tile, [col] * len(r))

    def fan(s, ring, tip, tile, ua, v0, v1, ca=None, cb=None, flip=False):
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            p = [ring[i], ring[j], tip]
            q = [(ua[i], v0), (ua[i + 1], v0), ((ua[i] + ua[i + 1]) / 2, v1)]
            c = [ca, ca, cb]
            if flip:
                p, q, c = p[::-1], q[::-1], c[::-1]
            s.face(p, q, tile, c)

    def lathe(s, prof, n, tile=None, ua=None, M=None, rot=0, sx=1, sy=1):
        """prof: list of (r, z, v[, tile][, col]) going up the OUTSIDE; faces wind outward"""
        ua = ua or [i / n for i in range(n + 1)]
        M = M or Matrix()
        rings = []
        for p in prof:
            off = p[5] if len(p) > 5 else (0, 0)
            rings.append([M @ V((p[0] * sx * math.cos(rot + i * tau / n) + off[0], p[0] * sy * math.sin(rot + i * tau / n) + off[1], p[1])) for i in range(n)])
        for k in range(len(prof) - 1):
            a, b = prof[k], prof[k + 1]
            t = (a[3] if len(a) > 3 and a[3] else tile)
            if t == '-':
                continue
            va = a[2][1] if isinstance(a[2], tuple) else a[2]
            vb = b[2][0] if isinstance(b[2], tuple) else b[2]
            ca = a[4] if len(a) > 4 else None
            cb = b[4] if len(b) > 4 else None
            s.bridge(rings[k], rings[k + 1], t, ua, va, vb, ca, cb)
        return rings

    def tube(s, path, rad, n, tile, up=(0, 0, 1), caps=True, v=None, ua=None, captile=None, squash=1.0, phase=0):
        """sweep an n-gon along a path; v runs along the path"""
        P = [V(p) for p in path]
        R = rad if isinstance(rad, (list, tuple)) else [rad] * len(P)
        ua = ua or [i / n for i in range(n + 1)]
        rings, side = [], None
        for k, p in enumerate(P):
            d = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
            if side is None:
                side = d.cross(V(up))
                if side.length < 1e-3:
                    side = d.cross(V((1, 0, 0)))
            side = (side - d * side.dot(d)).normalized()
            u2 = side.cross(d).normalized()
            rings.append([p + side * (R[k] * math.cos(phase + i * tau / n)) + u2 * (R[k] * squash * math.sin(phase + i * tau / n)) for i in range(n)])
        L = len(P) - 1
        for k in range(L):
            v0, v1 = (v[k], v[k + 1]) if v else (k / L, (k + 1) / L)
            s.bridge(rings[k], rings[k + 1], tile, ua, v0, v1, flip=True)
        if caps:
            c = captile or tile
            m = [(.5 + .5 * math.cos(i * tau / n), .5 + .5 * math.sin(i * tau / n)) for i in range(n)]
            if R[0] > .001: s.face(rings[0], m, c)
            if R[-1] > .001: s.face(rings[-1][::-1], m[::-1], c)
        return rings

    def box(s, c, d, tiles, taper=(1, 1), M=None, cols=None):
        """box; tiles: dict front(+y) back left(-x) right top bottom -> tile name or None"""
        M = M or Matrix()
        x, y, z = d[0] / 2, d[1] / 2, d[2] / 2
        tx, ty = taper
        c = V(c)
        b = [V((-x, -y, -z)), V((x, -y, -z)), V((x, y, -z)), V((-x, y, -z))]
        t = [V((-x * tx, -y * ty, z)), V((x * tx, -y * ty, z)), V((x * tx, y * ty, z)), V((-x * tx, y * ty, z))]
        b = [M @ (p + c) for p in b]; t = [M @ (p + c) for p in t]
        q = [(0, 0), (1, 0), (1, 1), (0, 1)]
        F = {'back': [b[0], b[1], t[1], t[0]], 'right': [b[1], b[2], t[2], t[1]], 'front': [b[2], b[3], t[3], t[2]],
             'left': [b[3], b[0], t[0], t[3]], 'top': [t[0], t[1], t[2], t[3]], 'bottom': [b[3], b[2], b[1], b[0]]}
        for k, p in F.items():
            tl = tiles.get(k, tiles.get('all'))
            if tl:
                s.face(p, q, tl)

    def plate(s, outline, th, M, tile, side=None, uvbox=None, bulge=0):
        """extruded flat shape in local xz, thickness along local y (fins, gears, combs)"""
        side = side or tile
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
        if (area > 0) != (M.determinant() > 0):
            outline = outline[::-1]
        xs = [p[0] for p in outline]; zs = [p[1] for p in outline]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
        U = [((p[0] - x0) / (x1 - x0), (p[1] - z0) / (z1 - z0)) for p in outline]
        F = [M @ V((p[0], -th / 2, p[1])) for p in outline]
        B = [M @ V((p[0], th / 2, p[1])) for p in outline]
        s.poly(F, U, tile)
        s.poly(B[::-1], U[::-1], tile)
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            if side == tile:
                q = [U[j], U[i], U[i], U[j]]
            else:
                q = [(1, 0), (0, 0), (0, 1), (1, 1)]
            s.face([F[j], F[i], B[i], B[j]], q, side)

    def poly(s, pts, uvs, tile):
        s.face(pts, uvs, tile)


class Gag:
    def __init__(s, name):
        s.name, s.parts, s.locs = name, [], []

    def part(s, name, shade=.55, two=False):
        p = Part(s, name)
        p.shade, p.two = shade, two
        return p


GAGS = []


def gag(fn):
    GAGS.append(fn)
    return fn


def rx(a): return Matrix.Rotation(math.radians(a), 4, 'X')
def ry(a): return Matrix.Rotation(math.radians(a), 4, 'Y')
def rz(a): return Matrix.Rotation(math.radians(a), 4, 'Z')
def tr(x, y, z): return Matrix.Translation((x, y, z))


# ---------------------------------------------------------------- 1
@gag
def canned_laughter():
    """front is +Y. origin: middle of the can, where the glove closes"""
    g = Gag('canned_laughter')
    M = tr(0, 0, -.46)
    c = g.part('can', .45)
    n = 8
    r0 = math.radians(22.5)
    # label design 1 (u=.25) faces +Y, design 2 the back
    ua = [((i / n) * 1.0) for i in range(n + 1)]
    rot = pi / 2 - .25 * tau
    D = (.62, .58, .7)
    c.lathe([(.36, .04, 0, 'tin', D), (.45, 0, .1, 'tin'), (.45, .075, (.9, 0), 'tin'), (.405, .09, 0, 'label'), (.415, .46, .5, 'label'), (.405, .84, (1, 0), 'tin'),
             (.45, .86, .1, 'tin'), (.45, .93, .9, 'tin'), (.37, .93, .3, 'tin'), (.36, .72, 0, 'tin', (.35, .3, .45))], n, ua=ua, M=M, rot=rot)
    ring = [M @ V((.36 * math.cos(rot + i * tau / n), .36 * math.sin(rot + i * tau / n), .04)) for i in range(n)]
    c.cap(ring, 'lid', -1)
    ring = [M @ V((.36 * math.cos(rot + i * tau / n), .36 * math.sin(rot + i * tau / n), .72)) for i in range(n)]
    c.cap(ring, 'lid', 1, col=(.32, .28, .42))
    # peeled lid, curled up behind
    L = g.part('lid', .4, True)
    pts = []
    H = M @ tr(0, -.43, .93)
    def lid(x, t):       # t 0..1 up the lid, curls away
        a = math.radians(100 + 34 * t)
        return H @ V((x, .84 * t * math.cos(a) - .02, .84 * t * math.sin(a)))
    rows = [(-.17, .17, 0), (-.40, .40, .27), (-.42, .42, .62), (-.2, .2, 1)]
    for k in range(3):
        a, b = rows[k], rows[k + 1]
        P = [lid(a[0], a[2]), lid(a[1], a[2]), lid(b[1], b[2]), lid(b[0], b[2])]
        L.face(P, [(.5 + a[0] / .84, a[2]), (.5 + a[1] / .84, a[2]), (.5 + b[1] / .84, b[2]), (.5 + b[0] / .84, b[2])], 'lid')
    # spring snake body
    s = g.part('spring', .4)
    path = [(.0, .02, .72), (.05, .02, .90), (.07, -.01, 1.08), (.03, -.05, 1.26), (-.03, -.07, 1.44), (-.05, -.08, 1.60)]
    m = 6
    rings = []
    for k, p in enumerate(path):
        rings.append((p, .185))
        if k < len(path) - 1:
            q = [(p[i] + path[k + 1][i]) / 2 for i in range(3)]
            rings.append((q, .30))
    R = [[M @ V((p[0] + r * math.cos(i * tau / m), p[1] + r * math.sin(i * tau / m), p[2])) for i in range(m)] for p, r in rings]
    um = [i / m for i in range(m + 1)]
    for k in range(len(R) - 1):
        t = 'spring' if (k // 2) % 2 == 0 else 'spring2'
        v0, v1 = (0, .5) if k % 2 == 0 else (.5, 1)
        s.bridge(R[k], R[k + 1], t, um, v0, v1)
    # laughing mouth
    H = M @ tr(-.05, 0, 1.98) @ ry(-9) @ rx(8)
    mo = g.part('mouth', .35)
    W, T, B = .60, .27, -.46
    out = [(-W, T + .06), (-W * .5, T - .0), (0, T - .03), (W * .5, T - .0), (W, T + .06), (W * 1.0, -.03), (W * .76, -.29), (W * .33, B), (-W * .33, B), (-W * .76, -.29), (-W * 1.0, -.03)]
    N = len(out)
    cen = V((0, 0, -.06))
    def rg(k, y, dz=0):
        return [H @ (cen + (V((x, 0, z)) - cen) * k + V((0, y, dz))) for x, z in out]
    def off(d, y):       # keep the lip roll an even width
        r = []
        for i in range(N):
            p0, p, p1 = V((*out[i - 1], 0)), V((*out[i], 0)), V((*out[(i + 1) % N], 0))
            e = ((p1 - p).normalized() + (p - p0).normalized()).normalized()
            nn = V((e.y, -e.x, 0))
            if nn.dot(p - V((0, -.06, 0))) < 0: nn = -nn
            q = p + nn * d
            r.append(H @ V((q.x, y, q.y)))
        return r
    ul = [abs(((2 * i / N) % 2) - 1) for i in range(N + 1)]
    a, b, c2, d = off(.02, -.12), off(.15, .06), off(.05, .22), off(-.045, .10)
    mo.bridge(a, b, 'lip', ul, 0, .42, (.8, .76, .85), None, flip=False)
    mo.bridge(b, c2, 'lip', ul, .42, .72)
    mo.bridge(c2, d, 'lip', ul, .72, 1)
    xs = [p[0] for p in out]
    pts = [(x, z) for x, z in out]
    mo.face(d, [(.5 - x / (2 * W) * .98, (z - B) / (T + .06 - B)) for x, z in pts], 'mouth')
    # plump rounded back of the mouth
    def dome(k, y): return [H @ (cen + (V((x, 0, z)) - cen) * k + V((0, y, 0))) for x, z in out]
    b1, b2 = dome(.90, -.27), dome(.52, -.40)
    mo.bridge(b1, a, 'lip', ul, .26, .12, (.93, .86, .92), (.8, .76, .85))
    mo.bridge(b2, b1, 'lip', ul, .36, .26, (1, .95, .95), (.93, .86, .92))
    mo.face(b2[::-1], [(u, .36) for u in ul[:N]][::-1], 'lip')
    return g


# ---------------------------------------------------------------- 2
@gag
def mop_bucket():
    """origin on the floor under the middle, long side faces +Y (the Toons) and -Y"""
    g = Gag('mop_bucket')
    b = g.part('bucket', .4)
    base = [(.62, -.70), (1, -.34), (1, .34), (.62, .70), (-.62, .70), (-1, .34), (-1, -.34), (-.62, -.70)]   # ccw from above
    def ring(k, z, kx=None, dx=0):
        kx = kx or k
        return [V((x * kx + dx, y * k, z)) for x, y in base]
    lo, up = ring(.80, .30, .80), ring(1.0, 1.26, 1.0)
    # sides: long faces get the sticker, corners and ends the plain panel
    for i in range(8):
        j = (i + 1) % 8
        if i in (3, 7):
            q, t = [(0, 0), (1, 0), (1, 1), (0, 1)], 'side'
        elif i in (1, 5):
            q, t = [(0, 0), (1, 0), (1, 1), (0, 1)], 'end'
        else:
            q, t = [(.08, 0), (.92, 0), (.92, 1), (.08, 1)], 'end'
        k = (.86, .82, .9) if i in (0, 2, 4, 6) else None
        b.face([lo[i], lo[j], up[j], up[i]], q, t, [k] * 4)
    b.cap(lo, 'plain', -1, col=(.5, .4, .45))
    uu = [0, .3, .4, .7, 1, .7, .4, .3, 0]
    r1, r2, r3 = ring(1.075, 1.27, 1.06), ring(1.075, 1.40, 1.06), ring(.93, 1.41, .945)
    b.bridge(up, r1, 'rim', uu, 0, .1, (.6, .5, .55), (.75, .65, .65))
    b.bridge(r1, r2, 'rim', uu, .05, .6)
    b.bridge(r2, r3, 'rim', uu, .7, 1)
    r4 = ring(.9, 1.16, .91)
    b.bridge(r3, r4, 'rim', uu, .5, .1, (.85, .75, .7), (.55, .42, .5))
    w = g.part('water', 0)
    w.cap(r4, 'water', 1)
    # soap suds piled on the rim
    f = g.part('suds', .35)
    for x, y, z, r, a in ((-.60, .60, 1.50, .31, 10), (-1.0, .16, 1.49, .27, 40), (-.16, .70, 1.46, .21, 70), (-.62, -.60, 1.48, .29, 20), (-.80, .36, 1.78, .20, 0)):
        M = tr(x, y, z) @ rz(a)
        ua = [i / 5 for i in range(6)]
        ua = [0, .4, .8, 1, .6, .2]
        rr = f.lathe([(r * .62, -r * .85, 0, None, (.80, .84, .96)), (r, -r * .1, .45), (r * .68, r * .62, .8)], 5, 'foam', ua=ua, M=M)
        f.fan(rr[-1], M @ V((0, 0, r * .98)), 'foam', ua, .8, 1)
        f.face(rr[0][::-1], [(.5, .05)] * 5, 'foam', [(.72, .76, .92)] * 5)
    # wringer: a squat steel box sat over one end
    s = g.part('wringer', .5)
    s.box((.58, 0, 1.60), (.74, 1.34, .56), {'left': 'steel', 'right': 'steel', 'front': 'plain', 'back': 'plain', 'top': None, 'bottom': 'plain'}, (1.22, 1.06))
    X, Y, Z = .58, 0, 1.88
    o = [(X - .45, -.71), (X + .45, -.71), (X + .45, .71), (X - .45, .71)]
    i_ = [(X - .33, -.58), (X + .33, -.58), (X + .33, .58), (X - .33, .58)]
    O = [V((*p, Z)) for p in o]; I = [V((*p, Z)) for p in i_]; D = [V((X + (p[0] - X) * .75, p[1] * .85, Z - .32)) for p in i_]
    s.bridge(O, I, 'plain', [0, 1, 0, 1, 0], .9, .98)
    s.bridge(I, D, 'steel', [0, 1, 0, 1, 0], .95, .2, (.7, .66, .8), (.4, .36, .52))
    s.cap(D, 'plain', 1, col=(.32, .28, .42))
    h = g.part('lever', .5)
    h.tube([(1.02, .30, 1.62), (1.20, .30, 1.98), (1.26, .30, 2.42)], [.075, .07, .06], 5, 'plain')
    M = tr(1.27, .30, 2.50) @ ry(8)
    ua = [0, .25, .5, .75, .5, .25, 0]
    rr = h.lathe([(.07, -.15, 0), (.155, -.05, .35), (.155, .07, .65), (.09, .16, .9)], 6, 'knob', ua=ua, M=M)
    h.fan(rr[-1], M @ V((0, 0, .18)), 'knob', ua, .9, 1)
    # casters
    k = g.part('casters', .4)
    for x in (-.62, .62):
        for y in (-.46, .46):
            k.box((x, y, .29), (.22, .24, .14), {'all': 'plain'}, (1.2, 1.2))
            a = 25 if x * y > 0 else -20
            M = tr(x, y, .165) @ rz(a) @ ry(90)
            n = 6
            R0 = [M @ V((.165 * math.cos(i * tau / n), .165 * math.sin(i * tau / n), -.075)) for i in range(n)]
            R1 = [M @ V((.165 * math.cos(i * tau / n), .165 * math.sin(i * tau / n), .075)) for i in range(n)]
            k.bridge(R0, R1, 'tread', [i / n for i in range(n + 1)], 0, 1)
            q = [(.5 + .5 * math.cos(i * tau / n), .5 + .5 * math.sin(i * tau / n)) for i in range(n)]
            k.face(R1, q, 'wheel'); k.face(R0[::-1], q[::-1], 'wheel')
    return g


# ---------------------------------------------------------------- 3
@gag
def cog_of_the_month():
    """origin on the floor under the plinth; front is -Y, the side the Cog sees... and +Y carries the same plaque"""
    g = Gag('cog_of_the_month')
    b = g.part('plinth', .45)
    b.box((0, 0, .055), (.86, .74, .11), {'all': 'wood', 'bottom': 'wood'}, (.97, .97))
    b.box((0, 0, .235), (.74, .62, .25), {'front': 'plaque', 'back': 'plaque', 'left': 'wood', 'right': 'wood', 'top': 'wood'}, (.86, .86))
    c = g.part('cup', .35)
    n = 8
    rot = pi / 2 - tau * .5
    ua = [i / n for i in range(n + 1)]
    D = (.7, .55, .5)
    c.lathe([(.235, .355, 0, 'gold'), (.215, .42, .6, 'gold'), (.075, .48, (1, .3), 'gold'), (.14, .565, .8, 'gold'), (.08, .625, (.3, 0), 'cup', D),
             (.29, .73, .18, 'cup'), (.40, .88, .42, 'cup'), (.42, 1.15, .93, 'cup'), (.49, 1.215, (1, .6), 'gold'), (.40, 1.215, (.9, 1), 'inside'),
             (.33, 1.02, 0, 'inside')], n, ua=ua, rot=rot)
    ring = [V((.33 * math.cos(rot + i * tau / n), .33 * math.sin(rot + i * tau / n), 1.02)) for i in range(n)]
    c.cap(ring, 'inside', 1, col=(.55, .45, .5))
    h = g.part('handles', .45)
    for s in (-1, 1):
        P = [(s * .39, 0, 1.07), (s * .60, 0, 1.15), (s * .78, 0, 1.03), (s * .75, 0, .84), (s * .56, 0, .74), (s * .33, 0, .80)]
        h.tube(P, [.055, .065, .072, .07, .062, .05], 4, 'gold', up=(0, 1, 0), caps=False)
    # the prize: a big shiny gear standing in the cup
    w = g.part('gear', .3)
    M = tr(.01, 0, 1.40) @ ry(11) @ rz(4)
    ol = []
    T = 8
    for i in range(T):
        a = i * tau / T
        for da, r in ((-.27, .27), (-.17, .375), (.17, .375), (.27, .27)):
            ol.append((r * math.sin(a + da), r * math.cos(a + da)))
    ol = ol[::-1]
    w.plate(ol, .15, M, 'gear', 'gearside')
    # fishing line and bobber: it is bait, after all
    l = g.part('line', .3)
    l.tube([(-.70, .02, .78), (-.74, .12, .42), (-.66, .30, .06), (-.44, .50, .025), (-.18, .62, .03), (.02, .60, .06)], .022, 3, 'line', caps=False)
    kn = g.part('bobber', .4)
    M = tr(.17, .60, .150) @ ry(64)
    ua = [i / 6 for i in range(7)]
    rr = kn.lathe([(.07, -.145, .04), (.145, -.06, .28), (.155, .0, .47), (.145, .06, .68), (.075, .14, .95)], 6, 'bobber', ua=ua, M=M)
    kn.fan(rr[-1], M @ V((0, 0, .155)), 'bobber', ua, .95, 1)
    kn.fan(rr[0], M @ V((0, 0, -.16)), 'bobber', ua, .04, 0, flip=True)
    return g


# ---------------------------------------------------------------- 4
@gag
def wake_up_call():
    """same frame as the other Sound horns: starts at y=0, blares out along +Y, scaled .5 or so in the movie"""
    g = Gag('wake_up_call')
    Y = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))    # lathe z -> +Y, lathe y -> -z
    b = g.part('bulb', .4)
    n = 8
    ua = [i / n for i in range(n + 1)]
    rr = b.lathe([(.38, .07, .04), (.74, .32, .25), (.86, .78, .55), (.66, 1.26, .85), (.36, 1.50, 1)], n, 'bulb', ua=ua, M=Y, rot=-1.9)
    b.fan(rr[0], Y @ V((0, 0, 0)), 'bulb', ua, .04, 0, flip=True)
    c = g.part('collar', .35)
    c.lathe([(.36, 1.46, 0), (.52, 1.48, .2), (.52, 1.78, .85), (.40, 1.82, 1)], n, 'brass', ua=ua, M=Y, rot=-1.9)
    # neck and head: rings along a gentle S so it leans into the crow. u 0 = crown .. 1 = throat
    um = [0, .28, .55, .8, 1, .8, .55, .28, 0]
    S = [(1.76, .00, .40, .40, 0), (2.10, .02, .74, .78, .14), (2.55, .10, .84, .92, .34), (3.05, .24, .88, .96, .58), (3.50, .34, .80, .86, .80), (3.80, .36, .60, .64, .97)]
    R = [[V((x * math.sin(i * tau / 8), y, z + h * math.cos(i * tau / 8))) for i in range(8)] for y, z, x, h, v in S]
    hd = g.part('head', .5)
    for k in range(len(R) - 1):
        hd.bridge(R[k], R[k + 1], 'head', um, S[k][4], S[k + 1][4])
    # hackle feathers flaring over the brass
    rf = g.part('hackle', .4, True)
    m = 8
    for i in range(m):
        a0, a1 = i * tau / m, (i + 1) * tau / m
        am = (a0 + a1) / 2
        ft = lambda a, r, y, z=0: V((r * math.sin(a), y, z + r * 1.05 * math.cos(a)))
        u0 = (i % 4) / 4
        rf.quad([ft(a0, .83, 2.62, .11), ft(a1, .83, 2.62, .11), ft(a1, 1.02, 2.05, .04), ft(a0, 1.02, 2.05, .04)][::-1], [(u0, 1), (u0 + .25, 1), (u0 + .25, .45), (u0, .45)][::-1], 'ruff')
        rf.face([ft(a0, 1.02, 2.05, .04), ft(a1, 1.02, 2.05, .04), ft(am, 1.14, 1.42, 0)][::-1], [(u0, .45), (u0 + .25, .45), (u0 + .125, 0)][::-1], 'ruff')
    # wide open beak, grown from the head's own front ring so there is no gap
    bk = g.part('beak', .45)
    E = [V((v.x * 1.07, 3.74, .36 + (v.z - .36) * 1.07)) for v in R[-1]]
    hd.bridge(R[-1], E, 'head', um, .97, 1, (.8, .7, .7), (.7, .55, .55))
    H6, H2 = E[6], E[2]
    U = {6: V((-.42, 4.42, .84)), 7: V((-.31, 4.42, 1.13)), 0: V((0, 4.42, 1.27)), 1: V((.31, 4.42, 1.13)), 2: V((.42, 4.42, .84))}
    Lw = {2: V((.38, 4.24, -.12)), 3: V((.27, 4.20, -.38)), 4: V((0, 4.18, -.47)), 5: V((-.27, 4.20, -.38)), 6: V((-.38, 4.24, -.12))}
    TU, TL = V((0, 5.12, 1.20)), V((0, 4.80, -.27))
    vv = {6: .1, 7: .6, 0: 1, 1: .6, 2: .1}
    for a, b in ((6, 7), (7, 0), (0, 1), (1, 2)):
        bk.face([E[a], E[b], U[b], U[a]], [(0, vv[a]), (0, vv[b]), (.6, vv[b]), (.6, vv[a])], 'beak')
        bk.face([U[a], U[b], TU], [(.6, vv[a]), (.6, vv[b]), (1, .5)], 'beak')
    vl = {2: .95, 3: .5, 4: .15, 5: .5, 6: .95}
    for a, b in ((2, 3), (3, 4), (4, 5), (5, 6)):
        bk.face([E[a], E[b], Lw[b], Lw[a]], [(0, vl[a]), (0, vl[b]), (.6, vl[b]), (.6, vl[a])], 'beak')
        bk.face([Lw[a], Lw[b], TL], [(.6, vl[a]), (.6, vl[b]), (1, .4)], 'beak')
    mw = g.part('maw', 0)
    mw.face([H2, H6, U[6], U[2]], [(1, .95), (0, .95), (.1, .3), (.9, .3)], 'maw')
    mw.face([U[2], U[6], TU], [(.9, .3), (.1, .3), (.5, 0)], 'maw')
    mw.face([H6, H2, Lw[2], Lw[6]], [(0, .95), (1, .95), (.9, .3), (.1, .3)], 'maw')
    mw.face([Lw[6], Lw[2], TL], [(.1, .3), (.9, .3), (.5, 0)], 'maw')
    tg = g.part('tongue', .3)
    A = [V((-.20, 3.82, .42)), V((.20, 3.82, .42)), V((.25, 4.20, .10)), V((.0, 4.58, .16)), V((-.25, 4.20, .10))]
    B = [p + V((0, -.05, -.13)) for p in A]
    tq = [(.1, 0), (.9, 0), (1, .6), (.5, 1), (0, .6)]
    tg.face(A, tq, 'tongue')
    tg.face(B[::-1], tq[::-1], 'tongue', [(.7, .6, .7)] * 5)
    for i in range(1, 5):
        j = (i + 1) % 5
        tg.face([B[i], B[j], A[j], A[i]], [tq[i], tq[j], tq[j], tq[i]], 'tongue', [(.75, .65, .75)] * 4)
    # comb: three fat floppy points
    cb = g.part('comb', .45)
    ol = [(2.42, .74), (2.10, 1.18), (2.16, 1.58), (2.50, 1.42), (2.56, 1.86), (2.90, 2.02), (2.98, 1.58), (3.24, 1.90), (3.58, 1.74), (3.50, 1.28), (3.66, .96)]
    P = lambda x, y, z: V((x, y, z))
    N = len(ol)
    xs = [p[0] for p in ol]; zs = [p[1] for p in ol]
    U = [((p[0] - min(xs)) / (max(xs) - min(xs)), (p[1] - min(zs)) / (max(zs) - min(zs))) for p in ol]
    wd = [.17, .13, .06, .14, .13, .06, .15, .11, .05, .13, .15]
    F = [P(-w, *p) for w, p in zip(wd, ol)]; K = [P(w, *p) for w, p in zip(wd, ol)]
    cb.face(F, U, 'comb'); cb.face(K[::-1], U[::-1], 'comb')
    for i in range(N - 1):
        j = i + 1
        cb.face([F[j], F[i], K[i], K[j]], [U[j], U[i], U[i], U[j]], 'comb')
    # wattles
    for s in (-1, 1):
        M = tr(s * .22, 3.42, -.62) @ ry(-s * 10) @ rx(-8)
        uw = [0, .3, .6, .9, .6, .3, 0]
        rr = cb.lathe([(.10, .22, .95), (.23, -.14, .5), (.17, -.36, .2)][::-1], 6, 'comb', ua=uw[:7], M=M, sx=.8)
        cb.fan(rr[0], M @ V((0, 0, -.46)), 'comb', uw, .2, 0, flip=True)
    # bug eyes, set high and wide
    ey = g.part('eyes', .25)
    for s in (-1, 1):
        M = tr(s * .56, 3.32, .98) @ rz(-s * 52) @ rx(-90 + 14)
        n6 = 8
        r1 = [M @ V((.31 * math.cos(i * tau / n6), .37 * math.sin(i * tau / n6), -.02)) for i in range(n6)]
        r2 = [M @ V((.21 * math.cos(i * tau / n6), .26 * math.sin(i * tau / n6), .20)) for i in range(n6)]
        r0 = [M @ V((.27 * math.cos(i * tau / n6), .32 * math.sin(i * tau / n6), -.22)) for i in range(n6)]
        def eu(k): return [(.5 - s * k * math.cos(i * tau / n6), .5 - k * math.sin(i * tau / n6)) for i in range(n6)]
        u1, u2 = eu(.5), eu(.36)
        for i in range(n6):
            j = (i + 1) % n6
            ey.face([r1[i], r1[j], r2[j], r2[i]], [u1[i], u1[j], u2[j], u2[i]], 'eye')
            ey.face([r0[i], r0[j], r1[j], r1[i]], [u1[i], u1[j], u1[j], u1[i]], 'eye', [(.7, .66, .8)] * 2 + [None] * 2)
        ey.face(r2, u2, 'eye')
        ey.face(r0[::-1], u1[::-1], 'eye', [(.6, .56, .7)] * n6)
    return g


# ---------------------------------------------------------------- 5
@gag
def wobbly_gelatin():
    """origin on the bottom of the plate, like the pie"""
    g = Gag('wobbly_gelatin')
    p = g.part('plate', .3)
    n = 10
    ua = [i / n for i in range(n + 1)]
    rr = p.lathe([(.50, 0, 0, 'under'), (.62, .05, .6, 'under'), (1.0, .17, (1, 1), 'plate'), (.97, .205, .9, 'plate'), (.60, .09, .05, 'plate')], n, ua=ua)
    p.cap(rr[0], 'under', -1, col=(.75, .72, .85), box=(0, .2, 1, .6))
    p.cap(rr[-1], 'plate', 1, box=(.3, .1, .5, .2))
    j = g.part('jelly', .35)
    L, N = 6, 18
    lean = [(.0, .0), (.02, .01), (.07, .025), (.13, .04)]
    #       lobe r, groove r, z, v
    P = [(.76, .62, .135, 0), (.75, .60, .30, .26), (.63, .50, .70, .74), (.44, .37, .97, 1)]
    R = []
    for (a, b, z, v), (ox, oy) in zip(P, lean):
        R.append([])
        for i in range(N):
            ang = (i // 3 + (0, .27, .73)[i % 3]) * tau / L
            q = b if i % 3 == 0 else a
            R[-1].append(V((q * math.cos(ang) + ox, q * math.sin(ang) + oy, z)))
    for k in range(len(R) - 1):          # each lobe is one of the three painted lobes
        for i in range(N):
            u0 = ((i // 3) % 3 + (0, .27, .73)[i % 3]) / 3
            u1 = ((i // 3) % 3 + (.27, .73, 1)[i % 3]) / 3
            jn = (i + 1) % N
            j.face([R[k][i], R[k][jn], R[k + 1][jn], R[k + 1][i]], [(u0, P[k][3]), (u1, P[k][3]), (u1, P[k + 1][3]), (u0, P[k + 1][3])], 'jelly')
    j.cap(R[-1], 'top', 1)
    c = g.part('cream', .35)
    n = 7
    ua = [i / n for i in range(n + 1)]
    M = tr(.14, .04, .95) @ ry(5)
    c.lathe([(.27, -.02, 0, None, (.86, .8, .9)), (.35, .07, .2), (.29, .16, .4, None, (.92, .88, .95)), (.245, .17, .42), (.21, .27, .7), (.09, .33, .95)], n, 'cream', ua=ua, M=M)
    h = g.part('cherry', .4)
    M = tr(.17, .045, 1.40) @ ry(12)
    n = 7
    ua = [i / n for i in range(n + 1)]
    rr = h.lathe([(.08, -.155, .05), (.165, -.06, .35), (.165, .05, .68), (.09, .125, .95)], n, 'cherry', ua=ua, M=M, rot=2.4)
    h.fan(rr[-1], M @ V((0, 0, .09)), 'cherry', ua, .95, .8, None, (.55, .45, .55))
    h.tube([M @ V((0, 0, .08)), M @ V((.02, 0, .22)), M @ V((.10, .02, .36))], [.022, .02, .032], 4, 'stem')
    return g


# ---------------------------------------------------------------- 6
@gag
def pucker_fish():
    """held like the Squirt Gun: fist round the tail at the origin, water leaves the lips along +Y"""
    g = Gag('pucker_fish')
    b = g.part('body', .5)
    #  y, z, half width, half height, tilt of the ring (deg from upright), v along the body
    S = [(-.13, -.13, .085, .075, 86, 0), (-.13, .06, .105, .095, 76, .10), (-.05, .27, .20, .20, 48, .24), (.12, .44, .335, .36, 20, .40), (.40, .53, .425, .435, 3, .58),
         (.70, .53, .40, .40, -4, .75), (.92, .52, .27, .27, -4, .90), (1.0, .52, .15, .15, -2, 1)]
    um = [0, .3, .52, .78, 1, .78, .52, .3, 0]
    R = []
    for y, z, w, h, t, v in S:
        a = math.radians(t)
        up = V((0, -math.sin(a), math.cos(a)))
        R.append([V((0, y, z)) + V((w * math.sin(i * tau / 8), 0, 0)) + up * (h * math.cos(i * tau / 8)) for i in range(8)])
    for k in range(len(R) - 1):
        b.bridge(R[k], R[k + 1], 'body', um, S[k][5], S[k + 1][5])
    b.cap(R[0], 'fin', -1, col=(.7, .6, .75), box=(.3, 0, .7, .3))
    # puckered lips
    l = g.part('lips', .35)
    Y = tr(0, 0, .52) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    ua = [i / 8 for i in range(9)]
    rr = l.lathe([(.145, .98, .98), (.255, 1.03, .80), (.285, 1.12, .60), (.225, 1.225, .44), (.13, 1.24, .30), (.075, 1.15, .10)], 8, 'lips', ua=ua, M=Y, rot=pi / 8)
    l.cap(rr[-1], 'lips', 1, col=(.25, .12, .2), axes=(0, 2), box=(.4, .1, .6, .2))
    # startled eyes on top
    e = g.part('eyes', .25)
    for s in (-1, 1):
        M = tr(s * .215, .56, .93) @ rz(-s * 33) @ rx(-90 + 10)
        n = 8
        def rg(k, z): return [M @ V((.165 * k * math.cos(i * tau / n), .195 * k * math.sin(i * tau / n), z)) for i in range(n)]
        def eu(k): return [(.5 - s * k * math.cos(i * tau / n), .5 - k * math.sin(i * tau / n)) for i in range(n)]
        r0, r1, r2 = rg(.9, -.17), rg(1, .0), rg(.68, .105)
        u1, u2 = eu(.5), eu(.36)
        for i in range(n):
            j = (i + 1) % n
            e.face([r1[i], r1[j], r2[j], r2[i]], [u1[i], u1[j], u2[j], u2[i]], 'eye')
            e.face([r0[i], r0[j], r1[j], r1[i]], [(0, 0), (1, 0), (1, 1), (0, 1)], 'lid')
        e.face(r2, u2, 'eye')
        e.face(r0[::-1], [(.5, .2)] * n, 'lid')
    f = g.part('fins', .3)
    # back fin: ragged fan between the eyes and the tail
    ol = [(-.10, .50), (-.30, .66), (-.24, .90), (-.06, .84), (.02, 1.09), (.17, 1.0), (.32, 1.17), (.40, .98), (.36, .84)]
    Mz = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    f.plate(ol[::-1], .06, Mz, 'fin')
    # side fins
    for s in (-1, 1):
        M = tr(s * .36, .34, .40) @ rz(s * -52) @ ry(s * 24)
        ol = [(0, .09), (0, -.10), (s * .20, -.22), (s * .27, -.09), (s * .37, -.05), (s * .32, .08), (s * .36, .20), (s * .18, .19)]
        if s < 0: ol = ol[::-1]
        f.plate(ol[::-1], .05, M, 'fin')
    # tail fan sticks out under the fist
    ol = [(-.075, -.08), (-.13, -.28), (-.34, -.45), (-.15, -.47), (0, -.41), (.15, -.47), (.34, -.45), (.13, -.28), (.075, -.08)]
    f.plate(ol, .075, tr(0, -.13, 0) @ rx(-4), 'fin')
    g.locs.append(('joint_nozzle', (0, 1.25, .52)))
    return g


# ---------------------------------------------------------------- 7
@gag
def vending_machine():
    """origin on the floor under the middle; front is +Y. Full size, no scale joint needed"""
    g = Gag('vending_machine')
    b = g.part('cabinet', .45)
    W, D = 2.05, 1.62
    def ring(k, z, kd=None, ch=.30):
        kd = kd or k
        w, d = W * k, D * kd
        return [V((-w, -d, z)), V((w, -d, z)), V((w, d - ch, z)), V((w - ch, d, z)), V((-w + ch, d, z)), V((-w, d - ch, z))]
    A = ring(.90, .30, .92); B = ring(.985, 2.8, .985); C_ = ring(1.0, 5.05, 1.0)
    for lo, up, v0, v1 in ((A, B, 0, .53), (B, C_, .53, 1)):
        b.quad([lo[0], lo[1], up[1], up[0]], [(0, v0), (1, v0), (1, v1), (0, v1)], 'side')
        b.quad([lo[1], lo[2], up[2], up[1]], [(1, v0), (0, v0), (0, v1), (1, v1)], 'side')
        b.quad([lo[5], lo[0], up[0], up[5]], [(0, v0), (1, v0), (1, v1), (0, v1)], 'side')
        b.quad([lo[3], lo[4], up[4], up[3]], [(0, v0), (1, v0), (1, v1), (0, v1)], 'front')
        for i, j in ((2, 3), (4, 5)):
            b.quad([lo[i], lo[j], up[j], up[i]], [(.2, .5 + v0 * .3), (.8, .5 + v0 * .3), (.8, .5 + v1 * .3), (.2, .5 + v1 * .3)], 'trim')
    b.cap(A, 'foot', -1, col=(.5, .45, .6))
    # vent panel on the back
    b.box((0, -1.58, 1.35), (2.3, .34, 1.5), {'back': 'back', 'left': 'foot', 'right': 'foot', 'top': 'foot', 'bottom': 'foot'})
    # sign box, fatter than the cabinet
    s = g.part('sign', .35)
    E = ring(1.0, 5.05); F = ring(1.09, 5.18, 1.10, .34); G = ring(1.12, 6.28, 1.14, .34); H = ring(1.0, 6.52, 1.0, .34); T = ring(.72, 6.66, .66, .2)
    uu = [0, 1, 0, 1, 0, 1, 0]
    s.bridge(E, F, 'trim', uu, 0, .25, (.6, .52, .66), (.8, .74, .8))
    q = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i in range(6):
        j = (i + 1) % 6
        t, qq = ('sign', [(1, 0), (0, 0), (0, 1), (1, 1)][0:4]) if i == 3 else ('trim', q) if i in (2, 4) else ('top', q)
        if t == 'sign':
            qq = [(0, 0), (1, 0), (1, 1), (0, 1)]
        s.quad([F[i], F[j], G[j], G[i]], qq, t)
    s.bridge(G, H, 'trim', uu, .3, .95)
    s.bridge(H, T, 'top', uu, .15, .6)
    s.cap(T, 'top', 1)
    # chunky coin box and hatch lip stand proud of the front
    f = g.part('feet', .4)
    for x in (-1.4, 1.4):
        for y in (-1.05, 1.0):
            f.box((x, y, .17), (.62, .62, .34), {'all': 'foot', 'top': None}, (.8, .8))
    h = g.part('hatch', .35)
    def fy(z): return D * (.92 + (z - .3) / 2.5 * .065)
    h.box((0, fy(.62) + .10, .60), (3.15, .34, .16), {'all': 'trim'}, (.97, .8))
    # a can already on its way out
    c = g.part('can', .35)
    M = tr(-.50, 1.93, .93) @ rz(14) @ ry(90) @ rz(-58)
    n = 7
    ua = [i / n for i in range(n + 1)]
    rr = c.lathe([(.20, -.46, .0), (.26, -.40, .10), (.26, .40, .90), (.20, .46, 1)], n, 'can', ua=ua, M=M)
    m = [(.5 + .5 * math.cos(i * tau / n), .5 + .5 * math.sin(i * tau / n)) for i in range(n)]
    c.face(rr[-1], m, 'canend'); c.face(rr[0][::-1], m[::-1], 'canend')
    # yanked-out power cord whipping up over the top
    k = g.part('cord', .4)
    k.tube([(1.2, -1.70, 1.2), (1.45, -2.05, .95), (1.75, -2.25, 1.6), (1.70, -2.22, 2.7), (1.35, -2.18, 3.5), (1.42, -2.35, 4.2), (1.80, -2.50, 4.6)], .085, 4, 'cord', caps=False)
    M = tr(1.80, -2.50, 4.6) @ ry(48) @ rx(14)
    k.box((0, 0, .26), (.36, .30, .46), {'all': 'plug'}, (1.25, 1.2), M=M)
    for x in (-.11, .11):
        k.box((x, 0, .62), (.07, .13, .30), {'all': 'prong', 'bottom': None}, M=M)
    return g


# ---------------------------------------------------------------- build, shade, export
def finish(g):
    """merge soft directional paint shading into the corner colours"""
    for p in g.parts:
        acc = {}
        fn = []
        for pts, uv, col in p.f:
            nrm = V((0, 0, 0))
            for i in range(len(pts)):
                nrm += (pts[i] - pts[0]).cross(pts[(i + 1) % len(pts)] - pts[0])
            nn = nrm.normalized() if nrm.length > 1e-12 else V((0, 0, 1))
            fn.append(nn)
            for q in pts:
                k = tuple(round(x, 4) for x in q)
                acc[k] = acc.get(k, V((0, 0, 0))) + nn
        for (pts, uv, col), nn in zip(p.f, fn):
            for i, q in enumerate(pts):
                s = acc[tuple(round(x, 4) for x in q)]
                s = s.normalized() if s.length > 1e-6 else nn
                m = (s * .65 + nn * .35).normalized()
                t = max(0, min(1, .5 + .62 * m.dot(LIGHT)))
                t = 1 - (1 - t) * p.shade
                col[i] = V([min(1, max(0, col[i][k] * (SHADOW[k] + (1 - SHADOW[k]) * t))) for k in range(3)])


def to_blender(g, i):
    col = bpy.data.collections.new(g.name)
    bpy.context.scene.collection.children.link(col)
    root = bpy.data.objects.new(g.name, None)
    col.objects.link(root)
    img = bpy.data.images.load(os.path.join(ROOT, 'maps', g.name + '.jpg'))
    img.filepath = '//maps/' + g.name + '.jpg'
    mat = bpy.data.materials.new(g.name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'
    em = nt.nodes.new('ShaderNodeEmission')
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tex.outputs['Color'], mx.inputs[0]); nt.links.new(vc.outputs['Color'], mx.inputs[1])
    nt.links.new(mx.outputs[0], em.inputs['Color']); nt.links.new(em.outputs[0], o.inputs['Surface'])
    obs = []
    for p in g.parts:
        vs, idx, faces = [], {}, []
        for pts, uv, c in p.f:
            f = []
            for q in pts:
                k = tuple(round(x, 5) for x in q)
                if k not in idx:
                    idx[k] = len(vs); vs.append(k)
                f.append(idx[k])
            faces.append(f)
        me = bpy.data.meshes.new(p.name)
        me.from_pydata(vs, [], faces)
        ul = me.uv_layers.new(name='UVMap')
        cl = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        assert len(me.polygons) == len(p.f), (g.name, p.name)
        for poly, (pts, uv, c) in zip(me.polygons, p.f):
            for li, u, cc in zip(poly.loop_indices, uv, c):
                ul.data[li].uv = u
                cl.data[li].color_srgb = (*cc, 1)
        me.materials.append(mat)
        ob = bpy.data.objects.new(g.name + '.' + p.name, me)
        ob['two_sided'] = bool(p.two)
        col.objects.link(ob)
        ob.parent = root
        obs.append(ob)
    for nm, pos in g.locs:
        e = bpy.data.objects.new(nm, None)
        e.empty_display_size = .1
        e.location = pos
        col.objects.link(e); e.parent = root
    return root, obs


def write_egg(root):
    """exports straight from the Blender meshes, so edits made in the .blend export the same way"""
    name = root.name
    tris = 0
    o = ['<CoordinateSystem> { Z-Up }', f'<Comment> {{ "Toontown Afterhours gag prop: {name}" }}',
         f'<Texture> tex {{\n  "maps/{name}.jpg"\n  <Scalar> format {{ rgb }}\n  <Scalar> wrapu {{ clamp }}\n  <Scalar> wrapv {{ clamp }}\n  <Scalar> minfilter {{ linear_mipmap_linear }}\n  <Scalar> magfilter {{ linear }}\n}}',
         f'<Group> {name} {{']
    for ob in root.children:
        if ob.type == 'EMPTY':
            x, y, z = ob.location
            o.append(f'  <Group> {ob.name} {{\n    <Model> {{ 1 }}\n    <Transform> {{ <Translate> {{ {x:.5f} {y:.5f} {z:.5f} }} }}\n  }}')
            continue
        me = ob.data
        me.calc_loop_triangles()
        ul = me.uv_layers[0].data; cl = me.color_attributes['Col'].data
        part = ob.name.split('.')[1]
        pool, key, polys = [], {}, []
        for t in me.loop_triangles:
            ids = []
            for li in t.loops:
                co = me.vertices[me.loops[li].vertex_index].co
                k = (*(round(v, 5) for v in co), *(round(v, 5) for v in ul[li].uv), *(round(v, 4) for v in cl[li].color_srgb[:3]))
                if k not in key:
                    key[k] = len(pool) + 1
                    pool.append(k)
                ids.append(key[k])
            polys.append(ids)
        tris += len(polys)
        o.append(f'  <Group> {part} {{\n    <VertexPool> {part}.vp {{')
        for i, k in enumerate(pool):
            o.append(f'      <Vertex> {i + 1} {{ {k[0]:.5f} {k[1]:.5f} {k[2]:.5f} <UV> {{ {k[3]:.5f} {k[4]:.5f} }} <RGBA> {{ {k[5]:.4f} {k[6]:.4f} {k[7]:.4f} 1 }} }}')
        o.append('    }')
        bf = ' <BFace> { 1 }' if ob.get('two_sided') else ''
        for ids in polys:
            o.append(f'    <Polygon> {{ <TRef> {{ tex }}{bf} <VertexRef> {{ {ids[0]} {ids[1]} {ids[2]} <Ref> {{ {part}.vp }} }} }}')
        o.append('  }')
    o.append('}')
    open(os.path.join(ROOT, name + '.egg'), 'w', newline='\n').write('\n'.join(o) + '\n')
    return tris


if __name__ == '__main__':
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    roots = []
    for i, fn in enumerate(GAGS):
        g = fn()
        finish(g)
        roots.append(to_blender(g, i)[0])
    bpy.context.view_layer.update()
    for r in roots:
        print('GAG', r.name, write_egg(r), 'triangles')
    x = 0
    for r in roots:                      # only the display spacing in the .blend; the exports sit at the origin
        w = max(max(abs(c[0]) for c in ob.bound_box) for ob in r.children if ob.type == 'MESH')
        x += w + .8
        r.location.x = x
        x += w
    for s in bpy.data.screens:
        for a in s.areas:
            if a.type == 'VIEW_3D':
                a.spaces[0].shading.type = 'MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'gags.blend'), compress=True)
