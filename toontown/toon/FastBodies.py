"""
Draws Toons and Cogs fast. The look stays the same, down to the pixel.

A Toon is made of about 16 parts and a Cog of about 14. The engine draws them one by one and bends every
part on the processor. Here all of them become one body, and the graphics card bends it.

The parts themselves stay where they are, only out of sight of the cameras, so everything else in the game
goes on using them: it shows and hides mouths, changes clothes and colours and hangs things on joints.
FastBody.look reads what the parts look like now and tells it to the graphics card. When a part looks in a
way that can not be copied (see-through, cut off, a second texture on it ...), the body steps back and the
parts are drawn the normal way, until all is normal again.

fast-bodies 0 in the settings file turns all of this off.
"""
import weakref
from array import array
from direct.directnotify import DirectNotifyGlobal
from pandac.PandaModules import *

notify = DirectNotifyGlobal.directNotify.newCategory('FastBodies')

MaxParts = 40
MaxJoints = 96
MaxTextures = 16
FirstPause = 30
LongestPause = 1800
MostShapes = 150
MostPieces = 1000
MakePerFrame = 3            # new bodies in one frame, so that a crowd does not stop the game

# every camera, but not the bit for hide() and show()
AllCameras = BitMask32.allOn() & ~PandaNode.getOverallBit()

