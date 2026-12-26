"""Paints the seven texture sheets by hand-placed soft strokes (PIL + numpy, 4x supersampled).
Run:  C:\\Python314\\python.exe scripts\\paint.py     -> maps/*.jpg, maps/tiles.json"""
import os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MAPS = os.path.join(HERE, '..', 'maps')
S = 4
FONT = 'C:/Windows/Fonts/'


def C(h):
    if not isinstance(h, str):
        return np.array(h, float)
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


class Tile:
    def __init__(s, w, h, base):
        s.w, s.h = w, h
        s.a = np.empty((h * S, w * S, 3))
        s.a[:] = C(base)

    def comp(s, m, col, alpha=1.0, mode='n'):
        m = (m * alpha)[..., None]
        c = C(col)
        if mode == 'n':
            s.a = s.a * (1 - m) + c * m
        elif mode == 'm':
            s.a = s.a * (1 - m) + s.a * c * m
        else:
            s.a = s.a * (1 - m) + (1 - (1 - s.a) * (1 - c)) * m
        return s

    def grad(s, stops, axis='v', box=None, alpha=1.0, mode='n'):
        n = s.h * S if axis == 'v' else s.w * S
        t = (np.arange(n) + .5) / n
        xs = [p[0] for p in stops]
        cs = np.array([C(p[1]) for p in stops])
        g = np.stack([np.interp(t, xs, cs[:, k]) for k in range(3)], 1)
        g = np.repeat(g[:, None], s.w * S, 1) if axis == 'v' else np.repeat(g[None], s.h * S, 0)
        if mode == 'm':
            g = s.a * g
        m = np.ones(s.a.shape[:2])
        if box:
            m = s.mask(lambda d: d.rectangle([v * S for v in box], fill=255))
        m = (m * alpha)[..., None]
        s.a = s.a * (1 - m) + g * m
        return s

    def mask(s, fn, blur=0.0):
        im = Image.new('L', (s.w * S, s.h * S), 0)
        fn(ImageDraw.Draw(im))
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur * S))
        return np.asarray(im, float) / 255

    def blob(s, cx, cy, rx, ry, col, alpha=1.0, soft=1.0, rot=0, mode='n'):
        y, x = np.mgrid[0:s.h * S, 0:s.w * S]
        x = (x + .5) / S - cx
        y = (y + .5) / S - cy
        r = math.radians(rot)
        u = (x * math.cos(r) + y * math.sin(r)) / rx
        v = (-x * math.sin(r) + y * math.cos(r)) / ry
        d = np.sqrt(u * u + v * v)
        inner = 1 - soft
        m = np.clip((1 - d) / max(1 - inner, 1e-3), 0, 1)
        m = m * m * (3 - 2 * m)
        return s.comp(m, col, alpha, mode)

    def poly(s, pts, col, blur=0.3, alpha=1.0, mode='n', out=None, ow=1.5):
        P = [(x * S, y * S) for x, y in pts]
        if out is not None:
            m = s.mask(lambda d: (d.polygon(P, fill=255), d.line(P + P[:2], fill=255, width=int(ow * 2 * S), joint='curve')), blur)
            s.comp(m, out)
        m = s.mask(lambda d: d.polygon(P, fill=255), blur)
        return s.comp(m, col, alpha, mode)

    def disc(s, cx, cy, rx, ry, col, blur=0.3, alpha=1.0, out=None, ow=1.5, mode='n'):
        def E(d, g):
            d.ellipse([(cx - rx - g) * S, (cy - ry - g) * S, (cx + rx + g) * S, (cy + ry + g) * S], fill=255)
        if out is not None:
            s.comp(s.mask(lambda d: E(d, ow), blur), out)
        return s.comp(s.mask(lambda d: E(d, 0), blur), col, alpha, mode)

    def line(s, pts, w, col, blur=0.4, alpha=1.0, mode='n'):
        P = [(x * S, y * S) for x, y in pts]

        def f(d):
            d.line(P, fill=255, width=max(1, int(w * S)), joint='curve')
            for x, y in (P[0], P[-1]):
                r = w * S / 2
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        return s.comp(s.mask(f, blur), col, alpha, mode)

    def rrect(s, box, r, col, blur=0.3, alpha=1.0, mode='n', out=None, ow=1.5):
        def f(g):
            return lambda d: d.rounded_rectangle([(box[0] - g) * S, (box[1] - g) * S, (box[2] + g) * S, (box[3] + g) * S], (r + g) * S, fill=255)
        if out is not None:
            s.comp(s.mask(f(ow), blur), out)
        return s.comp(s.mask(f(0), blur), col, alpha, mode)

    def rim(s, col, w=4, alpha=.8, sides='tblr', mode='n'):
        y, x = np.mgrid[0:s.h * S, 0:s.w * S]
        x = (x + .5) / S
        y = (y + .5) / S
        d = np.full(x.shape, 1e9)
        if 't' in sides: d = np.minimum(d, y)
        if 'b' in sides: d = np.minimum(d, s.h - y)
        if 'l' in sides: d = np.minimum(d, x)
        if 'r' in sides: d = np.minimum(d, s.w - x)
        m = np.clip(1 - d / w, 0, 1)
        m = m * m * (3 - 2 * m)
        return s.comp(m, col, alpha, mode)

    def strokes(s, col, n, axis='v', alpha=.18, seed=1, wide=3.0, length=.6, mode='n'):
        """a handful of broad soft brush strokes, the mottled look of the old painted tiles"""
        r = np.random.default_rng(seed)
        for _ in range(n):
            cx, cy = r.uniform(0, s.w), r.uniform(0, s.h)
            L = (s.h if axis == 'v' else s.w) * length * r.uniform(.5, 1) / 2
            W = wide * r.uniform(.5, 1.2)
            rx, ry = (W, L) if axis == 'v' else (L, W)
            for ox in ((-s.w, 0, s.w) if axis == 'v' else (0,)):
                if abs(cx + ox - s.w / 2) < s.w / 2 + rx:
                    s.blob(cx + ox, cy, rx, ry, col, alpha * r.uniform(.5, 1), 1.0, r.uniform(-8, 8), mode)
        return s

    def text(s, txt, cx, cy, size, col, font='ariblk.ttf', out=None, ow=1.2, blur=.25, sx=1.0, rot=0, shadow=None):
        f = ImageFont.truetype(FONT + font, int(size * S))
        l, t, r, b = f.getbbox(txt)
        pad = 8 * S
        im = Image.new('L', (r - l + 2 * pad, b - t + 2 * pad), 0)
        ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=f, fill=255)
        om = Image.new('L', im.size, 0)
        ImageDraw.Draw(om).text((pad - l, pad - t), txt, font=f, fill=255, stroke_width=int(ow * S), stroke_fill=255)

        def place(i, dx=0, dy=0):
            i = i.resize((max(1, int(i.size[0] * sx)), i.size[1]), Image.LANCZOS)
            if rot:
                i = i.rotate(rot, expand=True, resample=Image.BICUBIC)
            full = Image.new('L', (s.w * S, s.h * S), 0)
            full.paste(i, (int((cx + dx) * S - i.size[0] / 2), int((cy + dy) * S - i.size[1] / 2)))
            return np.asarray(full.filter(ImageFilter.GaussianBlur(blur * S)), float) / 255
        if shadow is not None:
            s.comp(place(om, .8, 1.0), shadow, .8)
        if out is not None:
            s.comp(place(om), out)
        return s.comp(place(im), col)

    def img(s):
        im = Image.fromarray((np.clip(s.a, 0, 1) * 255).astype('uint8'))
        return im.resize((s.w, s.h), Image.LANCZOS)


