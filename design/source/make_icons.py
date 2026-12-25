"""Makes the window and desktop icons: the coffee mug for the launcher, the night guard for the admin panel.

    python make_icons.py

Needs Pillow, and the pictures from make_art.py.
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ART = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / 'starter' / 'art'
CREW = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / 'crew'
SIZE, FINE = 512, 4  # Shapes are drawn four times bigger first, for smooth edges.
SIZES = [(size, size) for size in (16, 24, 32, 48, 64, 128, 256)]


def shape(kind, box, fill, mode='RGBA', radius=None, on=None):
    im = on or Image.new(mode, (SIZE * FINE, SIZE * FINE))
    draw = ImageDraw.Draw(im)
    box = [side * FINE for side in box]
    if kind == 'round':
        draw.rounded_rectangle(box, radius * FINE, fill=fill)
    else:
        draw.ellipse(box, fill=fill)
    return im


def small(im):
    return im.resize((SIZE, SIZE), Image.LANCZOS)


def guardTile():
    """The same tile as the mug's, with the guard and a moon."""
    tile = small(shape('round', (10, 10, 502, 502), '#15100e', radius=110))
    inside = small(shape('round', (24, 24, 488, 488), 255, 'L', 96))
    wall = Image.new('RGBA', (SIZE * FINE, SIZE * FINE), '#35579b')
    shape('oval', (300, 50, 452, 202), '#fff3c4', on=wall)
    shape('oval', (268, 34, 408, 174), '#35579b', on=wall)
    wall = small(wall)
    guard = Image.open(CREW / 'guard3.png').convert('RGBA')
    guard = guard.crop(guard.getchannel('A').getbbox())
    guard = guard.resize((400, round(guard.height * 400 / guard.width)), Image.LANCZOS)
    head = Image.new('RGBA', (SIZE, SIZE))
    head.alpha_composite(guard.crop((0, 0, 400, 452)), (56, 60))
    rim = Image.new('RGBA', (SIZE, SIZE), '#15100e')
    rim.putalpha(head.getchannel('A').filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(1)))
    wall.alpha_composite(rim)
    wall.alpha_composite(head)
    wall.putalpha(ImageChops.multiply(wall.getchannel('A'), inside))
    tile.alpha_composite(wall)
    return tile


Image.open(ART / '200' / 'icon.png').convert('RGBA').save(ART / 'launcher.ico', sizes=SIZES)
guardTile().save(ART / 'panel.ico', sizes=SIZES)
