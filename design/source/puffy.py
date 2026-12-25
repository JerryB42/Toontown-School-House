# Drawing the way the game's own menus are drawn: puffy, airbrushed, coloured edges instead of black pen lines
import base64, colorsys, math, os, random, re
PROJECT = __import__('pathlib').Path(__file__).resolve().parents[2].as_posix()
ART = PROJECT + '/design/art/'; FN = 'file:///' + PROJECT + '/resources/phase_3/models/fonts/'
G = []; N = [0]; J = 'stroke-linejoin="round" stroke-linecap="round"'
def uid(): N[0] += 1; return 'p%d' % N[0]
def mix(c, d, t): a, b = [[int(q[i:i+2], 16) for i in (1, 3, 5)] for q in (c, d)]; return '#%02x%02x%02x' % tuple(round(x + (y - x) * t) for x, y in zip(a, b))
def dark(c, t=.5):  # darker and a little richer, like the game's edges
    r, g, b = [int(c[i:i+2], 16) / 255 for i in (1, 3, 5)]; h, l, s = colorsys.rgb_to_hls(r, g, b); return '#%02x%02x%02x' % tuple(round(255 * q) for q in colorsys.hls_to_rgb(h, l * (1 - t), min(1, s * (.5 if l > .8 else 1.05))))
def lite(c, t=.5): return mix(c, '#ffffff', t)
def lg(*c, a=90):
    i = uid(); r = math.radians(a); x, y = math.cos(r) / 2, math.sin(r) / 2
    G.append(f'<linearGradient id="{i}" x1="{.5-x:.2f}" y1="{.5-y:.2f}" x2="{.5+x:.2f}" y2="{.5+y:.2f}">' + ''.join(f'<stop offset="{k/(len(c)-1):.2f}" stop-color="{q}"/>' for k, q in enumerate(c)) + '</linearGradient>'); return f'url(#{i})'
def rg(*c, x=.4, y=.3, r=.75):
    i = uid(); G.append(f'<radialGradient id="{i}" cx="{x}" cy="{y}" r="{r}">' + ''.join(f'<stop offset="{k/(len(c)-1):.2f}" stop-color="{q}"/>' for k, q in enumerate(c)) + '</radialGradient>'); return f'url(#{i})'
def poly(pts, r=30):  # corners rounded by hand-drawn amounts
    n = len(pts); o = ''
    for i in range(n):
        a, b, c = pts[i-1], pts[i], pts[(i+1) % n]; q = b[2] if len(b) > 2 else r
        def to(p): d = math.hypot(p[0]-b[0], p[1]-b[1]); k = min(q / d, .5); return b[0] + (p[0]-b[0]) * k, b[1] + (p[1]-b[1]) * k
        (x0, y0), (x1, y1) = to(a), to(c); o += f'{"L" if o else "M"}{x0:.1f} {y0:.1f}Q{b[0]} {b[1]} {x1:.1f} {y1:.1f}'
    return o + 'Z'
def wonk(x, y, w, h, r=24, s=0, k=5):
    R = random.Random(s); j = lambda: R.uniform(-k, k); return poly([(x + j(), y + j()), (x + w + j(), y + j()), (x + w + j(), y + h + j()), (x + j(), y + h + j())], r)
def el(x, y, a, b=None): b = b or a; return f'M{x-a} {y}A{a} {b} 0 1 1 {x+a} {y}A{a} {b} 0 1 1 {x-a} {y}Z'
def fill(d, c, o=1, x=''): return f'<path d="{d}" fill="{c}" opacity="{o}" {x}/>'
def line(d, c, w, x='', o=1): return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" opacity="{o}" {J} {x}/>'
def at(x, y, s, r=0, k=1): return f'<g transform="translate({x} {y}) rotate({r}) scale({k})">{s}</g>'
def puff(d, c, z=1, shadow=True, top=.16, edge=.52, inn='', rim=1):
    """A soft inflated shape. z is how thick it is."""
    i = uid(); D = dark(c, edge); F = dark(c, .72)
    return ((f'<path d="{d}" transform="translate({3*z} {7*z})" fill="#060a1c" stroke="#060a1c" stroke-width="{4*z}" opacity=".5" filter="url(#b{8 if z > .6 else 3})"/>' if shadow else '')
        + line(d, F, 5 * z * rim, 'filter="url(#b05)"') + f'<clipPath id="{i}"><path d="{d}"/></clipPath><path d="{d}" fill="{lg(lite(c, top), c, dark(c, .1))}"/><g clip-path="url(#{i})">{inn}'
        + line(d, D, 26 * z, f'transform="translate({-5*z} {-7*z})" filter="url(#b{8 if z > .6 else 3})"', .0) + f'<g filter="url(#b{5 if z > .6 else 2})">' + line(d, D, 17 * z, f'transform="translate({-1*z} {-3*z})"', .85)
        + '</g>' + f'<g filter="url(#b{3 if z > .6 else 1})">' + line(d, lite(c, .55), 7 * z, f'transform="translate({7*z} {9*z})"', .62) + '</g>' + line(d, D, 3 * z, 'filter="url(#b05)"') + '</g>')