SHEETS = {}


def sheet(name, size, rows, bg):
    """rows: list of (list of (tilename, Tile)); simple shelf packing with 2px bleed"""
    W, H = size
    A = Image.new('RGB', size, tuple(int(v * 255) for v in C(bg)))
    info, y = {}, 0
    for row in rows:
        x, hh = 0, 0
        for nm, t in row:
            im = t.img()
            a = np.pad(np.asarray(im), ((2, 2), (2, 2), (0, 0)), 'edge')
            assert x + t.w + 4 <= W and y + t.h + 4 <= H, (name, nm, x + t.w + 4, y + t.h + 4)
            A.paste(Image.fromarray(a), (x, y))
            info[nm] = [(x + 2.5) / W, 1 - (y + t.h + 1.5) / H, (x + t.w + 1.5) / W, 1 - (y + 2.5) / H]
            x += t.w + 4
            hh = max(hh, t.h + 4)
        y += hh
    A.save(os.path.join(MAPS, name + '.jpg'), quality=95, subsampling=0)
    SHEETS[name] = info
    print(name, 'used height', y, 'of', H)


def wrapx(t):
    """blend the left/right edges so the tile closes around a barrel"""
    n = 4 * S
    for i in range(n):
        k = .5 * (1 - i / n)
        a, b = t.a[:, i].copy(), t.a[:, -1 - i].copy()
        t.a[:, i] = a * (1 - k) + b * k
        t.a[:, -1 - i] = b * (1 - k) + a * k
    return t


def barrel(t, dark, light, amt=.55, lit=.35):
    """soft round shading across a wrapped tile: light left of centre, dark at the far side"""
    t.blob(t.w * .40, t.h * .5, t.w * .22, t.h * 1.6, light, lit, 1.0, 0, 's')
    t.blob(0, t.h * .5, t.w * .30, t.h * 2, dark, amt, 1.0, 0, 'm')
    t.blob(t.w, t.h * .5, t.w * .34, t.h * 2, dark, amt, 1.0, 0, 'm')
    return t


def metal(w, h, dk, mid, lt, axis='h'):
    t = Tile(w, h, mid)
    t.grad([(0, dk), (.12, mid), (.27, lt), (.36, mid), (.55, dk), (.68, mid), (.78, lt), (.86, mid), (1, dk)], axis)
    return t


# --------------------------------------------------------------- 1 canned laughter
def grin(t, cx, cy, w, h, lip='D8202C', lipd='7A0E1C', face=None):
    """cartoon open laughing mouth"""
    top = [(cx - w / 2 + w * i / 12, cy - h * .5 + h * .16 * math.sin(math.pi * i / 12)) for i in range(13)]
    bot = [(cx + w / 2 * math.cos(math.pi * i / 14), cy - h * .5 + h * math.sin(math.pi * i / 14)) for i in range(1, 14)]
    P = top + bot
    t.poly(P, '4A0A14', .3, out=lipd, ow=3.6)
    t.poly(P, '4A0A14', .3, out=lip, ow=2.5)
    m = t.mask(lambda d: d.polygon([(x * S, y * S) for x, y in P], fill=255), .3)
    keep = t.a.copy()
    t.blob(cx, cy + h * .42, w * .30, h * .34, 'F0687A', 1, .25)
    t.blob(cx - w * .05, cy + h * .30, w * .12, h * .12, 'FFA9B0', .7, 1)
    teeth = [(cx - w * .5, cy - h * .6)] + [(cx - w * .46 + w * .92 * i / 10, cy - h * .5 + h * (.16 * math.sin(math.pi * i / 10) + .26)) for i in range(11)] + [(cx + w * .5, cy - h * .6)]
    t.poly(teeth, 'FFFBEC', .3)
    t.blob(cx, cy - h * .5 + h * .43, w * .5, h * .07, 'B9B7C8', .6, 1)
    for i in range(1, 6):
        x = cx - w * .46 + w * .92 * i / 6
        t.line([(x, cy - h * .5), (x, cy - h * .12)], .7, 'A9A6BC', .3, .8)
    t.a = t.a * m[..., None] + keep * (1 - m[..., None])


