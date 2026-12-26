"""Renders the panels for preview.png. All unlit, exactly how the game draws its own props.
preview.py [grid|pairs|toons]..."""
from toonrig import *
from panda3d.core import WindowProperties, FrameBufferProperties, GraphicsPipe, GraphicsOutput
KEEP = []
NEW = lambda n: base.loader.loadModel(Filename.fromOsSpecific(OUT + f'/{n}.bam'))
OLD = lambda p: base.loader.loadModel(p)
ORDER = ['canned_laughter', 'mop_bucket', 'cog_of_the_month', 'wake_up_call', 'wobbly_gelatin', 'pucker_fish', 'vending_machine']
BG = (0.60, 0.66, 0.76, 1)


def snap(root, path, w, h, cam, look, fov, ss=2):
    """offscreen buffer of any size, supersampled"""
    tex = Texture()
    fb = FrameBufferProperties(); fb.setRgbColor(True); fb.setRgbaBits(8, 8, 8, 8); fb.setDepthBits(24)
    buf = base.graphicsEngine.makeOutput(base.pipe, 'b', 5, fb, WindowProperties.size(w * ss, h * ss), GraphicsPipe.BFRefuseWindow, base.win.getGsg(), base.win)
    buf.addRenderTexture(tex, GraphicsOutput.RTMCopyRam)
    buf.setClearColor(BG)
    c = base.makeCamera(buf, aspectRatio=w / h)
    c.reparentTo(root)
    c.node().setScene(root)
    ln = c.node().getLens()
    ln.setAspectRatio(w / h); ln.setMinFov(fov) if w >= h else ln.setMinFov(fov)
    ln.setNearFar(.1, 5000)
    c.setPos(*cam); c.lookAt(*look)
    base.graphicsEngine.renderFrame(); base.graphicsEngine.renderFrame()
    img = PNMImage(); tex.store(img)
    small = PNMImage(w, h); small.boxFilterFrom(1.0, img) if False else small.quickFilterFrom(img)
    small.write(Filename.fromOsSpecific(path))
    base.graphicsEngine.removeWindow(buf)


def single(n, hpr, path, w=380, h=380, size=1.0):
    r = NodePath('r')
    spin = r.attachNewNode('s')
    o = fit(NEW(n), size)
    o.reparentTo(spin)
    p = spin.attachNewNode('p'); o.reparentTo(p)
    o.setH(hpr[0]); p.setP(hpr[1])
    lo, hi = spin.getTightBounds(r)
    c = (lo + hi) / 2; ext = max((hi - lo)[0] / (w / h), (hi - lo)[2])
    spin.setPos(-c)
    d = ext * 1.12 / 2 / math.tan(math.radians(10))
    snap(r, path, w, h, (0, -d, 0), (0, 0, 0), 20)


def actor(ph, n, f):
    a = Actor(f'phase_{ph}/models/props/{n}-mod', {'a': f'phase_{ph}/models/props/{n}-chan'})
    a.pose('a', f); a.update(0); KEEP.append(a)
    return a