def dig(d, c, z=1, inn=''):
    """A dug-in area, like the dark panels in the gag shop."""
    i = uid(); return (line(d, lite(c, .5), 5 * z, f'transform="translate({1.5*z} {3*z})" filter="url(#b1)"', .5) + f'<clipPath id="{i}"><path d="{d}"/></clipPath><path d="{d}" fill="{lg(dark(c, .12), c)}"/><g clip-path="url(#{i})">{inn}<g filter="url(#b5)">'
        + line(d, dark(c, .75), 16 * z, f'transform="translate({3*z} {5*z})"', .85) + '</g>' + line(d, dark(c, .7), 4 * z, 'filter="url(#b05)"') + '</g>')
def tube(d, c, w, shadow=True):
    return ((line(d, '#060a1c', w + 5, 'transform="translate(3 7)" filter="url(#b5)"', .5) if shadow else '') + line(d, dark(c, .66), w + 4, 'filter="url(#b05)"') + line(d, dark(c, .28), w) + line(d, c, w * .74, f'transform="translate({-w*.06:.1f} {-w*.09:.1f})" filter="url(#b1)"') + line(d, lite(c, .62), w * .24, f'transform="translate({-w*.13:.1f} {-w*.2:.1f})" filter="url(#b1)"', .95))
def t(s, x, y, z, c='#3a2408', a='start', x_='', f='Impress'): return f'<text x="{x}" y="{y}" font-family="{f}" font-size="{z}" fill="{c}" text-anchor="{a}" {x_}>{s.replace("&", "&amp;")}</text>'
def label(s, x, y, z, c='#ffffff', e='#123', a='start'):  # menu text: flat letters with a soft dark drop, as in the game
    return t(s, x + z * .05, y + z * .09, z, e, a, f'stroke="{e}" stroke-width="{z*.17:.1f}" {J} opacity=".85" filter="url(#b05)"') + t(s, x, y, z, c, a)
def sign(s, x, y, z, c='#ffd42a', e='#1f7a35', a='middle', rot=0):
    """Shop sign letters: big first letter, small capitals after it, each one a bit crooked, with a coloured rim."""
    g = lg(lite(c, .5), c, dark(c, .22)); R = random.Random(s); o = ''
    for k, w in enumerate(s.split(' ')): o += (' ' if k else '') + f'<tspan font-size="{z*1.32:.0f}">{w[0].upper()}</tspan>{w[1:].upper()}'
    m = lambda x_, dx=0, dy=0: f'<text x="{x+dx}" y="{y+dy}" font-family="Impress" font-size="{z}" text-anchor="{a}" letter-spacing="{z*.03:.1f}" {J} {x_}>{o}</text>'
    return f'<g transform="rotate({rot} {x} {y})">' + m(f'fill="#060a1c" stroke="#060a1c" stroke-width="{z*.3:.0f}" opacity=".45" filter="url(#b3)"', 3, 7) + m(f'fill="{e}" stroke="{dark(e, .55)}" stroke-width="{z*.34:.1f}"', 0, 2) + m(f'fill="{e}" stroke="{e}" stroke-width="{z*.24:.1f}"') + m(f'fill="none" stroke="{lite(e, .45)}" stroke-width="{z*.2:.1f}" opacity=".45" filter="url(#b1)" style="clip-path:none"', -1, -3) + m(f'fill="{dark(e, .1)}" stroke="{dark(e, .1)}" stroke-width="{z*.17:.1f}"') + m(f'fill="{dark(c, .5)}" stroke="{dark(c, .5)}" stroke-width="{z*.05:.1f}"', 1, 2) + m(f'fill="{g}" stroke="{c}" stroke-width="{z*.035:.1f}"') + '</g>'
