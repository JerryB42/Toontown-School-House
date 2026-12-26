"""Shoes: Raccoon Slippers. A new shape ('slippers') for the legs models, in all three leg sizes and three LODs,
one shared 128 px texture. Built in a straight foot space (x across, y heel->toe, z up), then bent onto each foot.
Weights: heel/tail/ears-side -> ankle joint, toe/face/ears -> ball joint, cuff shared with the knee joint."""
from kit import *

FUR = [(0, '#34313f'), (.35, '#6a6676'), (.65, '#9c98a6'), (.88, '#c9c6d0'), (1, '#ecebf0')]
LL = 1.16
HW = .325
K = 67.0                                            # atlas px per unit on the upper


# size: heel y, length, leg opening (x, y in world), opening radii, extra cuff height, centre line x (heel, mid, toe), ball y, joints
SIZES = {
    's': dict(y0=-.41, L=1.13, leg=(.213, .03), r=(.225, .27), dz=.00, puff=1.22, ear=.105, cx=(.25, .327, .31), ball=.24),
    'm': dict(puff=1.36, ear=0, y0=-.26, L=1.17, leg=(.22, -.045), r=(.195, .195), dz=.00, cx=(.22, .327, .335), ball=.33),
    'l': dict(puff=1.36, ear=0, y0=-.32, L=1.26, leg=(.215, -.08), r=(.195, .185), dz=.06, cx=(.22, .327, .30), ball=.31),
}
#            toe      toe side  ball      waist     heel side heel
A = [0.0, .62, 1.0, .76, .66, 0.0]
B = [1.0, .92, .66, .34, .07, 0.0]
R2 = [(0, .765, .425), (.50, .72, .42), (.80, .545, .395), (.66, .32, .315), (.54, .095, .29), (0, .04, .29)]
CA = [0, 38, 75, 112, 150, 180]                     # collar angle of each column, 0 = front


def upper_local(ring, i, S):
    """point of half-column i (x >= 0) in foot space scaled to this size"""
    L = S['L']
    ly = S['leg'][1] - S['y0']
    rx, ry = S['r']
    if ring == 0:
        return vec(A[i] * HW * .93, .03 + B[i] * (L - .06), 0)
    if ring == 1:
        return vec(A[i] * HW, B[i] * L, .16)
    if ring == 2:
        a, b, z = R2[i]
        return vec(a * HW, b * L, z)
    k, z = {3: (1.03, .385), 4: (S['puff'], .455), 5: (.78, .545), 6: (S['puff'], .365)}[ring]
    c = math.radians(CA[i])
    return vec(k * rx * math.sin(c), ly + k * ry * math.cos(c), z + S['dz'] )


def q_uv():
    """unroll the medium slipper: rings laid out as nested outlines"""
    S = SIZES['m']
    P = {(r, i): upper_local(r, i, S) for r in range(6) for i in range(6)}
    q = {}
    for i in range(6):
        q[2, i] = P[2, i][:2].copy()
        for r, prev in ((1, 2), (0, 1)):
            d = P[1, i][:2] - P[2, i][:2]
            if i in (0, 5):
                d[0] = 0
            q[r, i] = q[prev, i] + unit(d) * np.linalg.norm(P[r, i] - P[prev, i])
        d = P[3, i][:2] - P[2, i][:2]
        q[3, i] = q[2, i] + unit(d) * max(np.linalg.norm(P[3, i] - P[2, i]), .04)
    return {k: (1 + v[0] * K, 2 + (q[0, 0][1] - v[1]) * K) for k, v in q.items()}


UVQ = q_uv()
CUFF = (62, 0, 92, 24)
TAIL = (96, 0, 127, 62)
SOLE = (62, 66, 20, 56)                              # x0, y0, w, h
EARF, EARB, NOSE = (88, 66, 126, 92), (88, 94, 126, 110), (100, 112, 126, 127)