def canned():
    lab = Tile(184, 62, 'FFD21E')
    lab.grad([(0, 'FFE24A'), (.5, 'FFCC14'), (1, 'E79A0A')])
    # radiating party stripes behind each design
    for c in (46, 138):
        for k in range(14):
            a = k * math.tau / 14
            b = a + math.tau / 28
            lab.poly([(c, 31), (c + 80 * math.cos(a), 31 + 80 * math.sin(a)), (c + 80 * math.cos(b), 31 + 80 * math.sin(b))], 'FF9A16', .6, .55)
    lab.poly([(88, 0), (96, 0), (96, 62), (88, 62)], 'F08A12', 2.5, .8)
    lab.strokes('FFF3A0', 10, 'v', .22, 3, 4)
    grin(lab, 46, 32, 46, 27)
    lab.text('HA', 126, 21, 22, 'E3242C', out='FFFFFF', ow=1.6, rot=10, shadow='B25208')
    lab.text('HA!', 149, 40, 22, '6A2A9C', out='FFFFFF', ow=1.6, rot=-7, shadow='B25208')
    lab.grad([(0, '7030A0'), (1, '5A2288')], box=(0, 0, 184, 6))
    lab.grad([(0, '7030A0'), (1, '5A2288')], box=(0, 56, 184, 62))
    lab.line([(0, 7), (184, 7)], 1.2, 'A8640A', .5, .7)
    lab.line([(0, 2), (184, 2)], 1.5, 'B57BE0', .6, .8)
    lab.rim('8A4A08', 5, .5, 'tb', 'm')
    for c in (0, 92, 184):
        lab.blob(c, 31, 20, 70, 'B8762C', .55, 1, 0, 'm')
    lab.blob(34, 31, 9, 50, 'FFFFFF', .22, 1)
    wrapx(lab)

    tin = metal(92, 14, '5E6078', 'A3A6BE', 'F6F7FF')
    tin.rim('3C3C58', 4, .55, 'tb')
    tin.line([(0, 5), (92, 5)], 1.6, 'FFFFFF', .8, .5)

    lid = Tile(56, 56, '8A8CA6')
    lid.disc(28, 28, 28, 28, 'B9BCD2', .8)
    lid.blob(20, 19, 24, 22, 'F4F5FF', .9, 1)
    for r, c in ((23, '7D7F9A'), (21.4, 'EEF0FF'), (14, '8C8EA8'), (12.6, 'E6E8FA')):
        lid.comp(lid.mask(lambda d: d.ellipse([(28 - r) * S, (28 - r) * S, (28 + r) * S, (28 + r) * S], outline=255, width=int(1.6 * S)), .5), c, .8)
    lid.blob(42, 42, 16, 16, '6F718E', .5, 1)

    spr = Tile(56, 40, '3DBB3A')           # one ridge of bellows, bright on the crest
    spr.grad([(0, '1C6A2A'), (.25, '37AE38'), (.48, 'A6F05A'), (.56, '7BE04A'), (.8, '2E9A36'), (1, '14522A')])
    spr.strokes('D8FF9A', 6, 'h', .2, 5, 2)
    barrel(spr, '4C8A60', 'FFFFD0', .7, .3)
    wrapx(spr)
    spr2 = Tile(56, 40, 'F08018')
    spr2.grad([(0, '8E3410'), (.25, 'EE7A18'), (.48, 'FFD66A'), (.56, 'FFB43A'), (.8, 'DB6414'), (1, '7A2A10')])
    barrel(spr2, 'A06A60', 'FFFFD0', .7, .3)
    wrapx(spr2)

    mouth = Tile(84, 60, '3E0812')
    mouth.grad([(0, '2A040C'), (.6, '5A0D1A'), (1, '8A1A28')])
    mouth.blob(42, 56, 27, 24, 'D64258', 1, .22)
    mouth.blob(41, 53, 22, 17, 'F47888', 1, .7)
    mouth.line([(42, 42), (42, 60)], 2, 'B8304A', 1, .8)
    mouth.blob(33, 45, 7, 4, 'FFC4C8', .8, 1)
    tp = [(0, 0), (0, 13), (7, 19), (20, 23), (42, 25), (64, 23), (77, 19), (84, 13), (84, 0)]
    mouth.line(tp[1:-1], 3, '200308', 1.2, .8)
    mouth.poly(tp, 'FFFDF2', .3)
    for x, b in ((8, 19), (19, 22), (30.5, 24), (42, 25), (53.5, 24), (65, 22), (76, 19)):
        mouth.line([(x, 2), (x, b)], 1.1, '9C98B4', .5, .85)
    for x in (13.5, 25, 36, 48, 59, 70):
        mouth.blob(x - 1.5, 11, 3, 8, 'FFFFFF', .9, 1)
    mouth.line([(p[0], p[1] - 1) for p in tp[1:-1]], 2.2, 'B4B0CC', 1, .7)
    mouth.grad([(0, '8E2A3C'), (.14, 'FFFFFF'), (1, 'FFFFFF')], mode='m')

    lip = Tile(84, 32, 'D81E2C')          # v: outer(0) crest inner(1)
    lip.grad([(0, '7C0C1C'), (.3, 'D01A28'), (.5, 'FF4A44'), (.62, 'E8242E'), (1, '8A0E1E')])
    lip.strokes('A8101E', 14, 'v', .4, 8, 1.6, .9)
    for x in (20, 62):
        lip.blob(x, 14, 11, 4, 'FFD8CC', .85, 1)
    lip.blob(42, 14, 8, 3, 'FF9A8A', .5, 1)
    sheet('canned_laughter', (256, 256), [[('label', lab)], [('lid', lid), ('spring', spr), ('spring2', spr2)],
                                          [('mouth', mouth), ('lip', lip)], [('tin', tin)]], '5A2288')


# --------------------------------------------------------------- 2 mop bucket
def bucket():
    side = Tile(120, 78, 'FFC814')
    side.grad([(0, 'FFDC3C'), (.35, 'FFC80E'), (1, 'D88A06')])
    side.strokes('FFEE80', 10, 'v', .22, 4, 5, .8)
    side.strokes('D07C04', 8, 'v', .2, 9, 5, .7)
    side.blob(24, 26, 15, 30, 'FFF8B8', .65, 1, 12)
    # moulded rib
    side.line([(0, 12), (120, 12)], 2.4, 'A86404', .9, .6)
    side.line([(0, 14.5), (120, 14.5)], 1.6, 'FFF2A0', .7, .7)
    # caution triangle: a cog leg flying up off a puddle
    side.poly([(60, 21), (92, 71), (28, 71)], 'FF7A12', .3, out='3A2A20', ow=2.6)
    side.poly([(60, 29.5), (84.5, 67.5), (35.5, 67.5)], 'FFF6D8', .4)
    side.blob(60, 66, 16, 3, '58B8E8', .95, .4)
    ink = '33241E'
    side.disc(50.5, 46.5, 3.7, 3.7, ink)
    side.line([(53, 51), (59, 58)], 5.4, ink, .3)
    side.line([(59, 58), (68, 52)], 3.4, ink, .3)
    side.line([(59, 58), (69, 60)], 3.4, ink, .3)
    side.line([(68, 52), (68.5, 48.5)], 2.8, ink, .3)
    side.line([(69, 60), (71, 57)], 2.8, ink, .3)
    side.line([(54, 53), (61, 48)], 2.4, ink, .3)
    side.line([(54, 53), (49, 58)], 2.4, ink, .3)
    side.rim('9A5204', 7, .75)
    end = Tile(56, 78, 'FFC814')
    end.grad([(0, 'FFDC3C'), (.35, 'FFC20E'), (1, 'CC7C06')])
    end.blob(20, 28, 12, 28, 'FFF4A8', .55, 1, 8)
    end.line([(0, 12), (56, 12)], 2.4, 'A86404', .9, .6)
    end.line([(0, 14.5), (56, 14.5)], 1.6, 'FFF2A0', .7, .7)
    end.strokes('D07C04', 6, 'v', .25, 2, 5, .7)
    end.rim('9A5204', 7, .75)
    rim = Tile(120, 14, 'FFD83C')
    rim.grad([(0, 'FFF6B4'), (.4, 'FFD42C'), (1, 'B86E06')])
    rim.strokes('FFFFFF', 4, 'h', .4, 6, 1.5, .4)
    water = Tile(76, 60, '3FA9DC')
    water.grad([(0, '2C86C4'), (1, '6CCBEE')])
    water.line([(6, 22), (24, 18), (44, 23), (66, 17)], 2, 'BDEBFA', 1.1, .8)
    water.line([(12, 40), (30, 36), (52, 42), (70, 37)], 2.4, 'D6F4FC', 1.1, .8)
    r = np.random.default_rng(4)
    for k in range(46):
        a = k / 46 * math.tau
        x, y = 38 + 37 * math.cos(a), 30 + 29 * math.sin(a)
        q = r.uniform(4, 8)
        water.disc(x, y, q, q, 'EAF6FF', .4, out='9CC8E4', ow=.8)
        water.blob(x - q * .3, y - q * .3, q * .7, q * .7, 'FFFFFF', 1, 1)
    foam = Tile(52, 52, 'E4EEFC')
    foam.grad([(0, 'FFFFFF'), (.5, 'EEF5FF'), (1, '9DBCE6')])
    for x, y, q in ((13, 13, 11), (37, 10, 12), (25, 30, 11), (44, 33, 9), (7, 35, 9), (33, 47, 9), (15, 49, 7)):
        foam.blob(x + 1.2, y + 1.6, q * 1.15, q * 1.15, 'A4BFE8', .6, .45)
        foam.blob(x, y, q, q, 'F6FAFF', 1, .35)
        foam.blob(x - q * .3, y - q * .35, q * .55, q * .45, 'FFFFFF', 1, 1)
        foam.blob(x + q * .3, y + q * .45, q * .6, q * .4, 'F6D4F4', .55, 1)
    steel = Tile(60, 56, '8C92B4')
    steel.grad([(0, 'C6CBE6'), (.3, '9AA0C2'), (1, '5A5F84')])
    for x in (13, 24.5, 36, 47.5):
        steel.rrect((x - 3.2, 12, x + 3.2, 45), 3.2, '2C2E4C', .4, out='70769C', ow=1.2)
        steel.line([(x + 3.6, 14), (x + 3.6, 43)], 1, 'E8ECFF', .5, .8)
    steel.line([(4, 4), (56, 4)], 2, 'F2F4FF', 1, .9)
    steel.rim('3C4068', 5, .7)
    plain = Tile(28, 28, '9298BC')
    plain.grad([(0, 'CCD1EC'), (.45, '969CC0'), (1, '565B82')])
    plain.blob(9, 8, 6, 5, 'FFFFFF', .7, 1)
    plain.rim('3C4068', 4, .7)
    wheel = Tile(36, 36, '34343E')
    wheel.disc(18, 18, 18, 18, '484854', .6)
    wheel.blob(13, 11, 10, 8, '8A8AA0', .7, 1)
    wheel.disc(18, 18, 8.5, 8.5, 'B4B9D6', .5, out='22222C', ow=1.5)
    wheel.blob(15.5, 15, 5, 5, 'FFFFFF', .9, 1)
    wheel.disc(18, 18, 2.4, 2.4, '3C4068', .5)
    tread = Tile(20, 28, '3A3A46')
    tread.grad([(0, '22222C'), (.5, '6A6A7C'), (1, '22222C')], 'h')
    knob = Tile(28, 28, 'E02830')
    knob.grad([(0, 'FF5A4A'), (.5, 'DC202C'), (1, '7E0E1E')])
    knob.blob(10, 9, 5.5, 4.5, 'FFE4DC', .95, 1)
    sheet('mop_bucket', (256, 256), [[('side', side), ('end', end), ('foam', foam)],
                                     [('water', water), ('steel', steel), ('wheel', wheel), ('tread', tread), ('plain', plain)],
                                     [('rim', rim), ('knob', knob)]], '9A5204')


