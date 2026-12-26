"""Draws every picture the launcher and admin panel windows use, at every size.

    python make_art.py <folder to write to> 100 125 ... [names of the only pictures to redo]

Needs Pillow, and a Chromium browser started with --headless=new --remote-debugging-port=9333
--allow-file-access-from-files. The windows themselves need neither.
"""
import base64, io, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, H)
exec(open(H + 'night3.py').read())
from cdp import Page
from PIL import Image, ImageChops, ImageFilter

src = open(H + 'panel3.py').read()
exec(src[src.index('def houses'):src.index('for k, (n, st, job')].replace('e8453a', 'b83a32'))
DEFS += ('<filter id="lamp" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="38"/></filter><filter id="hot" color-interpolation-filters="sRGB"><feComponentTransfer>' + ''.join(f'<feFunc{c} type="linear" slope="1.1" intercept=".035"/>' for c in 'RGB') + '</feComponentTransfer></filter>'
         '<filter id="cold" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values=".22"/><feComponentTransfer>' + ''.join(f'<feFunc{c} type="linear" slope=".72"/>' for c in 'RGB') + '</feComponentTransfer></filter>')
BLUE = '#2f4fa0'
COLORS = ['#c4342c', '#24795a', '#6b43b5', '#2f62c4', '#b8542a', '#a23a7a']
parts = []


def part(name, w, h, s, pad=0, window=None, x=0, y=0):
    """A picture. With a window it stays at x, y in that window and is cut to its outline."""
    if window:
        x0, y0 = x // 4 * 4, y // 4 * 4
        w, h, x, y = -(-(x + w - x0) // 4) * 4, -(-(y + h - y0) // 4) * 4, x0, y0
    else:
        s, w, h = at(pad, pad, s), w + 2 * pad, h + 2 * pad
    parts.append((name, x, y, w, h, s, pad, window))


def states(name, w, h, s, pad=0, window=None, x=0, y=0, off=False):
    part(name, w, h, s, pad, window, x, y)
    part(name + '-hover', w, h, f'<g filter="url(#hot)">{s}</g>', pad, window, x, y)
    if off:
        part(name + '-off', w, h, f'<g filter="url(#cold)">{s}</g>', pad, window, x, y)


def box(x, y, w, h, r): return poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], r)


def grain(x, y, w, h, step=17, c='#3c1c0a', o=.4): return ''.join(line(f'M{x} {q}Q{x+w/2} {q-7} {x+w} {q+3}', c, 2.5, '', o) for q in range(y, y + h, step))


def paper(d, x, y, w, head, c, inn=''):
    """A time card: cream paper, coloured strip with punched holes."""
    return puff(d, CREAM, .6, inn=fill(f'M{x-20} {y-20}H{x+w+20}V{y+head}H{x-20}Z', lg(lite(c, .12), dark(c, .18))) + line(f'M{x-20} {y+head}H{x+w+20}', dark(c, .5), 2.5) + inn)


ICONS = dict(I)
ICONS.update({
    'names': lambda c: fill(poly([(-28, -14), (12, -14), (30, 2), (12, 18), (-28, 18)], 5), c) + fill(el(13, 2, 4.5), '#fff6d6'),
    'commands': lambda c: line('M-24 -18L-4 0L-24 18', c, 11) + line('M2 20H26', c, 11),
    'world': lambda c: line(el(0, 0, 25), c, 8) + line(el(0, 0, 10, 25), c, 6) + line('M-24 0H24', c, 6),
    'back': lambda c: fill(poly([(14, -24), (-26, 0), (14, 24)], 8), c),
    'plus': lambda c: line('M0 -22V22M-22 0H22', c, 14),
    'check': lambda c: line('M-20 0L-5 16L22 -16', c, 14),
    'heal': lambda c: fill('M0 27C-40 0 -30 -26 -13 -26C-5 -26 0 -20 0 -14C0 -20 5 -26 13 -26C30 -26 40 0 0 27Z', c),
    'gags': lambda c: fill('M-30 4H30L20 24H-20Z', c) + fill('M-28 -1C-30 -14 -16 -16 -13 -22C-6 -32 8 -30 12 -22C18 -16 30 -14 28 -1Z', c),
    'kick': lambda c: line('M2 -24H-24V24H2', c, 9) + line('M-6 0H18', c, 9) + fill(poly([(12, -16), (32, 0), (12, 16)], 4), c),
    'ban': lambda c: line(el(0, 0, 24), c, 9) + line('M-16 -16L16 16', c, 9),
    'folder': lambda c: fill('M-28 -20H-6L2 -12H28V22H-28Z', c, 1, 'stroke="%s" stroke-width="5" stroke-linejoin="round"' % c)})