def p_upper(t):
    x, y = t.px - 1, t.py
    c = ramp(np.clip(light(t, (.15, .25, 1)) * .86 + .05 + .05 * wob(t, 1.1), 0, 1), FUR)
    # combed tufts
    tuft = np.sin(y * .95 + 1.6 * np.sin(x * .75)) * np.sin(x * .55 + y * .22)
    c = c * (1 + .055 * tuft)[:, None]
    # darker saddle down the back of the foot
    c = mix(c, hexc('#5a5666'), .45 * ss(16, 4, x) * ss(46, 60, y) * ss(118, 90, y))
    # ---- face: midline x = 0, nose at the toe tip
    ny, ey, ex = 13.0, 30.5, 10.2
    c = mix(c, hexc('#f7f3ee'), .96 * m_(ell(t, 1 + 8, ey - 0 + 5.5, 19, 8.6, -16) , 1.6))                      # white brow / cheek
    c = mix(c, hexc('#f7f3ee'), .96 * m_(ell(t, 1 + 20, ny + 7, 10, 8.5, 30), 2.2))
    mask = np.minimum(ell(t, 1 + ex + 1.2, ey - 1.2, 9.6, 7.4, 18), ell(t, 1 + 21.5, ey - 7.5, 7.5, 4.4, -38))
    c = mix(c, hexc('#241f2e'), m_(mask, 1.1))
    c = mix(c, hexc('#4b4459'), .6 * blob(t, 1 + ex + 3, ey + 3.4, 6, 2) * m_(mask + 1, 1))
    c = mix(c, hexc('#3a3444'), .95 * m_(cap(t, 1, ey - 3, 1, ey + 17, 2.6, 1.2), 1.0))                        # stripe up the forehead
    mz = m_(ell(t, 1, ny + 4.2, 10.4, 7.4), 1.0)                                                               # muzzle
    c = c * (1 - mz[:, None]) + ramp(np.clip(1 - (ny + 12 - y) / 26, 0, 1), [(0, '#b8aeb4'), (.45, '#efe8e4'), (1, '#ffffff')]) * mz[:, None]
    # sleepy eyes
    eye = ell(t, 1 + ex, ey, 5.3, 5.0)
    c = mix(c, hexc('#0c0912'), m_(eye - 1.0, .5))
    e = m_(eye, .5)
    c = mix(c, hexc('#ffffff'), e)
    c = mix(c, hexc('#120d1a'), e * m_(ell(t, 1 + ex - 1.2, ey - 1.7, 2.5, 2.7), .5))
    c = mix(c, hexc('#ffffff'), e * m_(ell(t, 1 + ex - 2.0, ey - .8, .8, .8), .4))
    ll = ey + .6 - .16 * (t.px - 1 - ex)
    lid = e * m_(ll - y, .5)
    c = c * (1 - lid[:, None]) + ramp(np.clip((y - ey) / 5, 0, 1), [(0, '#6d6580'), (1, '#a9a1bc')]) * lid[:, None]
    c = mix(c, hexc('#0c0912'), e * m_(np.abs(y - ll) - .55, .4))
    # mouth
    c = mix(c, hexc('#4a3a46'), .9 * m_(cap(t, 1, ny - 1, 1, ny - 5, .55), .5))
    c = mix(c, hexc('#4a3a46'), .9 * m_(cap(t, 1, ny - 5, 7.4, ny - 4.0, .6), .5))
    # creases: under the cuff and above the sole
    c = mix(c, hexc('#2a2633'), .55 * m_(np.minimum(np.hypot((t.px - 1) / 1.0, 0) * 0 + 9, 9) - 0, .1) * 0)
    return c


def shade_upper(paint):
    def f(t):
        c = paint(t)
        c = mix(c, hexc('#26222f'), .55 * ss(.055, 0, t.z))                     # contact shadow at the sole
        near = np.hypot(t.x / .20, (t.y - (SIZES['m']['leg'][1] - SIZES['m']['y0'])) / .20)
        return mix(c, hexc('#2a2633'), .42 * ss(1.6, 1.0, near) * ss(.24, .40, t.z))
    return f


