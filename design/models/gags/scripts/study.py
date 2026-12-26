from pview import *
import sys
G = {
 'study1': ['5/feather-mod','5/megaphone','5/lipstick','5/cane','5/hat','5/cubes-mod','5/ladder2',
            '5/banana-peel-mod','5/rake-mod','5/marbles-mod','5/tnt-mod','5/trapdoor','5/quicksand','5/traintrack2',
            '4/fishing-pole-mod','5/1dollar-bill-mod','5/magnet','5/hypnotize-mod','5/av_screen','3.5/tart'],
 'study2': ['5/bikehorn','5/whistle','5/bugle','5/aoogah','5/elephant','5/fog_horn','5/singing',
            '5/fruit-pie-slice','5/cream-pie-slice','5/birthday-cake-mod','5/wedding_cake',
            '3.5/squirting-flower','5/glass-mod','4/water-gun','3.5/bottle','5/firehose-mod','5/battle_hydrant',
            '5/flowerpot-mod','5/sandbag-mod','4/anvil-mod','5/weight-mod','5/safe-mod','5/piano-mod','4/stormcloud-mod','5/watercooler'],
}
base = start(1600, 1300)
for name, lst in G.items():
    items = []
    for m in lst:
        ph, f = m.split('/')
        np = base.loader.loadModel(f'phase_{ph}/models/props/{f}')
        t, lo, hi, tx = info(np)
        vc = any(g.node().getGeom(i).getVertexData().hasColumn('color') for g in np.findAllMatches('**/+GeomNode') for i in range(g.node().getNumGeoms()))
        nr = any(g.node().getGeom(i).getVertexData().hasColumn('normal') for g in np.findAllMatches('**/+GeomNode') for i in range(g.node().getNumGeoms()))
        print(f, 'tris', t, lo, hi, tx, 'vcol' if vc else '', 'nrm' if nr else '')
        items.append((f'{f} ({t})', np))
    r = grid(base, items, 5 if len(items) <= 25 else 6, path=OUT + f'/work/{name}.png')
    r.removeNode()