# ---------------------------------------------------------------- launcher

def lip(y): return puff(poly([(74, y, 12), (420, y - 5, 60), (772, y - 1, 12), (774, y + 30, 12), (420, y + 27, 60), (72, y + 32, 12)]), WOOD, .8, inn=grain(70, y + 9, 710, 20, 7, o=.45))


MUG = mug(806, 676, .92, 2)
REMOVE = at(652, 694, puff(poly([(-58, -16), (56, -18), (58, 16), (-58, 17)], 14), RED, .5) + label('Remove', 0, 7, 19, '#fff', '#5c0d08', 'middle'), -2)


def launcher(on):
    o = town([(58, 84, 92, '#3b3f94', '#7a3a78', 5, 'roof'), (150, 70, 142, '#35508f', '#a2492f', -6, 'flat'), (560, 92, 118, '#50388c', '#2f6a86', 6, 'dome'), (650, 78, 170, '#3a4a9c', '#9a3f55', -5, 'roof'), (728, 60, 110, '#2f5f86', '#6a3f8c', 4, 'flat')], 262)
    o += town([(812, 70, 78, '#4a3b90', '#a2492f', -5, 'roof'), (1050, 74, 96, '#35508f', '#7a3a78', 5, 'dome')], 250)
    o += puff(poly([(770, 238, 40), (900, 232, 40), (1130, 236, 50), (1146, 560, 40), (1130, 716, 56), (800, 722, 50)]), BRICK, 1.5)
    o += puff(poly([(44, 262, 56), (420, 246, 60), (800, 258, 56), (812, 480, 40), (802, 676, 56), (560, 684, 24), (548, 722, 30), (290, 726, 30), (276, 686, 24), (40, 680, 56)]), NIGHT, 1.5, inn=''.join(star(x, y, k, '#9fb0ff', .7) for x, y, k in ((60, 430, .6), (794, 420, .7), (52, 610, .5), (330, 672, .5), (742, 672, .6))))
    o += dig(poly([(70, 290, 36), (774, 286, 36), (778, 656, 36), (68, 662, 36)]), '#4a2716', 1, inn=grain(60, 300, 730, 360, 23, '#2a1208', .5) + fill(el(420, 350, 330, 120), '#ffb84a', .42, 'filter="url(#b8)"') + fill(el(420, 520, 330, 100), '#ff9a3a', .22, 'filter="url(#b8)"'))
    o += line('M92 294Q200 312 310 296T530 296T752 292', '#120a20', 3) + bulbs([(118, 301), (184, 306), (250, 303), (330, 297), (398, 304), (464, 304), (540, 297), (606, 304), (674, 303), (730, 297)], 5.5)
    o += dig(poly([(850, 262, 26), (1104, 260, 26), (1108, 372, 26), (852, 375, 26)]), '#1b1440', 1, inn=fill('M960 240L1040 240L950 390H870Z', '#8f8cf0', .13)) + clock(980, 176, 66)
    o += dig(el(980, 520, 122), '#1a2470', 1, inn=''.join(star(x, y, k) for x, y, k in ((890, 450, .7), (1064, 444, .8), (1078, 580, .6), (884, 590, .8), (980, 410, .5)))) + tube(el(980, 520, 124), '#39406e', 17)
    ring = [(980 + 124 * math.cos(math.radians(q)), 520 + 124 * math.sin(math.radians(q))) for q in range(9, 360, 24)]
    o += bulbs(ring, 5.5) if on else ''.join(fill(el(x, y, 8), '#1a1e3c') + fill(el(x, y, 5.5), rg('#9aa0b8', '#5a6080', '#343a58')) for x, y in ring)
    o += moon(980, 520, 93) + dig(poly([(872, 664, 18), (1092, 662, 18), (1094, 705, 18), (870, 707, 18)]), '#1b1030', .7) + neon('open all night', 982, 693, 26, '#ff4fa0', on)
    o += knob(1090, 226, 14, AMBER, I['min'], '#fffbe0') + knob(1126, 238, 14, RED, I['x'])
    return o + lip(458) + lip(634) + REMOVE + MUG + donut(98, 700, .85) + inc('logo', 150, 4, 510)


