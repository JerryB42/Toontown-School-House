import os, sys
H = os.path.dirname(os.path.abspath(__file__)) + '/'; exec(open(H + 'night3.py').read())
src = open(H + 'panel3.py').read(); exec(src[src.index('def houses'):src.index('for k, (n, st, job')].replace("e8453a", "b83a32"))
L = eval(src[src.index("L = [") + 4:src.index("\nfor k, l in")])
o = town([(742, 66, 70, '#3b3f94', '#7a3a78', 4, 'roof'), (818, 74, 104, '#35508f', '#a2492f', -5, 'flat'), (902, 62, 62, '#50388c', '#2f6a86', 5, 'dome'), (972, 60, 88, '#2f5f86', '#9a3f55', -4, 'roof')], 172)
main = poly([(306, 176, 54), (560, 158, 20), (1128, 160, 60), (1130, 262, 26), (1246, 256, 48), (1252, 716, 48), (1132, 722, 26), (1130, 796, 54), (312, 800, 58)])
o += puff(main, NIGHT, 1.5, inn=''.join(star(x, y, k, '#9fb0ff', .7) for x, y, k in ((318, 356, .6), (1116, 300, .7), (1240, 480, .5), (520, 790, .6), (900, 786, .5))))
for k, (n, st, job, c, ob) in enumerate((('Astron', 'Awake', 'Passes messages', '#5a3aa6', dish), ('UberDOG', 'Awake', 'Looks after accounts', '#b8542a', dog), ('Toon Valley', 'Awake', 'Runs the town', '#24795a', houses))):
    x = 334 + k * 262; e = dark(c, .74)
    o += puff(wonk(x, 212, 246, 128, 34, k + 3, 7), c, .95, inn=fill(el(x + 58, 290, 66, 54), '#ffcf5a', .5, 'filter="url(#b8)"')) + at(x + 56, 316, ob(True), 0, .78)
    o += label(n, x + 106, 256, 24, '#ffe27a', e) + bulb(x + 115, 280, '#3fe65f', 8) + label(st, x + 132, 286, 18, '#fff', e) + label(job, x + 106, 312, 14, '#fff', e)
# ---- the night log on the desk, under a lamp
o += dig(wonk(330, 362, 776, 412, 34, 9, 3), '#4a2716', 1, inn=''.join(line(f'M320 {y}Q700 {y-9} 1120 {y+3}', '#2a1208', 3, '', .5) for y in range(372, 780, 24)) + fill(el(680, 470, 330, 160), '#ffb84a', .5, 'filter="url(#b8)"'))
for k, (n, c) in enumerate((('Toon Valley', '#24795a'), ('UberDOG', '#b8542a'), ('Astron', '#5a3aa6'), ('Admin', RED))):
    y = 384 + k * 72; on = k == 0; w = 68 if on else 54
    o += puff(poly([(1000, y), (1026 + w, y + 3), (1026 + w, y + 66), (1000, y + 70)], 15), c, .6) + f'<g transform="translate({1024 + w/2 + 5} {y+36}) rotate(90)">' + label(n, 0, 5, 15 if n != 'Toon Valley' else 12.5, '#ffe27a' if on else '#fff', dark(c, .74), 'middle') + '</g>'
