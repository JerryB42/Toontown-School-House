"""The solid arrow at the bottom of the screen that shows the way to a ToonTask."""
import math

from direct.gui.DirectGui import DirectFrame, DirectLabel
from panda3d.core import (AmbientLight, AntialiasAttrib, DirectionalLight, Geom, GeomNode, GeomTriangles,
                          GeomVertexData, GeomVertexFormat, GeomVertexWriter, NodePath, TransparencyAttrib, Vec3, Vec4)

from toontown.toonbase import TTLocalizer, ToontownGlobals

# Half of the shape, seen from above, from the tip to the notch at the back.
HALF = ((0, 1.0), (0.78, 0.02), (0.36, 0.02), (0.36, -0.86), (0, -0.7))
THICK = 0.44
BEVEL = 0.07
TILT = 48  # How far it leans towards the player.
SIZE = 0.165
GOLD = Vec4(1.0, 0.8, 0.12, 1)


def outline(grow=0.0):
    """The points around the shape, against the clock, with every side moved out by this much."""
    points = [(-x, y) for x, y in HALF if x] + [(x, y) for x, y in reversed(HALF)]
    if not grow:
        return points
    moved = []
    for i, (x, y) in enumerate(points):
        before, after = points[i - 1], points[(i + 1) % len(points)]
        ways = []
        for a, b in ((before, (x, y)), ((x, y), after)):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dx, dy)
            ways.append((dy / length, -dx / length))
        nx, ny = ways[0][0] + ways[1][0], ways[0][1] + ways[1][1]
        reach = grow / max(0.35, (nx * ways[0][0] + ny * ways[0][1]))
        moved.append((x + nx * reach, y + ny * reach))
    return moved


def makeSolid(grow=0.0):
    data = GeomVertexData('arrow', GeomVertexFormat.getV3n3(), Geom.UHStatic)
    vertex, normal = GeomVertexWriter(data, 'vertex'), GeomVertexWriter(data, 'normal')
    triangles = GeomTriangles(Geom.UHStatic)
    count = [0]

    def face(*points):
        points = [Vec3(*point) for point in points]
        up = (points[1] - points[0]).cross(points[2] - points[0])
        up.normalize()
        for point in points:
            vertex.addData3(point)
            normal.addData3(up)
        for i in range(1, len(points) - 1):
            triangles.addVertices(count[0], count[0] + i, count[0] + i + 1)
        count[0] += len(points)

    side, flat = outline(grow), outline(grow - BEVEL)
    high = THICK / 2 + grow
    low = high - BEVEL
    for z, turn in ((high, 1), (-high, -1)):
        middle = (0, 0.3, z)  # From here every corner can be seen, so the triangles do not lie over each other.
        for i, (x, y) in enumerate(flat):
            nx, ny = flat[(i + 1) % len(flat)]
            face(middle, *(((x, y, z), (nx, ny, z)) if turn > 0 else ((nx, ny, z), (x, y, z))))
    for i in range(len(side)):
        (x, y), (nx, ny) = side[i], side[(i + 1) % len(side)]
        (fx, fy), (gx, gy) = flat[i], flat[(i + 1) % len(flat)]
        face((x, y, -low), (nx, ny, -low), (nx, ny, low), (x, y, low))
        face((x, y, low), (nx, ny, low), (gx, gy, high), (fx, fy, high))
        face((fx, fy, -high), (gx, gy, -high), (nx, ny, -low), (x, y, -low))
    geom = Geom(data)
    geom.addPrimitive(triangles)
    node = GeomNode('arrow')
    node.addGeom(geom)
    return NodePath(node)


def makeMark():
    """A small flat one that points to the left."""
    mark = NodePath('mark')
    shape = makeSolid()
    shape.setColor(GOLD)
    shape.setH(90)
    shape.setSz(0.01)
    shape.reparentTo(mark)
    mark.setP(90)
    mark.setScale(0.029)
    return mark


class TaskArrow(DirectFrame):
    def __init__(self):
        DirectFrame.__init__(self, parent=base.a2dBottomCenter, relief=None, pos=(0, 0, 0.285))
        self.tilt = self.attachNewNode('tilt')
        self.tilt.setP(TILT)
        self.tilt.setScale(SIZE)
        self.turning = self.tilt.attachNewNode('turning')
        solid = makeSolid()
        solid.reparentTo(self.turning)
        solid.setColor(GOLD)
        for light, color, hpr in ((AmbientLight('arrow-all'), Vec4(0.5, 0.46, 0.5, 1), None), (DirectionalLight('arrow-sun'), Vec4(0.72, 0.72, 0.66, 1), (-30, -58, 0))):
            light.setColor(color)
            path = self.attachNewNode(light)
            if hpr:
                path.setHpr(*hpr)
            solid.setLight(path)
        self.tilt.setDepthTest(True)
        self.tilt.setDepthWrite(True)
        self.tilt.setAntialias(AntialiasAttrib.MMultisample)
        self.text = DirectLabel(parent=self, relief=None, text='', text_scale=0.056, text_fg=(1, 1, 1, 1), text_shadow=(0, 0, 0, 1),
                                text_font=ToontownGlobals.getInterfaceFont(), textMayChange=1, pos=(0, 0, -0.2))
        self.distance = DirectLabel(parent=self, relief=None, text='', text_scale=0.043, text_fg=(1, 0.9, 0.35, 1), text_shadow=(0, 0, 0, 1),
                                    text_font=ToontownGlobals.getInterfaceFont(), textMayChange=1, pos=(0, 0, -0.25))
        self.angle = None
        self.hide()

    def appear(self, name):
        self.text['text'] = name
        if self.isHidden():
            self.angle = None
            self.show()
            # Names and chat at the edge of the screen keep out of its place.
            base.setCellsAvailable([base.bottomCells[2]], 0)

    def setDistance(self, feet):
        text = TTLocalizer.TaskHelperFeet % round(feet)
        if self.distance['text'] != text:
            self.distance['text'] = text

    def giveBackPlace(self):
        base.setCellsAvailable([base.bottomCells[2]], 1)

    def turnTo(self, angle):
        """Turns there smoothly. The angle is with the clock, and 0 is straight ahead."""
        if self.angle is None:
            self.angle = angle
        way = (angle - self.angle + 180) % 360 - 180
        self.angle += way * min(1, globalClock.getDt() * 9)
        self.turning.setH(-self.angle)
        self.turning.setPos(self.turning.getQuat().getForward() * 0.07 * math.sin(globalClock.getFrameTime() * 4))
