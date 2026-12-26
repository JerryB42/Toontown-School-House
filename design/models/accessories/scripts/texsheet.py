import glob, sys
from PIL import Image, ImageDraw
d = r'C:\OtherProjects\ToonTownTesting\resources\phase_4\maps'
pat, out, size, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
fs = []
for p in pat.split(','):
    fs += sorted(glob.glob(d + '\\tt_t_chr_avt_acc_' + p + '.jpg'))
rows = (len(fs) + cols - 1) // cols
W = Image.new('RGB', (cols * (size + 6), rows * (size + 18)), 'white')
dr = ImageDraw.Draw(W)
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB')
    x, y = (i % cols) * (size + 6), (i // cols) * (size + 18)
    W.paste(im.resize((size, size), Image.NEAREST if im.width < size else Image.LANCZOS), (x, y + 14))
    dr.text((x, y), f.split('acc_')[-1][:-4] + ' %d' % im.width, fill='black')
W.save(out)
