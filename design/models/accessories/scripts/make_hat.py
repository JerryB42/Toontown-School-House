"""Hat: Five More Minutes - a grumpy twin-bell alarm clock. Front is -Y, base near z 0.3 like the flower pot."""
from kit import *

C = vec(0, 0, 1.92)
RED = [(0, '#5e0d16'), (.35, '#a5161c'), (.62, '#dc2a20'), (.85, '#f4553a'), (1, '#ff9a78')]
BRASS = [(0, '#6b3a06'), (.3, '#b06a0c'), (.58, '#eda91a'), (.82, '#ffd34a'), (1, '#fff3a8')]
KEY0, KEY1 = (-.16, .80, -.26), (.12, 1.34, .16)             # key hole and bow centre, from the clock centre
STEEL = [(0, '#3a3f55'), (.4, '#70788f'), (.7, '#aeb6c6'), (1, '#eef3fa')]


def p_body(t):
    c = ramp(light(t) + .04 * wob(t), RED)
    f = (t.py - 70) / 24                        # 0 front edge .. 1 back
    c = mix(c, hexc('#ff8f70'), .75 * np.exp(-((f - .26) / .07) ** 2) * ss(.45, .85, light(t)))
    c = mix(c, hexc('#4c0a14'), .55 * ss(.12, .0, f))
    c = mix(c, hexc('#4c0a14'), .45 * ss(.62, .72, f) * ss(.80, .72, f))
    c = mix(c, hexc('#3f0814'), .45 * ss(.7, 1, (t.px - 2) / 62))
    return c


def p_bezel(t):
    f = (t.py - 98) / 10                        # 0 inside .. 1 outside
    c = ramp(light(t, (0, -.2, 1)) * .8 + .15, BRASS)
    c = mix(c, hexc('#fff8c4'), .8 * np.exp(-((f - .48) / .12) ** 2) * ss(.35, .9, light(t, (0, 0, 1))))
    c = mix(c, hexc('#5a2f06'), .75 * ss(.28, 0, f))
    c = mix(c, hexc('#6b3a06'), .5 * ss(.8, 1, f))
    return c


