import numpy as np, json, os
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
RES = 'C:/OtherProjects/ToonTownTesting/resources/'
K = 5

def raster(faces, W, H, k=K, pad=10):
    A = np.zeros((H * k, W * k, 2), np.float32); M = np.zeros((H * k, W * k), bool)
    for f in faces:
        p = np.array([(u * W * k, (1 - v) * H * k) for u, v in f['uv']]); a = np.array(f['aux'], np.float32)
        x0, y0 = np.floor(p.min(0)).astype(int) - pad; x1, y1 = np.ceil(p.max(0)).astype(int) + pad
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W * k), min(y1, H * k)
        if x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        d = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if abs(d) < 1e-9: continue
        l0 = ((p[1, 1] - p[2, 1]) * (X - p[2, 0]) + (p[2, 0] - p[1, 0]) * (Y - p[2, 1])) / d
        l1 = ((p[2, 1] - p[0, 1]) * (X - p[2, 0]) + (p[0, 0] - p[2, 0]) * (Y - p[2, 1])) / d
        l2 = 1 - l0 - l1
        ins = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6); e = .12
        near = (l0 >= -e) & (l1 >= -e) & (l2 >= -e)
        V = l0[..., None] * a[0] + l1[..., None] * a[1] + l2[..., None] * a[2]
        sa, sm = A[y0:y1, x0:x1], M[y0:y1, x0:x1]
        w = ins | (near & ~sm & (np.abs(sa).sum(-1) == 0))
        sa[w] = V[w]; sm |= ins
    return A, M

