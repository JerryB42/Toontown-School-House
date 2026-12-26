"""work views: look.py [gag ...]  -> work/look.png, four angles each"""
from pview import *
import sys
N = ['canned_laughter', 'mop_bucket', 'cog_of_the_month', 'wake_up_call', 'wobbly_gelatin', 'pucker_fish', 'vending_machine']
names = sys.argv[1:] or N
V4 = ((180 - 30, 14), (180 + 55, 18), (0 + 25, 14), (180, -35)) if len(names) > 3 else ((180 - 30, 14), (180 + 55, 18), (25, 14), (90, 5), (180, -35), (180, 60))
c = 4 if len(names) > 3 else 6 if len(names) == 1 and False else 3
base = start(1600, 400 * -(-len(names) * len(V4) // c) if c == 4 else int(1600 / 3 * len(names) * 2))
it = [(n, base.loader.loadModel(Filename.fromOsSpecific(OUT + f'/{n}.bam'))) for n in names]
grid(base, it, c, path=OUT + '/work/look.png', views=V4, cell=1.3, size=1.1)
