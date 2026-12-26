# C:\\Python314\\python.exe preview_compose.py  (puts the rows rendered by preview.py on one sheet)
from PIL import Image, ImageDraw, ImageFont
import json, glob, os
D = os.path.dirname(os.path.abspath(__file__)); names = json.load(open(D + '/_rows.json')); rows = []
for i, n in enumerate(names):
    p = glob.glob(D + '/_row%d_*.png' % i)[0]; h = int(p.rsplit('_', 1)[1][:-4])
    im = Image.open(p).convert('RGB').resize((1600, 900), Image.LANCZOS).crop((0, 450 - h // 2, 1600, 450 - h // 2 + h)); os.remove(p); rows.append((n, im))
os.remove(D + '/_rows.json')
H = sum(r[1].size[1] + 26 for r in rows); out = Image.new('RGB', (1600, H), (45, 52, 70)); y = 0
f = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 16); d = ImageDraw.Draw(out)
for name, im in rows:
    d.text((10, y + 4), name, font=f, fill=(255, 255, 255)); out.paste(im, (0, y + 26)); y += im.size[1] + 26
out.save(D + '/preview.png')
