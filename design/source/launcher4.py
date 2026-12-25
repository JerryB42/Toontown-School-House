import os, sys
H = os.path.dirname(os.path.abspath(__file__)) + '/'; exec(open(H + 'night3.py').read())
o = town([(58, 84, 92, '#3b3f94', '#7a3a78', 5, 'roof'), (150, 70, 142, '#35508f', '#a2492f', -6, 'flat'), (560, 92, 118, '#50388c', '#2f6a86', 6, 'dome'), (650, 78, 170, '#3a4a9c', '#9a3f55', -5, 'roof'), (728, 60, 110, '#2f5f86', '#6a3f8c', 4, 'flat')], 262)
o += town([(812, 70, 78, '#4a3b90', '#a2492f', -5, 'roof'), (1050, 74, 96, '#35508f', '#7a3a78', 5, 'dome')], 250)
# ---- the time card rack
o += puff(poly([(770, 238, 40), (900, 232, 40), (1130, 236, 50), (1146, 560, 40), (1130, 716, 56), (800, 722, 50)]), BRICK, 1.5)
o += puff(poly([(44, 262, 56), (420, 246, 60), (800, 258, 56), (812, 480, 40), (802, 676, 56), (560, 684, 24), (548, 722, 30), (290, 726, 30), (276, 686, 24), (40, 680, 56)]), NIGHT, 1.5, inn=''.join(star(x, y, k, '#9fb0ff', .7) for x, y, k in ((60, 430, .6), (794, 420, .7), (52, 610, .5), (330, 672, .5), (742, 672, .6))))
o += dig(poly([(70, 290, 36), (774, 286, 36), (778, 656, 36), (68, 662, 36)]), '#4a2716', 1, inn=''.join(line(f'M60 {y}Q420 {y-8} 790 {y+3}', '#2a1208', 3, '', .5) for y in range(300, 660, 23)) + fill(el(420, 350, 330, 120), '#ffb84a', .42, 'filter="url(#b8)"') + fill(el(420, 520, 330, 100), '#ff9a3a', .22, 'filter="url(#b8)"'))
o += line('M92 294Q200 312 310 296T530 296T752 292', '#120a20', 3) + bulbs([(118, 301), (184, 306), (250, 303), (330, 297), (398, 304), (464, 304), (540, 297), (606, 304), (674, 303), (730, 297)], 5.5)
A = [('jerry', 'Fancy Rollo', '15 laff', '#c4342c', 'duck', 1, ''), ('mainaccount', 'Captain Bebop', '137 laff', '#24795a', 'cat', 1, ''), ('nightowl', 'Lady Violet', '48 laff', '#6b43b5', 'rabbit', 0, 'On shift'),
     ('alt-2', "Good ol' Loopy", '61 laff', '#2f62c4', 'monkey', 0, ''), ('coffee', 'Master Peppy', '33 laff', '#b8542a', 'bear', 0, ''), None]