class Paint:
    def __init__(s, X, Y, base):
        s.pad = .3 if np.abs(X).max() < 10 else 16
        s.X, s.Y = X, Y; s.c = np.empty(X.shape + (3,), np.float32); s.c[:] = base
    def mix(s, a, col): a = np.clip(a, 0, 1)[..., None]; s.c += (np.array(col, np.float32) - s.c) * a
    def blob(s, x, y, rx, ry, col, k=1, rot=0, hard=0):
        c, n = np.cos(rot), np.sin(rot); dx, dy = s.X - x, s.Y - y
        r = np.sqrt(((dx * c + dy * n) / rx) ** 2 + ((-dx * n + dy * c) / ry) ** 2)
        a = np.exp(-r ** 2 * 1.6) if not hard else 1 - np.clip((r - 1 + hard) / (2 * hard), 0, 1)
        s.mix(a * k, col)
    def dist(s, pts, n=8):
        P = np.array(pts, float); 
        if P.shape[1] == 2: P = np.c_[P, np.ones(len(P))]
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); C = []
        for i in range(1, len(Q) - 2):
            for t in np.linspace(0, 1, n, endpoint=False):
                a, b, c, d = Q[i - 1:i + 3]
                C.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        C.append(P[-1]); C = np.array(C)
        D = np.full(s.X.shape, 9., np.float32); Wd = np.ones(s.X.shape, np.float32); Sg = np.zeros(s.X.shape, np.float32)
        pad = s.pad; lo, hi = C[:, :2].min(0) - pad, C[:, :2].max(0) + pad
        ix = np.nonzero((s.X >= lo[0]) & (s.X <= hi[0]) & (s.Y >= lo[1]) & (s.Y <= hi[1])); x, y = s.X[ix], s.Y[ix]
        dd, ww, ss = np.full(x.shape, 9e3, np.float32), np.ones(x.shape, np.float32), np.zeros(x.shape, np.float32)
        for a, b in zip(C[:-1], C[1:]):
            d = b[:2] - a[:2]; L = d @ d + 1e-12
            t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / L, 0, 1)
            ex, ey = x - a[0] - t * d[0], y - a[1] - t * d[1]; r = np.hypot(ex, ey); m = r < dd
            dd[m] = r[m]; ww[m] = (a[2] + (b[2] - a[2]) * t)[m]; ss[m] = np.sign(d[0] * ey - d[1] * ex)[m]
        D[:] = 9e3; D[ix], Wd[ix], Sg[ix] = dd, ww, ss
        return D, np.maximum(Wd, 0), Sg
    def line(s, pts, w, col, k=1, soft=.012):
        D, Wd, _ = s.dist(pts); a = 1 - np.clip((D - w * Wd + soft) / (2 * soft), 0, 1); s.mix(a * k * np.clip(Wd * 4, 0, 1), col)
    def air(s, pts, w, col, k=.6, side=0):
        D, Wd, S = s.dist(pts); a = np.exp(-(D / (w * np.maximum(Wd, .05))) ** 2)
        if side: a = np.where(S * side >= 0, a, np.exp(-(D / (w * .18)) ** 2))
        s.mix(a * k, col)
    def poly(s, pts, col, k=1, soft=.012, curve=True):
        D, _, _ = s.dist(list(pts) + [pts[0]], 10 if curve else 1)
        P = np.array(pts, float)
        if curve:
            n = len(P); C = []
            for i in range(n):
                a, b, c, d = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
                for t in np.linspace(0, 1, 10, endpoint=False): C.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            P = np.array(C)
        I = np.zeros(s.X.shape, bool)
        for a, b in zip(P, np.roll(P, -1, 0)):
            with np.errstate(divide='ignore', invalid='ignore'):
                I ^= ((a[1] > s.Y) != (b[1] > s.Y)) & (s.X < (b[0] - a[0]) * (s.Y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        a = np.clip(.5 + np.where(I, D, -D) / (2 * soft), 0, 1); s.mix(a * k, col); return a
def rgb(h): return tuple(int(h[i:i + 2], 16) / 255. for i in (0, 2, 4))
def down(c, k=K, blur=.45):
    im = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8))
    im = im.filter(ImageFilter.GaussianBlur(blur * k)); return im.resize((im.width // k, im.height // k), Image.BOX)

WAX, LITE, SHADE, DEEP, INK = rgb('ecdcae'), rgb('fdf6da'), rgb('b8945e'), rgb('7d5a3c'), rgb('1c100c')
GLOW, BAG, BAGD = rgb('fbc868'), rgb('8c6470'), rgb('553546')

def drip(p, x, z0, z1, w, ink=1):
    p.line([(x, z0, .8), (x, (z0 + z1) / 2, .75), (x + .01, z1 + w * .6, 1.15)], w * 1.1, WAX, 1, .02)
    p.air([(x + w * .95, z0), (x + w * .8, (z0 + z1) / 2), (x + w * 1.1, z1 + w * .3), (x + .01, z1 - w * .5)], .05, DEEP, .55)
    p.line([(x - w, z0, .3), (x - w * .85, (z0 + z1) / 2, .8), (x - w * 1.25, z1 + w * .9, 1), (x - w * .7, z1 - w * .35, 1.1), (x + .02, z1 - w * .75, 1.2), (x + w * .85, z1 - w * .3, 1.1), (x + w * 1.25, z1 + w * .9, 1), (x + w * .85, (z0 + z1) / 2, .8), (x + w, z0, .3)], .014, INK, .85 * ink, .012)
    p.blob(x - w * .35, z1 + w * .75, w * .4, w * .7, LITE, .95); p.air([(x - w * .3, z0), (x - w * .3, z1 + w * 1.6)], w * .3, LITE, .7)

def column(A):
    X, Z = A[..., 0], A[..., 1]; p = Paint(X, Z, WAX)
    p.mix(np.clip((Z - 1.05) / .9, 0, 1) * .5, GLOW)
    p.mix(np.clip((.25 - Z) / .5, 0, 1) * .55, SHADE)
    p.mix(np.clip((np.abs(X) - .55) / .7, 0, 1) * .75, SHADE)
    p.mix(np.clip((np.abs(X) - 1.15) / .8, 0, 1) * .45, DEEP)
    p.mix(np.exp(-((Z - 1.60) / .16) ** 2) * .55, SHADE)
    for sx in (-1, 1):
        p.blob(sx * .42, .62, .22, .26, LITE, .75); p.blob(sx * .50, .28, .22, .16, SHADE, .5)
        p.air([(sx * .16, 1.02), (sx * .26, .78), (sx * .46, .62), (sx * .60, .40)], .10, SHADE, .75)
    p.blob(.0, .12, .30, .13, LITE, .9)
    p.air([(-.42, -.06), (0, -.10), (.42, -.06)], .08, DEEP, .55)
    for sx in (-1, 1):
        ex, ez = sx * .285, 1.10 + (.02 if sx < 0 else -.015); r = 1.0 if sx < 0 else .92
        p.blob(ex + sx * .01, ez - .17, .29, .26, BAG, .95); p.blob(ex, ez - .25, .20, .11, BAGD, .75); p.blob(ex, ez + .06, .25, .20, BAG, .55)
        E = [(ex - .19 * r, ez - .01), (ex - .13 * r, ez + .13 * r), (ex, ez + .18 * r), (ex + .13 * r, ez + .13 * r), (ex + .19 * r, ez - .01), (ex + .13 * r, ez - .12 * r), (ex, ez - .165 * r), (ex - .13 * r, ez - .12 * r)]
        p.poly(E, rgb('fbf3d0'), 1, .014)
        p.air([(ex - .15, ez - .09), (ex, ez - .14), (ex + .15, ez - .09)], .04, rgb('dc6a4c'), .75)
        for q in ((-.165, -.04, -.08, -.03), (.165, -.04, .09, -.035), (.10, -.12, .055, -.07)): p.line([(ex + q[0], ez + q[1], 1), (ex + q[2], ez + q[3], .4)], .010, rgb('b8321f'), .9, .008)
        px, pz = ex - sx * .035, ez - .03
        p.blob(px, pz, .072, .082, INK, 1, 0, .15); p.blob(px - .025, pz + .012, .024, .022, (1, 1, 1), 1, 0, .3)
        o = .035 if sx > 0 else .055
        L = [(ex - .21 * r, ez - .01), (ex - .145 * r, ez + .145 * r), (ex, ez + .20 * r), (ex + .145 * r, ez + .145 * r), (ex + .21 * r, ez - .01), (ex + .10, ez + o - .015), (ex, ez + o), (ex - .10, ez + o - .015)]
        p.poly(L, rgb('c89a72'), 1, .012); p.blob(ex - .04, ez + .125, .10, .045, rgb('f4d8a8'), .95); p.air([(ex - .14, ez + o + .01), (ex, ez + o + .03), (ex + .14, ez + o + .01)], .025, rgb('8a5a48'), .6)
        p.line([(ex - .235, ez - .045, .5), (ex - .12, ez + o - .015, 1.2), (ex, ez + o, 1.35), (ex + .12, ez + o - .015, 1.2), (ex + .235, ez - .045, .5)], .027, INK)
        p.line([(ex - .205 * r, ez + .02, .5), (ex - .145 * r, ez + .145 * r, 1), (ex, ez + .20 * r, 1.1), (ex + .145 * r, ez + .145 * r, 1), (ex + .205 * r, ez + .02, .5)], .016, INK, .9)
        p.line([(ex - .19 * r, ez - .05, .5), (ex - .12 * r, ez - .13 * r, 1), (ex, ez - .165 * r, 1), (ex + .12 * r, ez - .13 * r, 1), (ex + .19 * r, ez - .05, .5)], .017, INK, .95)
        p.line([(ex - sx * .17, ez - .17, .4), (ex, ez - .275, 1.2), (ex + sx * .15, ez - .23, 1), (ex + sx * .225, ez - .10, .3)], .020, INK, .9)
        p.air([(ex - sx * .11, ez - .215), (ex + sx * .02, ez - .228), (ex + sx * .13, ez - .18)], .026, rgb('dcb098'), .85)
        p.line([(ex - sx * .11, ez - .315, .3), (ex + sx * .03, ez - .36, 1), (ex + sx * .16, ez - .31, .3)], .016, INK, .6)
        p.line([(ex - sx * .17, ez + .345, 1.3), (ex - sx * .03, ez + .32, 1.35), (ex + sx * .12, ez + .245, 1.), (ex + sx * .215, ez + .14, .2)], .040, INK)
        p.line([(sx * .15, .74, .2), (sx * .30, .665, .9), (sx * .47, .54, 1), (sx * .56, .36, .3)], .018, INK, .85)
    m = [(-.52, .20, .5), (-.43, .36, 1.1), (-.22, .485, 1.2), (.02, .505, 1.25), (.22, .46, 1.2), (.41, .31, 1.2), (.51, .13, .5)]
    p.air([(a, b - .05) for a, b, _ in m], .09, SHADE, .85, 0); p.air([(-.30, .53), (0, .575), (.30, .51)], .05, LITE, .6)
    p.line(m, .033, INK); p.line([(-.58, .25, .3), (-.51, .185, 1), (-.47, .11, .3)], .022, INK); p.line([(.45, .08, .3), (.52, .115, 1), (.59, .19, .3)], .022, INK)
    p.air([(-.24, .34), (0, .37), (.24, .32)], .055, LITE, .9)
    p.line([(-.18, .235, .3), (.02, .27, 1), (.21, .215, .3)], .018, INK, .8); p.air([(-.16, .20), (.02, .23), (.19, .18)], .035, SHADE, .8)
    hz = np.maximum(np.abs(X).max(1, keepdims=True), .5); p.X = np.where(np.abs(X) > .62, X * (1.75 / hz), X)
    drip(p, .86, 1.7, .62, .085); drip(p, 1.22, 1.7, .95, .07); drip(p, -.98, 1.7, .78, .09); drip(p, -1.40, 1.7, .50, .085); drip(p, 1.58, 1.7, .40, .08)
    return p.c
def lip(A):
    X, Z = A[..., 0], A[..., 1]; p = Paint(X, Z, WAX)
    p.mix(np.clip((Z - 1.55) / .5, 0, 1) * .75, GLOW); p.mix(np.exp(-((Z - 2.14) / .07) ** 2) * .8, LITE)
    p.mix(np.clip((np.abs(X) - .6) / 1.0, 0, 1) * .5, SHADE)
    return p, X, Z

def atlas():
    J = json.load(open(HERE + '/work/mesh.json')); F = J['burnout']['f']; W, H = 256, 128
    out = np.zeros((H * K, W * K, 3), np.float32); out[:] = WAX
    V = J['burnout']['v']
    def part(*n): return [f for f in F if f['part'] in n]
    A, _ = raster(part('col'), W, H); y1 = H * K; y0 = int((1 - 85 / 128) * H * K)
    out[y0:y1, :128 * K] = column(A[y0:y1, :128 * K])
    f = part('lip'); A, _ = raster(f, W, H); a, b = int((1 - 114.5 / 128) * H * K), int((1 - 85 / 128) * H * K)
    p, X, Z = lip(A[a:b, :128 * K])
    edge = {}
    for q in f:
        for (s, z), i in zip(q['aux'], q['i']): edge[(round(s, 3), i)] = z
    lowv = sorted((s, z) for (s, i), z in edge.items() if z < 1.95)
    E = [(s, z) for s, z in lowv]
    lz = np.interp(X, [e[0] for e in E], [e[1] for e in E])
    d = Z - lz
    p.mix(np.exp(-(d / .10) ** 2) * .6, SHADE); 
    for s, z in E:
        if z < 1.65: p.blob(s, z + .15, .06, .13, LITE, .7)
        else: p.air([(s, z), (s, z + .22)], .04, DEEP, .55); p.line([(s, z, 1), (s + .01, z + .17, .3)], .013, INK, .6)
    p.mix(1 - np.clip((d - .012) / .02, 0, 1), INK)
    out[a:b, :128 * K] = p.c
    f = part('crater'); A, _ = raster(f, W, H); a, b = 0, int((1 - 114 / 128) * H * K); t = A[a:b, :128 * K, 1]
    p = Paint(A[a:b, :128 * K, 0], t, rgb('f6b64a')); p.mix(np.clip((t - .55) / .35, 0, 1), LITE); p.mix(np.clip((.45 - t) / .3, 0, 1), rgb('c4702c')); out[a:b, :128 * K] = p.c
    Y, X = np.mgrid[0:H * K, 0:W * K]; X = (X + .5) / K; Y = H - (Y + .5) / K
    def region(x0, x1, y0, y1, fn):
        ys = slice(int((H - y1) * K), int((H - y0) * K)); xs = slice(int(x0 * K), int(x1 * K)); q = Paint(X[ys, xs], Y[ys, xs], WAX); fn(q); out[ys, xs] = q.c
    def nose(q):
        q.mix(np.clip((q.Y - 100) / 26, 0, 1) * .35, GLOW); q.blob(160, 100, 5, 22, LITE, 1); q.blob(160, 89, 9, 7, LITE, .9)
        q.air([(132, 88), (146, 108), (158, 128)], 6, SHADE, .85); q.air([(188, 88), (174, 108), (162, 128)], 8, SHADE, .95)
        q.mix(np.clip((88 - q.Y) / 16, 0, 1) * .8, SHADE); q.mix(np.clip((74 - q.Y) / 8, 0, 1) * .4, DEEP)
        q.line([(133, 88, .6), (141, 100, 1), (150, 113, .7), (157, 125, .2)], .9, INK, .75, .6); q.line([(187, 88, .6), (179, 100, 1), (170, 113, .7), (163, 125, .2)], .9, INK, .75, .6)
        q.line([(134, 88, .8), (142, 80, 1.3), (152, 73, 1.4), (160, 69, 1.2), (168, 73, 1.4), (178, 80, 1.3), (186, 88, .8)], 1.1, INK, .9, .6)
        for sx in (-1, 1): q.blob(160 + sx * 10, 81.5, 3.6, 1.8, INK, .95, sx * .5, .25)
    region(129, 189, 65, 128, nose)
    def flame(q):
        u = (q.X - 190) / 64; hgt = (q.Y - 64) / 63
        q.c[:] = rgb('f78a1c'); q.mix(np.clip((hgt - .45) / .5, 0, 1), rgb('e2481a')); q.mix(np.clip((.62 - hgt) / .5, 0, 1), rgb('ffc83a')); 
        for i in range(5):
            cx = 190 + 12.8 * (i + .5)
            q.blob(cx, 78, 5.5, 17, rgb('fff3a6'), .95); q.blob(cx, 72, 3, 7, rgb('ffffff'), .5)
            q.air([(cx - 6.4, 66), (cx - 6.0, 84), (cx - 5.0, 102)], 1.8, rgb('e8541a'), .65)
            q.line([(cx + 1, 92, .2), (cx - 1.5, 100, 1), (cx + 1, 108, .8), (cx, 118, .1)], .8, rgb('ffd24a'), .9, .6)
        q.mix(np.clip((74 - q.Y) / 2, 0, 1), INK)
    region(189.5, 256, 63.5, 128, flame)
    BR, BL, BS, BD = rgb('c99a3c'), rgb('fff0a8'), rgb('80551c'), rgb('38220c')
    def dishin(q):
        q.c[:] = BR; q.mix(np.clip((52 - q.Y) / 8, 0, 1) * .9, BD); q.mix(np.exp(-((q.Y - 56) / 2.2) ** 2) * .5, BS)
        for x in (137, 184, 233): q.blob(x, 55, 7, 5, BL, .85)
        q.mix(np.exp(-((q.Y - 60.4) / 1.0) ** 2) * .85, BL); q.mix(np.clip((q.Y - 61.6) / .8, 0, 1), INK)
    region(128, 256, 43, 63.5, dishin)
    def dishout(q):
        q.c[:] = BR; q.mix(np.clip((35 - q.Y) / 11, 0, 1) * .95, BD); q.mix(np.exp(-((q.Y - 40.2) / 1.1) ** 2) * .9, BL); q.mix(np.exp(-((q.Y - 37.4) / .8) ** 2) * .8, BS)
        for x in (142, 200, 246): q.blob(x, 35.5, 6, 3, BL, .6)
        for x in range(133, 256, 16): q.blob(x, 32.2, 1.5, 1.5, INK, .8, 0, .3); q.blob(x - .3, 32.6, .8, .8, BL, 1, 0, .5)
        q.mix(np.clip((q.Y - 41.6) / .6, 0, 1), INK)
    region(128, 256, 23, 43, dishout)
    def rng(q):
        t = (q.Y - 12) / 9.9; q.c[:] = BR; q.mix(np.clip(1 - np.abs(t - .33) / .22, 0, 1) * .6, BL); q.mix(np.clip((t - .6) / .4, 0, 1) * .55, BS); q.mix(np.exp(-((t - 0) / .10) ** 2) * .85, BD); q.mix(np.exp(-((t - 1) / .10) ** 2) * .85, BD)
        for x in (150, 205, 238): q.blob(x, 15.4, 6, 2, BL, .8)
    region(128, 256, 10, 23, rng)
    im = down(out); im.save(HERE + '/maps/burnout_head.jpg', quality=93, subsampling=0); return im

def mug():
    Y, X = np.mgrid[0:64 * K, 0:64 * K]; X = (X + .5) / K; Y = 64 - (Y + .5) / K
    q = Paint(X, Y, rgb('e8e2d6')); W1, S1 = rgb('ffffff'), rgb('9d8f8c')
    x = X
    q.mix(np.clip(np.abs(((x - 16) % 62) - 31) / 31, 0, 1) ** 1.5 * .1, S1)
    q.air([(6, 0), (6, 40)], 7, S1, .7); q.air([(30, 0), (30, 40)], 6, W1, .8); q.air([(56, 0), (56, 40)], 9, S1, .8)
    q.mix(np.clip((8 - Y) / 8, 0, 1) * .6, S1); band = ((Y > 9) & (Y < 13)); q.mix(band * .9, rgb('7c2a22')); q.mix((np.abs(Y - 8.6) < .5) * .8, INK); q.mix((np.abs(Y - 13.2) < .5) * .8, INK)
    q.mix((Y > 35.6) * .9, W1); q.mix((np.abs(Y - 35.2) < .5) * .7, INK); q.mix(np.clip((Y - 37.1) / .6, 0, 1), INK); q.mix((Y < 1.4) * 1., INK)
    for a, L in ((20, 22), (44, 26), (50, 29)): q.line([(a, 38, 1), (a + .3, (38 + L) / 2, .7), (a, L, 1.3)], 1.0, rgb('6b3d1e'), .85, .6)
    top = Y > 39.2; c = q.c.copy(); q.c[top] = rgb('d8cfc2'); q.blob(13, 51, 14, 14, rgb('5c4a42'), 1, 0, .02); q.blob(13, 51, 6.5, 6.5, rgb('2c1509'), 1, 0, .25); q.air([(8, 57), (13, 59.5), (19, 57)], 2.0, rgb('b8aaa2'), .8); q.mix(top * np.exp(-((np.hypot(X - 13, Y - 51) - 11.6) / .9) ** 2), rgb('f0e8da')); q.blob(10, 54, 5, 3, rgb('8a5a34'), .9, .5)
    r = (X > 28) & top; q.mix(r * .5, S1); q.mix(r * np.exp(-((Y - 45) / 1.6) ** 2) * .9, W1); q.mix(r * np.exp(-((Y - 41.8) / .7) ** 2) * .8, INK); q.mix(r * np.exp(-((Y - 48.2) / .7) ** 2) * .8, INK)
    im = down(q.c); im.save(HERE + '/maps/burnout_mug.jpg', quality=93, subsampling=0)

def suit():
    CR, HI = rgb('220a07'), rgb('8a5148')
    def wax(q, x, y0, y1, w, sl=0):
        bx = x; q0 = q.X; q.X = q.X - sl * np.clip(q.Y / 26, 0, 1.3)
        q.line([(x, y0, 1.25), (x + .3, (y0 + y1) / 2, .85), (x, y1 - w * .4, 1.15)], w + 1.35, INK, 1, .6)
        q.line([(x, y0, 1.3), (x + .3, (y0 + y1) / 2, .85), (x, y1 - w * .4, 1.15)], w, WAX, 1, .5)
        q.air([(x + w * .7, y0), (x + w * .75, (y0 + y1) / 2), (x + w * .8, y1 - w * .4), (x, y1 + w * .5)], w * .5, SHADE, .85)
        q.air([(x - w * .3, y0), (x - w * .1, (y0 + y1) / 2), (x - w * .35, y1 - w * .5)], w * .45, LITE, .95); q.X = q0
    def dot(q, x, y, r): q.blob(x, y, r + .9, r + .9, INK, .9, 0, .25); q.blob(x, y, r, r, WAX, 1, 0, .2); q.blob(x + r * .3, y + r * .35, r * .6, r * .6, SHADE, .6); q.blob(x - r * .3, y - r * .25, r * .6, r * .5, LITE, 1)
    def fold(q, pts, w):
        q.air(pts, w, CR, .55); q.air([(a + w * .7, b + w * .9) for a, b in pts], w * .7, HI, .45); q.line([(a, b, (.4, 1, .3)[min(i, 2)]) for i, (a, b) in enumerate(pts)], w * .22, CR, .7, .5)
    def job(name, n, fn):
        im = Image.open(HERE + '/work/c_%s.jpg' % name).convert('RGB'); o = np.asarray(im, np.float32) / 255
        b = np.asarray(im.resize((n * K, n * K), Image.BICUBIC), np.float32) / 255
        Y, X = np.mgrid[0:n * K, 0:n * K]; q = Paint((X + .5) / K, n - (Y + .5) / K, WAX); q.c = b.copy(); q.pad = 14; fn(q)
        ch = np.asarray(down(q.c, blur=.3), np.float32) / 255; m = (np.abs(q.c - b).max(-1) > .012).reshape(n, K, n, K).mean((1, 3))[..., None]
        Image.fromarray((np.clip(o + (ch - o) * np.minimum(1, m * 1.5), 0, 1) * 255).astype(np.uint8)).save(HERE + '/maps/burnout_%s.jpg' % name, quality=95, subsampling=0)
    def blazer(q):
        for pts in ([(24, 66), (34, 72), (44, 70)], [(20, 80), (30, 86), (42, 82)], [(104, 70), (94, 76), (86, 73)], [(108, 88), (98, 92), (88, 87)], [(56, 60), (66, 66), (78, 62)], [(52, 92), (64, 97), (76, 91)]): fold(q, pts, 2.6)
        for x, y0, y1, w in ((21.5, -2, 24, 2.3), (28.5, -2, 13, 2.0), (36, -2, 8, 1.9), (57, -2, 15, 2.2), (65, -2, 25, 2.4), (74, -2, 12, 2.1), (92, -2, 8, 1.9), (103, -2, 11, 2.0)): wax(q, x, y0, y1, w)
        wax(q, 110, -2, 21, 1.7, 11)
        dot(q, 21.5, 31, 1.9)
    def sleeve(q):
        for pts in ([(8, 38), (18, 41), (28, 37)], [(34, 33), (44, 30), (56, 34)], [(12, 28), (22, 30), (30, 27)]): fold(q, pts, 1.8)
    def leg(q):
        for pts in ([(8, 33), (17, 36), (26, 32)], [(38, 32), (47, 35), (56, 33)], [(9, 53), (17, 56), (25, 52)], [(39, 52), (47, 55), (55, 51)]): fold(q, pts, 1.8)
    job('blazer', 128, blazer); job('sleeve', 64, sleeve); job('leg', 64, leg)

if __name__ == '__main__':
    im = atlas(); mug(); suit(); im.resize((1536, 768), 0).save(HERE + '/work/atlas_big.png')


