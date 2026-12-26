"""Placement values. Same layout as ExtendedGlassesTransTable / ExtendedBackpackTransTable:
key: ((x, y, z), (h, p, r), (sx, sy, sz)).  The hat needs only the two duck heads (the feather would poke through the dial); all others use the plain HatTransTable."""
from toontown.toon.AccessoryGlobals import ExtendedGlassesTransTable

GLASSES = {}
for k, (pos, hpr, sc) in ExtendedGlassesTransTable[14].items():
    # the owl's eyes sit 0.14 model units lower than the insect lenses: lift by most of that
    GLASSES[k] = ((pos[0], round(pos[1] + .01, 4), round(pos[2] + .10 * sc[2], 4)), hpr, tuple(round(v, 4) for v in sc))
BACKPACK = {'s': ((0.1846, -1.47, 0.0), (180.0, 4.0, 0.0), (0.32, 0.32, 0.32)),
            'm': ((0.2275, -1.05, -0.05), (180.0, 6.0, 0.0), (0.3195, 0.3195, 0.3195)),
            'l': ((0.2658, -1.17, 0.0), (180.0, 0.0, 0.0), (0.32, 0.32, 0.32))}
HAT = {'fl': ((0.0, -0.06, 0.74), (180.0, 341.565, 0.0), (0.527, 0.5073, 0.56)),
       'fs': ((0.0, -0.06, 0.66), (180.0, 345.964, 0.0), (0.5279, 0.51, 0.4583))}
FIT = {'hat': HAT, 'glasses': GLASSES, 'backpack': BACKPACK}