VertexShader = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat4 p3d_TransformTable[%(joints)d];
uniform vec4 partInfo[%(parts)d];
uniform vec4 partColor[%(parts)d];
in vec4 vertex;
in vec2 texcoord;
in vec4 color;
in vec2 place;
in vec4 transform_weight;
in uvec4 transform_index;
out vec2 uv;
out vec4 tint;
out float far;
flat out int tex;
flat out int see;
void main() {
  int part = int(place.x + 0.5);
  vec4 info = partInfo[part];
  vec4 point = vec4(vertex.xyz, 1);
  vec4 bent = (p3d_TransformTable[transform_index.x] * point) * transform_weight.x
            + (p3d_TransformTable[transform_index.y] * point) * transform_weight.y
            + (p3d_TransformTable[transform_index.z] * point) * transform_weight.z
            + (p3d_TransformTable[transform_index.w] * point) * transform_weight.w;
  bent = p3d_TransformTable[int(place.y + 0.5)] * vec4(bent.xyz, 1);
  if (info.w < 0.5) {
    gl_Position = vec4(2, 2, 2, 1);
  } else {
    gl_Position = p3d_ModelViewProjectionMatrix * vec4(bent.xyz, 1);
    gl_Position.z -= info.y * 0.00002 * gl_Position.w;
  }
  far = -(p3d_ModelViewMatrix * vec4(bent.xyz, 1)).z;
  uv = texcoord;
  see = int(mod(info.z + 0.5, 2.0));
  tint = info.z > 1.5 ? color * partColor[part] : partColor[part];
  tex = int(info.x + 0.5);
}
"""

PixelShader = """#version 150
uniform vec4 p3d_ColorScale;
%(fogInput)s
%(textures)s
in vec2 uv;
in vec4 tint;
in float far;
flat in int tex;
flat in int see;
out vec4 result;
void main() {
  vec4 c = vec4(1);
  %(pick)s
  c *= tint;
  if (see == 0) c.a = 1; else if (c.a < 0.004) discard;
  c *= p3d_ColorScale;
  %(fog)s
  result = c;
}
"""

FogInput = 'uniform struct p3d_FogParameters { vec4 color; float density; float start; float end; float scale; } p3d_Fog;'
FogKinds = {None: ('', ''),
 'line': (FogInput, 'c.rgb = mix(p3d_Fog.color.rgb, c.rgb, clamp((p3d_Fog.end - far) * p3d_Fog.scale, 0.0, 1.0));'),
 'thick': (FogInput, 'c.rgb = mix(p3d_Fog.color.rgb, c.rgb, clamp(exp2(-p3d_Fog.density * far * 1.442695), 0.0, 1.0));')}

# What may be set on the nodes above a body, because the body then gets it too
Inherited = (ColorScaleAttrib, CullBinAttrib, DepthWriteAttrib, DepthTestAttrib, AntialiasAttrib, FogAttrib, DepthOffsetAttrib, RescaleNormalAttrib, ShadeModelAttrib, AlphaTestAttrib)
# What can be copied from a part
Copied = (ColorAttrib, ColorScaleAttrib, TextureAttrib, CullFaceAttrib, TransparencyAttrib, RescaleNormalAttrib, ShadeModelAttrib, AntialiasAttrib)
AllKinds = [ kind for kind in (ColorScaleAttrib, CullBinAttrib, DepthWriteAttrib, DepthTestAttrib, AntialiasAttrib, FogAttrib, DepthOffsetAttrib, RescaleNormalAttrib, ShadeModelAttrib, AlphaTestAttrib,
 ColorAttrib, TextureAttrib, CullFaceAttrib, TransparencyAttrib, ClipPlaneAttrib, ColorBlendAttrib, ColorWriteAttrib, LightAttrib, MaterialAttrib, RenderModeAttrib, ShaderAttrib, StencilAttrib, TexGenAttrib, TexMatrixAttrib, ScissorAttrib, LogicOpAttrib) ]
NotInherited = [ kind for kind in AllKinds if kind not in Inherited ]
NotCopied = [ kind for kind in AllKinds if kind not in Copied ]

_shaders = {}
_stages = []
_formats = []
_pieces = {}                # one part of a model, read only once
_shapes = {}                # all parts of one kind of body together, shared by everybody who has it


def getShader(textures, fog):
    key = (textures, fog)
    if key not in _shaders:
        numbers = {'joints': MaxJoints, 'parts': MaxParts}
        lines = [ 'uniform sampler2D p3d_Texture%d;' % i for i in range(textures) ]
        pick = [ 'if (tex == %d) c = texture(p3d_Texture%d, uv);' % (i, i) for i in range(textures) ]
        fogInput, fogLine = FogKinds[fog]
        _shaders[key] = Shader.make(Shader.SLGLSL, VertexShader % numbers, PixelShader % {'fogInput': fogInput,
         'fog': fogLine,
         'textures': '\n'.join(lines),
         'pick': ' else '.join(pick)})
    return _shaders[key]


def getStage(i):
    while len(_stages) <= i:
        stage = TextureStage('body%d' % len(_stages))
        stage.setSort(len(_stages))
        _stages.append(stage)

    return _stages[i]


def getCorners(primitive):
    if primitive.isIndexed():
        return primitive.getVertices().this
    return (primitive.getTypeIndex(), primitive.getFirstVertex(), primitive.getNumVertices())


def getFormat():
    """
    Exactly the format the engine wants on the graphics card, the joints in an array of their own behind the
    points. It changes any other one by itself and forgets the joints when it does that.
    """
    if not _formats:
        joints = GeomVertexArrayFormat()
        joints.addColumn(InternalName.getTransformWeight(), 4, Geom.NTFloat32, Geom.COther)
        joints.addColumn(InternalName.getTransformIndex(), 4, Geom.NTUint8, Geom.CIndex)
        points = GeomVertexArrayFormat()
        points.addColumn(InternalName.getVertex(), 3, Geom.NTFloat32, Geom.CPoint)
        points.addColumn(InternalName.getTexcoord(), 2, Geom.NTFloat32, Geom.CTexcoord)
        points.addColumn(InternalName.make('place'), 2, Geom.NTFloat32, Geom.COther)
        points.addColumn(InternalName.getColor(), 4, Geom.NTUint8, Geom.CColor)
        format = GeomVertexFormat()
        format.addArray(points)
        format.addArray(joints)
        spec = GeomVertexAnimationSpec()
        spec.setHardware(4, True)
        format.setAnimation(spec)
        _formats.append(GeomVertexFormat.registerFormat(format))
    return _formats[0]


def getJointName(transform):
    if isinstance(transform, JointVertexTransform):
        return transform.getJoint().getName()
    if isinstance(transform, UserVertexTransform):
        return transform.getName()
    return None


def findJoint(blend, number, name):
    """
    The same joint of another Toon. Every Toon has its joints in the same blends, but inside of a blend the
    engine sorts them by their place in the memory, so only the name is sure.
    """
    for q in range(blend.getNumTransforms()):
        transform = blend.getTransform(q)
        if getJointName(transform) == name:
            return transform
    return blend.getTransform(number)


class Piece:
    """The points of one part, read from its model."""

    def __init__(self, geom, twoSided):
        data = geom.getVertexData()
        n = self.count = data.getNumRows()
        points = GeomVertexReader(data, InternalName.getVertex())
        coords = data.hasColumn(InternalName.getTexcoord()) and GeomVertexReader(data, InternalName.getTexcoord())
        colors = data.hasColumn(InternalName.getColor()) and GeomVertexReader(data, InternalName.getColor())
        self.floats = array('f')
        self.colors = bytearray()
        for i in range(n):
            x, y, z = points.getData3()
            u, v = coords.getData2() if coords else (0.0, 0.0)
            self.floats.extend((x, y, z, u, v))
            if colors:
                self.colors.extend([ int(max(0.0, min(1.0, c)) * 255 + 0.5) for c in colors.getData4() ])

        if not colors:
            self.colors = bytearray(b'\xff' * (4 * n))
        self.joints = []        # where in the table of the part a joint is found: (blend, number, name)
        self.weights = None
        table = data.getTransformBlendTable()
        if table:
            known = {}
            blends = []
            for b in range(table.getNumBlends()):
                blend = table.getBlend(b)
                some = sorted([ (-blend.getWeight(q), q) for q in range(blend.getNumTransforms()) ])[:4]
                total = sum([ w for w, q in some ]) or 1.0
                weights = [ w / total for w, q in some ]
                index = []
                for w, q in some:
                    joint = blend.getTransform(q).this
                    if joint not in known:
                        known[joint] = len(self.joints)
                        self.joints.append((b, q, getJointName(blend.getTransform(q))))
                    index.append(known[joint])

                rest = 4 - len(some)
                blends.append((array('f', weights + [0.0] * rest), bytes(index + [255] * rest)))

            rows = GeomVertexReader(data, InternalName.getTransformBlend())
            self.weights = array('f')
            self.index = bytearray()
            for i in range(n):
                weights, index = blends[rows.getData1i()]
                self.weights.extend(weights)
                self.index.extend(index)

        self.corners = array('H')
        for k in range(geom.getNumPrimitives()):
            corners = list(geom.getPrimitive(k).decompose().getVertexList())
            self.corners.extend(corners)
            if twoSided:
                corners.reverse()
                self.corners.extend(corners)


class Part:
    """One drawn shape of a Toon or Cog."""

    def __init__(self, path, number, geom, level):
        self.path = path
        self.node = path.node()
        self.number = number
        self.geom = geom
        self.level = level          # 0 the body itself, 1 eyes, 2 pupils: they lie flat on what is below them
        self.state = self.node.getGeomState(number)
        self.above = []


class Shape:
    """All pieces of one kind of body. Everybody who looks like that shares it."""

    def __init__(self, pieces, frames, count):
        # pieces: (piece, number of the part, joints of the piece in the table of the body, frame of the part)
        total = sum([ piece.count for piece, part, joints, frame in pieces ])
        first = bytearray(20 * total)
        second = bytearray(32 * total)
        corners = array('H')
        at = 0
        for piece, part, joints, frame in pieces:
            n = piece.count
            a, b = at * 20, (at + n) * 20
            if piece.weights:
                weights = memoryview(piece.weights).cast('B').tobytes()
                turn = bytes(joints) + bytes(256 - len(joints))
                index = bytes(piece.index).translate(turn)
            else:
                weights = array('f', (1.0, 0.0, 0.0, 0.0)).tobytes() * n
                index = bytes(4 * n)
            for k in range(16):
                first[a + k:b:20] = weights[k::16]
            for k in range(4):
                first[a + 16 + k:b:20] = index[k::4]
            a, b = at * 32, (at + n) * 32
            floats = piece.floats.tobytes()
            for k in range(20):
                second[a + k:b:32] = floats[k::20]
            place = array('f', (part, frame)).tobytes()
            for k in range(8):
                second[a + 20 + k:b:32] = place[k:k + 1] * n
            for k in range(4):
                second[a + 28 + k:b:32] = piece.colors[k::4]
            corners.extend([ at + c for c in piece.corners ])
            at += n

        self.users = 0
        self.data = GeomVertexData('fastbody', getFormat(), Geom.UHStatic)
        self.data.uncleanSetNumRows(total)
        memoryview(self.data.modifyArray(0)).cast('B')[:] = second
        memoryview(self.data.modifyArray(1)).cast('B')[:] = first
        self.corners = GeomTriangles(Geom.UHStatic)
        self.corners.setIndexType(Geom.NTUint16)
        rows = self.corners.modifyVertices()
        rows.uncleanSetNumRows(len(corners))
        memoryview(rows).cast('B')[:] = memoryview(corners).cast('B')
        self.corners.closePrimitive()


def tidyUp():
    """Forget the shapes that nobody has any more, so that a long game does not fill the memory."""
    if len(_shapes) > MostShapes:
        for key in [ key for key, shape in _shapes.items() if not shape.users ][:len(_shapes) - MostShapes]:
            del _shapes[key]

    if len(_pieces) > MostPieces:
        used = set()
        for key in _shapes:
            used.update([ part[0] for part in key ])

        for key in [ key for key in _pieces if key not in used ]:
            del _pieces[key]


class FastBody:
    """One level of detail of one Toon or Cog."""

    def __init__(self, owner, root):
        self.root = root
        self.node = None
        self.shown = False
        self.seen = None
        self.shape = None
        self.parts = self.findParts()
        self.usable = len(self.parts) > 2 and len(self.parts) <= MaxParts
        if self.usable:
            self.make(owner)

    def findParts(self):
        found = []

        def search(path, level):
            for child in path.getChildren():
                node = child.node()
                name = child.getName()
                changes = name.startswith('muzzle') or name.startswith('eyes') or 'pupil' in name or name == 'tail'
                if child.isHidden() and not changes and level == 0 or name in ('drop_shadow.egg', 'fastbody'):
                    continue
                here = level
                if name.startswith('eyes'):
                    here = 1
                elif 'pupil' in name:
                    here = 2
                if isinstance(node, GeomNode) and node.getNumGeoms():
                    some = [ Part(child, i, node.getGeom(i), here) for i in range(node.getNumGeoms()) ]
                    if min([ self.canCopy(part) for part in some ]):
                        found.extend(some)
                search(child, here)

        search(self.root, 0)
        found.sort(key=lambda part: part.level)
        # a part that stays on its own must not hang below one that goes out of sight
        joined = set([ part.path.getKey() for part in found ])
        bad = set()
        for part in found:
            for below in part.path.findAllMatches('**/+GeomNode'):
                if below.node().getNumGeoms() and below.getKey() not in joined:
                    bad.add(part.path.getKey())

        return [ part for part in found if part.path.getKey() not in bad ]

    def canCopy(self, part):
        """Is this a shape that can be a piece of a body at all?"""
        if part.path.getEffect(BillboardEffect.getClassType()):
            return False
        state = part.path.getState(self.root).compose(part.state)
        if self.readPart(part, state) is None:
            return False
        for k in range(part.geom.getNumPrimitives()):
            if part.geom.getPrimitive(k).getPrimitiveType() != Geom.PTPolygons:
                return False

        return part.geom.getVertexData().getSliderTable() is None

    def readPart(self, part, state):
        """(texture, colour, use the colours of the points) of a part, or None if it can not be copied"""
        for kind in NotCopied:
            if state.hasAttrib(kind):
                return
        texture = None
        attrib = state.getAttrib(TextureAttrib)
        if attrib and attrib.getNumOnStages():
            if attrib.getNumOnStages() > 1:
                return
            stage = attrib.getOnStage(0)
            if stage.getMode() != TextureStage.MModulate or stage.getTexcoordName() != InternalName.getTexcoord():
                return
            texture = attrib.getOnTexture(stage)
        attrib = state.getAttrib(TransparencyAttrib)
        if attrib and attrib.getMode() != TransparencyAttrib.MNone and part.level == 0:
            return
        attrib = state.getAttrib(ColorAttrib)
        color = VBase4(1, 1, 1, 1)
        points = attrib is None or attrib.getColorType() == ColorAttrib.TVertex
        if attrib and attrib.getColorType() == ColorAttrib.TFlat:
            color = VBase4(attrib.getColor())
        attrib = state.getAttrib(ColorScaleAttrib)
        if attrib and attrib.hasScale():
            scale = attrib.getScale()
            if scale[3] != 1:
                return
            color = VBase4(color[0] * scale[0], color[1] * scale[1], color[2] * scale[2], color[3])
        return (texture, color, points)

    def getTransform(self, path):
        """How a node moves inside the body. The engine works it out by itself whenever the body is drawn."""
        key = path.getKey()
        if key not in self.chains:
            if path == self.root:
                self.chains[key] = None
            else:
                above = self.getTransform(path.getParent())
                self.chains[key] = NodeVertexTransform(path.node(), above) if above else NodeVertexTransform(path.node())
        return self.chains[key]

    def getFrame(self, path):
        """the place of that in the table of the body"""
        if path == self.root:
            return 0
        key = path.getKey()
        if key not in self.frames:
            self.frames[key] = len(self.table)
            self.table.append(self.getTransform(path))
        return self.frames[key]

    def make(self, owner):
        still = UserVertexTransform('still')
        still.setMatrix(Mat4.identMat())
        self.table = [still]
        self.chains = {}
        self.frames = {}
        joints = {}
        pieces = []
        key = []
        for i, part in enumerate(self.parts):
            data = part.geom.getVertexData()
            cull = part.path.getState(self.root).compose(part.state).getAttrib(CullFaceAttrib)
            twoSided = bool(cull and cull.getActualMode() == CullFaceAttrib.MCullNone)
            pieceKey = (tuple([ data.getArray(k).this for k in range(data.getNumArrays()) ]), tuple([ getCorners(part.geom.getPrimitive(k)) for k in range(part.geom.getNumPrimitives()) ]), twoSided)
            if pieceKey not in _pieces:
                # the geom is kept with the piece, so nothing else can ever have the same key
                _pieces[pieceKey] = (Piece(part.geom, twoSided), part.geom)
            piece = _pieces[pieceKey][0]
            part.flat = bool(piece.joints) and part.node.getTransform().isIdentity()
            frame = self.getFrame(part.path.getParent() if part.flat else part.path)
            places = []
            table = data.getTransformBlendTable()
            for b, q, name in piece.joints:
                joint = findJoint(table.getBlend(b), q, name)
                if joint.this not in joints:
                    joints[joint.this] = len(self.table)
                    self.table.append(joint)
                places.append(joints[joint.this])

            pieces.append((piece, i, places, frame))
            key.append((pieceKey, frame, tuple(places)))

        if len(self.table) > MaxJoints:
            notify.warning('%s has too many joints: %d' % (owner.getName(), len(self.table)))
            self.usable = False
            return
        key = tuple(key)
        if key not in _shapes:
            tidyUp()
            _shapes[key] = Shape(pieces, None, len(self.parts))
        # the ones used last are at the end
        shape = _shapes[key] = _shapes.pop(key)
        shape.users += 1
        self.shape = shape
        data = GeomVertexData(shape.data)
        table = TransformTable()
        for transform in self.table:
            table.addTransform(transform)

        data.setTransformTable(TransformTable.registerTable(table))
        geom = Geom(data)
        geom.addPrimitive(shape.corners)
        node = GeomNode('fastbody')
        node.addGeom(geom)
        sphere = self.root.getBounds()
        if sphere.isEmpty() or sphere.isInfinite():
            sphere = BoundingSphere(Point3(0, 0, 2), 4)
        node.setBounds(BoundingSphere(sphere.getCenter(), sphere.getRadius() * 1.4))
        node.setFinal(True)
        node.setIntoCollideMask(BitMask32.allOff())
        self.node = self.root.attachNewNode(node)
        self.node.hide()
        # The engine passes by a model that has nothing left to draw and its joints would stand still. An empty
        # thing to draw in each of them keeps them moving.
        self.keepers = []
        for path in self.root.findAllMatches('**/+Character'):
            self.keepers.append(path.attachNewNode(GeomNode('fastkeep')))

        # every node whose look counts for the parts
        self.watched = []
        self.joined = []
        known = set()
        for part in self.parts:
            if part.path.getKey() not in known or part.node not in self.joined:
                if part.node not in self.joined:
                    self.joined.append(part.node)
            path = part.path
            while path != self.root:
                part.above.append(path.node())
                if path.getKey() not in known:
                    known.add(path.getKey())
                    self.watched.append(path.node())
                path = path.getParent()

        self.over = []
        path = self.root
        while True:
            self.over.append(path.node())
            if path == owner:
                break
            path = path.getParent()

    def getSeen(self):
        """changes whenever any of the parts looks different"""
        seen = [ (node.getState().this, node.isOverallHidden(), node.getNumParents() and node.getParent(0).this) for node in self.watched ]
        seen += [ node.getState().this for node in self.over ]
        seen += [ (node.getNumChildren(), node.getNumParents(), node.getTransform().this) for node in self.joined ]
        return seen

    def check(self, fog):
        if not self.usable:
            return
        seen = self.getSeen()
        if seen != self.seen or fog != self.fogNow:
            self.look(fog)
            self.seen = seen

    fogNow = 0

    def look(self, fog):
        """Copy what the parts look like now."""
        self.fogNow = fog
        # held on to, so that the numbers in self.seen stay theirs
        self.held = [ node.getState() for node in self.watched + self.over ] + [ node.getTransform() for node in self.joined ]
        for state in [ node.getState() for node in self.over ]:
            for kind in NotInherited:
                attrib = state.getAttrib(kind)
                if attrib and not (kind is TransparencyAttrib and attrib.getMode() == TransparencyAttrib.MNone):
                    return self.stepBack()

            attrib = state.getAttrib(ColorScaleAttrib)
            if attrib and attrib.hasScale() and attrib.getScale()[3] != 1:
                return self.stepBack()

        for part in self.parts:
            if not self.root.isAncestorOf(part.path):
                # somebody took it off, like the head of a Toon that is dressed up as a Cog
                return self.stepBack()

        textures = []
        infos = PTALVecBase4f.emptyArray(MaxParts)
        colors = PTALVecBase4f.emptyArray(MaxParts)
        for i, part in enumerate(self.parts):
            hidden = False
            for node in part.above:
                if node.isOverallHidden():
                    hidden = True
                    break

            if hidden:
                continue
            some = self.readPart(part, part.path.getState(self.root).compose(part.state))
            if some is None or part.flat and not part.node.getTransform().isIdentity():
                return self.stepBack()
            texture, color, points = some
            if texture is None:
                slot = 99
            else:
                if texture not in textures:
                    textures.append(texture)
                slot = textures.index(texture)
            infos.setElement(i, LVecBase4f(slot, part.level, (1 if part.level else 0) + (2 if points else 0), 1))
            colors.setElement(i, LVecBase4f(*color))

        for node in self.joined:
            if node.getNumParents() > 1:
                # somebody else shows it too, like a Cog that falls apart
                return self.stepBack()
            for child in node.getChildren():
                if isinstance(child, GeomNode) and child.getNumGeoms() and child not in self.joined and not child.isOverallHidden():
                    return self.stepBack()

        if len(textures) > MaxTextures:
            return self.stepBack()
        attrib = TextureAttrib.make()
        for i, texture in enumerate(textures):
            attrib = attrib.addOnStage(getStage(i), texture)

        shader = ShaderAttrib.make(getShader(len(textures), fog))
        shader = shader.setShaderInput('partInfo', infos)
        shader = shader.setShaderInput('partColor', colors)
        shader = shader.setFlag(ShaderAttrib.F_hardware_skinning, True)
        blend = ColorBlendAttrib.make(ColorBlendAttrib.MAdd, ColorBlendAttrib.OIncomingAlpha, ColorBlendAttrib.OOneMinusIncomingAlpha)
        self.node.setState(RenderState.make(attrib, shader, blend, ColorAttrib.makeOff()))
        if not self.shown:
            self.shown = True
            self.node.show()
            for node in self.joined:
                node.adjustDrawMask(BitMask32.allOff(), AllCameras, BitMask32.allOff())

    def stepBack(self):
        """Let the parts be drawn the normal way."""
        if self.shown:
            self.shown = False
            self.node.hide()
            for node in self.joined:
                node.adjustDrawMask(BitMask32.allOff(), BitMask32.allOff(), AllCameras)

    def remove(self):
        if self.node:
            self.stepBack()
            self.node.removeNode()
            self.node = None
            for path in self.keepers:
                path.removeNode()

            self.keepers = []
            self.shape.users -= 1
        self.usable = False
        self.parts = []


class Entry:

    def __init__(self, owner):
        self.owner = weakref.ref(owner)
        self.bodies = None
        self.changed = True
        self.pause = FirstPause
        self.again = 0
        self.turn = 0
        self.fog = None
        self.normal = False
        self.netState = None

    def clear(self):
        for body in self.bodies or ():
            body.remove()

        self.bodies = None


class FastBodyManager:

    def __init__(self):
        self.entries = {}
        self.frame = 0
        self.wanted = ConfigVariableBool('fast-bodies', True).getValue()
        self.ready = None

    def add(self, owner):
        """A new Toon or Cog, or one that got other parts."""
        entry = self.entries.get(id(owner))
        if entry is not None and entry.owner() is owner:
            entry.clear()
            entry.changed = True
        else:
            self.entries[id(owner)] = Entry(owner)
        if not taskMgr.hasTaskNamed('fastBodies'):
            # after everything that moves, right before the picture is drawn
            taskMgr.add(self.work, 'fastBodies', sort=49)

    def clear(self, owner):
        """Call this before parts are taken away."""
        entry = self.entries.get(id(owner))
        if entry is not None and entry.owner() is owner:
            entry.clear()

    def remove(self, owner):
        entry = self.entries.get(id(owner))
        if entry is not None and entry.owner() is owner:
            entry.clear()
            del self.entries[id(owner)]

    def change(self, owner):
        """Something looks different right now, like closed eyes."""
        entry = self.entries.get(id(owner))
        if entry is not None:
            entry.changed = True

    def setWanted(self, wanted):
        """Turn it on or off while the game runs."""
        self.wanted = wanted
        if not wanted:
            for entry in self.entries.values():
                entry.clear()

    def isReady(self):
        gsg = base.win and base.win.getGsg()
        if not gsg:
            return False
        if self.ready is None:
            self.ready = bool(gsg.getSupportsBasicShaders() and gsg.getSupportsGlsl())
            if not self.ready:
                notify.warning('this graphics card can not do it, Toons and Cogs are drawn the normal way')
        return self.ready

    def isNormal(self, entry, owner):
        """Is it in the world, with nothing special set around it?"""
        parent = owner.getParent()
        if parent.isEmpty() or owner.getTop() != render:
            entry.netState = None
            return False
        state = parent.getNetState()
        if entry.netState is not None and state.this == entry.netState.this:
            return entry.normal
        entry.netState = state
        entry.normal = True
        for kind in NotInherited:
            attrib = state.getAttrib(kind)
            if attrib and kind not in (TextureAttrib, CullFaceAttrib, RenderModeAttrib):
                if kind is TransparencyAttrib and attrib.getMode() == TransparencyAttrib.MNone:
                    continue
                entry.normal = False

        fog = state.getAttrib(FogAttrib)
        fog = fog and fog.getFog()
        entry.fog = None
        if fog:
            entry.fog = 'line' if fog.getMode() == Fog.MLinear else 'thick' if fog.getMode() == Fog.MExponential else None
            if entry.fog is None:
                entry.normal = False
        return entry.normal

    def work(self, task):
        self.frame += 1
        if not self.wanted or not self.isReady():
            return task.cont
        made = 0
        looked = False
        gone = None
        for key, entry in self.entries.items():
            entry.turn += 1
            if not entry.changed and entry.turn % 2:
                continue
            owner = entry.owner()
            if owner is None or owner.isEmpty():
                gone = gone or []
                gone.append(key)
                continue
            bodies = entry.bodies
            if not self.isNormal(entry, owner):
                if bodies:
                    for body in bodies:
                        if body.usable:
                            body.stepBack()
                            body.seen = None
                continue
            if bodies is None:
                if made >= MakePerFrame:
                    continue
                made += 1
                try:
                    entry.bodies = bodies = [ FastBody(owner, root) for root in owner.getFastRoots() ]
                except Exception as e:
                    notify.warning('no fast body for %s: %r' % (owner.getName(), e))
                    entry.bodies = bodies = []
                entry.changed = True
                entry.pause = FirstPause
                entry.again = entry.turn + entry.pause
            elif not looked and entry.turn >= entry.again:
                # some parts are out of sight while a Toon arrives, so look for more of them now and then
                looked = True
                entry.pause = min(entry.pause * 2, LongestPause)
                entry.again = entry.turn + entry.pause
                if [ body for body in bodies if len(body.findParts()) > len(body.parts) ]:
                    entry.clear()
                    entry.changed = True
                    continue
            if entry.changed:
                entry.changed = False
                for body in bodies:
                    body.check(entry.fog)

            elif bodies:
                bodies[(entry.turn // 2) % len(bodies)].check(entry.fog)

        if gone:
            for key in gone:
                del self.entries[key]

        return task.cont


manager = FastBodyManager()