def p_cuff(t):
    f = (t.py - CUFF[1]) / 24                                                  # 0 top .. 1 bottom
    c = ramp(np.clip(.95 - .55 * f + .06 * wob(t, 2), 0, 1), [(0, '#7d7590'), (.4, '#cfc8d8'), (.75, '#f6f3f4'), (1, '#ffffff')])
    gx = (t.px + 2.6 * (np.floor(t.py / 5) % 2)) % 5.2 - 2.6
    r = np.hypot(gx, (t.py % 5 - 2.5) * 1.1)
    c = mix(c, hexc('#a79fb8'), .5 * m_(np.abs(r - 2.1) - .35, .5) * ss(-1, 1.6, t.py % 5 - 2.5))
    return mix(c, hexc('#6a6280'), .5 * ss(.10, 0, f) + .45 * ss(.86, 1, f))


def p_lining(t):
    return ramp(np.clip(np.hypot(t.px - 77, t.py - 45) / 12, 0, 1), [(0, '#241f2e'), (.7, '#3f394c'), (1, '#6a6280')])


def p_tail(t):
    f = 1 - (t.py - TAIL[1]) / 62                                              # 0 root .. 1 tip
    u = (t.px - TAIL[0]) / 31
    c = ramp(np.clip(light(t, (0, -.3, 1)) * .75 + .16 + .05 * wob(t, 2), 0, 1), FUR)
    j = f * 62 + 1.5 * np.sin(t.px * .85)
    bands = np.minimum.reduce([np.abs(j - k) - 4.4 for k in (11, 26, 41)] + [57 - 4.0 - j])
    dark = ramp(np.clip(light(t, (0, -.3, 1)), 0, 1), [(0, '#17131f'), (.6, '#2d2738'), (1, '#544c66')])
    m = m_(bands, .9)
    return c * (1 - m[:, None]) + dark * m[:, None]


def p_sole(t):
    c = ramp(np.clip(.5 + .1 * wob(t), 0, 1), [(0, '#4a4352'), (.5, '#6d6476'), (1, '#8d8496')])
    return mix(c, hexc('#3a3444'), .7 * m_(np.abs((t.py % 7) - 3.5) - .7, .6) * ss(1, 3, 20 - (t.px - SOLE[0])))


def p_ear(t):
    u, v = (t.px - EARF[0]) / 38, (t.py - EARF[1]) / 26
    c = ramp(np.clip(.95 - .45 * v, 0, 1), FUR)
    c = mix(c, hexc('#f7f3ee'), .9 * ss(.22, .0, v) + .5 * ss(.2, .05, np.minimum(u, 1 - u)))
    d = ell(t, (EARF[0] + EARF[2]) / 2, EARF[1] + 17, 10, 11.5)
    c = mix(c, hexc('#2a2434'), .95 * m_(d, 1.4))
    return mix(c, hexc('#d98a96'), .55 * m_(ell(t, 107, EARF[1] + 20, 5.5, 7), 2))


def p_earb(t):
    return ramp(np.clip(.62 - .4 * (t.py - EARB[1]) / 16 + .06 * wob(t, 2), 0, 1), FUR)


def p_nose(t):
    c = ramp(np.clip((127 - t.py) / 15, 0, 1), [(0, '#0c0912'), (.6, '#2a2434'), (1, '#4a4258')])
    return mix(c, hexc('#ffffff'), .9 * m_(ell(t, 109, 117.5, 2.6, 1.6, -15), .8))