# --------------------------------------------------------------- 3 trophy
def trophy():
    dk, md, lt = 'A8620A', 'F2B416', 'FFF6A6'
    cup = Tile(148, 76, md)
    cup.grad([(0, 'C88A0C'), (.10, 'FFD838'), (.20, 'FFF8B8'), (.30, 'FFD028'), (.38, 'E09C10'), (.5, 'FFC81E'), (.62, 'FFD840'), (.72, 'FFFAC4'),
              (.80, 'FFD02A'), (.90, 'CC8A0C'), (1, 'B87A0A')], 'h')
    cup.grad([(0, 'FFFFFF'), (.5, 'FFFFFF'), (1, 'B88850')], mode='m')
    # embossed star on the front
    def star(cx, cy, r, k=.46):
        return [(cx + .66 * (r if i % 2 == 0 else r * k) * math.sin(i * math.pi / 5), cy - (r if i % 2 == 0 else r * k) * math.cos(i * math.pi / 5)) for i in range(10)]
    cup.poly(star(75, 30.5, 22.5), '7A4204', 1.6, .55)
    cup.poly(star(74, 28.5, 21), 'E2242E', .3, out='8A0E18', ow=1.6)
    cup.poly([(74, 28.5)] + star(74, 28.5, 21)[7:10] + star(74, 28.5, 21)[:1], 'FF6A58', .8, .8)
    cup.poly([(74, 28.5)] + star(74, 28.5, 21)[2:5], 'A81420', .8, .7)
    cup.text('1', 74, 29.5, 15, 'FFF8DC', out='7A0A14', ow=1.0, sx=.72)
    cup.rim('7E4606', 6, .55, 'tb')
    cup.line([(0, 6), (148, 6)], 1.6, 'FFFCD8', .7, .8)
    wrapx(cup)
    gold = Tile(60, 30, md)
    gold.grad([(0, 'A8640A'), (.18, 'F4B41A'), (.32, 'FFF6B0'), (.42, 'FFC828'), (.65, 'C67E0C'), (.85, 'F4B820'), (1, 'A8640A')], 'h')
    gold.grad([(0, 'FFFFFF'), (.5, 'FFF4D8'), (1, 'A87040')], mode='m')
    inn = Tile(32, 32, '6E3A06')
    inn.grad([(0, 'E8A616'), (1, '4A2404')])
    wood = Tile(88, 48, '7A3E1C')
    wood.grad([(0, 'A85E30'), (.25, '86441E'), (1, '4C200E')])
    for y, a in ((9, .5), (17, .35), (27, .5), (36, .4), (42, .4)):
        wood.line([(0, y), (24, y + 1.5), (52, y - 1), (88, y + 1)], 1.3, '401A0A', .7, a)
        wood.line([(0, y + 1.8), (24, y + 3.2), (52, y + .8), (88, y + 2.8)], 1, 'C07848', .7, a * .7)
    wood.rim('30120A', 5, .75)
    plaq = Tile(88, 48, '7A3E1C')
    plaq.a = wood.a.copy()
    plaq.rrect((10, 9, 78, 39), 3, 'F6BE28', .3, out='5A2A08', ow=1.8)
    plaq.grad([(0, 'FFF0A0'), (.5, 'F8C028'), (1, 'CC860E')], box=(12, 11, 76, 37), alpha=.8)
    plaq.text('COG OF THE', 44, 18, 8.4, '5A2608', 'ariblk.ttf', sx=.98, blur=.15)
    plaq.text('MONTH', 44, 29, 13, '8E1420', 'ariblk.ttf', sx=1.05, blur=.15)
    for x, y in ((14, 13), (74, 13), (14, 35), (74, 35)):
        plaq.disc(x, y, 1.2, 1.2, '8A5208')
    gear = Tile(64, 64, '9AA2CC')
    gear.grad([(0, 'D6DCF8'), (.45, '9CA4D0'), (1, '5C628E')])
    gear.blob(20, 18, 17, 13, 'FFFFFF', .65, 1, -30)
    gear.comp(gear.mask(lambda d: d.ellipse([11 * S, 11 * S, 53 * S, 53 * S], outline=255, width=2 * S), .8), '4A5080', .75)
    gear.comp(gear.mask(lambda d: d.ellipse([12.4 * S, 12.8 * S, 54.4 * S, 54.8 * S], outline=255, width=int(1.4 * S)), .7), 'F0F3FF', .7)
    gear.disc(32, 32, 9.5, 9.5, '34385E', .4, out='E4E8FF', ow=2)
    gear.blob(33, 35, 7, 6, '6A70A0', .8, 1)
    for k in range(6):
        a = k * math.tau / 6 + .26
        x, y = 32 + 15.6 * math.cos(a), 32 + 15.6 * math.sin(a)
        gear.disc(x, y, 2.2, 2.2, '565C8C', .4)
        gear.blob(x - .7, y - .7, 1.5, 1.5, 'FFFFFF', .9, 1)
    gside = Tile(24, 24, '7077A4')
    gside.grad([(0, 'A8AEDA'), (.5, '7A82B2'), (1, '4A5080')])
    gside.rim('363A64', 4, .5)
    bob = Tile(52, 40, 'FFFFFF')
    bob.grad([(0, 'FF6A54'), (.25, 'EC2430'), (.46, 'B8121E'), (.485, '5A0A14'), (.52, '5A0A14'), (.54, 'FFFFFF'), (.75, 'EEF0FA'), (1, '9094B8')])
    bob.blob(17, 9, 7, 5, 'FFFFFF', .95, 1)
    bob.blob(16, 27, 7, 4, 'FFFFFF', 1, 1)
    barrel(bob, '9A94B8', 'FFFFFF', .6, .1)
    wrapx(bob)
    line = Tile(12, 24, 'EDE6D0')
    line.grad([(0, 'FFFCF0'), (.5, 'E4DCC4'), (1, 'A89C84')], 'h')
    for y in range(1, 24, 5):
        line.line([(0, y + 3), (12, y)], 1.1, '9C8E74', .5, .7)
    sheet('cog_of_the_month', (256, 256), [[('cup', cup), ('gold', gold), ('inside', inn)], [('plaque', plaq), ('wood', wood), ('gearside', gside), ('line', line)],
                                           [('gear', gear), ('bobber', bob)]], '7A4204')


