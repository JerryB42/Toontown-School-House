"""Glasses: Night Owl Specs - an owl's face as spectacles, one eye on duty and one asleep.
Front is -Y; lens plane and temples sit where the insect eye glasses have them."""
from kit import *

FEATHER = [(0, '#2e170c'), (.35, '#5e3417'), (.62, '#8f5626'), (.85, '#bf8040'), (1, '#e6b878')]
FY = -1.30
OUT = [(0, .34), (.24, .16), (.62, -.16), (1.12, -.20), (1.58, .08), (1.80, .55), (1.82, 1.02), (2.14, 1.93),
       (1.62, 1.55), (1.42, 1.76), (1.12, 1.40), (.62, 1.20), (0, .94)]
EC, ER = (.95, .56), .62
# atlas: right half of the mask is mirrored; two separate eyes
SX, SY = 30.0, 30.0
MX, MY = 2, 62                                      # px of (x=0, z=1.95)


def muv(x, z):
    return (MX + x * SX * .96, MY + (1.95 - z) * SY)


def p_mask(t):
    x, z = (t.px - MX) / (SX * .96), 1.95 - (t.py - MY) / SY
    ex, ez = muv(*EC)
    d = np.hypot(t.px - ex, t.py - ez) / (ER * SX)
    ang = np.arctan2(t.py - ez, t.px - ex)
    # rows of feathers radiating from the eye
    c = ramp(np.clip(.62 + .06 * wob(t, 1.2) - .12 * (z < .3), 0, 1), FEATHER)
    for k, (r0, n, col, dk) in enumerate(((2.55, 11, '#8a5022', '#3a1d0d'), (1.98, 12, '#b0712f', '#4a2611'), (1.52, 13, '#e3b36c', '#7a4a20'))):
        sc = r0 - .17 * np.abs(np.sin(ang * n / 2 + k * 1.3))
        inside = m_((d - sc) * ER * SX, .7)
        f = np.clip((sc - d) / .5, 0, 1)
        lay = ramp(f, [(0, dk), (.12, dk), (.32, col), (.7, '#f0c98a' if k == 2 else col), (1, dk)])
        c = c * (1 - inside[:, None]) + lay * inside[:, None]
    # shaggy light eyebrow running up into the ear tuft
    a, b, e = muv(.10, .84), muv(1.16, 1.33), muv(2.06, 1.88)
    brow = np.minimum(cap(t, *a, *b, 1.2, 4.6), cap(t, *b, *e, 4.6, .8))
    c = mix(c, hexc('#3a1d0d'), .8 * m_(brow - 1.3, 1.0))
    cb = ramp(np.clip(.55 - brow / 9 + .18 * np.sin((t.px + t.py * .6) * 1.25), 0, 1), [(0, '#b07a3c'), (.5, '#f3d9a4'), (1, '#fff6dc')])
    bm = m_(brow, .6)
    c = c * (1 - bm[:, None]) + cb * bm[:, None]
    c = mix(c, hexc('#2a130a'), .6 * m_(ell(t, ex, ez, ER * SX + 2.0, ER * SX + 2.0), 1.6))
    return c


def rim(t, cx, cy, R, c):
    d = np.hypot(t.px - cx, t.py - cy)
    up = np.clip((cy - t.py) / R * .5 + .5, 0, 1)
    ring = ramp(up, [(0, '#4a1c08'), (.5, '#a8480e'), (1, '#f08a28')])
    m = m_(R * .80 - d, .6)
    c = c * (1 - m[:, None]) + ring * m[:, None]
    c = mix(c, hexc('#ffd08a'), .8 * m_(np.abs(d - R * .90) - .6, .6) * ss(.6, 1, up))
    c = mix(c, hexc('#2a1006'), .9 * m_(np.abs(d - R * .80) - .7, .5))
    return mix(c, hexc('#2a1006'), .5 * ss(R * .94, R, d))


