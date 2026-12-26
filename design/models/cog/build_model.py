import bpy, bmesh, math, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
S = 128.0
W, H = 256.0, 128.0

class M:
    def __init__(s, name): s.name, s.v, s.f = name, [], []
    def vert(s, x, y, z): s.v.append((x, y, z)); return len(s.v) - 1
    def face(s, idx, uv, part, aux=None, two=False): s.f.append(dict(i=list(idx), uv=[tuple(u) for u in uv], part=part, aux=aux or [(0, 0)] * len(idx), two=two))

def ring(m, n, z, rx, ry, cx, cy, a0=90, warp=None):
    r = []
    for i in range(n):
        a = math.radians(a0 + 360.0 * i / n)
        zz = z(i) if callable(z) else z
        k = warp(i) if warp else 1
        r.append(m.vert(cx + rx * k * math.cos(a), cy + ry * k * math.sin(a), zz))
    return r

def arc(m, r):
    n = len(r); s = [0]
    for i in range(n):
        a, b = m.v[r[i]], m.v[r[(i + 1) % n]]
        s.append(s[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
    half = s[-1] / 2
    return s, half

def band(m, lo, hi, part, ufun, vfun):
    n = len(lo); sl, hl = arc(m, lo); sh, hh = arc(m, hi)
    for i in range(n):
        j = (i + 1) % n
        if i < n // 2: a, b = i, i + 1; sgn = 1
        else: a, b = i - n, i + 1 - n; sgn = 1
        def s_of(sarr, tot, k): return sarr[k] if k >= 0 else sarr[k + n] - 2 * tot
        q = [(lo[i], a, s_of(sl, hl, a), 0), (lo[j], b, s_of(sl, hl, b) if b != 0 or a >= 0 else 0.0, 0), (hi[j], b, s_of(sh, hh, b) if b != 0 or a >= 0 else 0.0, 1), (hi[i], a, s_of(sh, hh, a), 1)]
        idx = [t[0] for t in q]
        uv = [(ufun(t[1], n), vfun(m.v[t[0]], t[3])) for t in q]
        aux = [(t[2], m.v[t[0]][2]) for t in q]
        for tri in ((0, 1, 2), (0, 2, 3)):
            m.face([idx[k] for k in tri], [uv[k] for k in tri], part, [aux[k] for k in tri])

U6 = {0: 0, 1: .23, 2: .39, 3: .5}
def ucol(k, n):
    t = abs(k) * 6.0 / n
    i = int(math.floor(t)); f = t - i
    o = U6[i] + (U6[min(i + 1, 3)] - U6[i]) * f
    return .002 + (.5 + math.copysign(o, k) if k else .5) * .494

def head():
    m = M('burnout')
    COLZ0, COLZ1, COLV0, COLV1 = -.13, 1.95, 1 / S, 84 / S
    vc = lambda p, t: COLV0 + (p[2] - COLZ0) / (COLZ1 - COLZ0) * (COLV1 - COLV0)
    r0 = ring(m, 6, -.08, .57, .49, 0, -.05)
    r1 = ring(m, 6, .36, .74, .62, 0, -.02)
    r2 = ring(m, 6, 1.12, .54, .50, .03, -.03)
    r3 = ring(m, 6, 1.95, .50, .46, .10, -.08)
    for a, b in ((r0, r1), (r1, r2), (r2, r3)): band(m, a, b, 'col', ucol, vc)
    n = 12
    low = [1.72, 1.46, 1.41, 1.74, 1.31, 1.27, 1.72, 1.45, 1.40, 1.74, 1.54, 1.50]
    ang = [0, 24, 60, 78, 96, 120, 150, 180, 215, 240, 268, 300]
    hexr = lambda d: math.cos(math.pi / 6) / math.cos(math.radians(d % 60 - 30))
    out = [min(1.10, hexr(d) + (.10 if z > 1.7 else .12)) for d, z in zip(ang, low)]
    def cen(z): t = max(0, min(1, (z - 1.12) / .83)); return .03 + .07 * t, -.03 - .05 * t, .54 - .04 * t, .50 - .04 * t
    lo = []
    for i in range(n):
        a = math.radians(90 + ang[i]); z = low[i]; cx, cy, rx, ry = cen(z)
        lo.append(m.vert(cx + rx * out[i] * math.cos(a), cy + ry * out[i] * math.sin(a), z))
    hi = [m.vert(.13 + .53 * math.cos(math.radians(90 + ang[i])), -.09 + .49 * math.sin(math.radians(90 + ang[i])), 2.10 + .05 * math.sin(i * 2.1)) for i in range(n)]
    LV0, LV1 = 86 / S, 114 / S
    vl = lambda p, t: LV0 + (p[2] - 1.12) / (2.15 - 1.12) * (LV1 - LV0)
    band(m, lo, hi, 'lip', ucol, vl)
    c = m.vert(.13, -.09, 1.98)
    sl, hl = arc(m, hi)
    for i in range(n):
        j = (i + 1) % n
        a, b = (i, i + 1) if i < n // 2 else (i - n, i + 1 - n)
        m.face([hi[i], hi[j], c], [(ucol(a, n), 114 / S), (ucol(b, n), 114 / S), ((ucol(a, n) + ucol(b, n)) / 2, 127 / S)], 'crater', [(0, 1), (0, 1), (0, 0)])
    X = lambda px, py: (px / W, py / H)
    t = m.vert(.03, .47, 1.40); l = m.vert(-.13, .43, .80); r = m.vert(.19, .43, .80); f = m.vert(.03, .80, .84); b = m.vert(.03, .60, .60)
    nt, nl, nr, nf, nb = X(160, 126), X(134, 88), X(186, 88), X(160, 90), X(160, 68)
    for tri, uv in (((t, l, f), (nt, nl, nf)), ((t, f, r), (nt, nf, nr)), ((l, b, f), (nl, nb, nf)), ((f, b, r), (nf, nb, nr))):
        m.face(tri, uv, 'nose', [(u[0] * W, u[1] * H) for u in uv])
    k = 5
    fb = m.vert(.13, -.09, 1.99)
    f1 = ring(m, k, 2.42, .31, .31, .13, -.09, 90)
    f2 = ring(m, k, 2.72, .20, .20, .16, -.09, 90)
    ft = m.vert(.30, -.12, 3.16)
    fx = lambda i: 190 + 64.0 * i / k
    for i in range(k):
        j = (i + 1) % k
        a = lambda px, py: X(px, py)
        for idx, uv in (((fb, f1[j], f1[i]), (a((fx(i) + fx(i + 1)) / 2, 64), a(fx(i + 1), 84), a(fx(i), 84))),
                        ((f1[i], f1[j], f2[j]), (a(fx(i), 84), a(fx(i + 1), 84), a(fx(i + 1), 102))), ((f1[i], f2[j], f2[i]), (a(fx(i), 84), a(fx(i + 1), 102), a(fx(i), 102))),
                        ((f2[i], f2[j], ft), (a(fx(i), 102), a(fx(i + 1), 102), a((fx(i) + fx(i + 1)) / 2, 127)))):
            m.face(idx, uv, 'flame', [(u[0] * W, u[1] * H) for u in uv])
    n = 8
    d1 = ring(m, n, .02, 1.00, .88, 0, -.02, 90)
    d2 = ring(m, n, -.17, .25, .21, 0, -.05, 90)
    dx = lambda i: 129 + 126.0 * i / n
    for i in range(n):
        j = (i + 1) % n
        for A, B, p0, p1, part in ((d1, d2, 42, 24, 'dishout'),):
            q = [A[i], B[i], B[j], A[j]] if part == 'dishin' else [A[i], B[i], B[j], A[j]]
            uv = [X(dx(i), p0), X(dx(i), p1), X(dx(i + 1), p1), X(dx(i + 1), p0)]
            for tri in ((0, 2, 1), (0, 3, 2)) if False else ((0, 1, 2), (0, 2, 3)):
                m.face([q[z] for z in tri], [uv[z] for z in tri], part, [(uv[z][0] * W, uv[z][1] * H) for z in tri], True)
    path = [(.82, -.04), (1.10, .14), (1.36, .08), (1.38, -.14), (1.15, -.26), (.62, -.12)]
    ss = []
    for q, (px, pz) in enumerate(path):
        p0 = path[max(q - 1, 0)]; p1 = path[min(q + 1, len(path) - 1)]
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(tx, tz); nx, nz = -tz / L, tx / L
        ss.append([m.vert(px + nx * .055, -.10, pz + nz * .055), m.vert(px - nx * .045, -.10 + .07, pz - nz * .045), m.vert(px - nx * .045, -.10 - .07, pz - nz * .045)])
    for q in range(len(path) - 1):
        for e in range(3):
            g = (e + 1) % 3
            a, b, c1, d = ss[q][e], ss[q][g], ss[q + 1][g], ss[q + 1][e]
            u0, u1 = 129 + 126.0 * q / 5, 129 + 126.0 * (q + 1) / 5; v0, v1 = 12 + e * 3.3, 12 + (e + 1) * 3.3
            uv = [X(u0, v0), X(u0, v1), X(u1, v1), X(u1, v0)]; q4 = [a, b, c1, d]
            for tri in ((0, 1, 2), (0, 2, 3)):
                m.face([q4[z] for z in tri], [uv[z] for z in tri], 'ringh', [(uv[z][0] * W, uv[z][1] * H) for z in tri])
    return m

def mug():
    m = M('burnout_mug')
    n = 7; X = lambda a, b: (a / 64.0, b / 64.0)
    b = ring(m, n, -.26, .20, .20, 0, 0); t = ring(m, n, .26, .25, .25, 0, 0)
    ci = m.vert(0, 0, -.12); cb = m.vert(0, 0, -.26)
    for i in range(n):
        j = (i + 1) % n; u0, u1 = 1 + 62.0 * i / n, 1 + 62.0 * (i + 1) / n
        for idx, uv in (((b[i], b[j], t[j]), (X(u0, 1), X(u1, 1), X(u1, 38))), ((b[i], t[j], t[i]), (X(u0, 1), X(u1, 38), X(u0, 38)))):
            m.face(idx, uv, 'mug', [(u[0] * 64, u[1] * 64) for u in uv])
        a0, a1 = math.radians(90 + 360.0 * i / n), math.radians(90 + 360.0 * (i + 1) / n)
        P = lambda a, r: X(13 + r * math.cos(a), 51 + r * math.sin(a))
        m.face((t[i], t[j], ci), (P(a0, 12), P(a1, 12), X(13, 51)), 'coffee')
        m.face((b[j], b[i], cb), (X(56, 44), X(58, 44), X(57, 46)), 'mugbase')
    path = [(.23, .17), (.43, .12), (.42, -.12), (.20, -.17)]
    ss = []
    for q, (px, pz) in enumerate(path):
        p0 = path[max(q - 1, 0)]; p1 = path[min(q + 1, 3)]; tx, tz = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(tx, tz); nx, nz = -tz / L, tx / L
        ss.append([m.vert(px + nx * .045, 0, pz + nz * .045), m.vert(px - nx * .035, .055, pz - nz * .035), m.vert(px - nx * .035, -.055, pz - nz * .035)])
    for q in range(3):
        for e in range(3):
            g = (e + 1) % 3; idx = [ss[q][e], ss[q][g], ss[q + 1][g], ss[q + 1][e]]
            uv = [X(30 + q * 10, 41 + e * 3), X(30 + q * 10, 44 + e * 3), X(40 + q * 10, 44 + e * 3), X(40 + q * 10, 41 + e * 3)]
            for tri in ((0, 1, 2), (0, 2, 3)): m.face([idx[z] for z in tri], [uv[z] for z in tri], 'mughandle')
    return m

def fix_winding(m, groups):
    import collections
    for parts, mode in groups:
        for f in m.f:
            if f['part'] not in parts: continue
            p = [m.v[i] for i in f['i']]
            e1 = [p[1][k] - p[0][k] for k in range(3)]; e2 = [p[2][k] - p[0][k] for k in range(3)]
            nn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            c = [sum(q[k] for q in p) / 3 for k in range(3)]
            o = mode(c)
            if sum(nn[k] * (c[k] - o[k]) for k in range(3)) < 0:
                for key in ('i', 'uv', 'aux'): f[key] = [f[key][0], f[key][2], f[key][1]]

def tube(path, y):
    def f(c):
        best = None
        for (x0, z0), (x1, z1) in zip(path[:-1], path[1:]):
            d = (x1 - x0, z1 - z0); t = max(0, min(1, ((c[0] - x0) * d[0] + (c[2] - z0) * d[1]) / (d[0] ** 2 + d[1] ** 2)))
            q = (x0 + d[0] * t, y, z0 + d[1] * t); r = sum((a - b) ** 2 for a, b in zip(q, c))
            if best is None or r < best[0]: best = (r, q)
        return best[1]
    return f

def to_egg(ms, path, tex):
    o = ['<CoordinateSystem> { Z-Up }']
    for t, fn in tex.items():
        o.append('<Texture> %s {\n  "%s"\n  <Scalar> format { rgb }\n  <Scalar> wrapu { clamp }\n  <Scalar> wrapv { clamp }\n  <Scalar> minfilter { linear_mipmap_linear }\n  <Scalar> magfilter { linear }\n  <Scalar> envtype { modulate }\n}' % (t, fn))
    for m, t in ms:
        o.append('<Group> %s {' % m.name); vp = {}; vl = []; pl = []
        for f in m.f:
            ids = []
            for i, uv in zip(f['i'], f['uv']):
                k = (i, round(uv[0], 6), round(uv[1], 6))
                if k not in vp:
                    vp[k] = len(vp) + 1
                    vl.append('    <Vertex> %d { %.6f %.6f %.6f <UV> { %.6f %.6f } }' % ((vp[k],) + tuple(m.v[i]) + uv))
                ids.append(vp[k])
            pl.append('  <Polygon> { <TRef> { %s }%s <VertexRef> { %s <Ref> { %s.verts } } }' % (t, ' <BFace> { 1 }' if f['two'] else '', ' '.join(map(str, ids)), m.name))
        o += ['  <VertexPool> %s.verts {' % m.name] + vl + ['  }'] + pl + ['}']
    open(path, 'w').write('\n'.join(o) + '\n')

def to_blender(m, img, col):
    me = bpy.data.meshes.new(m.name); me.from_pydata(m.v, [], [f['i'] for f in m.f])
    uvl = me.uv_layers.new(name='UVMap'); k = 0
    for f in m.f:
        for uv in f['uv']: uvl.data[k].uv = uv; k += 1
    me.validate(); ob = bpy.data.objects.new(m.name, me); col.objects.link(ob)
    me.materials.append(material(m.name, img)); return ob

def material(name, img):
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); t = nt.nodes.new('ShaderNodeTexImage')
    p = os.path.join(HERE, 'maps', img)
    if os.path.exists(p): t.image = bpy.data.images.load(p)
    nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); return mat

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
h, g = head(), mug()
def axis_h(c): return (.05, -.05, c[2])
fix_winding(h, [(('col', 'lip'), axis_h), (('crater',), lambda c: (c[0], c[1], c[2] - 1)), (('nose',), lambda c: (.03, .40, .95)), (('flame',), lambda c: (.16, -.09, 2.5)),
                (('dishout',), lambda c: (0, -.03, 1.0)), (('ringh',), tube([(.82, -.04), (1.10, .14), (1.36, .08), (1.38, -.14), (1.15, -.26), (.62, -.12)], -.10))])
