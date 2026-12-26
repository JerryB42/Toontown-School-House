"""Paints the owl textures (soft airbrush + ink line, like the 2003 maps). Run with C:\\Python314\\python.exe"""
import os, math, shutil
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
D = os.path.dirname(os.path.abspath(__file__)); M = D + '/maps/'
R = 'C:/OtherProjects/ToonTownTesting/resources/phase_3/maps/'
SS = 4


def canvas(w, h, col, mode='RGB'): return Image.new(mode, (w * SS, h * SS), col)
def P(w, h, pts): return [(x * w * SS, (1 - y) * h * SS) for x, y in pts]


def soft(im, w, h, shape, col, blur, op=1.0, kind='poly', width=1):
    """paint a blurred stroke or shape onto im"""
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m); p = P(w, h, shape)
    if kind == 'poly': d.polygon(p, fill=255)
    elif kind == 'ell': d.ellipse([p[0][0], p[1][1], p[1][0], p[0][1]], fill=255)
    else:
        d.line(p, fill=255, width=int(width * SS), joint='curve')
        r = width * SS / 2
        for q in p: d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=255)
    if blur: m = m.filter(ImageFilter.GaussianBlur(blur * SS))
    m = m.point(lambda v: int(v * op))
    im.paste(Image.new(im.mode, im.size, col), (0, 0), m)


def curve(p0, p1, p2, n=14):
    return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(p0, p1, p2)) for t in [i / n for i in range(n + 1)]]


def grain(im, amt, seed):
    a = np.asarray(im).astype(float); rng = np.random.RandomState(seed)
    n = Image.fromarray((rng.rand(24, 24) * 255).astype('uint8')).resize(im.size, Image.BICUBIC)
    n = (np.asarray(n).astype(float) / 255 - 0.5) * amt
    if a.ndim == 3: n = n[..., None]
    return Image.fromarray(np.clip(a + n, 0, 255).astype('uint8'))


def save(im, w, h, name): im.resize((w, h), Image.LANCZOS).save(M + name, quality=92)


def vz(z): return 0.02 + 0.96 * (z + 0.45) / 1.65


def head():
    w = h = 128
    im = canvas(w, h, 250, 'L')
    soft(im, w, h, [(0.62, -0.1), (1.1, -0.1), (1.1, vz(0.42)), (0.90, vz(0.36)), (0.74, vz(-0.02))], 112, 11, 0.95)
    soft(im, w, h, [(-0.1, -0.1), (1.1, -0.1), (1.1, vz(-0.30)), (0.45, vz(-0.27)), (-0.1, vz(-0.32))], 120, 6, 0.85)
    # feather flicks, a few soft scallops only
    for a, z in ((0.44, 0.30), (0.52, 0.10), (0.45, -0.08), (0.58, 0.36), (0.66, 0.14)):
        soft(im, w, h, curve((a - 0.035, vz(z + 0.055)), (a, vz(z - 0.075)), (a + 0.035, vz(z + 0.055))), 182, 0.9, 0.6, 'line', 1.6)
    # soft shade on the feathers around the face disc
    rows = [(-0.290, 0.555), (-0.060, 0.735), (0.220, 0.785), (0.500, 0.730), (0.715, 0.570)]
    line = []
    for x, z in DISC:
        wd = np.interp(z, [r[0] for r in rows], [r[1] for r in rows])
        line.append((0.02 + 0.96 * math.degrees(math.asin(min(1, x / wd) ** (1 / 0.92))) / 180, vz(z)))
    soft(im, w, h, line, 150, 2.2, 0.75, 'line', 4)
    soft(im, w, h, line, 110, 0.6, 0.6, 'line', 1.2)
    save(grain(im, 5, 1), w, h, 'owl_head.jpg')


def ears():
    w = h = 64
    im = canvas(w, h, 240, 'L')
    soft(im, w, h, [(0.30, 0.0), (0.70, 0.0), (0.52, 1.0), (0.48, 1.0)], 150, 4, 0.8)
    soft(im, w, h, [(-0.1, 0.84), (1.1, 0.84), (1.1, 1.1), (-0.1, 1.1)], 140, 6, 0.7)
    save(grain(im, 3, 2), w, h, 'owl_ears.jpg')


DISC = [(0, 0.415), (0.105, 0.545), (0.255, 0.622), (0.425, 0.603), (0.560, 0.500), (0.632, 0.330),
        (0.636, 0.150), (0.582, -0.030), (0.465, -0.160), (0.290, -0.232), (0, -0.252)]


def disc():
    """grey, the cream comes from the polygon colour like the other species' neutral muzzles"""
    w = h = 128
    U = lambda x: x / 0.75
    V = lambda z: (z + 0.32) / 1.28
    line = [(U(x), V(z)) for x, z in DISC]
    im = canvas(w, h, 252, 'L')
    soft(im, w, h, line, 150, 5.5, 1, 'line', 7)
    for k in range(-60, 76, 17):      # soft radial feather ticks at the rim
        t = math.radians(k); c, s = math.cos(t), math.sin(t)
        soft(im, w, h, [(U(0.315 + 0.225 * c), V(0.215 + 0.29 * s)), (U(0.315 + 0.285 * c), V(0.215 + 0.36 * s))], 120, 0.8, 0.6, 'line', 1.6)
    soft(im, w, h, [(-0.1, V(-0.34)), (U(0.5), V(-0.34)), (U(0.36), V(-0.17)), (-0.1, V(-0.19))], 130, 5, 0.75)
    soft(im, w, h, line, 92, 0.7, 0.8, 'line', 2.0)
    save(grain(im, 6, 3), w, h, 'owl_disc.jpg')


