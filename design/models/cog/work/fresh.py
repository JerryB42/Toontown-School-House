from panda3d.core import *
import sys, os
loadPrcFileData('', 'window-type none\naudio-library-name null\nmodel-cache-dir')
L = Loader.getGlobalPtr(); D = Filename.fromOsSpecific(sys.argv[1])
getModelPath().clear()
for n in ('burnout', 'burnout-head', 'burnout-mug'):
    m = NodePath(L.loadSync(Filename(D, n + '.bam')))
    for t in m.findAllTextures(): print(n, t.getName(), t.getXSize(), t.getYSize(), 'found', t.getFullpath().exists(), str(t.getFullpath()).split('/cog/')[-1], 'resources' in str(t.getFullpath()))
m = NodePath(L.loadSync(Filename(D, 'burnout.bam'))); print(m.find('**/+Character'), [m.find('**/' + j).getName() for j in ('joint_head', 'joint_Rhold', 'joint_attachMeter')], m.find('**/burnout').getParent().getName())
