import os, sys
H = os.path.dirname(os.path.abspath(__file__)) + '/'; exec(open(H + 'puffy.py').read())
BLUE, GREEN, ORANGE, YEL, RED, PUR, CREAM = '#2f6be0', '#4fb52c', '#f58220', '#ffd21f', '#e8322a', '#8a55dc', '#fff6d2'
o = ''
# ---- the big sculpted panel
main = poly([(306, 176, 54), (560, 158, 20), (1128, 160, 60), (1130, 262, 26), (1246, 256, 48), (1252, 716, 48), (1132, 722, 26), (1130, 796, 54), (312, 800, 58)])
o += puff(main, BLUE, 1.5)
# ---- three servers on wonky coloured squares
def houses(on):
    s = ''
    for x, w, h, c, r, k in ((-46, 40, 56, '#ff9a3d', '#7a3fc4', 5), (-4, 36, 78, '#ffe07a', '#e8453a', -4), (30, 30, 48, '#7fd0ff', '#2f9c4c', 6)):
        s += puff(poly([(x + k * .4, -h), (x + w - k * .3, -h + 2), (x + w + 2, 6), (x - 2, 6)], 4), c, .3, False) + puff(poly([(x - 8, -h + 4), (x + w / 2 + k, -h - 30), (x + w + 8, -h + 5)], 9), r, .34, False)
        for yy in range(-h + 12, -14, 22):
            for xx in (x + 6, x + w - 15): s += fill(poly([(xx, yy), (xx + 10, yy), (xx + 10, yy + 13), (xx, yy + 13)], 3), '#fff27a' if on else '#33406a') + line(poly([(xx, yy), (xx + 10, yy), (xx + 10, yy + 13), (xx, yy + 13)], 3), dark(c, .5), 2)
    return s
def dog(on):
    return (puff(poly([(-38, -50), (38, -52), (42, 8), (-42, 8)], 10), '#e8453a', .5, False, inn=line('M-44 -30H44M-44 -11H44', '#9c1f18', 3, '', .55)) + puff(poly([(-60, -42), (-2, -98), (58, -44), (46, -34), (0, -74), (-48, -32)], 12), '#3f8fe8', .5, False)
        + fill('M-21 8V-20Q-21 -44 0 -44Q21 -44 21 -20V8Z', '#3a120c') + (fill(el(-7, -20, 6, 7), '#fff') + fill(el(8, -20, 6, 7), '#fff') + fill(el(-5, -18, 3), '#1a0d08') + fill(el(9, -18, 3), '#1a0d08') + fill(el(1, -7, 6, 4.5), '#0d0705') if on else '') + at(0, -60, puff('M-9 -4A5 5 0 1 0 -13 0A5 5 0 1 0 -9 4H9A5 5 0 1 0 13 0A5 5 0 1 0 9 -4Z', '#fff3d2', .26, False)))
def dish(on):
    return ((''.join(line(f'M{28+k*13} {-62-k*13}q{14+k*3} {10+k*2} {4+k} {28+k*8}', '#fff27a', 6, '', .95 - k * .2) for k in range(3)) if on else '') + puff(poly([(-34, 8), (-14, -34), (8, -34), (28, 8)], 6), '#a9b4c8', .42, False) + tube('M-22 -4H16M-15 -20H8', '#8a96ae', 4, False)
        + at(-8, -56, puff(el(0, 0, 46, 27), '#d7dfec', .6, False) + fill(el(4, -4, 34, 17), '#8d9ab4', .8, 'filter="url(#b2)"') + tube('M4 -4L18 -34', '#c3ccdc', 5, False) + puff(el(19, -37, 8), RED, .3, False), -38))
for k, (n, st, job, c, ob) in enumerate((('Astron', 'Running', 'Passes messages', PUR, dish), ('UberDOG', 'Running', 'Looks after accounts', '#f29a1c', dog), ('Toon Valley', 'Running', 'Runs the town', '#35ad52', houses))):
    x = 334 + k * 262; o += puff(wonk(x, 212, 246, 128, 34, k + 3, 7), c, .95) + at(x + 56, 316, ob(True), 0, .78)
    e = dark(c, .72); o += label(n, x + 106, 256, 24, '#fff36b', e) + bulb(x + 115, 280, '#3fe65f', 8) + label(st, x + 132, 286, 18, '#fff', e) + label(job, x + 106, 312, 14, '#fff', e)
# ---- the log: a dug-in tray, book tabs down the side, and a taped note with typewriter lines
o += dig(wonk(330, 362, 776, 412, 34, 9, 3), '#1f4bb0', 1)
for k, (n, c) in enumerate((('Toon Valley', '#35ad52'), ('UberDOG', '#f29a1c'), ('Astron', PUR), ('Admin', RED))):
    y = 392 + k * 88; on = k == 0; w = 68 if on else 54
    o += puff(poly([(1000, y), (1026 + w, y + 3), (1026 + w, y + 74), (1000, y + 78)], 17), c, .6) + f'<g transform="translate({1024 + w/2 + 5} {y+40}) rotate(90)">' + label(n, 0, 5, 15.5 if n != 'Toon Valley' else 14, '#fff36b' if on else '#fff', dark(c, .72), 'middle') + '</g>'