part('launcher-on', 1180, 740, launcher(True), window='launcher')
part('launcher-off', 1180, 740, launcher(False), window='launcher')
part('launcher-lip-0', 720, 56, lip(458), window='launcher', x=64, y=444)
part('launcher-lip-1', 700, 56, lip(634), window='launcher', x=64, y=620)
play = moon(980, 520, 93) + sign('Play', 980, 543, 58, '#ffc21f', '#22307f', rot=-4)
states('play', 216, 216, play, window='launcher', x=872, y=412, off=True)
for win, x, y, x2, y2 in (('launcher', 1090, 226, 1126, 238), ('panel', 1062, 176, 1098, 180)):
    states(win + '-min', 44, 44, knob(x, y, 14, AMBER, I['min'], '#fffbe0'), window=win, x=x - 22, y=y - 22)
    states(win + '-close', 44, 44, knob(x2, y2, 14, RED, I['x']), window=win, x=x2 - 22, y=y2 - 22)
for name, icon, x in (('back', 'back', 330), ('next', 'play', 498)):
    states(name, 68, 68, knob(x, 697, 17, AMBER, ICONS[icon], '#7a2d00'), window='launcher', x=x - 34, y=663)
states('remove', 136, 52, REMOVE, window='launcher', x=584, y=668, off=True)

for k, c in enumerate(COLORS):
    d = wonk(0, 0, 206, 156, 15, k + 11, 4)
    lines = ''.join(fill(el(84 + q * 12, 46, 3), '#8a6a34') for q in range(10)) + ''.join(line(f'M-6 {q}H216', '#cdb27a', 1.5, '', .6) for q in (74, 98, 122)) + fill(el(54, 96, 56), c, .4, 'filter="url(#b8)"')
    s = paper(d, 0, 0, 206, 34, c, lines)
    states('card-%d' % k, 206, 156, s, 20)
    states('card-%d-on' % k, 206, 156, line(d, '#ffd95a', 22, 'filter="url(#b8)"') + line(d, '#fff0a0', 7) + s, 40)
part('check', 60, 60, knob(30, 30, 16, GREEN, ICONS['check']))
states('card-new', 206, 156, puff(wonk(0, 0, 206, 156, 15, 16, 4), '#e6cf96', .55) + line(wonk(12, 12, 182, 126, 12, 3, 3), '#a8854a', 3, 'stroke-dasharray="10 9"') + knob(103, 55, 28, GREEN, ICONS['plus']) + t('New account', 103, 118, 21, BROWN, 'middle'), 20)
part('stamp-shift', 100, 44, stamp('On shift', 50, 22, 80))


# ---------------------------------------------------------------- admin panel

ring = lambda x, y, r: line(el(x, y, r, r * .93), '#9a5f24', 6, 'filter="url(#b1)"', .28) + line(el(x + 1, y, r - 2, r * .9), '#7a4414', 1.6, 'stroke-dasharray="60 9 90 14"', .45)
SIGN = 'M392 176C372 176 366 152 374 126C380 104 402 98 440 97C470 96 480 86 488 62C498 32 520 18 548 18C578 18 600 34 608 62C616 88 628 97 660 98C700 99 718 104 724 126C732 154 726 178 704 176C600 160 496 160 392 176Z'
NAV = (('Server', 'server'), ('Players', 'players'), ('Accounts', 'accounts'), ('Names', 'names'), ('Commands', 'commands'), ('World', 'world'))
NAV_TOP, NAV_STEP = 277, 46


def tray(x, y, w, h, s): return dig(wonk(x, y, w, h, 34, s, 3), '#4a2716', 1, inn=grain(x - 10, y + 10, w + 20, h, 24, '#2a1208', .5) + fill(el(x + w * .45, y + 90, w * .36, 130), '#ffb84a', .5, 'filter="url(#lamp)"'))


def navCard(k, on):
    name, icon = NAV[k]; y = NAV_TOP + k * NAV_STEP; hd = RED if on else BLUE; w = 252 if on else 246
    d = poly([(64, y), (w, y + (k % 3 - 1)), (w - 1, y + 41), (65, y + 42)], 9)
    return (line(d, '#ffd95a', 12, 'filter="url(#b5)"', .9) if on else '') + puff(d, '#ffdf5a' if on else CREAM, .5, inn=fill(f'M50 {y-6}H270V{y+8}H50Z', hd) + ''.join(fill(el(q, y + 4.5, 1.6), CREAM) for q in range(128, 244, 11))) + knob(90, y + 24, 13.5, hd, ICONS[icon]) + t(name, 114, y + 33, 22, BROWN)


