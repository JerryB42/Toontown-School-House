"""lays the Panda3D panels out as preview.png (C:\\Python314\\python.exe scripts\\compose.py)"""
from PIL import Image, ImageDraw, ImageFont
import os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
F = lambda s, b=True: ImageFont.truetype('C:/Windows/Fonts/' + ('arialbd.ttf' if b else 'arial.ttf'), s)
G = [('canned_laughter', 'Canned Laughter', 'Toon-Up', (211, 148, 255), 'Megaphone'), ('mop_bucket', 'Mop Bucket', 'Trap', (249, 255, 93), 'Banana Peel'),
     ('cog_of_the_month', 'Cog of the Month', 'Lure', (79, 190, 76), 'Big Magnet'), ('wake_up_call', 'Wake-Up Call', 'Sound', (93, 108, 239), 'Bike Horn'),
     ('wobbly_gelatin', 'Wobbly Gelatin', 'Throw', (255, 145, 66), 'Birthday Cake'), ('pucker_fish', 'Pucker Fish', 'Squirt', (255, 65, 199), 'Squirt Gun'),
     ('vending_machine', 'Vending Machine', 'Drop', (67, 243, 255), 'Safe')]
W = 1600
BG, INK = (38, 42, 66), (240, 242, 255)
im = Image.new('RGB', (W, 1560), BG)
d = ImageDraw.Draw(im)


def mid(x, y, t, f, c=INK):
    d.text((x - d.textlength(t, font=f) / 2, y), t, font=f, fill=c)


def panel(p, x, y):
    im.paste(Image.open(os.path.join(R, 'work', p)).convert('RGB'), (int(x), int(y)))


def card(i, x, y):
    k, name, track, col, _ = G[i]
    panel(f'g_{k}_0.png', x, y + 30); panel(f'g_{k}_1.png', x + 190, y + 30)
    d.rectangle([x, y, x + 379, y + 29], fill=col)
    d.text((x + 8, y + 5), name, font=F(18), fill=(20, 22, 40))
    t = track
    d.text((x + 372 - d.textlength(t, font=F(16)), y + 6), t, font=F(16), fill=(20, 22, 40))


y = 14
d.text((16, y), 'Seven new gags, two angles each', font=F(22), fill=INK)
y += 36
for i in range(4):
    card(i, 16 + i * 396, y)
y += 272
for i in range(3):
    card(i + 4, 16 + 198 + i * 396, y)
y += 276
d.text((16, y), 'Beside an existing gag of the same track (new left, original right; true scale inside each pair)', font=F(22), fill=INK)
y += 34
for i in range(7):
    x = 16 + i * 224.5
    panel(f'pair_{i}.png', x, y)
    mid(x + 110, y + 224, 'vs ' + G[i][4], F(15, False))
y += 256
d.text((16, y), 'Held by Toons in the original battle poses, and on the ground, all at one true scale', font=F(22), fill=INK)
y += 34
panel('toons.png', 16, y)
y += 520 + 16
im = im.crop((0, 0, W, y))
im.save(os.path.join(R, 'preview.png'))
print(im.size)