note = 'M352 384Q520 376 700 382T1030 379Q1034 560 1029 756Q900 764 730 757T356 762Q348 560 352 384Z'; i = uid()
o += fill(note, '#060a1c', .55, 'transform="translate(5 9)" filter="url(#b5)"') + line(note, '#8a6a2c', 3) + fill(note, lg('#fffbe2', '#fdf0bf', '#f3dd9b')) + f'<clipPath id="{i}"><path d="{note}"/></clipPath><g clip-path="url(#{i})">' + ''.join(line(f'M340 {y}Q690 {y-2} 1050 {y}', '#7fb2d8', 1.6, '', .5) for y in range(424, 760, 21)) + line('M392 370V770', '#e8685c', 2, '', .55) + line(note, '#c99a44', 15, 'filter="url(#b5)"', .55) + '</g>'
o += at(690, 383, fill(poly([(-66, -14), (62, -17), (66, 12), (-62, 16)], 3), '#ffe48a', .82) + line('M-60 -10L60 -13', '#fff', 3, '', .6), -2)
L = ['Starting the AI server for Toon Valley...', 'Reading Toontown Central, 2 playgrounds, 3 streets', "Reading Donald's Dock, 1 playground, 3 streets", 'Reading Daisy Gardens, 1 playground, 3 streets', "Reading Minnie's Melodyland, 1 playground, 3 streets", 'Reading The Brrrgh, 1 playground, 3 streets', 'Placing 14 Cog buildings on the streets', 'Sellbot HQ is ready', 'Cashbot HQ is ready', 'Lawbot HQ is ready', 'Bossbot HQ is ready', 'Fishing ponds are stocked', '!Traceback: a Cog walked into a wall on Silly Street', 'The trolley is running', 'Toon Valley is open for the night shift']
for k, l in enumerate(L): o += t(l.strip('!'), 404, 420 + k * 21, 15.5, '#c3231a' if l[0] == '!' else '#2c2f45', f='Typer')
# ---- glossy controls on the bump at the right
o += dig(poly([(1150, 284), (1232, 282), (1235, 692), (1150, 696)], 38), '#1f4bb0', .8)
for y, c, ic, n in ((332, RED, 'stop', 'Stop'), (464, '#ffb31a', 'again', 'Restart'), (596, '#22a7f0', 'save', 'Back up')): o += knob(1192, y, 34, c, I[ic], None if c != '#ffb31a' else '#fffbe0') + label(n, 1192, y + 62, 18, '#fff', '#0c1f52', 'middle')
# ---- sign on top: cream board in a fat tube frame, with a hill in the middle for the moon
sg = 'M392 176C372 176 366 152 374 126C380 104 402 98 440 97C470 96 480 86 488 62C498 32 520 18 548 18C578 18 600 34 608 62C616 88 628 97 660 98C700 99 718 104 724 126C732 154 726 178 704 176C600 160 496 160 392 176Z'
o += fill(sg, lg('#fffdf0', '#fdf0c4', '#f0d68c')) + tube(sg, ORANGE, 17)
mo = 'M541 34A21 21 0 1 0 565 62A17 17 0 0 1 541 34Z'
o += puff('M556 34A24 24 0 1 0 574 70A21 21 0 0 1 556 34Z', YEL, .42, False) + ''.join(at(x, y, fill(poly([(0, -9), (2.6, -3), (9, -2.6), (4, 2), (5.6, 8.6), (0, 5), (-5.6, 8.6), (-4, 2), (-9, -2.6), (-2.6, -3)], 1), YEL) + '', 10, k) for x, y, k in ((582, 48, .8), (520, 40, .55), (590, 76, .5)))
o += sign('Server', 549, 146, 48, '#ffd42a', '#1f7a35', rot=-1)
o += knob(1070, 172, 15, '#ffb31a', I['min'], '#fffbe0') + knob(1108, 178, 15, RED, I['x'])
o += label('3 toons on the night shift', 748, 192, 19, '#fff36b', '#0c1f52')
# ---- menu: green frame with ribbed orange bars, like the friends panel
o += puff(poly([(42, 252, 34), (150, 238, 60), (268, 250, 34), (272, 470, 20), (292, 476, 22), (290, 546, 30), (40, 552, 40)]), GREEN, 1.15)
o += dig(wonk(58, 270, 196, 202, 18, 2, 2), '#2c7a18', .7)
for k, (n, ic) in enumerate((('Server', 'server'), ('Players', 'players'), ('Accounts', 'accounts'))):
    y = 277 + k * 65; c = YEL if k == 0 else ORANGE; e = dark(c, .7)
    o += puff(poly([(64, y), (249, y + (k - 1)), (248, y + 57), (65, y + 58)], 13), c, .62, inn=''.join(line(f'M60 {y+q}H256', dark(c, .3), 2, '', .28) for q in (14, 43))) + knob(93, y + 29, 18, '#2a6fe0', I[ic]) + (label(n, 122, y + 37, 24, '#fff', e) if k else t(n, 122, y + 38.5, 24, '#fff7b0') + t(n, 122, y + 37, 24, '#7a2d00'))
o += puff(poly([(66, 487), (270, 484), (272, 534), (68, 537)], 22), '#22a7f0', .62) + knob(94, 510, 17, YEL, I['play'], '#a33a00') + label('Open launcher', 120, 517, 20, '#fff', '#0a3c66')
# ---- logo and a real toon
o += inc('logo', 22, 14, 322)
o += pic(ART + 't_duck_wave.webp', 60, 520, 250, 296)
open(H + 'panel3.html', 'w', encoding='utf-8').write(page(1280, 820, o, sys.argv[1] if len(sys.argv) > 1 else 'transparent'))