OPENER = puff(poly([(66, 569), (258, 566), (260, 614), (68, 617)], 20), NIGHT, .62) + moon(93, 592, 14) + fill(poly([(88, 583), (102, 592), (88, 601)], 3), '#22307f') + label('Open launcher', 116, 599, 19, '#ffe98a', INKY)


def panel(page, title, inn):
    o = town([(742, 66, 70, '#3b3f94', '#7a3a78', 4, 'roof'), (818, 74, 104, '#35508f', '#a2492f', -5, 'flat'), (902, 62, 62, '#50388c', '#2f6a86', 5, 'dome'), (972, 60, 88, '#2f5f86', '#9a3f55', -4, 'roof')], 172)
    o += puff(poly([(306, 176, 54), (560, 158, 20), (1128, 160, 60), (1130, 262, 26), (1246, 256, 48), (1252, 716, 48), (1132, 722, 26), (1130, 796, 54), (312, 800, 58)]), NIGHT, 1.5, inn=''.join(star(x, y, k, '#9fb0ff', .7) for x, y, k in ((318, 356, .6), (1116, 300, .7), (1240, 480, .5), (520, 790, .6), (900, 786, .5))))
    o += inn + clock(1190, 222, 47) + dig(poly([(1150, 296), (1232, 294), (1235, 694), (1150, 698)], 38), DEEP, .8)
    o += fill(SIGN, lg('#141a58', '#2c3a9c', '#5a3f9e')) + fill(el(548, 66, 40), '#ffe98a', .3, 'filter="url(#b8)"') + tube(SIGN, ORANGE, 17) + bulbs([(392, 170), (377, 136), (414, 101), (470, 90), (490, 56), (522, 26), (572, 26), (606, 56), (626, 91), (684, 101), (721, 136), (705, 170)], 5)
    o += puff('M556 36A23 23 0 1 0 573 70A20 20 0 0 1 556 36Z', '#fff0b0', .42, False) + ''.join(star(x, y, k) for x, y, k in ((582, 50, .8), (522, 44, .55), (592, 80, .5), (420, 122, .6), (686, 124, .6), (408, 148, .4)))
    o += sign(title, 549, 148, 48 if len(title) < 7 else 40, '#ffd42a', '#c43a22', rot=-1)
    o += knob(1062, 176, 14, AMBER, I['min'], '#fffbe0') + knob(1098, 180, 14, RED, I['x'])
    o += puff(poly([(42, 252, 34), (150, 238, 60), (268, 250, 34), (272, 480, 20), (276, 626, 34), (40, 632, 40)]), WOOD, 1.15, inn=grain(36, 252, 264, 384))
    o += dig(wonk(58, 269, 196, 288, 18, 2, 2), '#35180a', .7, inn=fill(el(156, 300, 100, 50), '#ffb84a', .4, 'filter="url(#b8)"')) + ''.join(navCard(k, False) for k in range(len(NAV))) + OPENER
    part('panel-' + page, 1280, 820, o + inc('logo', 22, 14, 322) + cut('guard3', 62, 600, 188, 216), window='panel')


# the night log
note = 'M352 384Q520 376 700 382T1030 379Q1034 560 1029 756Q900 764 730 757T356 762Q348 560 352 384Z'; i = uid()
log = tray(330, 362, 776, 412, 9) + fill(note, '#05030f', .6, 'transform="translate(5 9)" filter="url(#b5)"') + line(note, '#8a6a2c', 3) + fill(note, lg('#fff6d2', '#f9e6ae', '#dcbd78')) + f'<clipPath id="{i}"><path d="{note}"/></clipPath><g clip-path="url(#{i})">' + ''.join(line(f'M340 {y}Q690 {y-2} 1050 {y}', '#b99a5a', 1.5, '', .5) for y in range(436, 760, 19)) + ring(930, 660, 46) + ring(978, 700, 30) + fill(el(890, 716, 5), '#9a5f24', .35) + fill(el(690, 460, 300, 90), '#fffbe0', .5, 'filter="url(#b8)"') + fill('M340 370H1050V408H340Z', lg('#3d62bd', '#27458f')) + line('M340 409H1050', '#16285c', 2) + ''.join(fill(el(x, 394, 3.2), CREAM) for x in range(500, 850, 17)) + line(note, '#8f6424', 18, 'filter="url(#b5)"', .5) + '</g>' + t('Night log', 380, 402, 22, CREAM) + mug(1074, 748, .7, -2)
panel('server', 'Server', log)
for k, (key, c, ob) in enumerate((('astron', '#5a3aa6', dish), ('uberdog', '#b8542a', dog), ('district', '#24795a', houses))):
    d = wonk(0, 0, 246, 128, 34, k + 3, 7)
    for state, tint, g in (('on', None, '#ffcf5a'), ('amber', ('#c98a1e', .3), '#ffb52e'), ('red', ('#a81c14', .6), '#ff5a3c'), ('off', ('#252a48', .62), None)):
        cc = mix(c, *tint) if tint else c
        thing = at(56, 104, ob(state == 'on'), 0, .78)
        part('%s-%s' % (key, state), 246, 128, puff(d, cc, .95, inn=fill(el(58, 78, 66, 54), g, .5, 'filter="url(#b8)"') if g else '') + (f'<g filter="url(#cold)">{thing}</g>' if state == 'off' else thing), 24)