note = 'M352 384Q520 376 700 382T1030 379Q1034 560 1029 756Q900 764 730 757T356 762Q348 560 352 384Z'; i = uid()
ring = lambda x, y, r: line(el(x, y, r, r * .93), '#9a5f24', 6, 'filter="url(#b1)"', .28) + line(el(x + 1, y, r - 2, r * .9), '#7a4414', 1.6, 'stroke-dasharray="60 9 90 14"', .45)
o += fill(note, '#05030f', .6, 'transform="translate(5 9)" filter="url(#b5)"') + line(note, '#8a6a2c', 3) + fill(note, lg('#fff6d2', '#f9e6ae', '#dcbd78')) + f'<clipPath id="{i}"><path d="{note}"/></clipPath><g clip-path="url(#{i})">' + ''.join(line(f'M340 {y}Q690 {y-2} 1050 {y}', '#b99a5a', 1.5, '', .5) for y in range(445, 760, 21)) + ring(930, 660, 46) + ring(978, 700, 30) + fill(el(890, 716, 5), '#9a5f24', .35) + fill(el(690, 460, 300, 90), '#fffbe0', .5, 'filter="url(#b8)"') + fill('M340 370H1050V408H340Z', lg('#3d62bd', '#27458f')) + line('M340 409H1050', '#16285c', 2) + ''.join(fill(el(x, 394, 3.2), '#fdf0c6') for x in range(640, 1016, 17)) + line(note, '#8f6424', 18, 'filter="url(#b5)"', .5) + '</g>' + t('Night log', 380, 402, 22, '#fdf0c6')
for k, l in enumerate(L): o += t(l.strip('!'), 380, 441 + k * 21, 15.5, '#c3231a' if l[0] == '!' else '#2f2114', f='Typer')
# ---- controls on the bump, punch clock on top of it
o += clock(1190, 222, 47)
o += dig(poly([(1150, 296), (1232, 294), (1235, 694), (1150, 698)], 38), DEEP, .8)
for y, c, ic, n in ((340, RED, 'stop', 'Stop'), (470, AMBER, 'again', 'Restart'), (600, '#2f8fd0', 'save', 'Back up')): o += knob(1192, y, 33, c, I[ic], '#fffbe0') + label(n, 1192, y + 60, 18, '#ffe98a', INKY, 'middle')
# ---- sign: a piece of night sky in a tube frame with bulbs
sg = 'M392 176C372 176 366 152 374 126C380 104 402 98 440 97C470 96 480 86 488 62C498 32 520 18 548 18C578 18 600 34 608 62C616 88 628 97 660 98C700 99 718 104 724 126C732 154 726 178 704 176C600 160 496 160 392 176Z'
o += fill(sg, lg('#141a58', '#2c3a9c', '#5a3f9e')) + fill(el(548, 66, 40), '#ffe98a', .3, 'filter="url(#b8)"') + tube(sg, ORANGE, 17) + bulbs([(392, 170), (377, 136), (414, 101), (470, 90), (490, 56), (522, 26), (572, 26), (606, 56), (626, 91), (684, 101), (721, 136), (705, 170)], 5)
o += puff('M556 36A23 23 0 1 0 573 70A20 20 0 0 1 556 36Z', '#fff0b0', .42, False) + ''.join(star(x, y, k) for x, y, k in ((582, 50, .8), (522, 44, .55), (592, 80, .5), (420, 122, .6), (686, 124, .6), (408, 148, .4)))
o += sign('Server', 549, 148, 48, '#ffd42a', '#c43a22', rot=-1)
o += knob(1062, 176, 14, AMBER, I['min'], '#fffbe0') + knob(1098, 180, 14, RED, I['x']) + label('3 toons on the night shift', 742, 194, 19, '#ffe27a', INKY)
# ---- menu: time cards in a wooden rack
o += puff(poly([(42, 252, 34), (150, 238, 60), (268, 250, 34), (272, 470, 20), (292, 476, 22), (290, 546, 30), (40, 552, 40)]), WOOD, 1.15, inn=''.join(line(f'M36 {y}Q160 {y-8} 300 {y+3}', '#3c1c0a', 2.5, '', .4) for y in range(252, 556, 17)))
o += dig(wonk(58, 270, 196, 202, 18, 2, 2), '#35180a', .7, inn=fill(el(156, 300, 100, 50), '#ffb84a', .4, 'filter="url(#b8)"'))
for k, (n, ic) in enumerate((('Server', 'server'), ('Players', 'players'), ('Accounts', 'accounts'))):
    y = 277 + k * 65; on = k == 0; c = '#ffdf5a' if on else CREAM; hd = RED if on else '#2f4fa0'; w = 252 if on else 246; d = poly([(64, y), (w, y + (k - 1)), (w - 1, y + 56), (65, y + 57)], 10)
    o += (line(d, '#ffd95a', 14, 'filter="url(#b5)"', .9) if on else '') + puff(d, c, .5, inn=fill(f'M50 {y-6}H270V{y+12}H50Z', hd) + ''.join(fill(el(q, y + 7, 2), '#fdf0c6') for q in range(128, 244, 11))) + knob(93, y + 32, 17, hd, I[ic]) + t(n, 122, y + 42, 24, BROWN)
o += puff(poly([(66, 487), (270, 484), (272, 534), (68, 537)], 22), NIGHT, .62) + moon(94, 510, 15) + fill(poly([(89, 501), (103, 510), (89, 519)], 3), '#22307f') + label('Open launcher', 120, 517, 20, '#ffe98a', INKY)
# ---- the night watchman, and his coffee
o += inc('logo', 22, 14, 322) + cut('guard3', 40, 528, 250, 288) + mug(1074, 748, .7, -2)
open(H + 'panel4.html', 'w', encoding='utf-8').write(page(1280, 820, o, sys.argv[1] if len(sys.argv) > 1 else 'transparent'))