def p_face(t):
    cx, cy, R = 33, 33, 32
    x, y = t.px - cx, t.py - cy
    r = np.hypot(x, y) / R
    c = ramp(np.clip(1 - r ** 2.2 * .75 + .05 * wob(t, .8), 0, 1), [(0, '#d9a860'), (.4, '#f6dda0'), (.75, '#fff1c8'), (1, '#fffbe6')])
    c = mix(c, hexc('#9a6a3c'), .6 * ss(-.2, -.95, y / R) * ss(.55, .98, r))
    navy = hexc('#2b2450')
    for i in range(12):                          # hour marks
        a = math.radians(30 * i)
        s, k = math.sin(a), -math.cos(a)
        big = i % 3 == 0
        c = mix(c, navy, m_(cap(t, cx + s * R * (.76 if big else .82), cy + k * R * (.76 if big else .82), cx + s * R * .89, cy + k * R * .89, 1.7 if big else .95), .5))
    for sx in (-1, 1):                           # tired eyes
        ex, ey = cx + sx * 8.4, cy - 7.2
        c = mix(c, hexc('#b98a9c'), .75 * m_(arc(t, ex, ey + 1.8, 7.6, 30, 150, 1.0), 1.0))
        c = mix(c, navy, m_(ell(t, ex, ey, 7.7, 8.3), .5))
        white = m_(ell(t, ex, ey, 6.5, 7.1), .5)
        c = mix(c, ramp(np.clip((t.py - ey + 7) / 14, 0, 1), [(0, '#b9c4dc'), (.55, '#ffffff'), (1, '#ffffff')]), white) if False else c * (1 - white[:, None]) + ramp(np.clip((t.py - ey + 7) / 14, 0, 1), [(0, '#b9c4dc'), (.6, '#ffffff'), (1, '#ffffff')]) * white[:, None]
        c = mix(c, hexc('#d85a50'), .55 * white * m_(cap(t, ex + sx * 6, ey + 3, ex + sx * 3.2, ey + 4.6, .35), .4))
        c = mix(c, hexc('#140f26'), white * m_(ell(t, ex - sx * 1.0, ey + 3.0, 2.7, 3.3), .5))
        c = mix(c, hexc('#ffffff'), white * m_(ell(t, ex - sx * 1.0 - .9, ey + 1.9, .9, .9), .4))
        lidline = ey + .4 + sx * (t.px - ex) * .13
        lid = white * m_(t.py - lidline, .5)
        lc = ramp(np.clip((t.py - ey + 8) / 9, 0, 1), [(0, '#ffd9a0'), (.5, '#f0b478'), (1, '#c98452')])
        c = c * (1 - lid[:, None]) + lc * lid[:, None]
        c = mix(c, navy, white * m_(np.abs(t.py - lidline) - .55, .4))
        c = mix(c, navy, m_(cap(t, ex - sx * 5.5, ey - 9.4, ex + sx * 5.5, ey - 10.6, 1.25, .8), .5))
    # twenty past eight: the hands make a droopy moustache
    px, py = cx, cy + 5.2
    sh = lambda ax, ay, bx, by, ra, rb: m_(cap(t, ax, ay + 1.1, bx, by + 1.1, ra, rb), 1.2) * .35
    for (hx, hy, ln) in ((-1, .5, 13), (1, .5, 17.5)):
        n = math.hypot(hx, hy)
        ux, uy = hx / n, hy / n
        bx, by = px + ux * ln, py + uy * ln
        mx, my = px + ux * ln * .55, py + uy * ln * .55 - 1.4
        c = mix(c, hexc('#7a5030'), sh(px, py, bx, by, 2.4, 1.2))
        c = mix(c, navy, m_(cap(t, px, py, mx, my, 1.7, 2.9), .5))
        c = mix(c, navy, m_(cap(t, mx, my, bx, by, 2.9, .7), .5))
        c = mix(c, hexc('#6a62a8'), .8 * m_(cap(t, px + ux * 3, py + uy * 3 - 1.2, mx, my - 1.2, .4, .8), .5))
    c = mix(c, hexc('#3a0c10'), m_(ell(t, px, py - .6, 3.9, 3.7), .5))
    n_ = m_(ell(t, px, py - .6, 3.1, 2.9), .5)
    c = c * (1 - n_[:, None]) + ramp(np.clip((py + 2.6 - t.py) / 6, 0, 1), [(0, '#a5161c'), (.5, '#e8362a'), (1, '#ff8a6a')]) * n_[:, None]
    c = mix(c, hexc('#ffffff'), .9 * m_(ell(t, px - .9, py - 2.0, 1.0, .7), .4))
    # yawn
    c = mix(c, navy, m_(ell(t, cx, cy + 16.2, 4.6, 4.4), .5))
    mo = m_(ell(t, cx, cy + 16.2, 3.7, 3.5), .5)
    c = mix(c, hexc('#7a1626'), mo)
    c = mix(c, hexc('#f07a80'), mo * m_(ell(t, cx, cy + 19, 3.0, 2.2), .5))
    # glass sheen
    c = mix(c, hexc('#ffffff'), .30 * m_(np.abs((x + y * .8) + 24) - 3.2, 1.2) * ss(.93, .8, r))
    return c


def p_back(t):
    cx, cy, R = 98, 21, 20
    x, y = t.px - cx, t.py - cy
    r = np.hypot(x, y) / R
    c = ramp(.62 - .5 * y / R * .5 + .04 * wob(t), RED)
    c = mix(c, hexc('#5e0d16'), .65 * m_(np.abs(r - .74) * R - .9, .8))
    c = mix(c, hexc('#ff8f70'), .55 * m_(np.abs(r - .84) * R - .6, .8) * ss(.3, -.6, y / R))
    hx, hy = cx - KEY0[0] * R, cy - KEY0[2] * R    # brass collar round the key hole
    d = np.hypot(t.px - hx, t.py - hy)
    c = mix(c, hexc('#4c0a14'), .55 * m_(np.hypot(t.px - hx, t.py - hy - 1.0) - 5.4, 1.4))
    ring = ramp(np.clip(.6 - (t.py - hy) / 9, 0, 1), BRASS)
    m = m_(d - 4.3, .6)
    c = c * (1 - m[:, None]) + ring * m[:, None]
    return mix(c, hexc('#2c1604'), m_(d - 2.6, .6))