TABS = (('Toon Valley', '#24795a'), ('UberDOG', '#b8542a'), ('Astron', '#5a3aa6'), ('Admin', RED))
for k, (n, c) in enumerate(TABS):
    y = 384 + k * 72
    for on in (False, True):
        w = 68 if on else 54
        s = puff(poly([(1000, y), (1026 + w, y + 3), (1026 + w, y + 66), (1000, y + 70)], 15), c, .6) + f'<g transform="translate({1031 + (w - 4) / 2 + 3} {y+35}) rotate(90)">' + label(n, 0, 5, 15 if len(n) < 9 else 12, '#ffe27a' if on else '#fff', dark(c, .74), 'middle') + '</g>'
        # Only the piece that sticks out from behind the paper.
        states('tab-%d%s' % (k, '-on' if on else ''), 72, 80, f'<svg x="1032" y="{y-4}" width="72" height="80" viewBox="1032 {y-4} 72 80">{s}</svg>', window='panel', x=1032, y=y - 4)
part('notice', 660, 84, puff(wonk(0, 0, 660, 84, 12, 5, 2), '#f2a08a', .5), 12)

# players: the list, and a toon card with a photo booth
stage = poly([(822, 246), (1088, 244), (1090, 484), (820, 486)], 18)
card = wonk(806, 208, 298, 566, 24, 21, 3)
booth = dig(stage, '#26328a', .8, inn=fill('M800 230H1110V500H800Z', lg('#141a58', '#3142a8', '#6a48ac')) + ''.join(star(x, y, k) for x, y, k in ((850, 280, .8), (1062, 340, .6), (842, 380, .5), (1000, 268, .5))) + puff(el(1044, 288, 20), '#fff0b0', .4, False) + fill(el(955, 474, 96, 20), '#0a0f33', .5, 'filter="url(#b5)"'))
players = tray(330, 204, 466, 572, 9) + paper(card, 806, 208, 298, 24, RED, ''.join(fill(el(x, 220, 3), CREAM) for x in range(828, 1096, 15))) + booth
panel('players', 'Players', players)
sleepy = ''.join(at(x, y, t('z', 0, 0, z, '#cfd8ff', f='Impress'), -12) for x, y, z in ((800, 330, 40), (838, 296, 54), (886, 258, 72)))
panel('empty', 'Players', dig(wonk(330, 204, 776, 572, 34, 9, 3), DEEP, 1, inn=fill('M320 200H1120V790H320Z', lg('#141a58', '#26328a', '#4a3a94')) + ''.join(star(x, y, k) for x, y, k in ((390, 260, .9), (470, 330, .6), (400, 420, .7), (560, 250, .6), (1040, 270, .9), (980, 380, .6), (1050, 460, .7), (620, 300, .5))) + town([(360, 80, 60, '#2c3180', '#5a2f62', 4, 'roof'), (452, 70, 90, '#2a3f78', '#7a3a2c', -5, 'flat'), (900, 84, 50, '#3f2f74', '#264f68', 5, 'dome'), (996, 72, 84, '#26486a', '#6a3044', -4, 'roof')], 720)) + moon(718, 372, 82) + line('M680 366q14 12 28 0M728 366q14 12 28 0', '#6b531f', 6) + line('M704 402q14 8 28 0', '#6b531f', 5) + sleepy)

