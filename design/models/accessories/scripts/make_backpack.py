"""Backpack: The Sleeper Sheep - a little wooden bed strapped to your back with a sheep already asleep in it.
The toon's back is at Y=0, +Y points away from the toon, Z up: same space as the jet pack."""
from kit import *

WOOD = [(0, '#3d1a0a'), (.3, '#6e3413'), (.6, '#a85a22'), (.85, '#d08238'), (1, '#f2b468')]
WOOL = [(0, '#8d86a8'), (.35, '#c9c2d2'), (.65, '#f1ebe6'), (1, '#ffffff')]
FACE = [(0, '#2a1f33'), (.4, '#54465f'), (.7, '#7c6b86'), (1, '#b3a2ba')]
UP = (0, .75, .75)

# atlas rects
Q = (0, 0, 66, 74)          # quilt
PIL = (68, 0, 104, 26)      # pillow
FC = (88, 43, 15)           # face disc centre + radius
WO = (68, 76, 126, 100)     # wool strip
WD = (0, 76, 66, 104)       # head/foot board
PO = (106, 0, 116, 60)      # posts
KN = (118, 0, 127, 14)      # knobs
FR = (0, 106, 66, 126)      # frame sides
EA = (68, 102, 90, 126)     # ear
HO = (92, 102, 108, 126)    # hoof
BK = (110, 102, 127, 126)   # plain back


def p_quilt(t):
    u, v = (t.px - Q[0]) / 66, (t.py - Q[1]) / 74           # v 0 top (chin) .. 1 foot
    x = t.px
    shade = np.clip(1 - 1.15 * np.abs(u - .5) ** 1.6 - .28 * ss(.75, 1, v) + .05 * wob(t, .8), 0, 1)
    fold = 14.5
    gw, gh = 16.5, 14.9
    gx, gy = x / gw, (t.py - fold) / gh
    ix, iy = np.floor(gx).clip(0, 3).astype(int), np.floor(gy).clip(0, 3).astype(int)
    pal = [('#1c3f98', '#3f78dc', '#9cc8ff'), ('#a8741a', '#f3bd2e', '#fff09a'), ('#8a1c3c', '#dc4560', '#ff9fa6'), ('#1b6a58', '#34b08a', '#a2f0c8')]
    order = np.array([[0, 1, 2, 0], [2, 0, 3, 1], [1, 3, 0, 2], [0, 2, 1, 3]])
    pick = order[iy, ix]
    fx, fy = gx - np.floor(gx), gy - np.floor(gy)
    puff = np.clip((1 - (2 * fx - 1) ** 4) * (1 - (2 * fy - 1) ** 4), 0, 1)
    k = np.clip(shade * .55 + .42 * puff - .12 * (fy - .35), 0, 1)
    c = np.zeros((len(x), 3))
    for i, (d, m, l) in enumerate(pal):
        cc = ramp(k, [(0, d), (.45, m), (.8, m), (1, l)])
        c[pick == i] = cc[pick == i]
    # moons and stars on alternate patches
    cx, cy = (np.floor(gx) + .5) * gw, fold + (np.floor(gy) + .5) * gh
    dx, dy = x - cx, t.py - cy
    moon = np.maximum(np.hypot(dx, dy) - 4.6, 4.0 - np.hypot(dx - 2.5, dy + 1.2))
    a = np.arctan2(dx, -dy)
    star = np.hypot(dx, dy) - (3.3 + 1.7 * np.cos(5 * a))
    c = mix(c, hexc('#fff3b0'), (pick == 0) * m_(moon, .6))
    c = mix(c, hexc('#fff6cf'), (pick == 2) * m_(star, .6))
    dots = np.minimum(np.hypot((dx + 2.9) % 5.8 - 2.9, (dy + 2.9) % 5.8 - 2.9), 9) - 1.25
    c = mix(c, hexc('#e8781c'), (pick == 1) * m_(dots, .5) * .9)
    c = mix(c, hexc('#d8fff0'), (pick == 3) * m_(np.abs((dx + dy) % 6 - 3) - .8, .5) * .55)
    # seams + stitches
    seam = np.minimum(np.minimum(fx, 1 - fx) * gw, np.minimum(fy, 1 - fy) * gh)
    c = c * (1 - .55 * m_(seam - .55, .6))[:, None]
    st = m_(np.abs(seam - 2.0) - .28, .35) * (np.sin((np.where(np.minimum(fx, 1 - fx) * gw < np.minimum(fy, 1 - fy) * gh, t.py, x)) * 2.6) > 0)
    c = mix(c, hexc('#fff8e0'), .55 * st)
    # turned-down sheet
    s = m_(t.py - fold - .8 * np.sin(x * .35), .6)
    sc = ramp(np.clip(shade * .75 + .22 * np.sin(x * .42 + .6) * ss(4, 12, t.py) + .15, 0, 1), [(0, '#8f98c4'), (.5, '#dfe6f8'), (1, '#ffffff')])
    sc = mix(sc, hexc('#6fa0e8'), .8 * m_(np.abs(t.py - 10.4) - .8, .5))
    c = mix(c, hexc('#1a1a40'), .5 * ss(fold + 5, fold, t.py))
    c = c * (1 - s[:, None]) + sc * s[:, None]
    c = mix(c, hexc('#5c6496'), .55 * ss(2.4, 0, t.py))
    return mix(c, hexc('#20183a'), .5 * ss(.10, 0, np.minimum(u, 1 - u)))