fix_winding(g, [(('mug',), lambda c: (0, 0, c[2])), (('coffee',), lambda c: (c[0], c[1], -9)), (('mugbase',), lambda c: (c[0], c[1], 9)), (('mughandle',), tube([(.23, .17), (.43, .12), (.42, -.12), (.20, -.17)], 0))])
to_egg([(h, 'burnout_head')], os.path.join(HERE, 'burnout-head.egg'), {'burnout_head': 'maps/burnout_head.jpg'})
to_egg([(g, 'burnout_mug')], os.path.join(HERE, 'burnout-mug.egg'), {'burnout_mug': 'maps/burnout_mug.jpg'})
json.dump({m.name: dict(v=m.v, f=m.f) for m in (h, g)}, open(os.path.join(HERE, 'work', 'mesh.json'), 'w'))
print('TRIS', len(h.f), len(g.f), {p: sum(f['part'] == p for f in h.f) for p in set(f['part'] for f in h.f)})
c1 = bpy.data.collections.new('Burnout_export'); sc.collection.children.link(c1)
oh = to_blender(h, 'burnout_head.jpg', c1); og = to_blender(g, 'burnout_mug.jpg', c1)
bj = os.path.join(HERE, 'work', 'body.json')
if os.path.exists(bj):
    B = json.load(open(bj)); c2 = bpy.data.collections.new('Reference_suitA_body_neutral'); sc.collection.children.link(c2)
    for p in B['parts']:
        me = bpy.data.meshes.new(p['name']); me.from_pydata(p['v'], [], p['t']); uvl = me.uv_layers.new(name='UVMap')
        for l in me.loops: uvl.data[l.index].uv = p['uv'][l.vertex_index]
        ob = bpy.data.objects.new(p['name'], me); c2.objects.link(ob); me.materials.append(material(p['name'], p['tex']))
    from mathutils import Matrix
    for ob, key in ((oh, 'head_mat'), (og, 'mug_mat')): ob.matrix_world = Matrix(B[key]).transposed()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'burnout.blend'), relative_remap=True)