# accounts: the list, and one account's time card
accounts = tray(330, 204, 272, 572, 9) + paper(wonk(614, 208, 490, 566, 24, 22, 3), 614, 208, 490, 24, BLUE, ''.join(fill(el(x, 220, 3), CREAM) for x in range(640, 1092, 17)))
panel('accounts', 'Accounts', accounts)

# names: the ones waiting
panel('names', 'Names', tray(330, 204, 776, 572, 9))

# commands: the list, the card with its boxes, and the command line along the bottom
strip = dig(wonk(330, 718, 776, 60, 24, 14, 2), '#1b1440', .9)
panel('commands', 'Commands', tray(330, 204, 300, 502, 9) + paper(wonk(642, 208, 462, 498, 24, 23, 3), 642, 208, 462, 24, BLUE, ''.join(fill(el(x, 220, 3), CREAM) for x in range(666, 1092, 17))) + strip)

# world: invasion, fireworks and message on one card, holidays or buildings on the other
def worldCard(x, w, seed, c): return paper(wonk(x, 208, w, 566, 24, seed, 3), x, 208, w, 24, c, ''.join(fill(el(q, 220, 3), CREAM) for q in range(x + 24, x + w - 12, 17)))


rule = lambda y: line(f'M352 {y}H684', '#cdb27a', 2, 'stroke-dasharray="9 7"')
panel('world', 'World', worldCard(330, 376, 24, '#24795a') + rule(452) + rule(638) + worldCard(718, 386, 25, RED))

for k in range(len(NAV)):
    for on in (False, True):
        y = NAV_TOP + k * NAV_STEP
        states('nav-%d%s' % (k, '-on' if on else ''), 212, 60, navCard(k, on), window='panel', x=52, y=y - 9)
states('opener', 212, 68, OPENER, window='panel', x=56, y=558)
part('count', 36, 32, puff(box(2, 2, 32, 26, 13), RED, .35, False))
for name, w, h in (('row-players', 440, 64), ('row-accounts', 248, 64)):
    for on in (False, True):
        c = RED if on else BLUE
        d = box(0, 0, w, h, 11)
        states(name + ('-on' if on else ''), w, h, (line(d, '#ffd95a', 12, 'filter="url(#b5)"', .9) if on else '') + puff(d, '#ffe27a' if on else CREAM, .45, inn=fill(f'M-9 -9H{w+9}V9H-9Z', c)), 12)
for name, w, h in (('row-word', 276, 36), ('row-building', 342, 40)):
    for on in (False, True):
        d = box(0, 0, w, h, 9)
        states(name + ('-on' if on else ''), w, h, (line(d, '#ffd95a', 10, 'filter="url(#b5)"', .9) if on else '') + puff(d, '#ffe27a' if on else CREAM, .4, inn=fill(f'M-9 -9H7V{h+9}H-9Z', RED if on else BLUE)), 10)
part('row-names', 752, 64, puff(box(0, 0, 752, 64, 11), CREAM, .45, inn=fill('M-9 -9H761V9H-9Z', BLUE)), 12)
states('suggest', 96, 32, fill(box(0, 0, 96, 32, 4), lg('#fffaf0', '#f1dfb0')) + line(box(0, 0, 96, 32, 4), '#a07a3a', 1.6), 4)
for on in (False, True):
    states('switch' + ('-on' if on else ''), 58, 28, dig(box(0, 0, 58, 28, 14), '#3fae4c' if on else '#8f8468', .35) + knob(43 if on else 15, 14, 11, '#fff3cf', lambda c: ''), 6)
    states('tick' + ('-on' if on else ''), 26, 26, dig(box(0, 0, 26, 26, 7), '#fffaf0', .3) + (f'<g transform="translate(13 13) scale(.42)">{ICONS["check"](GREEN)}</g>' if on else ''), 6)
for n in range(21):
    i = uid(); d = box(0, 0, 332, 18, 9)
    part('bar-%d' % n, 332, 18, line(d, '#4a2608', 3) + f'<clipPath id="{i}"><path d="{d}"/></clipPath><g clip-path="url(#{i})">' + fill(d, '#c9ab72') + fill(box(0, 0, max(332 * n / 20, .1), 18, 2), lg('#ff9a7a', '#d8392c', '#8f1d15')) + '</g>', 4)