def p_pillow(t):
    x, y = (t.px - 86) / 18, (t.py - 13) / 13
    c = ramp(np.clip(.95 - .5 * (x * x + y * y) - .18 * y + .06 * wob(t, 1), 0, 1), [(0, '#6d6cae'), (.4, '#a9b0e6'), (.75, '#dfe4ff'), (1, '#ffffff')])
    c = mix(c, hexc('#7f9be0'), .55 * m_(np.abs((t.px - 86 + 3.4) % 6.8 - 3.4) - .75, .5))
    for a in range(0, 360, 45):                                 # creases from the head
        ca, sa = math.cos(math.radians(a + 12)), math.sin(math.radians(a + 12))
        c = mix(c, hexc('#5b5aa0'), .35 * m_(cap(t, 86 + ca * 9, 17 + sa * 7, 86 + ca * 14, 17 + sa * 11, 1.2, .3), .9))
    return c


def p_face(t):
    cx, cy, R = FC
    x, y = t.px - cx, t.py - cy
    c = ramp(np.clip(.60 - .42 * y / R * .9 + .04 * wob(t, 1), 0, 1), FACE)
    c = mix(c, hexc('#a898ae'), .55 * blob(t, cx, cy - 6, 4.5, 6))
    c = mix(c, hexc('#1d1524'), .45 * ss(.75, 1.05, np.hypot(x, y) / R))
    mz = m_(ell(t, cx, cy + 7.4, 7.8, 5.6), 1.4)                # soft muzzle
    c = c * (1 - .85 * mz[:, None]) + ramp(np.clip(.9 - (t.py - cy - 2.5) / 12, 0, 1), [(0, '#5f4a62'), (.6, '#9a8298'), (1, '#c4acc0')]) * .85 * mz[:, None]
    for sx in (-1, 1):                                          # fast asleep
        ex, ey = cx + sx * 5.3, cy - 2.2
        lid = m_(ell(t, ex, ey, 3.9, 3.7), .5)
        c = c * (1 - lid[:, None]) + ramp(np.clip((ey + 4 - t.py) / 8, 0, 1), [(0, '#a08cb0'), (.5, '#cdbcd8'), (1, '#efe4f4')]) * lid[:, None]
        c = mix(c, hexc('#0d0812'), m_(arc(t, ex, ey - .9, 3.9, 14, 166, .8), .45))
        for k in (40, 90, 140):
            ca, sa = math.cos(math.radians(k)), math.sin(math.radians(k))
            c = mix(c, hexc('#0d0812'), m_(cap(t, ex + ca * 3.9, ey - .9 + sa * 3.9, ex + ca * 5.6, ey - .9 + sa * 5.6, .5, .3), .4))
        c = mix(c, hexc('#e88a9c'), .5 * blob(t, cx + sx * 8.6, cy + 4.6, 2.6, 1.8))
    c = mix(c, hexc('#f07a96'), m_(ell(t, cx, cy + 4.6, 2.9, 1.9), .5))
    c = mix(c, hexc('#ffd0da'), m_(ell(t, cx - .9, cy + 3.9, .9, .5), .4))
    c = mix(c, hexc('#2a1626'), .9 * m_(cap(t, cx, cy + 6.4, cx, cy + 8, .4), .4))
    c = mix(c, hexc('#2a1626'), .9 * m_(np.minimum(arc(t, cx - 2, cy + 7.2, 2.1, 10, 150, .4), arc(t, cx + 2, cy + 7.2, 2.1, 30, 170, .4)), .4))
    return c