def p_bell(t):
    f = (t.py - 44) / 32                         # 0 tip .. 1 rim
    c = ramp(light(t, (0, -.7, .85)) + .05 * wob(t, 1.3), BRASS)
    c = mix(c, hexc('#7a4408'), .75 * m_(np.abs(f - .80) - .02, .03))
    c = mix(c, hexc('#fff3a8'), .75 * m_(np.abs(f - .90) - .02, .04) * ss(.3, .8, light(t, (0, -.7, .8))))
    c = mix(c, hexc('#6b3a06'), .55 * ss(.96, 1, f))
    c = mix(c, hexc('#ffffff'), .95 * np.exp(-(((t.px - 77) / 5.5) ** 2 + ((t.py - 57) / 4.5) ** 2)))
    return c


def p_bellin(t):
    r = np.hypot(t.px - 80, t.py - 90) / 9
    return ramp(r, [(0, '#2c1604'), (.6, '#5a2f06'), (.9, '#9a5c0c'), (1, '#c98a18')])


def p_steel(t):
    c = ramp(light(t, (0, -.6, .8)) + .05 * wob(t, 2), STEEL)
    return c


def p_hammer(t):
    c = ramp(light(t, (0, -.6, .8)), STEEL)
    return mix(c, hexc('#2c3044'), .5 * ss(86.5, 84, t.py))


def p_foot(t):
    f = (t.py - 102) / 24
    c = ramp(np.maximum(light(t, (0, -.6, .7)), .32) + .04 * wob(t), BRASS)
    c = mix(c, hexc('#fffbd0'), .8 * np.exp(-(((t.px - 76) / 4) ** 2 + ((t.py - 114) / 3) ** 2)))
    return mix(c, hexc('#8a5208'), .4 * ss(.8, 1, f))


def p_key(t):
    x, y = np.abs(t.px - 112), t.py - 114
    c = ramp(np.clip(.60 - y / 26 + .04 * wob(t, 2), 0, 1), BRASS)
    edge = 11 * (.30 + .70 * np.clip(x / 10.5, 0, 1)) - np.abs(y)         # distance to the flared top / bottom edge
    edge = np.minimum(edge, (14 - x) * 1.1)
    c = mix(c, hexc('#7a4408'), .75 * ss(1.9, .3, edge))
    c = mix(c, hexc('#fff3a8'), .75 * m_(np.abs(edge - 3.0) - .5, .7) * ss(1, -3, y))
    c = mix(c, hexc('#a8640c'), .55 * m_(cap(t, 112, 114, 105, 114, 1.6, .5), 1.2) + .55 * m_(cap(t, 112, 114, 119, 114, 1.6, .5), 1.2))   # pinched middle
    return c


n = 10
at = lambda x, y, z: C + vec(x, y, z)
body = lathe('clock_body', [(1.0, -.82), (1.5, -.48), (1.5, .55)], n, (2, 70, 64, 94), p_body, C, (0, -1, 0), (0, 0, 1), phase=.5 - .5, cap0=(98, 21, 20))
face = lathe('clock_bezel', [(1.5, .55), (1.43, .80), (1.2, .64)], n, (2, 98, 64, 108), p_bezel, C, (0, -1, 0), (0, 0, 1), cap1=(33, 33, 32))


def split_cap(p, paint, name):
    """last face is the flat cap: give it its own part so it is painted separately and with a hard edge"""
    q = Part(name, [p.V[i] for i in p.F[-1]], [tuple(range(len(p.F[-1])))], [p.UV[-1]], paint, False)
    p.F.pop(); p.UV.pop()
    return q


back = split_cap(body, p_back, 'clock_back')
dial = split_cap(face, p_face, 'clock_face')