def grounded(np, h, scale=1, p=0):
    q = NodePath('q'); np.reparentTo(q); np.setScale(np.getScale() * scale); np.setHpr(h, p, 0)
    lo, hi = q.getTightBounds()
    np.setPos(np.getPos() - Point3((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    return q, hi - lo


PAIRS = [('canned_laughter', 205, 1, 0, lambda: OLD('phase_5/models/props/megaphone'), 140, 1, 0),
         ('mop_bucket', 215, 1, 0, lambda: actor(5, 'banana-peel', 104), 20, 1, 0),
         ('cog_of_the_month', 205, 1, 0, lambda: OLD('phase_5/models/props/magnet'), 25, 1, 0),
         ('wake_up_call', 235, .325, 0, lambda: OLD('phase_5/models/props/bikehorn'), 235, .325, 0),
         ('wobbly_gelatin', 200, 1, 0, lambda: actor(5, 'birthday-cake', 0), 20, 1, 0),
         ('pucker_fish', 235, 1, 0, lambda: OLD('phase_4/models/props/water-gun'), 235, 1, 0),
         ('vending_machine', 210, 1, 0, lambda: actor(5, 'safe', 12), 210, .85, 0)]


def pairs():
    for i, (n, h1, s1, p1, old, h2, s2, p2) in enumerate(PAIRS):
        r = NodePath('r')
        a, sa = grounded(NEW(n), h1, s1, p1); b, sb = grounded(old(), h2, s2, p2)
        gap = .16 * max(sa[0], sb[0])
        a.reparentTo(r); b.reparentTo(r)
        a.setX(-gap / 2 - sa[0] / 2); b.setX(gap / 2 + sb[0] / 2)
        W = sa[0] + sb[0] + gap; H = max(sa[2], sb[2])
        cx = (sb[0] - sa[0]) / 2
        e = max(W, H) * 1.1
        d = e / 2 / math.tan(math.radians(9))
        z = H / 2
        snap(r, OUT + f'/work/pair_{i}.png', 220, 220, (cx, -d, z + d * .2), (cx, 0, z), 18)


def shadow(root, x, y, s):
    c = CardMaker('s'); c.setFrame(-1, 1, -1, 1)
    q = root.attachNewNode(c.generate()); q.setP(-90); q.setPos(x, y, .02); q.setScale(s)
    q.setTexture(base.loader.loadTexture('phase_3/maps/drop-shadow.jpg', 'phase_3/maps/drop-shadow_a.rgb') if os.path.exists(RES + '/phase_3/maps/drop-shadow_a.rgb') else base.loader.loadTexture('phase_3/maps/drop-shadow.jpg'))
    q.setTransparency(TransparencyAttrib.MAlpha); q.setColor(0, 0, 0, .45); q.setDepthWrite(False); q.setBin('fixed', 5) if False else None
    return q


POSES = [  # gag, anim, frame, pos, hpr, scale, facing, x
    ('canned_laughter', 'watergun', 62, (0, 0, 0), (0, 0, 0), .9),
    ('wake_up_call', 'sound', 40, (-1.1, -1.4, .1), (145, 0, 85), .325),
    ('wobbly_gelatin', 'throw', 22, (0, 0, 0), (0, 0, 0), 1),
    ('pucker_fish', 'watergun', 62, (.28, .1, .08), (85.6, -4.44, 94.43), 1),
]
COL = [((.96, .60, .24, 1), (.36, .66, .95, 1), (.22, .30, .68, 1)), ((.55, .80, .95, 1), (.98, .80, .25, 1), (.75, .25, .35, 1)),
       ((.80, .62, .92, 1), (.45, .80, .45, 1), (.30, .35, .45, 1)), ((.95, .75, .40, 1), (.92, .42, .45, 1), (.25, .45, .55, 1))]


def toons(path, w=1568, h=520, side=False):
    r = NodePath('r')
    cm = CardMaker('g'); cm.setFrame(-200, 200, -200, 200)
    g = r.attachNewNode(cm.generate()); g.setP(-90); g.setColor(.50, .56, .67, 1)
    g.setZ(-.02)
    xs = (-9.3, -5.9, -2.4, 1.0)
    hs = (243, 232, 212, 240)
    for (n, an, f, p, hpr, s), c, x, hd in zip(POSES, COL, xs, hs):
        a, hand = toon(an, f, c[0], c[0], c[0], c[1], c[2])
        KEEP.append(a)
        a.reparentTo(r); a.setX(x); a.setH(hd + (90 if side else 0))
        shadow(r, x, 0, 1.1)
        if n == 'wake_up_call':
            m = OLD('phase_5/models/props/megaphone'); m.reparentTo(hand)
        q = NEW(n); q.reparentTo(hand); q.setPosHprScale(*p, *hpr, s, s, s)
        if n == 'canned_laughter':           # upright in the fist, mouth towards the hurt Toon
            q.setHpr(a, 0, -6, 0)
            q.setPos(hand.getRelativePoint(a, a.getRelativePoint(hand, Point3(0)) + Point3(-.10, .34, .10)))
            print('can in hand pos', q.getPos(), 'hpr', q.getHpr())
    for n, x, y, hd, s in (('cog_of_the_month', 4.2, -.6, 200, .5), ('mop_bucket', 6.7, -.2, 205, .9), ('vending_machine', 11.3, 2.0, 180, 1.55)):
        q = NEW(n); q.reparentTo(r); q.setPos(x, y, 0); q.setH(hd); shadow(r, x, y, s * 1.7)
    snap(r, path, w, h, (1.75, -60, 8), (1.75, 0, 3.0), 7.9)


if __name__ == '__main__':
    base = start(200, 200)
    what = sys.argv[1:] or ['grid', 'pairs', 'toons']
    if 'grid' in what:
        A = {'canned_laughter': ((155, 10), (12, 14)), 'mop_bucket': ((152, 20), (62, 24)), 'cog_of_the_month': ((158, 12), (235, 14)), 'wake_up_call': ((130, 8), (212, 16)),
             'wobbly_gelatin': ((190, 14), (140, 38)), 'pucker_fish': ((135, 10), (28, 22)), 'vending_machine': ((152, 10), (40, 18))}
        for n in ORDER:
            for k in (0, 1):
                single(n, A[n][k], OUT + f'/work/g_{n}_{k}.png', 190, 230)
    if 'pairs' in what:
        pairs()
    if 'toons' in what:
        toons(OUT + '/work/toons.png')
    if 'side' in what:
        toons(OUT + '/work/toons_side.png', side=True)
    print({n: tris(NEW(n)) for n in ORDER})
