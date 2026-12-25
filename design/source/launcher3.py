import os, sys
H = os.path.dirname(os.path.abspath(__file__)) + '/'; exec(open(H + 'puffy.py').read())
BLUE, GREEN, ORANGE, YEL, RED, PUR, PINK, SKY = '#2f6be0', '#4fb52c', '#f58220', '#ffd21f', '#e8322a', '#8a55dc', '#ee5fb0', '#22a7f0'
o = ''
# ---- sculpted body: orange card rack on the left, blue machine on the right
o += puff(poly([(770, 226, 50), (900, 210, 60), (1130, 222, 60), (1146, 560, 40), (1128, 716, 60), (800, 722, 50)]), BLUE, 1.5)
o += puff(poly([(44, 262, 56), (420, 246, 60), (800, 258, 56), (812, 480, 40), (802, 676, 56), (560, 684, 24), (548, 722, 30), (290, 726, 30), (276, 686, 24), (40, 680, 56)]), ORANGE, 1.5)
o += dig(poly([(70, 290, 40), (774, 286, 40), (778, 654, 40), (68, 660, 40)]), '#d95a10', 1)
# ---- one coloured square for every account, like choosing a toon in the game
A = [('jerry', 'Fancy Rollo', '15 laff', '#f0423c', 't_duck_wave', 1, ''), ('mainaccount', 'Captain Bebop', '137 laff', '#62c43a', 't_cat_think', 1, ''), ('nightowl', 'Lady Violet', '48 laff', PUR, 't_rabbit_run', 0, 'Playing'),
     ('alt-2', 'Good ol\' Loopy', '61 laff', '#3b9cf2', 't_monkey_dance', 0, ''), ('coffee', 'Master Peppy', '33 laff', PINK, 't_bear_neutral', 0, ''), None]
S = {'t_duck_wave': (8, -2, 150), 't_cat_think': (4, -2, 170), 't_rabbit_run': (0, -2, 170), 't_monkey_dance': (4, -2, 170), 't_bear_neutral': (6, -2, 170)}
for k, a in enumerate(A):
    x, y = 92 + k % 3 * 229, 308 + k // 3 * 173
    if not a:
        d = wonk(x, y, 206, 154, 34, 41, 7); o += puff(d, '#ffc21f', 1) + knob(x + 103, y + 62, 31, GREEN, lambda c: line('M0 -22V22M-22 0H22', c, 14)) + label('New account', x + 103, y + 131, 21, '#fff', '#7a3a00', 'middle'); continue
    n, tn, laff, c, img, on, note = a; d = wonk(x, y, 206, 154, 34, k + 20, 7); i = uid(); e = dark(c, .74)
    if on: o += line(d, '#fff27a', 20, 'filter="url(#b5)"', .9) + line(d, '#fff6b0', 11)
    o += puff(d, c, 1, inn=fill(el(x + 66, y + 92, 78), lite(c, .55), .55, 'filter="url(#b8)"'))
    dx, dy, w = S[img]; o += f'<clipPath id="{i}"><path d="M{x-40} {y-40}H{x+230}V{y+76}H{x-40}Z{wonk(x+7, y+4, 192, 142, 30, k+20, 6)}"/></clipPath><g clip-path="url(#{i})">' + pic(ART + img + '.webp', x - (30 if 'duck' in img else 34), y - 22, 168 if 'duck' in img else 200, 262 if 'duck' not in img else 206) + '</g>'
    o += label(n, x + 194, y + 42, 22 if len(n) < 9 else 18, '#fff36b', e, 'end')
    f, _, r = tn.partition(' '); o += label(f, x + 194, y + 74, 16.5, '#fff', e, 'end') + label(r, x + 194, y + 94, 16.5, '#fff', e, 'end') + label(laff, x + 194, y + 122, 15, '#fff', e, 'end')
    if on: o += knob(x + 196, y + 3, 17, GREEN, lambda c: line('M-20 0L-5 16L22 -16', c, 14))
    if note: o += at(x + 162, y + 144, puff(poly([(-46, -13), (46, -15), (47, 13), (-46, 14)], 13), GREEN, .45) + label(note, 0, 6, 16, '#fff', '#0d3f12', 'middle'), -3)
# ---- lower lip: pages and remove
o += knob(330, 696, 18, YEL, lambda c: fill(poly([(14, -24), (-26, 0), (14, 24)], 8), c), '#a33a00') + label('1 of 2', 414, 703, 20, '#fff', '#7a2d00', 'middle') + knob(498, 696, 18, YEL, I['play'], '#a33a00')
# ---- the screen and the big button
o += dig(poly([(850, 252, 30), (1104, 248, 30), (1108, 366, 30), (852, 370, 30)]), '#12307c', 1, inn=fill('M960 230L1040 230L950 390H870Z', '#5b8cf0', .16))
o += label('Fancy and Captain', 872, 292, 24, '#fff36b', '#071640') + label('Opens 2 games', 872, 319, 17.5, '#fff', '#071640') + bulb(882, 344, '#3fe65f', 7) + label('Toon Valley is open', 898, 350, 16.5, '#cfe4ff', '#071640')
o += fill(el(980, 532, 146), '#fff27a', .28, 'filter="url(#b8)"') + tube(el(980, 532, 124), '#a9b8d8', 20) + ''.join(bulb(980 + 124 * math.cos(a), 532 + 124 * math.sin(a), '#ffe14a', 5.5) for a in [math.radians(q) for q in range(0, 360, 24)])
o += fill(el(980, 532, 110), lg('#0a4a12', '#052a08')) + fill(el(980, 528, 102), rg('#b4ff7a', '#3fc935', '#137a1c', x=.5, y=.76, r=.8)) + line(el(980, 528, 100), '#0a5a14', 9, 'filter="url(#b3)"', .7) + fill('M896 506A88 88 0 0 1 1064 506Q980 462 896 506Z', lg('#ffffff', '#b4ff7a'), .5, 'filter="url(#b1)"') + sign('Play', 980, 556, 62, YEL, '#0d4f98', rot=-4)
# ---- window buttons
o += knob(1090, 214, 15, '#ffb31a', I['min'], '#fffbe0') + knob(1128, 226, 15, RED, I['x'])
# ---- remove sits on the rack edge, logo and the crew in front
o += at(748, 688, puff(poly([(-62, -17), (60, -19), (62, 17), (-62, 18)], 15), RED, .5) + label('Remove', 0, 7, 19, '#fff', '#5c0d08', 'middle'), -2)
o += inc('logo', 150, 4, 520)
open(H + 'launcher3.html', 'w', encoding='utf-8').write(page(1180, 740, o, sys.argv[1] if len(sys.argv) > 1 else 'transparent'))