ax = unit((math.sin(math.radians(36)), 0, math.cos(math.radians(36))))
base = C + ax * 1.72
bell = lathe('bell_L', [(.80, 0), (.63, .50), (0, .84)], 8, (70, 44, 126, 76), p_bell, base, ax, (0, -1, 0), cap0=(80, 90, 9))
bellin = split_cap(bell, p_bellin, 'bell_in_L')
stem = lathe('stem_L', [(.17, 0), (.17, .3)], 3, (92, 82, 98, 100), p_steel, C + ax * 1.45, ax, (0, -1, 0))
foot_ax = unit((.62, 0, -1))
foot = lathe('foot_L', [(.17, 0), (.36, .34), (0, .66)], 5, (70, 102, 96, 126), p_foot, C + foot_ax * 1.38, foot_ax, (0, -1, 0))

ham_stick = lathe('hammer_stick', [(.1, 0), (.1, .95)], 3, (92, 82, 98, 100), None, C + vec(0, 0, 1.42), (0, 0, 1), (0, -1, 0))
ham_head = lathe('hammer_head', [(.27, -.32), (.27, .32)], 5, (100, 84, 126, 98), p_hammer, C + vec(0, 0, 2.42), (1, 0, 0), (0, 0, 1), mirror=True,
                 cap0=(113, 91, 5), cap1=(113, 91, 5))

# the stem leaves the clock at a slant, so it shows from straight behind; the bow sits across its end, tilted
key_a, key_b = C + vec(*KEY0), C + vec(*KEY1)
sl = unit((KEY1[0] - KEY0[0], 0, KEY1[2] - KEY0[2]))              # slant of the stem seen from behind
across = vec(sl[2], 0, -sl[0])
K = [(0, .19), (.62, .42), (.84, .20), (.84, -.20), (.62, -.42), (0, -.19), (-.62, -.42), (-.84, -.20), (-.84, .20), (-.62, .42)]
KV = [key_b + across * u + sl * v for u, v in K]
KF = [(0, 1, 2, 3, 4, 5), (5, 6, 7, 8, 9, 0)]
KU = [[(112 + K[i][0] / .84 * 14, 114 - K[i][1] / .42 * 11) for i in f] for f in KF]


def key_side(front):
    q = Part('key_front' if front else 'key_back', KV, KF, KU, None if front else p_key, False)
    y = np.cross(KV[1] - KV[0], KV[2] - KV[0])[1]
    if (y > 0) == front:
        q.F, q.UV = [tuple(reversed(f)) for f in q.F], [list(reversed(u)) for u in q.UV]
    return q


key_stem = lathe('key_stem', [(.13, 0), (.13, float(np.linalg.norm(key_b - key_a)))], 4, (92, 82, 98, 100), None, key_a, key_b - key_a, (0, 0, 1))
sd = (key_b - key_a) / (key_b - key_a)[1]
key_stem.V = [v + sd * (key_b[1] - .01 - v[1]) if np.dot(v - key_a, sd) > .5 * np.dot(key_b - key_a, sd) else v for v in key_stem.V]   # cut flush with the bow
parts = [body, back, face, dial, bell, bellin, stem, foot, ham_stick, ham_head, key_side(False), key_side(True), key_stem]
parts += [p.mirrored(p.name.replace('_L', '_R')) for p in (bell, bellin, stem, foot)]

TILT = math.radians(15)                       # the hat tables lean hats back by 8-40 degrees; lean forward to meet them
PIV = vec(0, 0, .5)


def lean(v):
    y, z = v[1], v[2] - PIV[2]
    return (v[0], y * math.cos(TILT) - z * math.sin(TILT), PIV[2] + y * math.sin(TILT) + z * math.cos(TILT))


TEXN = 'tt_t_chr_avt_acc_hat_alarmClock.jpg'
bake(parts, HERE + '/' + TEXN, bg='#5e0d16')
for q in parts:
    q.xform(lean)
save('tt_m_chr_avt_acc_hat_alarmClock', parts, TEXN)
