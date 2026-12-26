from PIL import Image, ImageDraw, ImageFont
import json, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = HERE + '/renders/cells/'
T = {k.split('_acc_')[1]: v for k, v in json.load(open(C + 'tris.json')).items()}
big, f, sm = (ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', s) for s in (24, 18, 13))
im = lambda n: Image.open(C + n + '.png').convert('RGB')
rows = []


def bar(text, sub='', h=38):
    b = Image.new('RGB', (1600, h), '#2b2450'); d = ImageDraw.Draw(b)
    d.text((12, 6), text, font=big, fill='#ffe9a8')
    d.text((24 + d.textlength(text, font=big), 12), sub, font=f, fill='white')
    rows.append(b)


def strip(names, w, h, labels=None):
    r = Image.new('RGB', (1600, h), '#99abc2'); d = ImageDraw.Draw(r)
    for i, n in enumerate(names):
        r.paste(im(n), (i * w, 0))
        if labels and labels[i]:
            d.rectangle((i * w, h - 19, i * w + w - 1, h - 1), fill='#4b5578'); d.text((i * w + 6, h - 17), labels[i], font=sm, fill='white')
    rows.append(r)


L = lambda old: ['alone', 'alone, other side', 'new beside ' + old, 'worn', 'worn']
bar('Five More Minutes', 'hat, %d triangles (flower pot 174, bird nest 310)' % T['hat_alarmClock'])
strip(['hat_' + c for c in 'abcde'], 320, 320, L('the flower pot'))
bar('Night Owl Specs', 'glasses, %d triangles (insect eyes 36, alien glasses 172)' % T['msk_nightOwl'])
strip(['msk_' + c for c in 'abcde'], 320, 320, L('the insect eye glasses'))
bar('The Sleeper Sheep', 'backpack, %d triangles (Flunky pack 380, gag pack 420)' % T['pac_sleeperSheep'])
strip(['pac_' + c for c in 'abcde'], 320, 320, L('the Flunky pack'))
bar('Raccoon Slippers', 'shoes, %d triangles the pair (shoes 128, boots 152)' % T['sho_raccoonSlippers_m_1000'])
strip(['sho_' + c for c in 'abcde'], 320, 320, L('the red athletic shoes'))
bar('All four together')
strip(['all%d%s' % (i, k) for i in range(4) for k in 'fb'], 200, 400)
bar('Hat and glasses on ten heads', 'front and side')
strip(['head%df' % i for i in range(10)], 160, 240)
strip(['head%ds' % i for i in range(10)], 160, 240, ['dog, long', 'dog, short', 'cat', 'horse', 'rabbit', 'mouse', 'duck', 'monkey', 'bear', 'pig'])
bar('Backpack on every torso', 'small, medium and large, shorts and skirt')
strip(['back%d%s' % (i, k) for i in range(6) for k in 'bs'], 133, 240, [x for y in ('small, shorts', 'small, skirt', 'medium, shorts', 'medium, skirt', 'large, shorts', 'large, skirt') for x in (y, '')])
bar('Slippers on every leg size', 'standing and running')
strip(['foot%d' % i for i in range(8)], 200, 200, ['short', 'short, running', 'medium', 'medium, running', 'long', 'long, running', 'medium, running', 'long, from behind'])
W = Image.new('RGB', (1600, sum(r.height for r in rows)))
y = 0
for r in rows:
    W.paste(r, (0, y)); y += r.height
W.save(HERE + '/preview.png')
print(W.size)
half = 1300
for i in range(0, W.height, half):
    W.crop((0, i, 1600, min(W.height, i + half))).save(HERE + '/renders/pv%d.png' % (i // half))
