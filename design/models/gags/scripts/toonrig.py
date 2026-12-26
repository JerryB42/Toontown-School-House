"""A plain dog toon built the way Toon.py does it, posable, for scale and hand checks."""
from pview import *
from direct.actor.Actor import Actor
ANIMS = {'neutral': (3, 'neutral'), 'throw': (3.5, 'pie-throw'), 'button': (3.5, 'press-button'), 'cast': (4, 'fish'),
         'watergun': (5, 'water-gun'), 'bottle': (5, 'hold-bottle'), 'smooch': (5, 'smooch'), 'sound': (5, 'shout'), 'dust': (5, 'sprinkle-dust'),
         'magnet': (5, 'hold-magnet')}


def toon(anim='neutral', frame=0, head=(1, 0.65, 0.25, 1), arm=(1, 0.65, 0.25, 1), leg=(1, 0.65, 0.25, 1), shirt=(0.35, 0.65, 0.95, 1), shorts=(0.25, 0.3, 0.7, 1), scale=0.85):
    b = 'phase_3/models/char/tt_a_chr_dgm_shorts_%s_1000'
    a = Actor({p: b % p for p in ('head', 'torso', 'legs')},
              {p: {k: f'phase_{ph}/models/char/tt_a_chr_dgm_shorts_{p}_{n}' for k, (ph, n) in ANIMS.items()} for p in ('head', 'torso', 'legs')})
    a.attach('head', 'torso', 'def_head')
    a.attach('torso', 'legs', 'joint_hips')
    for n in ('boots_short', 'boots_long', 'shoes'):
        a.findAllMatches('**/' + n).stash()
    t, l, h = a.getPart('torso'), a.getPart('legs'), a.getPart('head')
    for n in ('arms', 'neck'):
        t.find('**/' + n).setColor(*arm)
    t.find('**/hands').setColor(1, 1, 1, 1)
    for n in ('legs', 'feet'):
        for q in l.findAllMatches('**/%s;+s' % n):
            q.setColor(*leg)
    for n, c, tx in (('torso-top', shirt, 'desat_shirt_1'), ('sleeves', shirt, 'desat_sleeve_1'), ('torso-bot', shorts, 'desat_shorts_1')):
        for q in t.findAllMatches('**/' + n):
            try:
                q.setTexture(base.loader.loadTexture(f'phase_3/maps/{tx}.jpg'), 1)
            except Exception:
                pass
            q.setColor(*c)
    for q in h.findAllMatches('**/head*;+s'):
        if 'front' in q.getName() or q.getName() in ('head', 'head-front'):
            q.setColor(*head)
    for q in h.findAllMatches('**/ears*;+s') if False else []:
        q.setColor(*head)
    a.setScale(scale)
    for p in ('head', 'torso', 'legs'):
        a.pose(anim, frame, partName=p)
    a.update(0)
    hand = t.find('**/def_joint_right_hold')
    if hand.isEmpty():
        hand = t.find('**/joint_Rhold')
    return a, hand


if __name__ == '__main__':
    base = start(1500, 900)
    a, hand = toon()
    print(hand, a.getAnimNames(), a.getNumFrames('watergun'))
    from panda3d.core import LineStream
    for m in ('bikehorn', 'elephant', 'safe-mod', 'flowerpot-mod'):
        np = base.loader.loadModel('phase_5/models/props/' + m)
        for g in np.findAllMatches('**/+GeomNode'):
            lo, hi = g.getTightBounds(np)
            print(m, g.getName(), [round(v, 2) for v in lo], [round(v, 2) for v in hi])
    ls = LineStream(); a.getPart('head').ls(ls)
    while ls.isTextAvailable(): print(ls.getLine())
    base.camLens.setFov(28)
    S = [('watergun', 60, 'phase_4/models/props/water-gun', (0.28, 0.1, 0.08), (85.6, -4.44, 94.43), 1),
         ('throw', 25, 'phase_3.5/models/props/tart', (0, 0, 0), (0, 0, 0), .75), ('throw', 50, 'phase_3.5/models/props/tart', (0, 0, 0), (0, 0, 0), .75),
         ('sound', 50, 'phase_5/models/props/megaphone', (0, 0, 0), (0, 0, 0), 1),
         ('smooch', 40, 'phase_5/models/props/lipstick', (-0.27, -0.24, -0.95), (-118, -10.6, -25.9), 1),
         ('dust', 40, 'phase_5/models/props/lipstick', (-0.27, -0.24, -0.95), (-118, -10.6, -25.9), 1),
         ('bottle', 60, 'phase_3.5/models/props/bottle', (0, 0, 0), (0, 0, 0), 1)]
    for i, (an, f, m, p, hpr, sc) in enumerate(S):
        for r in range(2):
            a, hand = toon(an, f)
            a.reparentTo(base.render)
            a.setPos((i % 7) * 4.2, 0, -r * 5)
            a.setH(180 + (35 if r else -60))
            q = base.loader.loadModel(m); q.reparentTo(hand); q.setPosHprScale(*p, *hpr, sc, sc, sc)
            if an == 'sound':
                q = base.loader.loadModel('phase_5/models/props/bikehorn'); q.reparentTo(hand); q.setPosHprScale(-1.1, -1.4, .1, 145, 0, 0, .325, .325, .325)
            print(an, 'hand scale', hand.getScale(base.render))
    base.camera.setPos(12.6, -60, -.8)
    shot(base, OUT + '/work/toon.png')
