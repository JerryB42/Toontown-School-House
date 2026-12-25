import json, sys, subprocess, numpy as np
from PIL import Image
S = sys.argv[1]
if sys.argv[2] == 'jobs':
    L = [j['look'][0] for j in json.load(open(S + '/tp/jobs.json'))['pictures']]; Z = [0, 0, 0]
    P = [('guard', 2, 46, 'bored', 40, 14), ('guard2', 5, 46, 'bored', 40, 14), ('guard3', 2, 46, 'think', 25, 10), ('duck', 2, 0, 'think', 25, 10), ('cat', 8, 0, 'neutral', 0, 16), ('rabbit', 1, 0, 'teleport', 5, 8), ('monkey', 6, 0, 'think', 25, 12), ('bear', 5, 0, 'think', 25, -6)]
    json.dump([{'name': n, 'look': [L[l], [h, 0, 0], Z, Z, Z], 'pose': p, 'frame': f, 'turn': t, 'size': [540, 720]} for n, l, h, p, f, t in P], open(S + '/crew/hd.json', 'w'))
else:
    for j in json.load(open(S + '/crew/hd.json')):
        b, w = [np.asarray(Image.open('%s/crew/%s_%s.png' % (S, j['name'], q)).convert('RGB')).astype(float) for q in 'bw']; a = np.clip(1 - (w - b).mean(2) / 255, 0, 1); c = np.clip(b / np.maximum(a, .02)[..., None], 0, 255)
        im = Image.fromarray(np.dstack([c, a * 255]).round().astype('uint8'), 'RGBA'); box = im.getchannel('A').point(lambda v: 255 * (v > 8)).getbbox(); im.crop(box).save('%s/crew/%s.png' % (S, j['name'])); print(j['name'], box)
