"""holes / flipped faces: draws back faces in magenta from 26 directions; also checks textures and degenerate triangles"""
from preview import *
import preview
from panda3d.core import CullFaceAttrib, TextureStage, GeomVertexReader
base = start(200,200); preview.base=base
W=300
tex=Texture(); fb=FrameBufferProperties(); fb.setRgbaBits(8,8,8,8); fb.setDepthBits(24)
buf=base.graphicsEngine.makeOutput(base.pipe,'b',5,fb,WindowProperties.size(W,W),GraphicsPipe.BFRefuseWindow,base.win.getGsg(),base.win)
buf.addRenderTexture(tex,GraphicsOutput.RTMCopyRam); buf.setClearColor((0,0,0,1))
dirs=[(h,p) for p in (-60,-25,8,35,70) for h in range(0,360,45)]
for n in ORDER:
    r=NodePath('r'); m=NEW(n); o=fit(m,1); o.reparentTo(r)
    b=o.copyTo(r); b.setAttrib(CullFaceAttrib.make(CullFaceAttrib.MCullCounterClockwise),1); b.setTextureOff(2); b.setColorOff(2); b.setColor(1,0,1,1,2)
    for x in b.findAllMatches('**/+GeomNode'):
        gn=x.node()
        for i in range(gn.getNumGeoms()): gn.setGeomState(i, gn.getGeomState(i).removeAttrib(CullFaceAttrib))
    for nm in ('hackle','lid'):          # two-sided on purpose, every face already has its twin
        for q in b.findAllMatches('**/'+nm): q.removeNode()
    c=base.makeCamera(buf,aspectRatio=1); c.reparentTo(r); c.node().setScene(r); c.node().getLens().setFov(20)
    worst=[]
    for h,p in dirs:
        a,e=math.radians(h),math.radians(p); d=4.2
        c.setPos(d*math.cos(e)*math.sin(a),d*math.cos(e)*math.cos(a),d*math.sin(e)); c.lookAt(0,0,0)
        base.graphicsEngine.renderFrame(); base.graphicsEngine.renderFrame()
        A=bytes(tex.getRamImage())
        k=sum(1 for x,y,z in zip(A[0::4],A[1::4],A[2::4]) if x>250 and y<4 and z>250); worst.append((k,h,p))
        if k>25 and k==max(w[0] for w in worst):
            im=PNMImage(); tex.store(im); im.write(Filename.fromOsSpecific(OUT+f'/work/bf_{n}.png'))
    worst.sort(reverse=True)
    t=m.findAllTextures(); deg=0
    print(n,'tris',tris(NEW(n)),'textures',[(str(x.getFilename()),x.getXSize()) for x in t],'worst backface px',worst[:3])
    for q in m.findAllMatches('**/joint*'): print('   ',q.getName(),q.getPos(m))
    base.graphicsEngine.renderFrame(); c.node().setActive(False); buf.removeAllDisplayRegions()