# --------------------------------------------------------------- 4 rooster horn
def rooster():
    head = Tile(128, 76, 'FFF6E4')         # u: 0 = crown, 1 = throat ; v: 0 = back of the neck, 1 = beak
    head.grad([(0, 'FFFFFF'), (.35, 'FFF8E8'), (.7, 'F2DCC4'), (1, 'C49C9C')], 'h')
    r = np.random.default_rng(2)
    for row in range(5):
        y = 70 - row * 12
        for k in range(12):
            x = k * 11.6 + (row % 2) * 5.8
            head.poly([(x - 5, y - 6), (x + 5, y - 6), (x + 4, y + 2), (x, y + 6.5), (x - 4, y + 2)], 'B48A8E', .9, .42)
            head.poly([(x - 4.4, y - 8), (x + 4.4, y - 8), (x + 3.4, y), (x, y + 4.2), (x - 3.4, y)], (1, .985 - x * .0011, .95 - x * .0018), .7, .9)
    head.blob(28, 26, 20, 18, 'FFFFFF', .8, 1)
    head.blob(62, 14, 14, 11, 'FF9C94', .75, 1)      # rosy cheek
    head.rim('B8867C', 6, .5, 't')
    ruff = Tile(64, 60, 'E87820')           # tail of the neck: feather points
    ruff.grad([(0, 'FFFFFF'), (.22, 'FFE27A'), (.5, 'F79A22'), (1, 'A83C10')])
    for x in (0, 16, 32, 48, 64):
        ruff.line([(x, 0), (x, 60)], 2.6, '8A2C0C', 1.0, .7)
        ruff.line([(x + 6, 4), (x + 8, 54)], 1.4, 'FFF2A0', .8, .75)
        ruff.line([(x + 11, 10), (x + 9.5, 50)], 1.2, 'C8560E', .8, .6)
    beak = Tile(64, 48, 'FFB81A')
    beak.grad([(0, 'D87206'), (.3, 'FFAE14'), (.7, 'FFD23C'), (1, 'FFEC88')])
    beak.blob(20, 26, 12, 15, 'FFFBD0', .8, 1, 10)
    beak.strokes('E07C08', 7, 'v', .3, 3, 2.4, .8)
    beak.disc(47, 13, 2.6, 1.7, '7A3A04', .5)
    beak.rim('A85004', 5, .6)
    maw = Tile(48, 48, '8E1424')
    maw.grad([(0, '3A060E'), (.45, '8E1626'), (1, 'E06A5A')])
    maw.blob(24, 8, 18, 14, '1E0206', .8, 1)
    tong = Tile(28, 40, 'F0687A')
    tong.grad([(0, 'C23A52'), (.5, 'F4768A'), (1, 'FFA8B0')])
    tong.line([(14, 2), (14, 30)], 2, 'B8304A', .9, .8)
    tong.blob(9, 30, 4, 6, 'FFE4E4', .9, 1)
    tong.rim('A62A42', 4, .6)
    comb = Tile(64, 56, 'E01E2A')
    comb.grad([(0, 'FF5A46'), (.4, 'E4222E'), (1, '920E20')])
    comb.strokes('FF8A74', 5, 'v', .35, 5, 3, .7)
    comb.strokes('A01020', 6, 'v', .4, 8, 2.4, .7)
    comb.blob(18, 15, 7, 9, 'FFC4B4', .75, 1, 15)
    comb.blob(44, 14, 6, 8, 'FFB4A4', .6, 1, 15)
    comb.rim('700A18', 4, .55)
    eye = Tile(44, 44, 'FFFFFF')
    eye.grad([(0, 'FFFFFF'), (.6, 'FAFAFF'), (1, 'B4B8D8')])
    eye.rim('6A6C90', 6, .75)
    eye.disc(25, 24, 9.4, 11.5, '141018', .4)
    eye.blob(20.6, 18, 3.6, 4.2, 'FFFFFF', 1, .4)
    eye.blob(29, 29.5, 2, 2.2, '6A6A86', .9, .8)
    brass = Tile(60, 24, 'F0B41C')
    brass.grad([(0, '8A5206'), (.18, 'F0AE18'), (.32, 'FFF4A8'), (.42, 'F8BE24'), (.65, 'B4700A'), (.85, 'F0B41C'), (1, '8A5206')], 'h')
    brass.rim('6E3E04', 5, .7, 'tb')
    brass.line([(0, 9), (60, 9)], 1.6, 'FFFBD0', .8, .6)
    bulb = Tile(76, 60, '2B7FD8')
    bulb.grad([(0, '174C9C'), (.3, '2E86E0'), (.55, '3C9CF0'), (1, '123A80')])
    barrel(bulb, '5A5AA0', 'BFE6FF', .7, .35)
    bulb.blob(26, 23, 8, 9, 'FFFFFF', .95, .9)
    bulb.blob(41, 40, 12, 5, '7CC6FF', .5, 1, -10)
    for y in (8, 52):
        bulb.line([(0, y), (76, y)], 1.8, '10306A', .9, .6)
    wrapx(bulb)
    sheet('wake_up_call', (256, 256), [[('head', head), ('ruff', ruff), ('maw', maw)], [('beak', beak), ('comb', comb), ('eye', eye), ('tongue', tong)],
                                       [('bulb', bulb), ('brass', brass)]], '9A3A10')