states('toon', 152, 62, puff(box(0, 0, 152, 62, 10), '#fff8e0', .35), 8)
for on in (False, True):
    s = puff(box(0, 0, 456, 44, 13), '#ffd95a' if on else '#efdcae', .42) + fill(el(24, 22, 11), dark('#efdcae', .55)) + fill(el(24, 22, 8.5), '#fff8e0') + (fill(el(24, 22, 5.5), RED) if on else '')
    states('rank' + ('-on' if on else ''), 456, 44, s, 8)
for n in range(21):
    c = '#3fbf52' if n > 7 else '#e0402e'; i = uid(); d = box(0, 0, 84, 12, 6)
    part('meter-%d' % n, 84, 12, line(d, '#4a2608', 3) + f'<clipPath id="{i}"><path d="{d}"/></clipPath><g clip-path="url(#{i})">' + fill(d, '#c9ab72') + fill(box(0, 0, max(84 * n / 20, .1), 12, 2), lg(lite(c, .5), c, dark(c, .25))) + '</g>', 4)
part('places', 288, 452, paper(box(0, 0, 288, 452, 18), 0, 0, 288, 14, RED), 16)
for name, s, c, w in (('playing', 'On shift', '#1f7540', 110), ('offline', 'Clocked out', '#7a5a2a', 130), ('banned', 'Banned', '#cf2a22', 100), ('picking', 'Picking a toon', '#1f7540', 156)):
    part('stamp-' + name, 168, 48, stamp(s, 84, 24, w, c, -4, 19))

# ---------------------------------------------------------------- both

for name, icon, c in (('stop', 'stop', RED), ('start', 'play', GREEN), ('restart', 'again', AMBER), ('backup', 'save', '#2f8fd0'), ('heal', 'heal', '#d9457a'), ('gags', 'gags', AMBER), ('kick', 'kick', ORANGE), ('ban', 'ban', RED), ('unban', 'check', GREEN), ('play', 'play', GREEN)):
    states('knob-' + name, 116, 116, knob(58, 58, 33, c, ICONS[icon], '#fffbe0'), off=True)
states('knob-folder', 68, 68, knob(34, 34, 12, AMBER, ICONS['folder'], '#7a2d00'))
for name, c in (('btn', '#e9cf92'), ('btn-go', GREEN), ('btn-bad', RED), ('btn-blue', '#3450b8')):
    states(name, 96, 40, puff(box(0, 0, 96, 40, 15), c, .55), 12, off=True)
states('pick', 96, 40, puff(box(0, 0, 96, 40, 11), '#f3dfae', .5) + line('M72 17L79 24L86 17', '#7a4414', 4.5), 12, off=True)
part('field', 96, 40, line(box(0, 0, 96, 40, 11), '#fff6d6', 6) + fill(box(0, 0, 96, 40, 11), '#fffaf0') + line(box(0, 0, 96, 40, 11), '#8a5a24', 2.6), 8)
part('toast', 96, 46, puff(box(0, 0, 96, 46, 18), '#ffc93c', .6), 14)
part('toast-bad', 96, 46, puff(box(0, 0, 96, 46, 18), RED, .6), 14)
part('dialog', 460, 260, paper(wonk(0, 0, 460, 260, 26, 31, 3), 0, 0, 460, 52, BLUE, ''.join(line(f'M-9 {y}H470', '#cdb27a', 1.5, '', .35) for y in range(86, 260, 24))), 24)
for c, k in (('#3fe65f', 'green'), (AMBER, 'amber'), ('#ff4a36', 'red')):
    part('bulb-' + k, 80, 80, bulb(40, 40, c, 7.5))
part('bulb-off', 80, 80, fill(el(40, 40, 10), '#12162e') + fill(el(40, 40, 7.5), rg('#9aa0b8', '#5a6080', '#343a58')))
shape = pic(H + 'crew/rabbit.png', 0, 0, 178, 252)
ghost = lambda s: f'<g opacity=".8"><g filter="url(#ghost)">{s}</g></g>'
DEFS += '<filter id="ghost" color-interpolation-filters="sRGB"><feColorMatrix values="0 0 0 0 .3  0 0 0 0 .34  0 0 0 0 .6  0 0 0 1 0"/></filter>'
part('nobody-card', 180, 180, ghost(shape) + label('?', 89, 116, 64, '#fff', '#1a2050', 'middle'))
part('nobody-stage', 260, 236, ghost(pic(H + 'crew/rabbit.png', 0, 4, 260, 232)) + label('?', 130, 140, 70, '#fff', '#1a2050', 'middle'))
part('nobody-face', 48, 48, fill(el(24, 24, 23), dark(BLUE, .7)) + fill(el(24, 24, 20.5), lg('#8fb0ea', '#4f72c0')) + label('?', 24, 34, 29, '#fff', '#1a2050', 'middle'))
part('icon', 256, 256, inc('icon', 0, 0, 256))


