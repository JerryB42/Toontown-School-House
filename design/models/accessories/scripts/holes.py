import os
from PIL import Image
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'renders')
n = ['msk_nightOwl', 'pac_sleeperSheep', 'sho_raccoonSlippers_s_1000', 'sho_raccoonSlippers_s_250']
W = Image.new('RGB', (2048, 512))
for i, k in enumerate(n):
    p = os.path.join(R, 'hole_%s.png' % k)
    if os.path.exists(p):
        W.paste(Image.open(p).resize((512, 512)), (i * 512, 0))
W.save(os.path.join(R, 'holes.png'))