# --------------------------------------------------------------- 5 wobbly gelatin
def gelatin():
    jel = Tile(144, 72, '4CC82C')         # three lobes wide, v: 0 top edge .. 1 plate
    jel.grad([(0, '58D038'), (.35, '3CB82C'), (.7, '64DA38'), (1, 'CCF868')])
    def embed(kind, x, y, q):
        if kind == 'cherry':
            jel.disc(x, y, q, q, 'E8302C', 1.0, .85)
            jel.blob(x - q * .3, y - q * .4, q * .5, q * .4, 'FFC0A0', .7, 1)
        elif kind == 'orange':
            jel.disc(x, y, q, q * .8, 'FF8A1C', 1.0, .85)
            jel.disc(x, y, q * .76, q * .56, 'FFD860', .7, .85)
            for k in range(6):
                a = k * math.pi / 3
                jel.line([(x, y), (x + q * .75 * math.cos(a), y + q * .55 * math.sin(a))], .8, 'F08A1C', .5, .7)
        else:
            jel.rrect((x - q, y - q * .7, x + q, y + q * .7), 2, 'FFE84A', 1.0, .85)
            jel.blob(x - q * .3, y - q * .3, q * .5, q * .3, 'FFFFD0', .8, 1)
    embed('cherry', 27, 38, 7); embed('orange', 72, 47, 10); embed('pine', 118, 33, 7); embed('cherry', 133, 57, 5); embed('pine', 20, 60, 6); embed('cherry', 83, 25, 5)
    for i in range(3):
        c = 24 + 48 * i
        jel.blob(c - 24, 36, 10, 70, '3E9C48', .75, 1, 0, 'm')
        jel.blob(c + 24, 36, 10, 70, '3E9C48', .75, 1, 0, 'm')
        jel.blob(c - 9, 21, 4.4, 15, 'F2FFD0', .92, .8, 6)
        jel.blob(c - 8, 47, 2.6, 5, 'F2FFD0', .7, .9, 4)
        jel.blob(c + 11, 58, 6, 9, 'E4FF8C', .7, 1)
    jel.rim('E8FFB0', 5, .55, 't')
    jel.rim('EFFF9C', 5, .5, 'b')
    top = Tile(60, 60, '4CC82C')
    top.blob(30, 30, 40, 40, '7BE044', 1, 1)
    top.blob(30, 30, 18, 18, '2A9A2A', .8, 1)
    top.blob(19, 16, 11, 6, 'F4FFD8', .9, 1, -30)
    top.rim('C6F87A', 5, .5)
    plate = Tile(120, 20, 'F4F6FF')        # v: well -> rim
    plate.grad([(0, 'A8B0D4'), (.3, 'E8ECFA'), (.55, 'FFFFFF'), (.62, '3A6CD0'), (.80, '4C80E0'), (.86, 'FFFFFF'), (1, 'D4DAF0')])
    plate.blob(38, 10, 22, 30, 'FFFFFF', .5, 1)
    plate.blob(100, 10, 24, 40, '7480B8', .45, 1, 0, 'm')
    wrapx(plate)
    under = Tile(60, 16, 'C8CEE8')
    under.grad([(0, 'E0E5F8'), (1, '7C86B4')])
    cream = Tile(72, 48, 'FFFDF4')
    cream.grad([(0, 'FFFFFF'), (.55, 'FFF8EA'), (1, 'D8C4D4')])
    for k in range(5):
        x = k * 18 - 10
        cream.line([(x, 50), (x + 12, 24), (x + 28, -2)], 3.4, 'C8AEC8', 1.3, .65)
        cream.line([(x + 5, 50), (x + 17, 24), (x + 33, -2)], 3, 'FFFFFF', 1.1, .95)
    cher = Tile(44, 40, 'DC1A28')
    cher.grad([(0, 'F43A38'), (.5, 'D41626'), (1, '7A0A1C')])
    barrel(cher, '8A4A70', 'FFB0A0', .6, .25)
    cher.blob(15, 12, 5, 4.5, 'FFFFFF', .95, .8)
    cher.blob(25, 32, 9, 3, 'FF7060', .5, 1)
    wrapx(cher)
    stem = Tile(10, 24, '6E8A24')
    stem.grad([(0, 'A8B83C'), (1, '5A5A1A')])
    sheet('wobbly_gelatin', (256, 256), [[('jelly', jel), ('top', top)], [('plate', plate), ('cream', cream)],
                                         [('cherry', cher), ('under', under), ('stem', stem)]], '2A9A2A')