BEAK = (243, 176, 58); BDARK = (176, 98, 20); INK = (28, 14, 8)
# v of rows: 0 base .98, .84, .70, lip .56, low lip .36, .20, chin .03


def muzzle(e):
    w = h = 128
    im = canvas(w, h, BEAK)
    soft(im, w, h, [(-0.1, 0.93), (1.1, 0.93), (1.1, 1.1), (-0.1, 1.1)], BDARK, 4, 0.75)            # root
    soft(im, w, h, [(0.72, 0.5), (1.1, 0.5), (1.1, 1.1), (0.72, 1.1)], BDARK, 7, 0.6)                 # cheeks
    soft(im, w, h, [(-0.05, 0.72), (0.07, 0.74), (0.10, 0.95), (-0.05, 0.95)], (255, 222, 140), 3, 0.8)  # ridge light
    soft(im, w, h, [(-0.1, 0.54), (0.16, 0.54), (0.10, 0.70), (-0.1, 0.72)], (140, 74, 20), 3.5, 0.7)    # tip
    soft(im, w, h, [(-0.1, -0.1), (1.1, -0.1), (1.1, 0.19), (-0.1, 0.17)], BDARK, 6, 0.95)            # underside
    soft(im, w, h, curve((0.22, 0.86), (0.28, 0.90), (0.33, 0.84)), INK, 0.5, 0.95, 'line', 3.0)       # nostril
    band = [(-0.1, 0.37), (1.1, 0.37), (1.1, 0.56), (-0.1, 0.56)]
    lipw = 2.6
    if e in ('neutral',):
        soft(im, w, h, band, INK, 0.5, 1)
        soft(im, w, h, [(-0.1, 0.36), (0.20, 0.36), (0.27, 0.555), (-0.1, 0.555)], (140, 76, 20), 1.6, 1)
        soft(im, w, h, [(-0.1, 0.56), (1.1, 0.56)], INK, 0.5, 1, 'line', 2.2)
    elif e == 'smile':
        soft(im, w, h, band, (243, 241, 236), 0.3, 1)
        soft(im, w, h, [(-0.1, 0.52), (1.1, 0.52), (1.1, 0.57), (-0.1, 0.57)], (196, 190, 184), 1.2, 0.8)
        soft(im, w, h, [(-0.1, 0.462), (0.95, 0.462)], (176, 172, 168), 0.4, 1, 'line', 1.4)
        for x in (0.0, 0.2, 0.40, 0.60, 0.79): soft(im, w, h, [(x, 0.37), (x, 0.56)], (176, 172, 168), 0.4, 1, 'line', 1.4)
    elif e in ('laugh', 'surprise', 'sad'):
        soft(im, w, h, band, (52, 8, 22), 0.4, 1)
        if e == 'laugh':
            soft(im, w, h, [(-0.1, 0.36), (0.62, 0.36), (0.50, 0.435), (0.25, 0.465), (0.0, 0.45), (-0.1, 0.45)], (206, 62, 92), 0.9, 1)
            soft(im, w, h, [(-0.1, 0.37), (0.02, 0.37), (0.0, 0.44)], (150, 32, 62), 1.2, 0.8)
        if e == 'sad':
            soft(im, w, h, [(-0.1, 0.36), (0.5, 0.36), (0.3, 0.42), (-0.1, 0.43)], (170, 40, 70), 1, 0.9)
    elif e == 'angry':
        soft(im, w, h, band, INK, 0.4, 1)
        soft(im, w, h, [(0.42, 0.40), (0.52, 0.53), (0.86, 0.53), (0.93, 0.47), (0.86, 0.40)], (243, 241, 236), 0.4, 1)
        for x in (0.57, 0.72): soft(im, w, h, [(x, 0.40), (x, 0.53)], (170, 166, 162), 0.4, 1, 'line', 1.3)
    if e != 'neutral':
        for y in (0.565, 0.362): soft(im, w, h, [(-0.1, y), (1.1, y)], INK, 0.5, 1, 'line', lipw)
    soft(im, w, h, [(0.965, 0.33), (0.965, 0.60)], INK, 0.8, 0.9, 'line', 3.5)                       # corner crease
    save(im, w, h, 'owl_muzzle_%s.jpg' % e)


def lashes():
    w, h = 128, 64
    m = Image.new('L', (w * SS, h * SS), 0); d = ImageDraw.Draw(m)
    for x0, x1, ln in ((0.10, 0.12, 0.70), (0.36, 0.42, 0.90), (0.62, 0.71, 0.97), (0.88, 0.965, 0.86)):
        b = 0.024
        c1 = curve((x0 - b, 0.0), (x0 - b * 0.7, ln * 0.55), (x1, ln)); c2 = curve((x1, ln), (x0 + b * 1.2, ln * 0.45), (x0 + b, 0.0))
        d.polygon(P(w, h, c1 + c2), fill=255)
    d.rectangle([0, h * SS * 0.95, w * SS, h * SS], fill=255)
    a = m.filter(ImageFilter.GaussianBlur(0.4 * SS)).resize((w, h), Image.LANCZOS)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 255)); im.putalpha(a); im.save(M + 'owl_lashes.png')


if __name__ == '__main__':
    head(); ears(); disc(); lashes()
    for e in ('neutral', 'smile', 'laugh', 'angry', 'sad', 'surprise'): muzzle(e)
    for f in ('eyes.jpg', 'eyes_a.rgb', 'pupils.jpg', 'pupils_a.rgb'): shutil.copy(R + f, M + f)