def p_eye_open(t):
    cx, cy, R = 31, 30, 29
    x, y = t.px - cx, t.py - cy
    r = np.hypot(x, y) / R
    c = ramp(np.clip(.5 + .55 * y / R + .12 * np.sin(np.arctan2(y, x) * 14) * ss(.25, .6, r), 0, 1), [(0, '#e87808'), (.45, '#ffb81c'), (.8, '#ffe45a'), (1, '#fff8b0')])
    c = mix(c, hexc('#b04a06'), .7 * ss(.55, .80, r))
    p = ell(t, cx - 1.5, cy + 1.5, 12.5, 13.5)
    c = mix(c, hexc('#c86008'), .7 * m_(p - 1.6, 1.4))
    c = mix(c, hexc('#120a14'), m_(p, .6))
    c = mix(c, hexc('#3c3a78'), .75 * blob(t, cx + 2, cy + 9, 7, 4) * m_(p + 1, .8))
    # a lid trying its best
    ll = cy - 9.5 + .035 * (t.px - cx + 3) ** 2 * .35
    lid = m_(t.py - ll, .6)
    lc = ramp(np.clip((t.py - cy + 24) / 15, 0, 1), [(0, '#d99a58'), (.55, '#b8763a'), (1, '#7a451c')])
    c = c * (1 - lid[:, None]) + lc * lid[:, None]
    c = mix(c, hexc('#2a1006'), .95 * m_(np.abs(t.py - ll) - .8, .5))
    c = mix(c, hexc('#ffffff'), m_(ell(t, cx - 6.5, cy - 3.2, 3.8, 3.4, -20), .6))
    c = mix(c, hexc('#ffffff'), .85 * m_(ell(t, cx + 5, cy + 7.5, 1.5, 1.5), .5))
    return rim(t, cx, cy, R, c)


def p_eye_shut(t):
    cx, cy, R = 95, 30, 29
    x, y = t.px - cx, t.py - cy
    c = ramp(np.clip(.72 - .5 * y / R + .05 * wob(t, 1), 0, 1), [(0, '#7a451c'), (.35, '#a86630'), (.7, '#d2935286'[:7]), (1, '#f2c68c')])
    c = mix(c, hexc('#ffe2b4'), .7 * blob(t, cx - 5, cy - 9, 10, 5, -12))
    line = arc(t, cx, cy - 10.5, 20.5, 38, 142, .9)
    c = mix(c, hexc('#5a2d10'), .55 * m_(line - 2.2, 2.0) * ss(cy + 2, cy + 8, t.py))
    c = mix(c, hexc('#1e0c06'), m_(line - .5, .6))
    for a in (48, 69, 90, 111, 132):                 # lashes
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        c = mix(c, hexc('#1e0c06'), m_(cap(t, cx + ca * 20.5, cy - 10.5 + sa * 20.5, cx + ca * 26.2, cy - 10.5 + sa * 25.6, 1.1, .45), .5))
    c = mix(c, hexc('#8a5022'), .7 * m_(arc(t, cx, cy + 5, 20.5, 218, 322, .55), .7))
    return rim(t, cx, cy, R, c)


def p_beak(t):
    f = (t.py - 66) / 26
    c = ramp(np.clip(1.02 - .62 * f - .35 * np.abs(t.px - 77) / 8 * 1 + .04 * wob(t), 0, 1), [(0, '#8a3a04'), (.4, '#e8860c'), (.75, '#ffc02a'), (1, '#ffee9a')])
    c = mix(c, hexc('#6e2c04'), .8 * m_(np.abs(t.px - 74 - f * 1.5) - .4, .4) * ss(.62, .7, f) * 0)
    for sx in (-1, 1):
        c = mix(c, hexc('#7a3204'), .9 * m_(cap(t, 77 + sx * 2.0, 75.2, 77 + sx * 3.0, 74.2, .55), .4))
    c = mix(c, hexc('#8a3a04'), .75 * m_(np.abs(t.py - 81.5 - np.abs(t.px - 77) * .5) - .5, .5))
    return mix(c, hexc('#5a2404'), .7 * ss(.10, 0, f))


def p_temple(t):
    f = (t.py - 98) / 9
    return ramp(np.clip(1 - np.abs(f - .3) * 1.5 + .06 * wob(t, 2), 0, 1), FEATHER)


def p_backside(t):
    return ramp(np.clip(.4 + .1 * wob(t, 2), 0, 1), FEATHER)