# --------------------------------------------------------------- 6 pucker fish
def fish():
    body = Tile(108, 124, 'FF8E1C')        # u: 0 back .. 1 belly ; v: 0 lips .. 1 tail
    body.grad([(0, 'E8560E'), (.22, 'FF7E16'), (.45, 'FFA026'), (.62, 'FFCE5A'), (.78, 'FFF0B4'), (1, 'FFF8DC')], 'h')
    for row in range(9):                     # soft scale arcs
        y = 16 + row * 12.5
        for k in range(6):
            x = 6 + k * 12 + (row % 2) * 6
            pts = [(x + 6.4 * math.cos(a), y + 6.8 * math.sin(a)) for a in np.linspace(0, math.pi, 9)]
            body.line(pts, 1.3, 'BC3E08', .6, .55 * (1 - k / 7.5))
            body.line([(p[0], p[1] - 1.7) for p in pts[2:7]], 1.2, 'FFE08A', .7, .6 * (1 - k / 7))
    # purple wavy bands
    for y, a in ((46, .95), (76, .95), (102, .95)):
        body.poly([(0, y - 6), (20, y - 7), (42, y - 3), (57, y + 1), (62, y + 4), (55, y + 6), (38, y + 5), (18, y + 7), (0, y + 7)], '7A2C9C', .5, a)
        body.poly([(0, y - 3.4), (18, y - 4.4), (36, y - 1.6), (48, y + 1), (34, y + 1), (16, y), (0, y)], 'B264D4', 1.0, .8)
    body.blob(22, 24, 11, 9, 'FFF4C0', .75, 1, 20)
    body.blob(62, 28, 14, 13, 'FF6E5A', .7, 1)          # puffed cheek
    body.blob(57, 22, 5, 4, 'FFE8D8', .8, 1)
    for k in range(5):
        body.line([(82, 40 + k * 15), (108, 43 + k * 15)], 1.6, 'E0B878', 1, .5)
    body.rim('A83808', 7, .6, 'tb')
    lips = Tile(88, 48, 'E8305A')
    lips.grad([(0, '94102E'), (.3, 'E42C56'), (.52, 'FF7A96'), (.7, 'DC2450'), (.86, '7A0A28'), (1, '22040E')])
    lips.strokes('A81238', 18, 'v', .42, 7, 1.5, .7)
    for x in (12, 32, 56, 76):
        lips.blob(x, 23, 6, 4, 'FFF0F0', .85, 1)
    wrapx(lips)
    eye = Tile(48, 48, 'FFFFFF')
    eye.grad([(0, 'FFFFFF'), (.55, 'FFFFFF'), (1, 'B8BCE0')])
    eye.rim('70749C', 7, .7)
    eye.disc(27, 25, 11, 12.5, '3C9C3C', .5, out='1C5A2C', ow=1)
    eye.disc(28, 25, 6.8, 8.4, '10101A', .4)
    eye.blob(23.6, 19.5, 3.8, 4.2, 'FFFFFF', 1, .4)
    lid = Tile(28, 24, 'F06A12')
    lid.grad([(0, 'FFA03A'), (.6, 'EA6410'), (1, 'A23606')])
    fin = Tile(64, 56, '8A34AC')             # v: 0 tips .. 1 root
    fin.grad([(0, 'E49CFA'), (.35, 'B050D4'), (.75, '7A2C9C'), (1, '4C186A')])
    for k in range(7):
        x = 4 + k * 9.4
        fin.line([(x, 0), (32 + (x - 32) * .75, 56)], 2, '561C78', .8, .75)
        fin.line([(x + 3, 0), (32 + (x + 3 - 32) * .75, 50)], 1.5, 'F0B8FF', .8, .7)
    fin.rim('46145E', 3.5, .6)
    sheet('pucker_fish', (256, 256), [[('body', body), ('lips', lips)], [('eye', eye), ('fin', fin), ('lid', lid)]], '7A2C9C')