def p_wool(t):
    c = ramp(np.clip(light(t, UP) * .8 + .12, 0, 1), WOOL)
    # painted curls
    gx = (t.px + 4 * (np.floor(t.py / 6) % 2)) % 8 - 4
    gy = t.py % 6 - 3
    r = np.hypot(gx, gy * 1.15)
    c = mix(c, hexc('#a79fc0'), .55 * m_(np.abs(r - 3.0) - .45, .6) * ss(-1.5, 2, gy))
    c = mix(c, hexc('#ffffff'), .75 * m_(np.hypot(gx + .8, gy + 1) - 1.2, 1.0))
    return mix(c, hexc('#6f6690'), .5 * ss(95, 100, t.py))


def grain(t, along='x', s=1.0, seed=0):
    a, b = (t.px, t.py) if along == 'x' else (t.py, t.px)
    return np.sin(b * 1.5 * s + 1.4 * np.sin(a * .13 + seed) + seed) * .5 + np.sin(b * .8 * s + .9 * np.sin(a * .2 + 2 + seed)) * .5


def p_board(t):
    x0, y0, x1, y1 = WD
    u, v = (t.px - x0) / (x1 - x0), (t.py - y0) / (y1 - y0)
    c = ramp(np.clip(.70 - .30 * v + .07 * grain(t) + .08 * wob(t, .6), 0, 1), WOOD)
    # raised rim that follows the arch, then a carved moon
    arch = .06 + .62 * (np.abs(2 * u - 1)) ** 2.2
    d = (v - arch) * (y1 - y0)
    c = mix(c, hexc('#ffd694'), .55 * m_(np.abs(d - 1.6) - .8, .8))
    c = mix(c, hexc('#4a200c'), .75 * m_(np.abs(d - 4.2) - .55, .6))
    cx, cy = (x0 + x1) / 2, y0 + 15.5
    dx, dy = t.px - cx, t.py - cy
    moon = np.maximum(np.hypot(dx, dy) - 6.6, 5.6 - np.hypot(dx - 3.6, dy + 1.4))
    c = mix(c, hexc('#4a200c'), .85 * m_(moon - .9, .5))
    mm = m_(moon, .5)
    c = c * (1 - mm[:, None]) + ramp(np.clip(.5 - dy / 12, 0, 1), [(0, '#e8a020'), (.6, '#ffdb52'), (1, '#fff6b8')]) * mm[:, None]
    for sx, sy, r in ((-14, 2, 1.7), (13, -1, 1.7), (20, 5, 1.2), (-21, 6, 1.2)):
        a = np.arctan2(dx - sx, -(dy - sy))
        s = np.hypot(dx - sx, dy - sy) - r * (1 + .45 * np.cos(5 * a))
        c = mix(c, hexc('#4a200c'), .7 * m_(s - .7, .4))
        c = mix(c, hexc('#ffdb52'), m_(s, .4))
    return mix(c, hexc('#3d1a0a'), .5 * ss(.8, 1, v))


def p_frame(t):
    v = (t.py - FR[1]) / 20
    c = ramp(np.clip(.62 - .30 * v + .08 * grain(t, seed=2), 0, 1), WOOD)
    c = mix(c, hexc('#f2b468'), .6 * m_(np.abs(t.py - FR[1] - 1.8) - .7, .7))
    c = mix(c, hexc('#3d1a0a'), .75 * m_(np.abs(t.py - FR[1] - 4.4) - .5, .5))
    return mix(c, hexc('#2a1006'), .6 * ss(.75, 1, v))


def p_post(t):
    f = (t.px - PO[0]) / 10
    c = ramp(np.clip(light(t, (0, .9, .35)) * .8 + .10 + .05 * grain(t, 'y'), 0, 1), WOOD)
    for y in (4, 7, 52):
        c = mix(c, hexc('#3d1a0a'), .7 * m_(np.abs(t.py - y) - .5, .5))
        c = mix(c, hexc('#ffd694'), .6 * m_(np.abs(t.py - y - 1.4) - .5, .5) * (1 - f))
    return c


def p_knob(t):
    c = ramp(np.clip(light(t, UP) + .02, 0, 1), [(0, '#7a4a08'), (.4, '#d8941a'), (.7, '#ffcf45'), (1, '#fff6bc')])
    return mix(c, hexc('#5a3206'), .5 * ss(11, 14, t.py))


def p_ear(t):
    u, v = (t.px - EA[0]) / 22, (t.py - EA[1]) / 24
    c = ramp(np.clip(.75 - .5 * v, 0, 1), FACE)
    return mix(c, hexc('#e88a9c'), .85 * m_(ell(t, EA[0] + 11, EA[1] + 12, 5, 8), 1.6))


