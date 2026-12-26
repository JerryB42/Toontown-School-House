from pview import *
from direct.actor.Actor import Actor
base = start(400, 300)
P = [(5,'banana-peel',(0,40)),(5,'flowerpot',(12,30)),(5,'sandbag',(4,20)),(5,'weight',(11,20)),(5,'safe',(11,20)),(5,'piano',(11,20)),(5,'1dollar-bill',(0,20)),(5,'glass',(0,20)),(5,'tnt',(0,5)),(4,'stormcloud',(10,30)),(5,'feather',(0,30)),(5,'marbles',(0,20)),(5,'cubes',(0,20))]
for ph, n, fr in P:
    a = Actor(f'phase_{ph}/models/props/{n}-mod', {'a': f'phase_{ph}/models/props/{n}-chan'})
    for f in fr:
        a.pose('a', min(f, a.getNumFrames('a') - 1)); a.update(0)
        lo, hi = a.getTightBounds()
        print(n, 'f', f, '/', a.getNumFrames('a'), 'lo', [round(x, 2) for x in lo], 'hi', [round(x, 2) for x in hi])
for m in ['3.5/tart','5/bikehorn','5/elephant','4/water-gun','3.5/bottle','5/lipstick','5/magnet']:
    ph,f = m.split('/')
    np = base.loader.loadModel(f'phase_{ph}/models/props/{f}')
    print('----', f); np.ls()