# --------------------------------------------------------------- 7 vending machine
def vending():
    red, rd, rl = 'D8202A', '7C0C18', 'FF6A54'
    fr = Tile(136, 156, red)
    fr.grad([(0, 'EE3A36'), (.4, 'D41E2A'), (1, '9A1020')])
    fr.strokes('FF7460', 8, 'v', .22, 3, 6, .7)
    fr.blob(8, 40, 9, 60, 'FF9A80', .5, 1)
    # glass window with shelves
    X0, Y0, X1, Y1 = 11, 10, 92, 108
    fr.rrect((X0, Y0, X1, Y1), 5, '1E2A5C', .3, out='F2E6C8', ow=4.2)
    fr.comp(fr.mask(lambda d: d.rounded_rectangle([(X0 - 4.2) * S, (Y0 - 4.2) * S, (X1 + 4.2) * S, (Y1 + 4.2) * S], 9 * S, outline=255, width=S), .5), '6A0A14', .8)
    fr.grad([(0, '16204C'), (.35, '2A3C80'), (.62, '3C58A6'), (1, '3C58A6')], box=(X0 + 1, Y0 + 1, X1 - 1, Y1 - 1), alpha=.9)
    cans = ['2FA8E8', 'FFC81E', '4CC43A', 'F07A1C', 'C04AD8', 'F4F0E4', 'E8303A']
    r = np.random.default_rng(12)
    for row in range(3):
        yb = Y0 + 31 + row * 31
        for k in range(5):
            if (row, k) in ((1, 3),):       # one slot already empty
                fr.blob(X0 + 9 + k * 15.8, yb - 10, 6, 11, '0E1638', .7, 1)
                continue
            c = C(cans[(row * 3 + k * 2) % 7])
            x = X0 + 9 + k * 15.8
            w, h = 6, 21
            if row == 1:                    # snack bags
                pts = [(x - 6.4, yb - 20), (x - 3, yb - 18.4), (x, yb - 20), (x + 3, yb - 18.4), (x + 6.4, yb - 20), (x + 5.4, yb - 10), (x + 6.6, yb), (x - 6.6, yb), (x - 5.4, yb - 10)]
                fr.poly(pts, c, .3, out=c * .35, ow=1)
                fr.disc(x, yb - 9.5, 3.6, 3.6, 'FFF8E0', .3)
                fr.blob(x + .4, yb - 9.2, 2.4, 2.4, c * .6, .9, .6)
            else:
                fr.rrect((x - w, yb - h, x + w, yb), 2.4, c, .3, out=c * .35, ow=1)
                fr.rrect((x - w, yb - h, x + w, yb - h + 3), 1.5, 'D8DCF0', .3)
                fr.poly([(x - w, yb - 7), (x + w, yb - 13), (x + w, yb - 8), (x - w, yb - 2.4)], 'FFFFFF', .4, .85)
            fr.blob(x - 3, yb - 11, 1.8, 9, 'FFFFFF', .85, 1)
            fr.blob(x + 5, yb - 9, 3, 11, c * .25, .6, 1)
        fr.rrect((X0 + 1, yb + .5, X1 - 1, yb + 4.2), 1, 'B4BCDC', .3, out='141C42', ow=.8)
        fr.line([(X0 + 2, yb + 1.3), (X1 - 2, yb + 1.3)], 1, 'FFFFFF', .4, .8)
        for k in range(5):
            fr.rrect((X0 + 6 + k * 15.8, yb + 1.4, X0 + 12 + k * 15.8, yb + 4), .6, 'FFE24A', .25)
    m = fr.mask(lambda d: d.rounded_rectangle([X0 * S, Y0 * S, X1 * S, Y1 * S], 5 * S, fill=255))
    gl = fr.mask(lambda d: (d.polygon([(18 * S, 108 * S), (62 * S, 10 * S), (76 * S, 10 * S), (32 * S, 108 * S)], fill=255),
                            d.polygon([(38 * S, 108 * S), (82 * S, 10 * S), (87 * S, 10 * S), (43 * S, 108 * S)], fill=255)), 1.0)
    fr.comp(m * gl, 'D8F0FF', .26)
    # coin panel
    fr.rrect((102, 14, 128, 104), 4, 'B0B6D2', .3, out='5A0A16', ow=2)
    fr.grad([(0, 'DCE1F6'), (.5, 'AEB4D2'), (1, '787EA4')], box=(103, 15, 127, 103), alpha=.85)
    fr.rrect((106, 20, 124, 33), 2, '1C3A24', .3, out='565C80', ow=1.2)
    fr.text('25', 115, 26.4, 10, '7CFF6A', 'arialbd.ttf', blur=.3)
    for j in range(3):
        for i in range(2):
            x, y = 110.5 + i * 9, 42 + j * 9
            fr.rrect((x - 3.2, y - 3, x + 3.2, y + 3), 1.4, 'F8F2DC', .3, out='585E84', ow=1)
            fr.blob(x + 1, y + 1.6, 2.4, 1.6, 'C0A890', .8, 1)
    fr.rrect((107, 69, 123, 79), 2, 'F4B820', .3, out='7A4A06', ow=1.2)
    fr.rrect((114, 70.4, 116.4, 77.6), 1, '2A1404', .25)
    fr.disc(115, 91, 6, 6, 'E8303A', .3, out='585E84', ow=1.6)
    fr.blob(113, 88.6, 2.6, 2.2, 'FFE8E0', .95, 1)
    # hatch
    fr.rrect((14, 121, 122, 145), 5, '180C1C', .4, out='E4D4B4', ow=3.4)
    fr.comp(fr.mask(lambda d: d.rounded_rectangle([10.6 * S, 117.6 * S, 125.4 * S, 148.4 * S], 8 * S, outline=255, width=S), .5), '5A0812', .8)
    fr.grad([(0, 'FFFFFF'), (.8, 'FFFFFF'), (.9, '7A6A80'), (1, '40303C')], box=(15, 122, 121, 144), alpha=.0)
    fr.blob(68, 143, 50, 7, '5A3A50', .9, 1)
    fr.text('PUSH', 68, 129, 9, 'C8B8D0', 'ariblk.ttf', blur=.3)
    fr.rim(rd, 7, .8)
    side = Tile(76, 156, red)
    side.grad([(0, 'EC3834'), (.4, 'CC1C28'), (1, '8C0E1C')])
    side.poly([(0, 96), (20, 82), (48, 78), (76, 62), (76, 84), (48, 100), (20, 104), (0, 118)], 'FFF2D4', .4, out='7C0C18', ow=1.6)
    side.poly([(0, 106), (20, 95), (48, 91), (76, 75), (76, 84), (48, 100), (20, 104), (0, 118)], 'F4B424', .6, .95)
    side.rrect((9, 10, 67, 146), 6, 'FFFFFF', 1.2, .0)
    side.comp(side.mask(lambda d: d.rounded_rectangle([8 * S, 9 * S, 68 * S, 147 * S], 7 * S, outline=255, width=2 * S), .7), '6E0A16', .75)
    side.comp(side.mask(lambda d: d.rounded_rectangle([9.8 * S, 11 * S, 69.8 * S, 149 * S], 7 * S, outline=255, width=int(1.4 * S)), .7), 'FF8A74', .6)
    side.blob(22, 38, 11, 28, 'FFA48E', .6, 1, 10)
    side.strokes('8C0E1C', 6, 'v', .25, 5, 5, .7)
    side.rim(rd, 7, .8)
    back = Tile(48, 40, '5C6088')
    back.grad([(0, '7E84AC'), (1, '3C4064')])
    for k in range(5):
        back.rrect((9, 6 + k * 6, 39, 8.8 + k * 6), 1.3, '1E2040', .35)
        back.line([(10, 10 + k * 6), (38, 10 + k * 6)], .9, 'B8BEE0', .5, .7)
    back.rim('26284A', 5, .7)
    sign = Tile(136, 40, 'FFE24A')
    sign.grad([(0, 'FFF6A8'), (.45, 'FFDC34'), (1, 'F0940E')])
    sign.blob(68, 18, 62, 20, 'FFFFFF', .55, 1)
    sign.text('SNACKS', 68, 20.5, 25, 'D81E2C', out='FFFFFF', ow=1.4, shadow='8A3A08', sx=1.02)
    sign.rim('B4560A', 5, .8)
    for k in range(12):                     # bulbs
        x = 6 + k * 11.3
        for y in (3.6, 36.4):
            sign.disc(x, y, 1.9, 1.9, 'FFFFFF', .4, out='C06A0C', ow=.7)
    trim = Tile(64, 20, 'F4E8CC')
    trim.grad([(0, 'FFFFF4'), (.5, 'EADAB6'), (1, 'A08468')])
    trim.strokes('FFFFFF', 4, 'h', .4, 3, 2, .5)
    trim.rim('80604A', 3, .5, 'tb')
    top = Tile(48, 40, 'E8482C')
    top.grad([(0, 'FF8A5A'), (.6, 'DC3428'), (1, 'A01820')])
    top.blob(16, 12, 14, 8, 'FFD8B8', .7, 1, -10)
    top.rim('7C0C18', 6, .6)
    foot = Tile(24, 20, '4A4C68')
    foot.grad([(0, '262844'), (.4, '686C92'), (1, '303250')])
    cord = Tile(12, 24, '34344A')
    cord.grad([(0, '1C1C2C'), (.4, '8488A8'), (1, '1C1C2C')], 'h')
    plug = Tile(28, 28, '50546E')
    plug.grad([(0, '9CA0C0'), (.5, '585C7C'), (1, '2A2C44')])
    plug.rim('1E2036', 4, .6)
    prong = Tile(10, 16, 'FFD860')
    prong.grad([(0, 'FFF4B0'), (1, 'C8860E')])
    can = Tile(72, 40, '2FA8E8')
    can.grad([(0, 'C4C8E0'), (.08, 'F4F6FF'), (.12, '7A80A4'), (.15, '38B0F0'), (.6, '2298DC'), (.86, '1874B4'), (.89, '6A7094'), (.94, 'F0F2FF'), (1, '8A90B0')])
    can.poly([(0, 26), (36, 13), (72, 26), (72, 32), (36, 20), (0, 32)], 'FFFFFF', .5, .95)
    can.text('FIZZ', 36, 22, 11, 'FFE438', out='123C74', ow=1.1)
    barrel(can, '6A6AA8', 'FFFFFF', .7, .25)
    wrapx(can)
    canend = Tile(28, 28, 'C0C4DC')
    canend.disc(14, 14, 14, 14, 'D8DCF0', .6)
    canend.blob(10, 9, 8, 7, 'FFFFFF', .9, 1)
    canend.disc(14, 15, 4, 3, '8086A8', .5, out='F4F6FF', ow=1)
    canend.rim('747A9C', 4, .6)
    sheet('vending_machine', (256, 256), [[('front', fr), ('side', side), ('cord', cord), ('prong', prong)],
                                          [('sign', sign), ('back', back), ('top', top)],
                                          [('can', can), ('trim', trim), ('canend', canend), ('plug', plug), ('foot', foot)]], '7C0C18')


if __name__ == '__main__':
    os.makedirs(MAPS, exist_ok=True)
    for f in (canned, bucket, trophy, rooster, gelatin, fish, vending):
        f()
    json.dump(SHEETS, open(os.path.join(MAPS, 'tiles.json'), 'w'), indent=1)
    W = Image.new('RGB', (4 * 516, 2 * 516), (128, 128, 128))
    for i, n in enumerate(SHEETS):
        im = Image.open(os.path.join(MAPS, n + '.jpg'))
        W.paste(im.resize((512, 512 * im.size[1] // im.size[0]), 0), ((i % 4) * 516, (i // 4) * 516))
    W.save(os.path.join(HERE, '..', 'work', 'maps.png'))
