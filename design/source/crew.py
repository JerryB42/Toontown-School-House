"""See-through pictures of real toons: black and white backgrounds, then work out what is solid."""
import json, os, sys, traceback
sys.path.insert(0, os.getcwd())
from starter import photo
from panda3d.core import Filename, Point3
S = sys.argv[1]; jobs = json.load(open(sys.argv[2]))
photo.startEngine(); st = photo.Studio(100)
for j in jobs:
    try:
        toon = st.makeToon(j['look'], j['pose'], j['frame'], j.get('turn', 0)); low, high = toon.getTightBounds(); w, h = j.get('size', [300, 400])
        import math
        half = max((high[2] - low[2]) / 2, (high[0] - low[0]) / 2 * h / w) * 1.04; c = Point3((low + high) * .5); fov = 2 * math.degrees(math.atan(math.tan(math.radians(9)) * min(w / h, 1)))
        for n, bg in (('b', (0, 0, 0)), ('w', (255, 255, 255))): st.take(w, h, bg, c, half / math.tan(math.radians(9)) + (high[1] - low[1]) / 2, fov).write(Filename.fromOsSpecific('%s/crew/%s_%s.png' % (S, j['name'], n)))
        toon.delete()
    except Exception as e: print('SKIP', j['name'], repr(e)[:160], flush=True)
print('done', flush=True); os._exit(0)
