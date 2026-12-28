"""Continues scenes that were built for old, narrow screens, so wide windows don't show where they end."""
from panda3d.core import CullFaceAttrib, Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat
from panda3d.core import GeomVertexReader, GeomVertexWriter, Mat4, NodePath, Plane, PlaneNode, Point3, Vec3
NAME = 'wide'


def extend(node, planes, space=None):
    """Adds a mirrored copy of the node behind each plane: (point, direction to grow in[, shift]), seen from space."""
    if space is None:
        space = node.getParent()
    mat = node.getMat(space)
    back = Mat4(mat)
    back.invertInPlace()
    copies = []
    for point, normal, *shift in planes:
        n = Vec3(normal)
        n.normalize()
        move = n * (2 * n.dot(Vec3(point))) + (Vec3(*shift[0]) if shift else Vec3(0))
        mirror = Mat4(1 - 2 * n[0] * n[0], -2 * n[0] * n[1], -2 * n[0] * n[2], 0,
                      -2 * n[1] * n[0], 1 - 2 * n[1] * n[1], -2 * n[1] * n[2], 0,
                      -2 * n[2] * n[0], -2 * n[2] * n[1], 1 - 2 * n[2] * n[2], 0,
                      move[0], move[1], move[2], 1)
        holder = NodePath(NAME)
        copy = node.copyTo(holder)
        copy.setMat(mat * mirror * back)
        copy.setAttrib(CullFaceAttrib.makeReverse())
        for solid in copy.findAllMatches('**/+CollisionNode'):
            solid.removeNode()
        copies.append(holder)
    for holder in copies:
        holder.reparentTo(node)


def extendCard(node):
    """Goes on with the outer colors of a flat picture to its left and right."""
    for path in [node] if node.node().isGeomNode() else list(node.findAllMatches('**/+GeomNode')):
        geom = path.node().getGeom(0)
        vertices, uvs = GeomVertexReader(geom.getVertexData(), 'vertex'), GeomVertexReader(geom.getVertexData(), 'texcoord')
        corners = {}
        while not vertices.isAtEnd():
            uv = uvs.getData2()
            corners[round(uv[0], 3), round(uv[1], 3)] = (Point3(vertices.getData3()), uv[0], uv[1])
        columns, rows = sorted({u for u, v in corners}), sorted({v for u, v in corners})
        strips = GeomNode(NAME)
        for edge, other in ((columns[0], columns[-1]), (columns[-1], columns[0])):
            data = GeomVertexData(NAME, GeomVertexFormat.getV3t2(), Geom.UHStatic)
            vertex, texcoord = GeomVertexWriter(data, 'vertex'), GeomVertexWriter(data, 'texcoord')
            for v in (rows[0], rows[-1]):
                here = corners[edge, v]
                for point in (here[0], here[0] + (here[0] - corners[other, v][0]) * 1.5):
                    vertex.addData3(point)
                    texcoord.addData2(here[1], here[2])
            triangles = GeomTriangles(Geom.UHStatic)
            triangles.addVertices(0, 1, 2)
            triangles.addVertices(1, 3, 2)
            strip = Geom(data)
            strip.addPrimitive(triangles)
            strips.addGeom(strip, path.node().getGeomState(0))
        path.attachNewNode(strips).setTwoSided(True)


def extendMakeAToonRoom(room):
    """The walls end left of the furniture and right of the window, and the floor with them."""
    for wall in room.findAllMatches('**/wall1'):
        extend(wall, [((-8.33, 8.27, 0), (-1, 0, 0), (0, 0.03, 0))], room)
    for wall in room.findAllMatches('**/wall2'):
        extend(wall, [((7.93, wall.getTightBounds(room)[0][1], 0), (0.108, -0.994, 0))], room)
    extend(room.find('**/floor'), [((-8.52, 8.35, 0), (-0.989, 0.146, 0)), ((6.74, 8.35, 0), (0.996, 0.09, 0))], room)


def extendElevator(model):
    """Makes the cabin longer towards the camera, which stands behind its open back."""
    if not model.find('**/' + NAME).isEmpty():
        return
    cabin = model.find('**/elevator/+GeomNode') or model.find('**/elevator')
    if cabin.isEmpty():
        return
    end = cabin.getTightBounds(model)[1][1]
    for part in list(model.findAllMatches('**/elevator')) + list(model.findAllMatches('**/ground')):
        extend(part, [((0, end, 0), (0, 1, 0))], model)
    # The back wall can't be seen from behind, but its mirrored copy can.
    cut = model.attachNewNode(PlaneNode(NAME, Plane(Vec3(0, 1, 0), Point3(0, end + 0.01, 0))))
    for copy in model.findAllMatches('**/%s/+GeomNode' % NAME):
        copy.setClipPlane(cut)


def restore(model):
    """Takes the copies away again."""
    if not model.isEmpty():
        for copy in model.findAllMatches('**/' + NAME):
            copy.removeNode()
