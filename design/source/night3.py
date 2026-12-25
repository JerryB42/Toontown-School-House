# Night shift props and colours, drawn with puffy.py
exec(open(H + 'puffy.py').read())
NIGHT, DEEP, WOOD, BRICK, CREAM, AMBER, YEL, RED, GREEN, ORANGE = '#2b3897', '#161d58', '#8a4d28', '#b32f2a', '#fdf0c6', '#ffb52e', '#ffd21f', '#d92f26', '#3f9f3a', '#ee7a1a'
INKY = '#0a0f33'; BROWN = '#4a2608'
def star(x, y, k=1, c='#ffe98a', o=1): return at(x, y, fill(poly([(0, -9), (2.6, -3), (9, -2.6), (4, 2), (5.6, 8.6), (0, 5), (-5.6, 8.6), (-4, 2), (-9, -2.6), (-2.6, -3)], 1), c, o), 12, k)
def town(blds, base):
    """The town asleep behind everything, with a few windows still lit."""
    R = random.Random(4); s = ''
    for x, w, h, c, r, lean, kind in blds:
        t = base - h; b = poly([(x + lean, t), (x + w + lean * .6, t + 3), (x + w + 5, base + 60), (x - 5, base + 60)], 9); s += puff(b, c, .7, False, .1)
        if kind == 'roof': s += puff(poly([(x - 14 + lean, t + 8), (x + w * .5 + lean * 1.8, t - w * .62), (x + w + 14 + lean, t + 10)], 15), r, .6, False)
        elif kind == 'flat': s += puff(poly([(x - 9 + lean, t - 12), (x + w + 9 + lean, t - 10), (x + w + 7 + lean, t + 10), (x - 8 + lean, t + 9)], 8), r, .5, False)
        else: s += puff(f'M{x-6+lean} {t+8}Q{x+w*.5+lean} {t-w*.95} {x+w+6+lean} {t+9}Z', r, .55, False) + line(f'M{x+w*.5+lean*1.2} {t-w*.42}V{t-w*.42-20}', dark(r, .3), 4)
        n = max(1, int((w - 14) // 25)); gap = (w - n * 15) / (n + 1)
        for yy in range(int(t) + 24, int(base) + 20, 34):
            for k in range(n):
                xx = x + gap + k * (15 + gap) + lean * .6; on = R.random() < .55; q = poly([(xx, yy + 3), (xx + 7.5, yy - 4), (xx + 15, yy + 3), (xx + 15, yy + 20), (xx, yy + 20)], 5)
                s += (fill(q, '#ffc94a', .8, 'filter="url(#b5)"') if on else '') + line(q, dark(c, .55), 5) + fill(q, lg('#fff3a0', '#ffb834') if on else dark(c, .45)) + line(f'M{xx+7.5} {yy}V{yy+20}', dark(c, .55), 2)
    return s
def mug(x, y, k=1, r=0):
    b = 'M-42 -40C-44 0 -40 34 -34 42Q0 54 34 42C40 34 44 0 42 -40Z'
    steam = ''.join(line(f'M{q} -58q-12 -16 0 -30t0 -30', '#ffffff', 9, 'filter="url(#b2)"', .75) for q in (-14, 14))
    return at(x, y, steam + tube('M38 -22C74 -30 76 22 34 24', '#efe2bd', 11) + puff(b, '#f7ecd0', .75, inn=fill('M-50 -8H50V4H-50ZM-50 10H50V15H-50Z', RED)) + fill(el(0, -40, 42, 13), dark('#efe2bd', .3)) + fill(el(0, -41, 40, 11), '#fff9e6') + fill(el(0, -39, 35, 8.5), lg('#4a2410', '#8a4f28')) + fill(el(-9, -41, 12, 2.6), '#c98d5a', .7), r, k)
def donut(x, y, k=1): return at(x, y, puff(el(0, 0, 38, 30), '#d08a45', .7) + puff('M-32 -4C-30 -30 30 -32 32 -6C34 6 24 2 18 10C10 4 4 16 -4 9C-12 14 -18 4 -24 8C-30 8 -33 4 -32 -4Z', '#ff8db4', .5, False) + ''.join(line(f'M{a} {b}l{c} {d}', e, 4) for a, b, c, d, e in ((-20, -10, 6, 4, '#fff3a0'), (-6, -20, 7, 0, '#7fd6ff'), (12, -18, 5, 5, '#fff3a0'), (22, -6, -2, 6, '#7fd6ff'), (-12, 0, 5, 3, '#fff'))) + fill(el(0, -4, 11, 7), '#6b3a14') + fill(el(0, -2, 9, 5), '#3a1c08'), -6, k)
def clock(x, y, r):
    o = fill(el(x, y, r * 1.25), '#ffd877', .45, 'filter="url(#b8)"') + fill(el(x, y, r), rg('#fffdf0', '#fff2c4', '#e8c878')) + line(el(x, y, r * .86), '#b98a3a', r * .16, 'filter="url(#b5)"', .5) + tube(el(x, y, r), AMBER, r * .24)
    for k in range(12): a = math.radians(k * 30); q = .7 if k % 3 else .62; o += line(f'M{x+r*q*math.sin(a):.1f} {y-r*q*math.cos(a):.1f}L{x+r*.79*math.sin(a):.1f} {y-r*.79*math.cos(a):.1f}', '#3a1f0a', r * (.045 if k % 3 else .09))
    return o + line(f'M{x} {y}V{y-r*.56}', '#000', r * .1, 'transform="translate(2 4)" filter="url(#b1)"', .3) + line(f'M{x} {y}V{y-r*.56}', '#3a1f0a', r * .1) + line(f'M{x} {y}H{x+r*.42}', '#3a1f0a', r * .13) + puff(el(x, y, r * .1), RED, .3, False)
def neon(s, x, y, z, c, on=True):
    m = lambda f, w, x_='': f'<text x="{x}" y="{y}" font-family="Impress" font-size="{z}" text-anchor="middle" letter-spacing="1.5" fill="{f}" stroke="{f}" stroke-width="{w}" {J} {x_}>{s}</text>'
    return (m(c, 8, 'filter="url(#b8)" opacity=".9"') + m(c, 5, 'filter="url(#b3)"') + m(c, 2.4) + m(lite(c, .82), .3)) if on else m('#4a5078', 1)
def bulbs(pts, r=6, c='#ffdf6e'): return ''.join(bulb(x, y, c, r) for x, y in pts)
def moon(x, y, r):
    cr = ''.join(fill(el(x + a * r, y + b * r, q * r, q * r * .85), '#d9c287', .75) + line(el(x + a * r, y + b * r, q * r, q * r * .85), '#fffbe0', 2.5, f'transform="translate(1.5 2.5)"', .7) for a, b, q in ((-.52, -.45, .17), (.1, -.68, .11), (.56, -.4, .15), (-.7, .2, .1), (.66, .4, .14), (-.22, .7, .15), (.3, .74, .08)))
    return fill(el(x, y, r * 1.08), '#fff0a0', .6, 'filter="url(#b8)"') + puff(el(x, y, r), '#f8e9b4', 1.1, False, .4, .34, inn=cr)
def stamp(s, x, y, w, c='#cf2a22', rot=-7, z=16): return at(x, y, line(poly([(-w / 2, -12), (w / 2, -12), (w / 2, 12), (-w / 2, 12)], 4), c, 2.8) + t(s, 0, z * .36, z, c, 'middle'), rot)
def cut(n, x, y, w, h, flip=False): return pic(H + 'crew/' + n + '.png', x, y, w, h, flip)