# --- mask plate, front fanned round the eye so it folds softly, back flat
half = OUT
V = [(x, FY + .10 * max(0, x - 1.0), z) for x, z in half]
order = list(range(len(half)))
front = Part('owl_mask_L', V, [], [], p_mask, False)
hub = len(V)
front.V.append(vec(EC[0], FY, EC[1]))
for i in range(len(half) - 1):
    f = (i, i + 1, hub)
    u = [muv(*half[i]), muv(*half[i + 1]), muv(*EC)]
    front.F.append(f); front.UV.append(u)
front.F.append((len(half) - 1, 0, hub)); front.UV.append([muv(*half[-1]), muv(*half[0]), muv(*EC)])
back = Part('owl_mask_back_L', V, [tuple(reversed(order))], [[(86 + (i % 4) * 3, 112 + (i % 3) * 4) for i in reversed(order)]], p_backside, False)

# --- bulging eyes
def eye(name, cx, disc, paint, spin):
    n = 9
    on_plate = lambda x: FY + .10 * max(0, abs(x) - 1.0) - .004          # the rim lies on the bent plate
    ring = [(cx + ER * math.sin(2 * math.pi * (i + .5) / n), on_plate(cx + ER * math.sin(2 * math.pi * (i + .5) / n)),EC[1] + ER * math.cos(2 * math.pi * (i + .5) / n)) for i in range(n)]
    mid = [(cx + ER * .72 * math.sin(2 * math.pi * (i + .5) / n), FY - .27, EC[1] + ER * .72 * math.cos(2 * math.pi * (i + .5) / n)) for i in range(n)]
    q = Part(name, ring + mid, [], [], paint, True)
    dx, dy, R = disc
    uv = lambda i, k: (dx + R * k * math.sin(2 * math.pi * (i + .5) / n), dy - R * k * math.cos(2 * math.pi * (i + .5) / n))
    for i in range(n):
        j = (i + 1) % n
        q.F.append((j, i, n + i, n + j)); q.UV.append([uv(j, 1), uv(i, 1), uv(i, .74), uv(j, .74)])
    q.F.append(tuple(range(2 * n - 1, n - 1, -1))); q.UV.append([uv(i, .74) for i in range(n - 1, -1, -1)])
    return q


e1 = eye('eye_awake', EC[0], (31, 30, 29), p_eye_open, 0)
e2 = eye('eye_asleep', -EC[0], (95, 30, 29), p_eye_shut, 0)

# --- beak: a hooked wedge that sits on the bridge
bk = [(0, FY - .02, .80), (-.27, FY - .06, .44), (0, FY - .10, -.02), (.27, FY - .06, .44), (0, FY - .50, .42)]
bu = [(77, 66), (69, 78), (77, 92), (85, 78), (77, 80)]
beak = Part('beak', bk, [(1, 4, 0), (4, 3, 0), (1, 2, 4), (2, 3, 4)], [], p_beak, False)
beak.UV = [[bu[i] for i in f] for f in beak.F]

# --- temples: flat strips seen from both sides, same reach as the originals
def temple():
    a = [(1.74, FY + .07, .92), (1.90, .80, 1.02), (1.96, 1.42, .66)]
    b = [(1.74, FY + .07, .66), (1.90, .80, .84), (1.96, 1.42, .50)]
    V = a + b
    us = [72, 104, 126]
    F, UV = [], []
    for i in range(2):
        f = (3 + i, 4 + i, 1 + i, i)
        u = [(us[i], 107), (us[i + 1], 107), (us[i + 1], 98), (us[i], 98)]
        F += [f, tuple(reversed(f))]
        UV += [u, list(reversed(u))]
    return Part('temple_L', V, F, UV, p_temple, False)


tm = temple()
parts = [front, back, e1, e2, beak, tm] + [p.mirrored(p.name.replace('_L', '_R')) for p in (front, back, tm)]
TEXN = 'tt_t_chr_avt_acc_msk_nightOwl.jpg'
bake(parts, HERE + '/' + TEXN, bg='#5e3417')
save('tt_m_chr_avt_acc_msk_nightOwl', parts, TEXN)