def p_hoof(t):
    v = (t.py - HO[1]) / 24                                     # 0 tip
    c = ramp(np.clip(light(t, UP), 0, 1), FACE)
    c = mix(c, hexc('#c9b8c8'), .5 * m_(np.abs(v - .42) * 24 - .7, .6))
    f = np.abs((t.px - HO[0]) / 16)
    return mix(c, hexc('#0d0812'), .85 * m_((1 - f) * 16 - 1.1, .5) * ss(.45, .3, v))


def p_back(t):
    return ramp(np.clip(.38 + .10 * grain(t, 'y', .8), 0, 1), WOOD)


def ry(z):                                                       # quilt bulge down the middle of the bed
    return 1


# --- quilt: a puffy arch across the bed, the sheep's tummy pushes it up
xs = [-1.22, -.92, 0, .92, 1.22]
def row(z, side, mid, w=1.0):
    return [(xs[0] * w, .30, z), (xs[1] * w, side, z), (0, mid, z), (xs[3] * w, side, z), (xs[4] * w, .30, z)]
rows = [row(-2.10, .55, .72, .97), row(-1.80, .98, 1.18), row(-.75, 1.12, 1.52), row(.22, 1.08, 1.42), row(.50, .86, 1.12, .96)]
quilt = grid('quilt', [[(-p[0], p[1], p[2]) for p in r] for r in rows], Q, p_quilt, us=[0, .17, .5, .83, 1], vs=[0, .10, .47, .88, 1])

# --- pillow
def ring(cx, cz, rx, rz, y, n=8, ph=.5):
    out = []
    for i in range(n):
        a = 2 * math.pi * (i + ph) / n
        k = 1 / max(abs(math.cos(a)), abs(math.sin(a))) ** .55   # boxy round
        out.append((cx - rx * k * math.cos(a), y, cz + rz * k * math.sin(a)))
    return out
p0, p1 = ring(0, 1.34, 1.00, .64, .42), ring(0, 1.34, .78, .44, .94)
pillow = Part('pillow', p0 + p1, [], [], p_pillow, True)
puv = lambda p: (86 - p[0] / 1.12 * 18, 13 - (p[2] - 1.34) / .78 * 13)
for i in range(8):
    f = (i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i)
    pillow.F.append(f); pillow.UV.append([puv(pillow.V[k]) for k in f])
pillow.F.append(tuple(range(8, 16))); pillow.UV.append([puv(pillow.V[k]) for k in range(8, 16)])