def knob(x, y, r, c, icon, ink=None):
    """Round glossy button with the icon stamped in."""
    d = el(x, y, r); i = uid(); ink = ink or lite(c, .92)
    return (fill(el(x + 3, y + 8, r + 3), '#060a1c', .5, 'filter="url(#b5)"') + fill(el(x, y, r + 4), lg(dark(c, .35), dark(c, .78))) + fill(d, rg(lite(c, .3), c, dark(c, .42), x=.5, y=.78, r=.8)) + f'<clipPath id="{i}"><path d="{d}"/></clipPath><g clip-path="url(#{i})">'
        + line(d, dark(c, .6), r * .2, 'filter="url(#b3)"', .7) + '</g>' + at(x, y, f'<g transform="translate({r*.03} {r*.07})" opacity=".55" filter="url(#b1)">{icon(dark(c, .75))}</g>' + icon(ink), 0, r / 50)
        + fill(f'M{x-r*.8} {y-r*.12}A{r*.84} {r*.84} 0 0 1 {x+r*.8} {y-r*.12}Q{x} {y-r*.52} {x-r*.8} {y-r*.12}Z', lg('#ffffff', lite(c, .6)), .5, 'filter="url(#b05)"'))
def bulb(x, y, c, r=9): return fill(el(x, y, r * 2.2), c, .55, 'filter="url(#b5)"') + fill(el(x, y, r + 2.5), dark(c, .7)) + fill(el(x, y, r), rg(lite(c, .8), c, dark(c, .35))) + fill(el(x - r * .3, y - r * .4, r * .32, r * .22), '#fff', .95)
def inc(n, x, y, w):
    s = open(ART + n + '.svg').read(); vb = [float(q) for q in re.search(r'viewBox="([^"]+)"', s).group(1).split()]; p = uid()
    s = re.sub(r'id="([^"]+)"', lambda m: f'id="{p}{m.group(1)}"', s); s = re.sub(r'url\(#([^)]+)\)', lambda m: f'url(#{p}{m.group(1)})', s); s = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{p}{m.group(1)}"', s)
    return f'<svg x="{x}" y="{y}" width="{w}" height="{w*vb[3]/vb[2]:.0f}" viewBox="{" ".join(map(str, vb))}" overflow="visible">' + s[s.index('>', s.index('<svg')) + 1:s.rindex('</svg>')] + '</svg>'
def pic(f, x, y, w, h, flip=False): b = base64.b64encode(open(f, 'rb').read()).decode(); k = 'webp' if f.endswith('webp') else 'png'; return f'<g{f" transform=\"translate({2*x+w} 0) scale(-1 1)\"" if flip else ""}><image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMax meet" href="data:image/{k};base64,{b}" filter="url(#cast)"/></g>'
def blur(n, d): return f'<filter id="{n}" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="{d}"/></filter>'
DEFS = blur('b05', .55) + blur('b1', 1.1) + blur('b2', 2) + blur('b3', 3) + blur('b5', 5) + blur('b8', 9) + '<filter id="cast" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="4" dy="8" stdDeviation="6" flood-color="#060a1c" flood-opacity=".5"/></filter>'
def page(w, h, body, bg='transparent'): return f'<!doctype html><meta charset="utf-8"><style>@font-face{{font-family:Impress;src:url("{FN}ImpressBT.ttf")}}@font-face{{font-family:Typer;src:url("{FN}vtRemingtonPortable.ttf")}}html,body{{margin:0;background:{bg}}}svg{{display:block}}text{{white-space:pre}}</style><svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{DEFS}{"".join(G)}</defs>{body}</svg>'
# icons, drawn in a 100 wide circle
I = {'stop': lambda c: fill(poly([(-19, -19), (19, -19), (19, 19), (-19, 19)], 7), c), 'play': lambda c: fill(poly([(-15, -24), (26, 0), (-15, 24)], 8), c),
     'again': lambda c: line('M17 -14A22 22 0 1 0 22 6', c, 9) + fill(poly([(27, -30), (25, -3), (2, -12)], 4), c), 'save': lambda c: fill(poly([(-8, -27), (8, -27), (8, -3), (21, -3), (0, 19), (-21, -3), (-8, -3)], 4), c) + line('M-24 15V27H24V15', c, 7),
     'x': lambda c: line('M-17 -17L17 17M17 -17L-17 17', c, 13), 'min': lambda c: line('M-18 10H18', c, 13),
     'server': lambda c: ''.join(fill(poly([(-24, y), (24, y), (24, y + 15), (-24, y + 15)], 5), c) for y in (-26, -7, 12)), 'players': lambda c: fill(el(0, -10, 15), c) + fill(el(-14, -24, 8), c) + fill(el(14, -24, 8), c) + fill('M-26 28Q-24 6 0 6Q24 6 26 28Z', c),
     'accounts': lambda c: line(poly([(-27, -19), (27, -19), (27, 20), (-27, 20)], 7), c, 7) + fill(el(-11, -3, 7), c) + fill('M-21 14Q-20 5 -11 5Q-2 5 -1 14Z', c) + line('M7 -6H18M7 6H18', c, 6)}