def slipper(size, lod):
    S = SIZES[size]
    cols = {1000: [0, 1, 2, 3, 4, 5], 500: [0, 1, 2, 3, 5], 250: [0, 2, 3, 5]}[lod]
    rings = {1000: [0, 1, 2, 3], 500: [0, 1, 2, 3], 250: [0, 1, 3]}[lod]
    cuff = {1000: [3, 4, 5], 500: [6, 5], 250: [6, 5]}[lod]
    ring = cols + [-c for c in reversed(cols[1:-1])]          # signed columns, toe -> +x side -> heel -> -x side
    top_scale = {500: 1.0, 250: 1.0}

    def pt(r, c):
        p = upper_local(r, abs(c), S)
        return p * vec(-1 if c < 0 else 1, 1, 1)

    def shell(name, rs, uvf, paint):
        n = len(ring)
        V = [pt(r, c) for r in rs for c in ring]
        F, UV = [], []
        for j in range(len(rs) - 1):
            for i in range(n):
                k = (i + 1) % n                                # columns run clockwise seen from above
                F.append((j * n + k, j * n + i, (j + 1) * n + i, (j + 1) * n + k))
                UV.append([uvf(rs[j], ring[k]), uvf(rs[j], ring[i]), uvf(rs[j + 1], ring[i]), uvf(rs[j + 1], ring[k])])
        return Part(name, V, F, UV, paint, True)

    parts = [shell('slipper', rings, lambda r, c: UVQ[r, abs(c)], shade_upper(p_upper))]
    if cuff:
        lv = {3: 1.0, 4: .5, 5: 0.0} if lod == 1000 else {6: .8, 5: 0.0}
        parts.append(shell('cuff', cuff, lambda r, c: (CUFF[0] + CUFF[2] * 0 + 30 * abs(c) / 5, CUFF[1] + 24 * lv[r]), p_cuff))
    n = len(ring)
    lv_ = [pt(3, c) for c in ring]                            # dark lining closes the opening round the leg
    lm = np.mean(lv_, 0)
    parts.append(Part('lining', lv_, [tuple(reversed(range(n)))], [[(77 + (p[0] - lm[0]) * 50, 45 - (p[1] - lm[1]) * 50) for p in reversed(lv_)]], p_lining, False))
    sv = [pt(0, c) for c in ring]
    parts.append(Part('sole', sv, [tuple(range(n))], [[(SOLE[0] + abs(p[0]) / HW * SOLE[2], SOLE[1] + SOLE[3] * (1 - p[1] / LL)) for p in sv]], p_sole, False))
    L = S['L']
    # ears
    e = [vec(.045, .585 * L, .385), vec(.245, .530 * L, .355), vec(.285, .545 * L, .575), vec(.170, .580 * L, .665), vec(.150, .49 * L, .36)]
    e = [p + vec(0, S['ear'] * L, 0) for p in e]
    fu = [(EARF[0] + 2, EARF[3]), (EARF[2] - 2, EARF[3]), (EARF[2] - 1, EARF[1] + 8), (EARF[0] + 13, EARF[1])]
    x0, y0, x1, y1 = EARB
    if lod == 250:
        ear = Part('ear_L', e[:4], [(1, 0, 3, 2), (2, 3, 0, 1)], [[fu[1], fu[0], fu[3], fu[2]], [(x1, y0), (x0, y0), (x0, y1), (x1, y1)]], p_ear, False)
        parts += [ear]
    else:
        ear = Part('ear_L', e[:4], [(1, 0, 3, 2)], [[fu[1], fu[0], fu[3], fu[2]]], p_ear, False)
        eb = Part('ear_back_L', e, [(4, 1, 2), (4, 2, 3), (4, 3, 0)], [[(x0 + 19, y1), (x1, y1), (x1, y0)], [(x0 + 19, y1), (x1, y0), (x0 + 8, y0)], [(x0 + 19, y1), (x0 + 8, y0), (x0, y1)]], p_earb, False)
        parts += [ear, eb, eb.mirrored('ear_back_R')]
    parts.append(ear.mirrored('ear_R'))
    # nose
    if lod != 250:
        ny = L * 1.0
        nv = [vec(0, ny - .075, .275), vec(.075, ny - .045, .225), vec(0, ny - .005, .150), vec(-.075, ny - .045, .225), vec(0, ny + .022, .235)]
        nu = [(113, 112), (126, 116), (113, 127), (100, 116), (113, 119)]
        f = [(1, 4, 0), (2, 4, 1), (3, 4, 2), (0, 4, 3)]
        parts.append(Part('nose', nv, f, [[nu[i] for i in q] for q in f], p_nose, True))
    # tail: hugs the heel, then flicks up
    pts = [(.05, .17, .055), (-.10, .17, .125), (-.235, .27, .135), (-.285, .43, .10), (-.255, .57, 0)]
    if lod == 500:
        pts = [pts[0], pts[2], pts[4]]
    if lod == 250:
        pts = [pts[1], pts[4]]
    seg = {1000: 4, 500: 4, 250: 3}[lod]
    V, F, UV = [], [], []
    fr = {-.05: 0}
    allp = [(.05, .17), (-.10, .17), (-.235, .27), (-.285, .43), (-.255, .57)]
    cum = [0]
    for a, b in zip(allp, allp[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    rows = []
    for y, z, r in pts:
        k = allp.index((y, z))
        a = allp[max(0, k - 1)]; b = allp[min(4, k + 1)]
        T = unit((0, b[0] - a[0], b[1] - a[1]))
        X = vec(1, 0, 0); Y = np.cross(T, X)
        v = TAIL[3] - 62 * cum[k] / cum[-1]
        row = []
        for i in range(seg if r > 0 else 1):
            an = 2 * math.pi * i / seg - math.pi / 2
            V.append(vec(0, y, z) + r * (math.cos(an) * X + math.sin(an) * Y))
            row.append(len(V) - 1)
        rows.append((row, v))
    for (ra, va), (rb, vb) in zip(rows, rows[1:]):
        for i in range(seg):
            k = (i + 1) % seg
            u = lambda f: TAIL[0] + 31 * (1 - abs(2 * f / seg - 1))
            if len(rb) == 1:
                F.append((ra[i], ra[k], rb[0])); UV.append([(u(i), va), (u(i + 1), va), (u(i + .5), vb)])
            else:
                F.append((ra[i], ra[k], rb[k], rb[i])); UV.append([(u(i), va), (u(i + 1), va), (u(i + 1), vb), (u(i), vb)])
    parts.append(Part('tail', V, F, UV, p_tail, True))
    return parts


def bend(parts, size, side):
    """foot space -> world, plus joint weights"""
    S = SIZES[size]
    J = 'def_right_' if side > 0 else 'def_left_'
    out = []
    for p in parts:
        q = Part(p.name, p.V, p.F, p.UV, None, p.smooth)
        W, V = [], []
        for v in q.V:
            b = v[1] / S['L']
            heel, mid, toe = S['cx']
            cx = heel + (mid - heel) * float(ss(.12, .55, b)) + (toe - mid) * float(ss(.7, 1.0, b))
            if v[2] > .37 and b < .5 and p.name in ('cuff', 'slipper', 'lining'):
                cx = S['leg'][0]
            w = vec(cx + v[0], v[1] + S['y0'], v[2])
            V.append(w)
            k = float(ss(-.09, .09, w[1] - S['ball'])) if p.name not in ('cuff', 'tail', 'lining') else 0.0
            if p.name.startswith('ear'):
                k = float(ss(-.09, .09, .585 * S['L'] + S['y0'] - S['ball']))
            kn = {True: .5}.get(p.name == 'cuff' and v[2] > .5 + S['dz'], .2 if p.name == 'cuff' and v[2] > .43 + S['dz'] else 0)
            d = {}
            if k > .02: d[J + 'ball'] = k
            if 1 - k > .02: d[J + 'ankle'] = (1 - k) * (1 - kn)
            if kn: d[J + 'knee'] = kn
            tot = sum(d.values())
            W.append({a: round(x / tot, 3) for a, x in d.items()})
        q.V, q.W = V, W
        q.name = p.name + ('_right' if side > 0 else '_left')
        if side < 0:
            m = q.mirrored(q.name)
            q = m
        out.append(q)
    return out


TEXN = 'tt_t_chr_avt_acc_sho_raccoonSlippers.jpg'
if __name__ == '__main__':
    bake(slipper('m', 1000), HERE + '/' + TEXN, bg='#6a6676')
    for size in 'sml':
        for lod in (1000, 500, 250):
            sp = slipper(size, lod)
            save('tt_m_chr_avt_acc_sho_raccoonSlippers_%s_%d' % (size, lod), bend(sp, size, 1) + bend(sp, size, -1), TEXN)