# ---------------------------------------------------------------- take the pictures

def edgeOnly(im, mask):
    """The middle is always covered by the real window, so leaving it out makes the file much smaller."""
    middle = mask.filter(ImageFilter.MinFilter(7))
    return Image.composite(Image.new('RGBA', im.size), im, middle)


def main(folder, sizes, only=()):
    x = y = row = 0
    W, places = 2600, []
    names = {p[0] for p in parts} | {window + end for window in ('launcher', 'panel') for end in ('-edge', '-cover')}
    for p in parts:  # Lay them all out on one big sheet.
        w, h = p[3] + 40, p[4] + 40
        if x + w > W:
            x, y, row = 0, y + row, 0
        places.append((x, y)); x += w; row = max(row, h)
    tall = y + row
    body = ''.join(f'<svg x="{px}" y="{py}" width="{p[3]}" height="{p[4]}" viewBox="{p[1]} {p[2]} {p[3]} {p[4]}">{p[5]}</svg>' for p, (px, py) in zip(parts, places))
    html = os.path.join(folder, 'sheet.html'); os.makedirs(folder, exist_ok=True)
    open(html, 'w', encoding='utf-8').write(page(W, tall, body))
    for size in sizes:
        tab = Page(W, 1200, size / 100); tab.s.settimeout(120)
        tab.call('Emulation.setDefaultBackgroundColorOverride', color={'r': 0, 'g': 0, 'b': 0, 'a': 0})
        tab.call('Page.navigate', url='file:///' + html.replace('\\', '/'))
        tab.call('Runtime.evaluate', expression='new Promise(r=>{const f=()=>document.fonts.ready.then(()=>r(1));document.readyState=="complete"?f():addEventListener("load",f)})', awaitPromise=True)
        out = os.path.join(folder, str(size)); os.makedirs(out, exist_ok=True)
        masks, total = {}, 0
        # Whole windows first, because they decide the outline their pieces are cut to.
        for (name, px, py, w, h, _, pad, window), (sx, sy) in sorted(zip(parts, places), key=lambda pair: not (pair[0][7] and pair[0][3] > 1000)):
            if only and w < 1000 and name not in only:
                continue
            shot = tab.call('Page.captureScreenshot', format='png', captureBeyondViewport=True, clip={'x': sx, 'y': sy, 'width': w, 'height': h, 'scale': 1})
            im = Image.open(io.BytesIO(base64.b64decode(shot['data']))).convert('RGBA')
            want = round(w * size / 100), round(h * size / 100)
            if im.size != want:
                im = im.crop((0, 0) + want)
            if window:
                if window not in masks:  # The first full picture of a window decides its outline.
                    masks[window] = im.getchannel('A').point(lambda a: 255 if a >= 252 else 0)
                    edgeOnly(im, masks[window]).save(os.path.join(out, window + '-edge.png'), optimize=True)
                    cover = Image.new('RGBA', im.size, (8, 10, 34, 0)); cover.putalpha(masks[window].point(lambda a: 150 if a else 0)); cover.save(os.path.join(out, window + '-cover.png'), optimize=True)
                left, top = round(px * size / 100), round(py * size / 100)
                mask = masks[window].crop((left, top, left + want[0], top + want[1]))
                if want == masks[window].size:
                    im.putalpha(mask)
                else:
                    im.putalpha(ImageChops.multiply(im.getchannel('A'), mask))
            im.save(os.path.join(out, name + '.png'), optimize=True); total += os.path.getsize(os.path.join(out, name + '.png'))
        for file in os.listdir(out):  # Left over from an earlier design.
            if file[:-4] not in names:
                os.remove(os.path.join(out, file))
        import urllib.request; urllib.request.urlopen('http://127.0.0.1:9333/json/close/' + tab.info['id'])
        print(size, len(parts), 'pictures', total // 1024, 'KB', flush=True)
    json.dump({name: [px, py, w, h, pad] for name, px, py, w, h, _, pad, window in parts}, open(os.path.join(folder, 'parts.json'), 'w'), indent=0)


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), [int(a) for a in sys.argv[2:] if a.isdigit()], [a for a in sys.argv[2:] if not a.isdigit()])