def lip(y): return puff(poly([(74, y, 12), (420, y - 5, 60), (772, y - 1, 12), (774, y + 30, 12), (420, y + 27, 60), (72, y + 32, 12)]), WOOD, .8, inn=''.join(line(f'M70 {y+q}Q420 {y+q-6} 780 {y+q}', '#3c1c0a', 2, '', .45) for q in (9, 16, 23)))
for row in range(2):
    for k in range(3):
        a = A[row * 3 + k]; x, y = 96 + k * 227, 320 + row * 176; s = row * 3 + k + 11; i = uid()
        if a and a[5]: y -= 9
        d = wonk(x, y, 206, 156, 15, s, 4)
        if not a:
            o += puff(d, '#e6cf96', .55) + line(wonk(x + 12, y + 12, 182, 126, 12, 3, 3), '#a8854a', 3, 'stroke-dasharray="10 9"') + knob(x + 103, y + 55, 28, GREEN, lambda c: line('M0 -22V22M-22 0H22', c, 14)) + t('New account', x + 103, y + 118, 21, BROWN, 'middle'); continue
        n, tn, laff, c, img, on, note = a; e = dark(c, .72)
        if on: o += line(d, '#ffd95a', 22, 'filter="url(#b8)"', 1) + line(d, '#fff0a0', 7)
        holes = ''.join(fill(el(x + 84 + q * 12, y + 46, 3), '#8a6a34') for q in range(10))
        o += puff(d, CREAM, .6, inn=fill(f'M{x-12} {y-14}H{x+220}V{y+34}H{x-12}Z', lg(lite(c, .12), dark(c, .18))) + line(f'M{x-12} {y+35}H{x+220}', dark(c, .5), 2.5) + holes + ''.join(line(f'M{x-6} {q}H{x+216}', '#cdb27a', 1.5, '', .6) for q in (y + 74, y + 98, y + 122)) + fill(el(x + 54, y + 96, 56), c, .4, 'filter="url(#b8)"'))
        o += f'<clipPath id="{i}"><path d="M{x-40} {y-60}H{x+240}V{y+152}H{x-40}Z"/></clipPath><g clip-path="url(#{i})">' + cut(img, x - 32, y - 24, 178, 252) + '</g>'
        o += label(n, x + (178 if on else 196), y + 25, 22 if len(n) < 9 else 15.5 if on else 17.5, '#fff', e, 'end')
        f, _, r = tn.partition(' '); o += t(f, x + 194, y + 71, 17.5, BROWN, 'end') + t(r, x + 194, y + 94, 17.5, BROWN, 'end')
        o += stamp(note, x + 156, y + 119, 80) if note else t(laff, x + 194, y + 119, 15.5, '#7a5524', 'end')
        if on: o += knob(x + 200, y + 8, 16, GREEN, lambda c: line('M-20 0L-5 16L22 -16', c, 14))
    o += lip(464 + row * 176 - 6)
o += knob(330, 700, 17, AMBER, lambda c: fill(poly([(14, -24), (-26, 0), (14, 24)], 8), c), '#7a2d00') + label('1 of 2', 414, 707, 20, '#ffe98a', INKY, 'middle') + knob(498, 700, 17, AMBER, I['play'], '#7a2d00')
# ---- the punch clock
o += dig(poly([(850, 262, 26), (1104, 260, 26), (1108, 372, 26), (852, 375, 26)]), '#1b1440', 1, inn=fill('M960 240L1040 240L950 390H870Z', '#8f8cf0', .13))
o += label('Fancy and Captain', 870, 299, 24, '#ffd95a', '#0a0620') + label('Clocking in 2 toons', 870, 325, 17, '#fff', '#0a0620') + bulb(880, 349, '#3fe65f', 6.5) + label('Toon Valley is open', 895, 355, 16, '#cfd4ff', '#0a0620')
o += clock(980, 176, 66)
o += dig(el(980, 520, 122), '#1a2470', 1, inn=''.join(star(x, y, k) for x, y, k in ((890, 450, .7), (1064, 444, .8), (1078, 580, .6), (884, 590, .8), (980, 410, .5)))) + tube(el(980, 520, 124), '#39406e', 17) + bulbs([(980 + 124 * math.cos(math.radians(q)), 520 + 124 * math.sin(math.radians(q))) for q in range(9, 360, 24)], 5.5)
o += moon(980, 520, 93) + sign('Play', 980, 543, 58, '#ffc21f', '#22307f', rot=-4)
o += dig(poly([(872, 664, 18), (1092, 662, 18), (1094, 705, 18), (870, 707, 18)]), '#1b1030', .7) + neon('open all night', 982, 693, 26, '#ff4fa0')
o += knob(1090, 226, 14, AMBER, I['min'], '#fffbe0') + knob(1126, 238, 14, RED, I['x'])
# ---- things on the front edge
o += at(652, 694, puff(poly([(-58, -16), (56, -18), (58, 16), (-58, 17)], 14), RED, .5) + label('Remove', 0, 7, 19, '#fff', '#5c0d08', 'middle'), -2)
o += mug(806, 676, .92, 2) + donut(98, 700, .85) + inc('logo', 150, 4, 510)
open(H + 'launcher4.html', 'w', encoding='utf-8').write(page(1180, 740, o, sys.argv[1] if len(sys.argv) > 1 else 'transparent'))