# --- sheep
HC, HA = vec(0, 1.00, .92), unit((0, 1, -.10))
def face_part():
    n = 8
    prof = [(.50, .10, 0), (.47, .48, -.02), (.30, .78, -.13)]
    X, Y, A = frame(HA, (0, 0, 1))
    V = []
    for r, h, dz in prof:
        for i in range(n):
            a = 2 * math.pi * (i + .5) / n
            V.append(HC + A * h + X * (r * 1.18 * math.cos(a) + dz) + Y * r * math.sin(a))
    F, UV = [], []
    def uv(k):
        r, i = [1.0, .74, .42][k // n], k % n
        a = 2 * math.pi * (i + .5) / n
        off = [0, 1.0, 5.6][k // n]
        return (FC[0] - FC[2] * r * math.sin(a), FC[1] - FC[2] * r * math.cos(a) + off)
    for j in range(2):
        for i in range(n):
            f = (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
            F.append(f); UV.append([uv(k) for k in f])
    F.append(tuple(range(2 * n, 3 * n))); UV.append([uv(k) for k in F[-1]])
    return Part('sheep_face', V, F, UV, p_face, True)
face = face_part()
wool = lathe('sheep_wool', [(.66, -.50), (.80, -.05), (.56, .30), (.40, .30)], 10, WO, p_wool, HC + vec(0, 0, .12), HA, (0, 0, 1),
             radial=lambda i, h: 1.10 if i % 2 == 0 else .90, squash=(1.0, 1.08))
tuft = lathe('sheep_tuft', [(.34, 0), (.38, .22), (0, .46)], 6, WO, None, HC + vec(0, .10, .48), unit((0, .55, 1)), (0, 1, 0))
def ear():
    a = [vec(.44, 1.30, 1.14), vec(.74, 1.32, 1.32), vec(1.16, 1.28, 1.02), vec(.76, 1.44, .92)]
    u = [(EA[0] + 2, EA[1] + 12), (EA[0] + 10, EA[1] + 0), (EA[2], EA[1] + 14), (EA[0] + 11, EA[3])]
    u = [(EA[0] + 11, EA[3]), (EA[0], EA[1] + 12), (EA[0] + 11, EA[1]), (EA[2], EA[1] + 12)]
    F = [(0, 3, 2), (0, 2, 1)]
    F2 = [tuple(reversed(f)) for f in F]
    return Part('sheep_ear_L', a, F + F2, [[u[i] for i in f] for f in F + F2], p_ear, False)
hoof = lathe('sheep_hoof_L', [(.17, -.30), (.23, .05), (.13, .26)], 5, HO, p_hoof, (.46, 1.32, .42), unit((0, .62, -1)), (0, 1, .5), cap1=(100, 104, 3), phase=0)
hoof.F[-1], hoof.UV[-1] = hoof.F[-1], [(100, 106)] * 5

# --- woodwork
arch = [(-1.18, -.55), (1.18, -.55), (1.18, .20), (.80, .62), (.32, .84), (-.32, .84), (-.80, .62), (-1.18, .20)]
hz = 2.18
head = slab('headboard', [(-x, z + hz) for x, z in arch], .52, .22, WD, p_board, edge_rect=(4, 106, 62, 111), back_rect=(3, 113, 63, 125))
foot = Part('footboard', [(-1.24, -.02, -2.38), (1.24, -.02, -2.38), (1.24, 1.12, -2.44), (.62, 1.46, -2.46), (-.62, 1.46, -2.46), (-1.24, 1.12, -2.44),
                          (-1.24, -.02, -2.08), (1.24, -.02, -2.08), (1.24, 1.12, -2.14), (.62, 1.46, -2.16), (-.62, 1.46, -2.16), (-1.24, 1.12, -2.14)], [], [], None, False)
FTOP = lambda i: (33 + foot.V[i][0] * 26, 125 - foot.V[i][1] * 10)
foot.F = [(6, 7, 8, 9, 10, 11), (5, 4, 3, 2, 1, 0)]
foot.UV = [[(33 + foot.V[i][0] * 26, 122 - foot.V[i][1] * 7) for i in f] for f in foot.F]
for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)):
    foot.F.append((a, b, b + 6, a + 6))
    ua, ub = {0: (4, 62), 1: (2, 24), 2: (24, 30), 3: (30, 44), 4: (44, 50), 5: (50, 64)}[a]
    foot.UV.append([(ua, 118), (ub, 118), (ub, 106), (ua, 106)])
frame_ = Part('frame', [(-1.14, 0, -2.12), (1.14, 0, -2.12), (1.14, 0, 2.00), (-1.14, 0, 2.00), (-1.14, .55, -2.12), (1.14, .55, -2.12), (1.14, .55, 2.00), (-1.14, .55, 2.00)],
              [(5, 6, 2, 1), (7, 4, 0, 3)], [[(1, 106), (65, 106), (65, 124), (1, 124)]] * 2, p_frame, False)
plank = Part('frame_back', frame_.V[:4], [(0, 1, 2, 3)], [[(BK[0], BK[3]), (BK[2], BK[3]), (BK[2], BK[1]), (BK[0], BK[1])]], p_back, False)
mat = Part('mattress', [(-1.14, .55, .30), (1.14, .55, .30), (1.14, .55, 2.00), (-1.14, .55, 2.00)], [(3, 2, 1, 0)], [[(77, 11), (95, 11), (95, 5), (77, 5)]], None, False)
post = lathe('post_L', [(.15, -4.30), (.15, .42)], 5, PO, p_post, (1.22, .34, 2.20), (0, 0, 1), (0, 1, 0), mirror=True)
knob = lathe('knob_L', [(.13, 0), (.27, .17), (.20, .38), (0, .48)], 5, KN, p_knob, (1.22, .34, 2.56), (0, 0, 1), (0, 1, 0))
e = ear()
parts = [quilt, pillow, face, wool, tuft, e, hoof, head, foot, frame_, plank, mat, post, knob]
parts += [p.mirrored(p.name.replace('_L', '_R')) for p in (e, hoof, post, knob)]
for q in parts:
    q.xform(lambda v: (v[0], v[1] - .70, v[2] - .15))         # sit against the back like the school backpack
TEXN = 'tt_t_chr_avt_acc_pac_sleeperSheep.jpg'
bake(parts, HERE + '/' + TEXN, bg='#6e3413')
save('tt_m_chr_avt_acc_pac_sleeperSheep', parts, TEXN)
