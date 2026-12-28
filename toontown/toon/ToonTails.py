"""
Tails (and other loose parts that move by themselves) for every kind of Toon.

The table TAILS says which animal has which tail and how it moves, PLACES says where a tail leaves
the trousers of every torso, and ToonTail.mayShow is the only rule that hides one.

There are no body animations for this. A tail is a chain of joints, and every joint hangs on a soft
spring. The springs pull towards two things together:
    a pose    how high the tail is carried while the Toon stands, runs, sits, swims, is sad ...
    a move    short pieces of animation, drawn as keys: a flick, a wag, a swish. While the Toon walks
              or runs they follow its feet, otherwise one is picked at random with a pause after it.
What the Toon really does (turn, start, stop, jump, land) pushes the joints away from there. The root
leads and the tip comes later, because every joint is dragged along by the one before it.
"""
import math
import random
import weakref
from direct.directnotify import DirectNotifyGlobal
from direct.task import Task
from pandac.PandaModules import *
from toontown.toon import FastBodies

notify = DirectNotifyGlobal.directNotify.newCategory('ToonTails')

# A key of a move is (time, side of the root, side of the tip, up of the root, up of the tip) in
# degrees for the whole tail. The time is in seconds, or in steps of the feet in a move made by
# steps(), where 1 is one step with each foot.


def steps(side, tipSide, up, tipUp):
    """a move that follows the feet: to the side once and up twice in every round"""
    return ((0.0, side, tipSide, up, tipUp),
     (0.25, 0, 0, -up, -tipUp),
     (0.5, -side, -tipSide, up, tipUp),
     (0.75, 0, 0, -up, -tipUp),
     (1.0, side, tipSide, up, tipUp))


def wag(count, time, side, tipSide, up = 0):
    """there and back a few times, the last one smaller"""
    keys = [(0.0, 0, 0, 0, 0)]
    for i in range(count * 2):
        way = (1, -1)[i % 2]
        if i == count * 2 - 1:
            way *= 0.55
        keys.append(((i + 0.6) * time * 0.5, side * way, tipSide * way, up, up))

    keys.append(((count * 2 + 0.7) * time * 0.5, 0, 0, 0, 0))
    return tuple(keys)


Breathe = ((0.0, 0, 0, 0, 0), (1.9, 0, 0, 3, 5), (4.4, 0, 0, 0, 0))
Still = ((0.0, 0, 0, 0, 0), (1.0, 0, 0, 0, 0))


class TailStyle:
    """
    poses: how high the tail is carried, as degrees above the horizontal for (root, middle, tip).
           A state that is not named here uses the shape the tail was modelled in.
    moves: the moves for each state
    pause: seconds between two moves, at least and at most
    lag: how much later the tip makes a move than the root (seconds, or rounds of steps)
    spring: swings per second of (root, tip) when they are let go
    whip: how strongly turns, starts, stops and jumps throw the tail around
    wide: how much bigger than in the table the swings to the side of (root, tip) are while the feet are still
    squash: how much the tail is stretched and squashed by jumps and steps
    """

    def __init__(self, model, scale = 1.0, poses = {}, moves = {}, pause = (0.4, 2.0), lag = 0.3, spring = (3.2, 1.9), damp = 0.34, whip = 1.0, squash = 0.0, wide = (1.0, 1.0)):
        self.model = model
        self.scale = scale
        self.poses = poses
        self.moves = {}
        for state, some in moves.items():
            w, v = (1.0, 1.0) if state in ('walk', 'run') else wide
            self.moves[state] = tuple([ tuple([ (t, max(-85.0, min(85.0, a * w)), max(-95.0, min(95.0, b * v)), c, d) for t, a, b, c, d in move ]) for move in some ])

        self.pause = pause
        self.lag = lag
        self.spring = spring
        self.damp = damp
        self.whip = whip
        self.squash = squash


TAILS = {'cat': TailStyle('cat', wide=(3.4, 2.2), lag=0.45, pause=(0.1, 1.1), whip=1.0,
     poses={'walk': (12, 60, 45), 'run': (14, 34, 40), 'sad': (-66, -40, 0), 'sit': (2, 4, 30), 'swim': (-40, -62, -55), 'happy': (45, 88, 60), 'sleep': (-60, -30, 0)},
     moves={'stand': (((0, 0, 0, 0, 0), (0.7, 15, 30, -4, 22), (1.0, 17, 44, 0, 34), (1.9, -15, -30, 4, -16), (2.3, -17, -46, 0, 22), (3.1, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.6, 10, 10, -6, 70), (1.2, 12, 28, -8, 86), (1.9, 4, -26, 4, -40), (2.6, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.14, 0, 62, 0, 10), (0.32, 0, -58, 0, 0), (0.52, 0, 40, 0, 8), (0.72, 0, -14, 0, 0), (0.95, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.8, -16, -40, 5, 30), (1.4, -17, -34, 0, -30), (2.3, 0, 0, 0, 0))),
      'walk': (steps(13, 31, 4, 15),),
      'run': (steps(11, 32, 15, 46),),
      'sad': (((0, 0, 0, 0, 0), (1.6, 7, 16, 0, 0), (3.6, -7, -16, 0, 0), (5.0, 0, 0, 0, 0)),),
      'sit': (((0, 0, 0, 0, 0), (0.9, 12, 40, 0, 10), (1.6, 14, 52, 0, 0), (2.6, 0, 0, 0, 0)), ((0, 0, 0, 0, 0), (0.16, 0, -50, 0, 34), (0.4, 0, 34, 0, 0), (0.8, 0, 0, 0, 0))),
      'swim': (((0, 0, 0, 0, 0), (0.45, 12, 36, 0, 0), (1.05, -12, -36, 0, 0), (1.5, 0, 0, 0, 0)),),
      'happy': (wag(3, 0.62, 20, 46, 6), ((0, 0, 0, 0, 0), (0.3, 12, 20, 8, 50), (0.62, -12, -30, 8, 10), (0.95, 0, 0, 0, 0))),
      'angry': (((0, 0, 0, 0, 0), (0.18, 30, 20, 0, 0), (0.42, -30, -40, 0, 0), (0.7, 26, 40, 0, 0), (1.0, 0, 0, 0, 0)),),
      'sleep': (Breathe,)}),
 'dog': TailStyle('dog', wide=(1.6, 1.5), lag=0.07, pause=(0.25, 1.6), spring=(5.0, 3.6), damp=0.3, whip=0.8,
     poses={'run': (20, 35, 45), 'sad': (-72, -80, -80), 'sit': (6, 14, 26), 'swim': (-30, -35, -30), 'happy': (40, 62, 72), 'sleep': (-45, -45, -35), 'angry': (55, 80, 88)},
     moves={'stand': (wag(3, 0.34, 28, 30), wag(5, 0.30, 34, 36, 4), ((0, 0, 0, 0, 0), (0.5, 0, 0, 12, 14), (1.0, 0, 0, 0, 0)), wag(2, 0.40, 24, 28)),
      'walk': (steps(30, 39, 4, 8),),
      'run': (steps(20, 38, 17, 37),),
      'sad': (((0, 0, 0, 0, 0), (1.0, 6, 8, 0, 0), (1.7, -6, -8, 0, 0), (2.4, 0, 0, 0, 0)),),
      'sit': (wag(3, 0.36, 26, 30), wag(2, 0.42, 20, 26)),
      'swim': (wag(3, 0.5, 20, 30),),
      'happy': (wag(6, 0.21, 40, 42, 8),),
      'angry': (Still,),
      'sleep': (Breathe,)}),
 'horse': TailStyle('horse', wide=(1.8, 1.5), lag=0.32, pause=(1.0, 3.2), spring=(2.6, 1.5), damp=0.32, whip=1.0,
     poses={'walk': (18, -62, -80), 'run': (30, -8, -38), 'sad': (-30, -84, -86), 'sit': (0, -14, -4), 'swim': (-50, -70, -62), 'happy': (48, -30, -66), 'sleep': (-20, -86, -88)},
     moves={'stand': (((0, 0, 0, 0, 0), (0.22, 26, 8, 6, 0), (0.62, -24, -40, 4, 0), (1.05, 10, 26, 0, 0), (1.6, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.9, 7, 14, 0, 0), (2.0, -7, -14, 0, 0), (2.9, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.2, -28, -6, 14, 10), (0.6, 10, 40, 0, 0), (1.2, 0, 0, 0, 0))),
      'walk': (steps(12, 34, 4, 11),),
      'run': (steps(11, 42, 17, 55),),
      'sad': (((0, 0, 0, 0, 0), (1.5, 4, 9, 0, 0), (3.2, -4, -9, 0, 0), (4.5, 0, 0, 0, 0)),),
      'swim': (((0, 0, 0, 0, 0), (0.55, 10, 34, 0, 0), (1.25, -10, -34, 0, 0), (1.8, 0, 0, 0, 0)),),
      'happy': (wag(2, 0.6, 26, 46, 10),),
      'sleep': (Breathe,)}),
 'mouse': TailStyle('mouse', wide=(2.4, 1.6), lag=0.35, pause=(0.3, 1.7), spring=(3.6, 2.0), damp=0.28, whip=1.15,
     poses={'walk': (4, 12, 50), 'run': (12, 14, 26), 'sad': (-68, -34, -2), 'sit': (0, 2, 16), 'swim': (-45, -66, -60), 'happy': (26, 56, 84), 'sleep': (-62, -30, 0)},
     moves={'stand': (((0, 0, 0, 0, 0), (0.12, 0, 56, 0, 0), (0.28, 0, -48, 0, 12), (0.46, 0, 26, 0, 0), (0.7, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.7, 12, 50, 0, 0), (1.0, 12, 60, 0, 0), (1.8, -10, -40, 0, 0), (2.5, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.18, 0, 0, 4, 46), (0.42, 0, 0, 0, -20), (0.7, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.1, 8, 30, 0, 0), (0.22, -8, -30, 0, 0), (0.36, 8, 24, 0, 0), (0.6, 0, 0, 0, 0))),
      'walk': (steps(12, 60, 4, 15),),
      'run': (steps(11, 70, 11, 60),),
      'sad': (((0, 0, 0, 0, 0), (1.6, 6, 20, 0, 0), (3.4, -6, -20, 0, 0), (4.6, 0, 0, 0, 0)),),
      'swim': (((0, 0, 0, 0, 0), (0.4, 12, 48, 0, 0), (0.95, -12, -48, 0, 0), (1.35, 0, 0, 0, 0)),),
      'happy': (wag(4, 0.42, 18, 70, 6),),
      'sleep': (Breathe,)}),
 'rabbit': TailStyle('rabbit', lag=0.0, pause=(0.7, 3.0), spring=(5.5, 5.5), damp=0.26, whip=0.6, squash=1.0,
     moves={'stand': (((0, 0, 0, 0, 0), (0.07, 13, 0, 8, 0), (0.15, -12, 0, 0, 0), (0.23, 10, 0, 8, 0), (0.32, -6, 0, 0, 0), (0.45, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.1, 0, 0, 20, 0), (0.24, 0, 0, -8, 0), (0.42, 0, 0, 0, 0))),
      'walk': (steps(10, 0, 9, 0),),
      'run': (steps(10, 0, 22, 0),),
      'swim': (wag(2, 0.5, 10, 0),),
      'happy': (wag(5, 0.17, 18, 0, 8),),
      'sleep': (Breathe,)}),
 'duck': TailStyle('duck', lag=0.05, pause=(0.8, 3.0), spring=(4.6, 3.6), damp=0.28, whip=0.7,
     poses={'sad': (-35, -40, -30), 'swim': (-10, 0, 10), 'happy': (30, 52, 66), 'sleep': (-10, 0, 10)},
     moves={'stand': (wag(3, 0.17, 24, 14, 5), wag(2, 0.24, 18, 12), ((0, 0, 0, 0, 0), (0.35, 0, 0, 14, 16), (0.8, 0, 0, 0, 0))),
      'walk': (steps(30, 21, 8, 11),),
      'run': (steps(28, 26, 17, 28),),
      'swim': (wag(3, 0.32, 20, 14),),
      'happy': (wag(6, 0.18, 30, 18, 8),),
      'sleep': (Breathe,)}),
 'monkey': TailStyle('monkey', wide=(3.2, 2.0), lag=0.5, pause=(0.2, 1.4), spring=(2.9, 1.8), damp=0.32, whip=1.0,
     moves={'stand': (((0, 0, 0, 0, 0), (1.0, 8, 14, 0, -55), (1.7, 10, 24, 0, -70), (2.9, 0, 0, 0, 30), (3.8, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (1.1, -14, -30, 4, 0), (1.7, -16, -36, 0, 16), (2.9, 12, 26, 4, 0), (4.0, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.35, 0, 0, 0, 70), (0.9, 0, 10, 0, 80), (1.6, 0, 0, 0, 0))),
      'walk': (steps(13, 29, 6, 30),),
      'run': (steps(12, 32, 14, 78),),
      'sad': (((0, 0, 0, 0, 0), (1.6, 6, 12, 0, -10), (3.4, -6, -12, 0, 0), (4.6, 0, 0, 0, 0)),),
      'swim': (((0, 0, 0, 0, 0), (0.5, 12, 30, 0, 0), (1.15, -12, -30, 0, 0), (1.6, 0, 0, 0, 0)),),
      'happy': (wag(3, 0.5, 20, 36, 8),),
      'sleep': (Breathe,)},
     poses={'walk': (8, 60, 'curl'), 'run': (14, 36, 'curl'), 'sad': (-64, -34, 'curl'), 'sit': (2, 14, 'curl'), 'swim': (-40, -60, 'curl'), 'happy': (40, 84, 'curl'), 'sleep': (-58, -28, 'curl')}),
 'bear': TailStyle('bear', scale=1.25, lag=0.0, pause=(1.2, 4.0), spring=(5.0, 5.0), damp=0.3, whip=0.5, squash=0.8,
     moves={'stand': (((0, 0, 0, 0, 0), (0.09, 14, 0, 0, 0), (0.2, -14, 0, 0, 0), (0.31, 9, 0, 0, 0), (0.45, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.14, 0, 0, 14, 0), (0.4, 0, 0, 0, 0))),
      'walk': (steps(14, 0, 8, 0),),
      'run': (steps(12, 0, 18, 0),),
      'swim': (wag(2, 0.55, 12, 0),),
      'happy': (wag(4, 0.2, 18, 0, 6),),
      'sleep': (Breathe,)}),
 'pig': TailStyle('pig', lag=0.08, pause=(0.5, 2.4), spring=(4.4, 3.4), damp=0.17, whip=1.0, squash=1.7,
     poses={'sad': (-50, -62, -70), 'happy': (24, 30, 34)},
     moves={'stand': (((0, 0, 0, 0, 0), (0.1, 0, 0, 22, 26), (0.24, 0, 0, -10, -16), (0.5, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.12, 22, 22, 0, 0), (0.28, -16, -20, 0, 0), (0.55, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.5, 8, 8, 6, 10), (1.0, 0, 0, 0, 0))),
      'walk': (steps(12, 21, 12, 19),),
      'run': (steps(11, 26, 25, 55),),
      'swim': (wag(3, 0.4, 14, 18),),
      'happy': (wag(5, 0.24, 24, 30, 12),),
      'sleep': (Breathe,)}),
 'raccoon': TailStyle('raccoon', wide=(3.0, 1.9), lag=0.34, pause=(0.5, 2.4), spring=(2.7, 1.8), damp=0.38, whip=0.85,
     poses={'walk': (2, 22, 50), 'run': (8, 18, 26), 'sad': (-60, -42, -8), 'sit': (4, 8, 26), 'swim': (-42, -60, -52), 'happy': (28, 66, 84), 'sleep': (-54, -34, -4)},
     moves={'stand': (((0, 0, 0, 0, 0), (0.9, 13, 16, 0, 4), (1.4, 14, 20, 0, 0), (2.5, -13, -16, 0, 4), (3.6, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.28, 0, 0, 10, 22), (0.7, 0, 8, 0, -12), (1.3, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.2, 6, 30, 0, 0), (0.48, -6, -28, 0, 6), (0.8, 0, 0, 0, 0))),
      'walk': (steps(13, 21, 4, 11),),
      'run': (steps(11, 22, 15, 38),),
      'sad': (((0, 0, 0, 0, 0), (1.5, 5, 8, 0, 0), (3.2, -5, -8, 0, 0), (4.4, 0, 0, 0, 0)),),
      'swim': (((0, 0, 0, 0, 0), (0.5, 10, 24, 0, 0), (1.15, -10, -24, 0, 0), (1.6, 0, 0, 0, 0)),),
      'happy': (wag(4, 0.44, 24, 30, 8),),
      'sleep': (Breathe,)}),
 'fox': TailStyle('fox', wide=(2.8, 1.8), lag=0.36, pause=(0.4, 2.2), spring=(2.7, 1.7), damp=0.36, whip=0.95,
     poses={'walk': (0, 14, 44), 'run': (8, 12, 14), 'sad': (-60, -40, -6), 'sit': (4, 8, 24), 'swim': (-42, -62, -54), 'happy': (30, 68, 80), 'sleep': (-54, -32, -2)},
     moves={'stand': (((0, 0, 0, 0, 0), (1.0, 16, 22, 0, 4), (1.6, 17, 28, 0, 0), (2.8, -15, -22, 0, 6), (4.0, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.3, 6, 34, 4, 12), (0.75, -8, -30, 0, 0), (1.3, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.8, 0, 0, 8, 28), (1.6, 0, 0, 0, -8), (2.2, 0, 0, 0, 0))),
      'walk': (steps(15, 26, 4, 11),),
      'run': (steps(11, 29, 14, 41),),
      'sad': (((0, 0, 0, 0, 0), (1.5, 5, 9, 0, 0), (3.2, -5, -9, 0, 0), (4.4, 0, 0, 0, 0)),),
      'swim': (((0, 0, 0, 0, 0), (0.5, 10, 26, 0, 0), (1.15, -10, -26, 0, 0), (1.6, 0, 0, 0, 0)),),
      'happy': (wag(4, 0.42, 26, 36, 8),),
      'sleep': (Breathe,)}),
 'elephant': TailStyle('elephant', wide=(1.8, 1.5), lag=0.22, pause=(0.5, 2.6), spring=(2.9, 1.9), damp=0.3, whip=1.1,
     poses={'run': (20, -14, -34), 'sit': (0, -16, 0), 'swim': (-50, -70, -62), 'happy': (44, 14, 24), 'sad': (-50, -84, -80)},
     moves={'stand': (((0, 0, 0, 0, 0), (0.24, 26, 14, 4, 0), (0.6, -24, -44, 4, 0), (1.0, 10, 30, 0, 0), (1.5, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.8, 10, 22, 0, 0), (1.7, -10, -22, 0, 0), (2.4, 0, 0, 0, 0))),
      'walk': (steps(15, 42, 4, 11),),
      'run': (steps(15, 54, 17, 60),),
      'swim': (((0, 0, 0, 0, 0), (0.5, 12, 34, 0, 0), (1.15, -12, -34, 0, 0), (1.6, 0, 0, 0, 0)),),
      'happy': (wag(4, 0.4, 26, 50, 8),),
      'sleep': (Breathe,)}),
 'crocodile': TailStyle('crocodile', wide=(1.7, 1.4), lag=0.4, pause=(0.4, 2.0), spring=(2.3, 1.6), damp=0.42, whip=0.75,
     poses={'run': (4, 2, 10), 'sad': (-34, -24, 0), 'sit': (2, 2, 6), 'swim': (-50, -70, -72), 'happy': (6, 20, 48), 'sleep': (-32, -20, 0)},
     moves={'stand': (((0, 0, 0, 0, 0), (1.0, 15, 24, 0, 0), (1.5, 16, 30, 0, 0), (2.7, -15, -24, 0, 0), (3.2, -16, -30, 0, 0), (4.2, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.3, 4, 34, 0, 8), (0.8, -6, -34, 0, 0), (1.4, 0, 0, 0, 0))),
      'walk': (steps(20, 39, 2, 4),),
      'run': (steps(20, 51, 6, 16),),
      'sad': (((0, 0, 0, 0, 0), (1.6, 7, 12, 0, 0), (3.4, -7, -12, 0, 0), (4.6, 0, 0, 0, 0)),),
      'swim': (((0, 0, 0, 0, 0), (0.45, 16, 40, 0, 0), (1.05, -16, -40, 0, 0), (1.5, 0, 0, 0, 0)),),
      'happy': (wag(3, 0.56, 24, 44, 3),),
      'sleep': (Breathe,)})}

# Where the tail leaves the trousers or skirt, measured from joint_hips: (behind, up)
PLACES = {'ss': (-0.70, 0.02),
 'ms': (-0.49, 0.0),
 'ls': (-0.53, 0.0),
 'sd': (-0.76, 0.02),
 'md': (-0.56, 0.0),
 'ld': (-0.55, 0.0),
 's': (-0.70, 0.02),
 'm': (-0.51, 0.0),
 'l': (-0.53, 0.0)}

# What a Toon is doing, by the name of its animation. Everything else counts as standing.
STATES = {'walk': 'walk', 'catch-run': 'run', 'run': 'run', 'cogThiefRun': 'run', 'push': 'walk',
 'sad-neutral': 'sad', 'sad-walk': 'sad', 'losewalk': 'sad', 'lose': 'sad', 'cringe': 'sad', 'shrug': 'sad', 'bad-putt': 'sad',
 'sit': 'sit', 'sit-start': 'sit', 'start-sit': 'sit',
 'swim': 'swim', 'swimhold': 'swim',
 'victory': 'happy', 'happy-dance': 'happy', 'applause': 'happy', 'wave': 'happy', 'good-putt': 'happy', 'hypnotized': 'happy', 'think': 'stand',
 'angry': 'angry', 'taunt': 'angry',
 'jump': 'air', 'jump-squat': 'air', 'jump-idle': 'air', 'jump-land': 'air', 'running-jump': 'air', 'running-jump-squat': 'air', 'running-jump-idle': 'air', 'running-jump-land': 'air'}
OnFeet = ('walk', 'run')

DetailDistance = 20.0       # the distances at which a Toon itself changes to a simpler model
SimpleDistance = 80.0
ShowDistance = 200.0
# How often a tail is moved: up to this distance so many times per second. The Toons themselves have 24
# pictures per second. With fewer frames than that it moves in every frame, and the player's own always does.
MoveRates = ((16.0, 60.0), (30.0, 30.0), (55.0, 20.0), (ShowDistance, 12.0))
MostTurn = 62.0             # degrees a single joint can be bent away from its pose
MostSnap = 40.0             # a bigger turn than this in one frame is a jump and not a turn
_tails = []
_dice = random.Random()


def _moveTails(task):
    dt = min(globalClock.getDt(), 0.25)
    now = globalClock.getFrameTime()
    for tail in _tails[:]:
        # most of the time there is nothing to do yet
        if tail.moved < now + dt * 0.5 - tail.interval or tail.moved > now:
            if not tail.move(now):
                tail.destroy()

    if not _tails:
        return Task.done
    return Task.cont


def _spring(swings, damp, dt):
    """How a spring moves on in dt seconds. Exact, so it stays calm with few frames per second."""
    w = swings * 2 * math.pi
    a = damp * w
    d = w * math.sqrt(1 - damp * damp)
    e = math.exp(-a * dt)
    c = math.cos(d * dt) * e
    s = math.sin(d * dt) * e / d
    return (c + a * s, s, -w * w * s, c - a * s)


class _Shape:
    """What all tails of one kind share: the lengths of the joints and the poses in joint angles."""
    all = {}

    def __init__(self, style, joints):
        self.count = n = len(joints)
        self.pitch = [ p for length, p in joints ]
        self.length = [ length for length, p in joints ]
        last = max(n - 1, 1)
        along = [ i / float(last) for i in range(n) ]
        root = [ 1.0 - 0.75 * a for a in along ]
        tip = [ 0.05 + a ** 1.2 for a in along ]
        self.root = [ r / sum(root) for r in root ]
        self.tip = [ t / sum(tip) for t in tip ]
        # to the side a long tail bends most just behind the root, where it starts to go up
        side = [ r * (0.35 if i == 0 and n > 4 else 1.0) for i, r in enumerate(root) ]
        self.sideRoot = [ r / sum(side) for r in side ]
        self.late = along
        self.swings = [ style.spring[0] + (style.spring[1] - style.spring[0]) * a for a in along ]
        self.damp = style.damp
        self.springs = {}
        self.poses = {None: self.pitch}
        for state, high in style.poses.items():
            rel = []
            before = 0.0
            for i, a in enumerate(along):
                if a <= 0.5 or high[2] != 'curl':
                    end = high[2] if high[2] != 'curl' else high[1]
                    up = high[0] + (high[1] - high[0]) * a * 2 if a <= 0.5 else high[1] + (end - high[1]) * (a * 2 - 1)
                    rel.append(-up - before)
                    before = -up
                else:
                    rel.append(self.pitch[i])      # the end keeps its curl

            self.poses[state] = rel

    def getSprings(self, dt, tight):
        springs = self.springs.get((dt, tight))
        if springs is None:
            if len(self.springs) > 5:
                self.springs.clear()
            springs = self.springs[dt, tight] = [ _spring(s * tight, self.damp, dt) for s in self.swings ]
        return springs


class LoosePart:
    """Something on a Toon that moves by itself: knows what the Toon is doing and picks the moves for it."""
    farthest = SimpleDistance

    def __init__(self, toon):
        self.toon = weakref.ref(toon)
        self.nodes = []
        self.key = None
        self.shown = 0
        self.nextLook = 0.0
        self.anim = None
        self.state = None
        self.control = None
        self.hidden = True
        self.wait = 0.0
        self.pace = 1.0
        self.mirror = 1.0
        self.time = 0.0
        self.last = None
        self.moved = globalClock.getFrameTime() - _dice.random() * 0.05
        self.interval = 0.0
        self.stop()

    def stop(self):
        """Forget how the Toon was moving, after a jump to another place."""
        self.pos = None
        self.speed = (0.0, 0.0, 0.0)

    def look(self, distance):
        """A few times per second: what is the Toon doing?"""
        toon = self.toon()
        self.shown = 0 if distance < DetailDistance else 1 if distance < SimpleDistance else 2
        anim = toon.getCurrentAnim()
        state = STATES.get(anim, 'stand')
        if state == 'stand' and toon.animFSM.getCurrentState().getName() == 'Sleep':
            state = 'sleep'
        if anim != self.anim:
            self.anim = anim
            self.control = toon.getAnimControl(anim, 'legs') if state in OnFeet else None
        if state != self.state:
            self.state = state
            self.start(state)

    def getMoves(self, state):
        moves = self.style.moves
        return moves.get(state) or (state != 'air' and moves.get('stand')) or (Still,)

    def begin(self):
        """Pick the next move; a move can also be made the other way round and a bit faster or slower."""
        moves = self.moves
        move = _dice.choice(moves)
        if move is self.last and len(moves) > 1:
            move = _dice.choice(moves)
        self.last = self.keys = move
        self.time = 0.0
        self.mirror = _dice.choice((1.0, -1.0)) if self.state not in OnFeet else 1.0
        self.pace = _dice.uniform(0.85, 1.18)

    def getKey(self, t):
        """(side of root, side of tip, up of root, up of tip) of the move at time t, eased between the keys"""
        keys = self.keys
        if t <= 0:
            return keys[0][1:]
        a = keys[0]
        for b in keys:
            if t < b[0]:
                f = (t - a[0]) / (b[0] - a[0])
                f = f * f * (3 - 2 * f)
                return (a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f, a[4] + (b[4] - a[4]) * f)
            a = b

        return a[1:]

    def getTime(self, dt):
        """The place in the move: with the feet, or by the clock with pauses in between"""
        if self.control is not None and self.state in OnFeet:
            return self.control.getFullFframe() / max(self.control.getNumFrames(), 1) % 1.0
        if self.wait > 0:
            self.wait -= dt
            return 0.0
        self.time += dt * self.pace
        if self.time > self.keys[-1][0] + self.style.lag:
            self.begin()
            if self.state in ('stand', 'sit', 'sad'):
                self.wait = _dice.uniform(*self.style.pause)
        return self.time

    def move(self, now):
        toon = self.toon()
        if toon is None or not self.nodes or self.nodes[0].isEmpty():
            return False
        dt = min(now - self.moved, 0.25)
        self.moved = now
        inWorld = render.isAncestorOf(toon)
        distance = 0.0
        if inWorld:
            seen = toon.getPos(base.camera)
            distance = seen.length()
        if now >= self.nextLook or now < self.nextLook - 1:
            self.nextLook = now + 0.1
            self.look(distance)
            self.interval = 0.0
            if inWorld and toon is not getattr(base, 'localAvatar', None):
                for far, rate in MoveRates:
                    if distance < far:
                        self.interval = 1.0 / rate
                        break
        if self.hidden or distance > self.farthest or inWorld and seen[1] < -6:
            self.stop()
            return True
        if dt > 0:
            self.animate(dt, self.push(toon, dt) if inWorld else (0.0, (0.0, 0.0, 0.0)))
        return True

    def push(self, toon, dt):
        """How far the Toon turned and how much its speed changed, seen from the Toon itself."""
        pos = toon.getPos(render)
        heading = toon.getH(render)
        if self.pos is None:
            self.pos = pos
            self.heading = heading
            return 0.0, (0.0, 0.0, 0.0)
        step = pos - self.pos
        turn = (heading - self.heading + 180) % 360 - 180
        self.pos = pos
        self.heading = heading
        if step.lengthSquared() > 25.0 or abs(turn) > max(MostSnap, 720.0 * dt):
            # put somewhere else or turned round at once: nobody moved, so nothing swings
            self.speed = (0.0, 0.0, 0.0)
            return 0.0, (0.0, 0.0, 0.0)
        a = heading * math.pi / 180.0
        s = math.sin(a)
        c = math.cos(a)
        old = self.speed
        f = min(dt * 16.0, 1.0) / dt
        x = old[0] + (step[0] * c + step[1] * s - old[0] * dt) * f
        y = old[1] + (step[1] * c - step[0] * s - old[1] * dt) * f
        z = old[2] + (step[2] - old[2] * dt) * f
        self.speed = (x, y, z)
        return turn, (x - old[0], y - old[1], z - old[2])

    def clear(self):
        self.nodes = []
        self.hidden = True

    def destroy(self):
        self.clear()
        self.key = None
        if self in _tails:
            _tails.remove(self)

    def register(self):
        if self not in _tails:
            _tails.append(self)
            if not taskMgr.hasTaskNamed('toon-tails'):
                taskMgr.add(_moveTails, 'toon-tails', priority=30)


class ToonTail(LoosePart):
    covered = {}        # (animal, torso, backpack): is there no room for the tail?

    def __init__(self, toon):
        LoosePart.__init__(self, toon)
        self.joints = []
        self.bundles = []
        self.shape = None
        self.inTheWay = False
        self.floor = -99.0
        self.stretch = 1.0
        self.stretchSpeed = 0.0

    def look(self, distance):
        LoosePart.look(self, distance)
        shown = self.mayShow(distance)
        for node in self.nodes:
            if shown:
                node.show()
            else:
                node.hide()

        self.floor = -99.0
        if self.state != 'swim' and self.state != 'air' and self.shown < 2:
            self.floor = self.nodes[self.shown].getRelativePoint(self.toon(), Point3(0, 0, 0))[2] + 0.1
        self.hidden = not shown or not self.joints

    def refresh(self):
        """Called whenever a Toon gets a new body, head or colour."""
        toon = self.toon()
        species = toon.style.getAnimal()
        hips = [ (lodName, toon.getPart('legs', lodName).find('**/joint_hips')) for lodName in toon.getLODNames() ]
        key = (species, toon.style.torso)
        if key != self.key or not self.nodes or self.nodes[0].isEmpty() or not hips[0][1].isAncestorOf(self.nodes[0]):
            self.clear()
            self.key = key
            style = TAILS.get(species)
            if style is None:
                return
            self.style = style
            model = loader.loadModel('phase_3/models/char/tail-' + style.model, okMissing=True)
            if model is None:
                notify.warning('no model for the tail of a %s' % species)
                return
            y, z = PLACES[toon.style.torso]
            for (lodName, hip), piece in zip(hips, ('high', 'low', 'far')):
                node = hip.attachNewNode('tail')
                node.setPosHprScale(0, y, z, 0, 0, 0, style.scale, style.scale, style.scale)
                geom = model.find('**/' + piece)
                self.nodes.append(node)
                if isinstance(geom.node(), Character):
                    # only the shape goes into the scene. The joints stay outside, where they cost nothing while they rest
                    self.holdJoints(geom.node().getBundle(0))
                    geom.detachNode()
                    self.bundles.append((geom, geom.node().getBundle(0)))
                    for part in geom.findAllMatches('**/+GeomNode'):
                        part.reparentTo(node)
                else:
                    geom.reparentTo(node)
            model.removeNode()
            self.measure(species)
            self.register()
        self.setColor(toon.style.getLegColor())
        self.checkBackpack()

    def holdJoints(self, bundle):
        for i in range(12):
            joint = bundle.findChild('t%d' % i)
            if joint is None:
                break
            if i == len(self.joints):
                node = NodePath(ModelNode('t%d' % i))
                node.setMat(joint.getDefaultValue())
                self.joints.append(node)
            bundle.controlJoint('t%d' % i, self.joints[i].node())

    def measure(self, species):
        shape = _Shape.all.get(species)
        if shape is None:
            joints = []
            for i, node in enumerate(self.joints):
                length = self.joints[i + 1].getPos().length() if i + 1 < len(self.joints) else 0.3
                joints.append((length, node.getP()))
            shape = _Shape.all[species] = _Shape(self.style, joints)
        self.shape = shape
        n = shape.count
        self.side = [0.0] * n
        self.sideSpeed = [0.0] * n
        self.up = list(shape.pitch)
        self.upSpeed = [0.0] * n
        self.start(None)

    def setColor(self, color):
        for node in self.nodes:
            node.setColor(color, 1)

    def checkBackpack(self):
        """Is there a backpack, cape or pair of wings where the tail would be?"""
        self.inTheWay = False
        toon = self.toon()
        if not self.joints or not toon.backpackNodes:
            return
        key = (toon.style.getAnimal(), toon.style.torso, toon.getBackpack()[0])
        if key not in self.covered:
            self.covered[key] = self.isCovered(toon.backpackNodes[0], self.nodes[0].getParent())
        self.inTheWay = self.covered[key]

    def isCovered(self, pack, hip):
        """Does the tail go through the backpack while the Toon stands, walks or runs?"""
        back = {}       # how far the middle of the backpack sticks out behind the Toon, by height
        for path in pack.findAllMatches('**/+GeomNode'):
            mat = path.getMat(hip)
            for geom in path.node().getGeoms():
                geom = geom.decompose()
                points = GeomVertexReader(geom.getVertexData(), 'vertex')
                for part in geom.getPrimitives():
                    for t in range(part.getNumPrimitives()):
                        corners = []
                        for k in range(3):
                            points.setRow(part.getVertex(part.getPrimitiveStart(t) + k))
                            corners.append(mat.xformPoint(points.getData3()))

                        a, b, c = corners
                        for u in range(7):
                            for v in range(7 - u):
                                spot = a + (b - a) * (u / 6.0) + (c - a) * (v / 6.0)
                                if abs(spot[0]) < 0.45:
                                    z = int(math.floor(spot[2] * 10))
                                    back[z] = min(back.get(z, 9.0), spot[1])

        for state in (None, 'walk', 'run'):
            chain = self.nodes[0].attachNewNode('chain')
            top = chain
            for node, pitch in zip(self.joints, self.shape.poses.get(state) or self.shape.pitch):
                chain = chain.attachNewNode('joint')
                chain.setPosHpr(node.getPos(), Vec3(0, pitch, 0))
                x, y, z = chain.getPos(hip)
                z = int(math.floor(z * 10))
                if min([ back.get(z + k, 9.0) for k in (-1, 0, 1) ]) < y + 0.12:
                    top.removeNode()
                    return True

            top.removeNode()

        return False

    def mayShow(self, distance):
        """The one rule for when a Toon has no tail to be seen."""
        toon = self.toon()
        if toon.isDisguised or self.inTheWay or distance > ShowDistance:
            return False
        # somebody who sits in the trolley, a boat or a kart leans against something
        return not (self.state == 'sit' and toon.getParent() != render)

    def start(self, state):
        """Go over to the pose and the moves of another state."""
        shape = self.shape
        self.pose = shape.poses.get(state) or shape.poses[None]
        self.moves = self.getMoves(state)
        self.fromSide = list(self.side)
        self.fromUp = list(self.up)
        self.blend = 0.0
        self.last = None
        self.wait = _dice.uniform(0, 0.4) if state in ('stand', 'sit', 'sleep') else 0.0
        self.begin()

    def animate(self, dt, push):
        shape = self.shape
        style = self.style
        turn, (dx, dy, dz) = push
        onFeet = self.control is not None and self.state in OnFeet
        time = self.getTime(dt)
        blend = 1.0
        if self.blend < 1.0:
            self.blend = min(self.blend + dt / 0.4, 1.0)
            blend = self.blend * self.blend * (3 - 2 * self.blend)
        whip = style.whip
        vy, vz = self.speed[1], self.speed[2]
        springs = shape.getSprings(dt, 1.8 if onFeet else 1.0)      # tighter, to keep up with the feet
        sides, sideSpeeds, ups, upSpeeds = self.side, self.sideSpeed, self.up, self.upSpeed
        most = 700.0 * dt + 1.0
        pulled = turn * whip * 0.55     # what the next joint is dragged along by
        lifted = 0.0
        angle = 0.0
        z = self.joints[0].getZ()
        floor = self.floor
        for i in range(shape.count):
            t = time - shape.late[i] * style.lag
            key = self.getKey(t % 1.0 if onFeet else t)
            root = shape.root[i]
            tip = shape.tip[i]
            goalSide = (key[0] * shape.sideRoot[i] + key[1] * tip) * self.mirror
            goalUp = self.pose[i] - key[2] * root - key[3] * tip
            if blend < 1.0:
                goalSide = self.fromSide[i] + (goalSide - self.fromSide[i]) * blend
                goalUp = self.fromUp[i] + (goalUp - self.fromUp[i]) * blend
            side = sides[i]
            up = ups[i]
            # speed and changes of speed push against the tail: straight along it they do nothing
            a = (angle + up) * 0.0174533
            s = math.sin(a)
            c = math.cos(a)
            share = (root + tip) * 0.5 * whip
            goalUp += (vz * c * 2.8 - vy * s * 0.9) * share
            rush = max(-600.0, min(600.0, (dz * c * 40.0 - dy * s * 30.0) * share))
            upSpeed = upSpeeds[i] + rush
            sideSpeed = sideSpeeds[i] - max(-400.0, min(400.0, dx * 24.0 * share))
            e = side - goalSide - pulled * (share if i == 0 else 0.42)
            f = up - goalUp - lifted * 0.35
            A, B, C, D = springs[i]
            newSide = goalSide + e * A + sideSpeed * B
            sideSpeeds[i] = e * C + sideSpeed * D
            newUp = goalUp + f * A + upSpeed * B
            upSpeeds[i] = f * C + upSpeed * D
            # never a jump from one picture to the next
            if abs(newSide - side) > most:
                newSide = side + (most if newSide > side else -most)
            if abs(newUp - up) > most:
                newUp = up + (most if newUp > up else -most)
            if newSide > MostTurn or newSide < -MostTurn:
                newSide = max(-MostTurn, min(MostTurn, newSide))
                sideSpeeds[i] = 0.0
            if newUp > goalUp + 40.0 or newUp < goalUp - 40.0:
                newUp = max(goalUp - 40.0, min(goalUp + 40.0, newUp))
                upSpeeds[i] = 0.0
            # not through the ground: lie down on it instead
            length = shape.length[i]
            down = math.sin((angle + newUp) * 0.0174533) * length
            if z - down < floor:
                flat = math.degrees(math.asin(max(-0.6, min(1.0, (z - floor) / length))))
                newUp = max(flat - angle, up - most)
                down = z - floor
                upSpeeds[i] *= 0.5
            z -= down
            angle += newUp
            pulled = (pulled if i else turn * whip * 0.55) + newSide - side
            lifted += newUp - up
            sides[i] = newSide
            ups[i] = newUp
            self.joints[i].setHpr(newSide, newUp, 0)

        if style.squash:
            self.bounce(dt, dz, (key[2] if onFeet else 0.0) * 0.006 * style.squash)
        for geom, bundle in self.bundles:
            bundle.update()

    def bounce(self, dt, dz, goal):
        """round and curly tails are squashed and stretched like rubber"""
        A, B, C, D = _spring(3.8, 0.2, dt)
        e = self.stretch - 1.0 - goal
        speed = self.stretchSpeed + max(-3.0, min(3.0, dz * 0.16)) * self.style.squash
        self.stretch = max(0.72, min(1.45, 1.0 + goal + e * A + speed * B))
        self.stretchSpeed = e * C + speed * D
        wide = 1.0 / math.sqrt(self.stretch)
        self.joints[0].setScale(wide, self.stretch, wide)

    def clear(self):
        for node in self.nodes:
            if not node.isEmpty():
                node.removeNode()

        self.nodes = []
        self.joints = []
        self.bundles = []
        self.hidden = True


class EarStyle:
    """
    Ears that bend, made out of the ears a head already has. The keys of their moves and poses are
    (one ear, its tip, other ear, its tip) in degrees on top of the shape they have: backwards for
    ears that stand up, forwards for ears at the side of the head.
    up: the ears stand up (rabbit) or are flat at both sides of the head (elephant)
    speed: how far back they are blown by running     whip: how much jumps, turns and stops move them
    most: how far (ear, its tip) can ever go forwards and backwards. They get there softly.
    """

    def __init__(self, up, poses, moves, pause, lag, spring, damp, speed, whip, most = None):
        self.up = up
        self.poses = poses
        self.moves = moves
        self.pause = pause
        self.lag = lag
        self.spring = spring
        self.damp = damp
        self.speed = speed
        self.whip = whip
        self.most = most


def flaps(ear, tip):
    """both ears back and forth with every step"""
    return ((0.0, ear, tip, ear, tip),
     (0.25, -ear, -tip, -ear, -tip),
     (0.5, ear, tip, ear, tip),
     (0.75, -ear, -tip, -ear, -tip),
     (1.0, ear, tip, ear, tip))


class TrunkStyle:
    """
    The trunk of an elephant. The keys of its moves are those of a tail: (time, side of the trunk, side of its
    end, up, up of the end). side, high, low: how far (trunk, end) can ever go to the side, up and down.
    """
    lag = 0.12
    pause = (0.6, 2.6)
    spring = (2.4, 1.7)
    damp = 0.34
    side = (13.0, 24.0)
    high = (22.0, 34.0)
    low = (13.0, 24.0)
    poses = {'sad': (-10, -18), 'sleep': (-8, -14), 'happy': (10, 14), 'swim': (6, 10), 'angry': (8, 0)}
    moves = {'stand': (((0, 0, 0, 0, 0), (1.0, 8, 15, 2, 6), (2.3, -8, -15, 0, 0), (3.3, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.2, 0, 0, 5, 20), (0.42, 0, 4, 0, -8), (0.62, 0, 0, 5, 18), (1.0, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.7, 0, 0, -3, -14), (1.5, 0, 0, 4, 10), (2.2, 0, 0, 0, 0))),
     'walk': (steps(5, 11, 2, 6),),
     'run': (steps(6, 14, 5, 15),),
     'happy': (((0, 0, 0, 0, 0), (0.22, 0, 0, 12, 22), (0.5, 7, 14, 10, 16), (0.8, -7, -14, 12, 20), (1.15, 0, 0, 0, 0)),),
     'sleep': (Breathe,)}


class ThroatStyle:
    """The throat of a frog. The keys of its moves are (seconds, how far it is blown up, 0, 0, 0)."""
    lag = 0.0
    pause = (1.2, 4.5)
    moves = {'stand': (((0, 0, 0, 0, 0), (0.22, 1, 0, 0, 0), (0.5, 0.7, 0, 0, 0), (0.75, 1.05, 0, 0, 0), (1.25, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.3, 0.8, 0, 0, 0), (0.75, 0, 0, 0, 0))),
     'sit': (((0, 0, 0, 0, 0), (0.3, 0.8, 0, 0, 0), (0.75, 0, 0, 0, 0)),),
     'talk': (((0, 0.15, 0, 0, 0), (0.13, 1, 0, 0, 0), (0.27, 0.3, 0, 0, 0), (0.38, 0.8, 0, 0, 0), (0.52, 0.15, 0, 0, 0)),),
     'sleep': (((0, 0, 0, 0, 0), (1.6, 0.55, 0, 0, 0), (3.6, 0, 0, 0, 0)),),
     'walk': (Still,),
     'run': (Still,),
     'swim': (Still,)}


# How the joints of an ear share the bend of its root and its tip: a long ear bends a little everywhere
EarShare = {True: ((0.4, 0.0), (0.25, 0.1), (0.15, 0.2), (0.1, 0.3), (0.1, 0.4)),
 False: ((1.0, 0.0), (0.0, 1.0))}
EarLength = 0.9
EarRows = (7, 4)            # rows of points along an ear, near and far away

HEADS = {'rabbit': EarStyle(up=True, lag=0.08, pause=(0.8, 3.4), spring=(3.2, 2.4), damp=0.3, speed=0.65, whip=0.55,
     poses={'sad': (34, 60), 'swim': (22, 30), 'sleep': (26, 46), 'angry': (30, 12), 'happy': (-6, -6)},
     moves={'stand': (((0, 0, 0, 0, 0), (0.09, 24, 20, 0, 0), (0.2, -8, -12, 0, 0), (0.42, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.08, 20, 20, 0, 0), (0.17, 0, 0, 0, 0), (0.27, 20, 24, 0, 0), (0.5, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.5, 9, 16, 9, 16), (1.0, -3, -6, -3, -6), (1.5, 0, 0, 0, 0))),
      'walk': (flaps(5, 9),),
      'run': (flaps(7, 13),),
      'swim': (((0, 0, 0, 0, 0), (0.6, 6, 14, 6, 14), (1.2, 0, 0, 0, 0)),),
      'happy': (((0, 0, 0, 0, 0), (0.16, 16, 26, -6, -10), (0.32, -6, -10, 16, 26), (0.5, 0, 0, 0, 0)),),
      'sleep': (((0, 0, 0, 0, 0), (1.9, 4, 6, 4, 6), (4.4, 0, 0, 0, 0)),)}),
 'elephant': EarStyle(up=False, lag=0.1, pause=(0.7, 3.2), spring=(2.7, 1.9), damp=0.26, speed=0.5, whip=0.9, most=((10.0, 16.0), (32.0, 40.0)),
     poses={'sad': (-16, -20), 'swim': (-22, -22), 'sleep': (-8, -10), 'angry': (14, 12), 'happy': (4, 4)},
     moves={'stand': (((0, 0, 0, 0, 0), (0.35, -20, -24, -20, -24), (0.8, 16, 22, 16, 22), (1.4, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.16, 22, 26, 0, 0), (0.36, -8, -14, 0, 0), (0.7, 0, 0, 0, 0)),
           ((0, 0, 0, 0, 0), (0.9, 10, 14, 10, 14), (2.0, 0, 0, 0, 0))),
      'walk': (flaps(12, 18),),
      'run': (flaps(21, 34),),
      'happy': (((0, 0, 0, 0, 0), (0.15, -26, -20, -26, -20), (0.32, 22, 26, 22, 26), (0.48, 0, 0, 0, 0)),),
      'sleep': (((0, 0, 0, 0, 0), (1.9, 5, 6, 5, 6), (4.4, 0, 0, 0, 0)),)}),
 'frog': ThroatStyle}


def addBlendColumn(geom):
    """The points of a shape without joints, with room for the joints that each of them follows."""
    old = geom.getVertexData()
    array = GeomVertexArrayFormat(InternalName.getTransformBlend(), 1, Geom.NTUint16, Geom.CIndex)
    format = GeomVertexFormat(old.getFormat())
    format.addArray(array)
    spec = GeomVertexAnimationSpec()
    spec.setPanda()
    format.setAnimation(spec)
    return GeomVertexData(old.convertTo(GeomVertexFormat.registerFormat(format)))


def holdPoints(geom, blends, joints):
    """A copy of the shape whose points follow these joints; joint -1 is the head itself and stands still."""
    geom = geom.makeCopy()
    table = TransformBlendTable()
    still = UserVertexTransform('head')
    still.setMatrix(Mat4.identMat())
    places = []
    for some in blends:
        blend = TransformBlend()
        for k, weight in some:
            if weight > 0.001:
                blend.addTransform(joints[k] if k >= 0 else still, weight)

        # the table keeps only one of two blends that come out the same
        places.append(table.addBlend(blend))

    data = GeomVertexData(geom.getVertexData())
    if table.getNumBlends() < len(blends):
        index = GeomVertexRewriter(data, InternalName.getTransformBlend())
        while not index.isAtEnd():
            index.setData1i(places[index.getData1i()])

    table.setRows(SparseArray.lowerOn(data.getNumRows()))
    data.setTransformBlendTable(table)
    geom.setVertexData(data)
    return geom


class ToonTrunk(LoosePart):
    """The trunk of an elephant bends in two places. Its ears move it, so it needs no place in the list of its own."""
    style = TrunkStyle
    bent = {}

    def __init__(self, toon):
        LoosePart.__init__(self, toon)
        self.joints = [ UserVertexTransform('trunk%d' % i) for i in range(2) ]
        self.angle = [0.0] * 4
        self.angleSpeed = [0.0] * 4
        self.start(None)

    def start(self, state):
        self.moves = self.getMoves(state)
        self.pose = self.style.poses.get(state, (0.0, 0.0))
        self.last = None
        self.wait = _dice.uniform(0, 1.0) if state in ('stand', 'sit', None) else 0.0
        self.begin()

    def hold(self, parts, head):
        self.nodes = []
        for lod, part in enumerate(parts):
            for trunk in part.findAllMatches('**/muzzle-*-trunk/+GeomNode'):
                low, high = trunk.getTightBounds(trunk)
                root, tip = 0.56, high[1]
                self.hinges = (Point3(0, 0.6, -0.03), Point3(0, root + (tip - root) * 0.55, (low[2] + high[2]) * 0.5))
                node = trunk.node()
                for g in range(node.getNumGeoms()):
                    key = (head, lod, g)
                    if key not in self.bent:
                        self.bent[key] = self.findBlends(node.getGeom(g), root, tip)
                    geom, blends = self.bent[key]
                    node.setGeom(g, holdPoints(geom, blends, self.joints))

                self.nodes.append(trunk)

    def findBlends(self, geom, root, tip):
        data = addBlendColumn(geom)
        points = GeomVertexReader(data, 'vertex')
        index = GeomVertexWriter(data, InternalName.getTransformBlend())
        found = {}
        blends = []
        while not points.isAtEnd():
            t = max(0.0, min(1.0, (points.getData3()[1] - root) / (tip - root)))
            a = min(t / 0.45, 1.0)
            b = max(0.0, min(1.0, (t - 0.3) / 0.55))
            a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
            some = ((-1, round(1 - a, 2)), (0, round(a * (1 - b), 2)), (1, round(a * b, 2)))
            if some not in found:
                found[some] = len(blends)
                blends.append(some)
            index.addData1i(found[some])

        geom = geom.makeCopy()
        geom.setVertexData(data)
        return geom, blends

    def animate(self, dt, push):
        style = self.style
        turn, (dx, dy, dz) = push
        time = self.getTime(dt)
        keys = (self.getKey(time), self.getKey(time - style.lag))
        pulled = [0.0, 0.0]
        whole = Mat4.identMat()
        for j in (0, 1):
            A, B, C, D = _spring(style.spring[j], style.damp, dt)
            for way, goal, kick in ((0, keys[j][j] * self.mirror, -turn / dt * 0.22 - max(-160.0, min(160.0, dx * 10))),
             (1, keys[j][2 + j] + self.pose[j], max(-260.0, min(260.0, -dz * 11 - dy * 5)))):
                i = way * 2 + j
                old = self.angle[i]
                e = old - goal - pulled[way] * 0.5
                speed = self.angleSpeed[i] + kick
                new = max(-60.0, min(60.0, goal + e * A + speed * B))
                self.angleSpeed[i] = e * C + speed * D
                self.angle[i] = new
                pulled[way] += new - old

            side, up = self.angle[j], self.angle[2 + j]
            most = style.high[j] if up > 0 else style.low[j]
            side = style.side[j] * math.tanh(side / style.side[j])
            up = most * math.tanh(up / most)
            hinge = Vec3(self.hinges[j])
            whole = Mat4.translateMat(-hinge) * Mat4.rotateMat(up, Vec3(1, 0, 0)) * Mat4.rotateMat(side, Vec3(0, 0, 1)) * Mat4.translateMat(hinge) * whole
            self.joints[j].setMatrix(whole)


class ToonEars(LoosePart):
    """Bends the ears of a head. The joints for it are made here, so the heads need none."""
    farthest = 55.0
    bent = {}

    def __init__(self, toon, style):
        LoosePart.__init__(self, toon)
        self.style = style
        self.angle = [0.0] * 4
        self.angleSpeed = [0.0] * 4
        self.pose = (0.0, 0.0)
        self.wantPose = (0.0, 0.0)
        self.share = EarShare[style.up]
        self.joints = [ UserVertexTransform('ear%d' % i) for i in range(2 * len(self.share)) ]
        self.springs = {}
        self.trunk = None if style.up else ToonTrunk(toon)
        self.start(None)

    def refresh(self):
        toon = self.toon()
        parts = [ toon.getPart('head', lodName) for lodName in toon.getLODNames()[:2] ]
        if self.nodes and not self.nodes[0].isEmpty() and parts[0].isAncestorOf(self.nodes[0]):
            return
        self.nodes = []
        if self.trunk:
            self.trunk.hold(parts, toon.style.head)
        for lod, part in enumerate(parts):
            for ears in part.findAllMatches('**/ears-*'):
                if ears.isStashed() or ears.isHidden():
                    continue
                for node in [ears] + list(ears.findAllMatches('**/+GeomNode')):
                    if isinstance(node.node(), GeomNode) and node.node().getNumGeoms() and node not in self.nodes:
                        self.bend(node, (toon.style.head, lod, node.getName()))

        self.hidden = not self.nodes
        if self.nodes:
            self.register()

    def bend(self, node, key):
        """Every point of the ears follows the head at the root and more and more of the joints towards the tip."""
        geomNode = node.node()
        low, high = node.getTightBounds(node)
        if self.style.up:
            inner, outer = low[2], high[2]
        else:
            middle = (low[2] + high[2]) * 0.5
            inner, outer = 0.42, high[0]
            self.hinges = (Point3(inner, high[1] - 0.12, middle), Point3(inner + (outer - inner) * 0.45, high[1] - 0.06, middle))
        for g in range(geomNode.getNumGeoms()):
            geom = geomNode.modifyGeom(g)
            made = self.bent.get(key + (g,))
            if made is None:
                if self.style.up:
                    geom = self.addRows(geom, inner, outer, EarRows[key[1]])
                made = self.bent[key + (g,)] = self.findBlends(geom, inner, outer)
            geom, blends, line = made
            count = len(self.share)
            if line:
                self.hinges = [ Point3(0, line[0] + line[1] * z, z) for z in [ inner + (outer - inner) * EarLength * k / count for k in range(count) ] ]
            geomNode.setGeom(g, holdPoints(geom, [ [ (side * count + k if k >= 0 else k, weight) for k, weight in some ] for side, some in blends ], self.joints))

        self.nodes.append(node)

    def addRows(self, old, inner, outer, count):
        """
        A copy of the ears with more rows of points, so that they bend round and not with a crease. All
        old points stay where they are and the new ones lie on the old edges, so nothing changes at rest.
        """
        geom = old.decompose()
        data = GeomVertexData(geom.getVertexData())
        columns = [ data.getFormat().getColumn(i).getName() for i in range(data.getFormat().getNumColumns()) ]
        rows = []
        points = GeomVertexReader(data, 'vertex')
        while not points.isAtEnd():
            rows.append(points.getData3()[2])

        faces = []
        for i in range(geom.getNumPrimitives()):
            part = geom.getPrimitive(i)
            for j in range(part.getNumPrimitives()):
                a = part.getPrimitiveStart(j)
                faces.append(tuple([ part.getVertex(a + k) for k in range(3) ]))

        made = {}
        new = []

        def between(a, b, height):
            key = (min(a, b), max(a, b), height)
            if key not in made:
                a, b = key[:2]
                made[key] = len(rows)
                rows.append(height)
                new.append((a, b, (height - rows[a]) / (rows[b] - rows[a])))
            return made[key]

        for n in range(1, count):
            height = inner + (outer - inner) * n / count
            cut = []
            for face in faces:
                above = [ rows[p] > height + 0.004 for p in face ]
                below = [ rows[p] < height - 0.004 for p in face ]
                if not (any(above) and any(below)):
                    cut.append(face)
                    continue
                low, high = [], []
                for k in range(3):
                    a, b = face[k], face[(k + 1) % 3]
                    if not above[k]:
                        low.append(a)
                    if not below[k]:
                        high.append(a)
                    if above[k] and below[(k + 1) % 3] or below[k] and above[(k + 1) % 3]:
                        p = between(a, b, height)
                        low.append(p)
                        high.append(p)

                for shape in (low, high):
                    for k in range(1, len(shape) - 1):
                        cut.append((shape[0], shape[k], shape[k + 1]))

            faces = cut

        first = data.getNumRows()
        data.setNumRows(len(rows))
        for name in columns:
            reader = GeomVertexReader(data, name)
            values = []
            for i in range(first):
                reader.setRow(i)
                values.append(Vec4(reader.getData4()))

            writer = GeomVertexWriter(data, name)
            writer.setRow(first)
            for a, b, f in new:
                values.append(values[a] * (1 - f) + values[b] * f)
                writer.setData4(values[-1])

        triangles = GeomTriangles(Geom.UHStatic)
        for face in faces:
            triangles.addVertices(*face)

        geom = Geom(data)
        geom.addPrimitive(triangles)
        return geom

    def findBlends(self, geom, inner, outer):
        data = addBlendColumn(geom)
        points = GeomVertexReader(data, 'vertex')
        index = GeomVertexWriter(data, InternalName.getTransformBlend())
        blends = []
        found = {}
        spots = []
        while not points.isAtEnd():
            x, y, z = points.getData3()
            t = max(0.0, min(1.0, ((z if self.style.up else abs(x)) - inner) / (outer - inner)))
            if self.style.up:
                # half of the joint before and half of the next one at every hinge
                u = max(-1.0, min(len(self.share) - 1.0, t / EarLength * len(self.share) - 0.5))
                k = min(int(u + 1) - 1, len(self.share) - 2)
                f = round(u - k, 2)
                some = ((k, 1 - f), (k + 1, f))
                spots.append((y, z))
            else:
                first = min(t / 0.3, 1.0)
                second = max(0.0, min(1.0, (t - 0.3) / 0.55))
                second = second * second * (3 - 2 * second)
                a, b = round(first * (1 - second), 1), round(second, 1)
                some = ((-1, 1 - a - b), (0, a), (1, b))
            blend = (0 if x >= 0 else 1, some)
            if blend not in found:
                found[blend] = len(blends)
                blends.append(blend)
            index.addData1i(found[blend])

        geom.setVertexData(data)
        line = None
        if spots:
            # the middle line of the ears seen from the side: y = line[0] + line[1] * z
            n = float(len(spots))
            my, mz = sum([ p[0] for p in spots ]) / n, sum([ p[1] for p in spots ]) / n
            slope = sum([ (p[0] - my) * (p[1] - mz) for p in spots ]) / max(sum([ (p[1] - mz) ** 2 for p in spots ]), 1e-06)
            line = (my - slope * mz, slope)
        return geom, blends, line

    def start(self, state):
        self.moves = self.getMoves(state)
        self.wantPose = self.style.poses.get(state, (0.0, 0.0))
        self.last = None
        self.wait = _dice.uniform(0, 0.5) if state in ('stand', 'sit', None) else 0.0
        self.begin()

    def animate(self, dt, push):
        style = self.style
        turn, (dx, dy, dz) = push
        springs = self.springs.get(dt)
        if springs is None:
            if len(self.springs) > 4:
                self.springs.clear()
            springs = self.springs[dt] = (_spring(style.spring[0], style.damp, dt), _spring(style.spring[1], style.damp, dt))
        f = min(dt * 5.0, 1.0)
        self.pose = tuple([ a + (b - a) * f for a, b in zip(self.pose, self.wantPose) ])
        time = self.getTime(dt)
        keys = (self.getKey(time), self.getKey(time - style.lag))
        vy, vz = self.speed[1], self.speed[2]
        blown = (vy + vz * (0.9 if style.up else 0.2)) * style.speed
        rush = dy * 12 + dz * 17
        if not style.up:
            blown = -blown
            rush = dz * 7 - dy * 12
        rush = max(-500.0, min(500.0, rush * style.whip))
        for side in (0, 1):
            way = side if self.mirror > 0 else 1 - side
            pulled = 0.0
            for j in (0, 1):
                i = side * 2 + j
                goal = keys[j][way * 2 + j] + self.pose[j] + max(-25.0, min(45.0, blown * (0.8, 1.2)[j]))
                old = self.angle[i]
                kick = rush
                if not style.up:
                    kick += turn / dt * (-0.5, 0.5)[side] * style.whip * 0.1
                e = old - goal - pulled * 0.5
                A, B, C, D = springs[j]
                speed = self.angleSpeed[i] + kick
                new = max(-60.0, min(85.0, goal + e * A + speed * B))
                self.angleSpeed[i] = e * C + speed * D
                self.angle[i] = new
                pulled += new - old

            self.turn(side)

        trunk = self.trunk
        if trunk and trunk.nodes:
            trunk.control = self.control
            if trunk.state != self.state:
                trunk.state = self.state
                trunk.start(self.state)
            trunk.animate(dt, push)

    def turn(self, side):
        root, tip = self.angle[side * 2], self.angle[side * 2 + 1]
        if self.style.most:
            root, tip = [ m * math.tanh(a / m) for a, m in [ (a, self.style.most[a < 0][j]) for j, a in enumerate((root, tip)) ] ]
        way = 1 if side == 0 else -1
        axis = Vec3(1, 0, 0) if self.style.up else Vec3(0, 0, way)
        whole = Mat4.identMat()
        for k, (ofRoot, ofTip) in enumerate(self.share):
            hinge = self.hinges[k]
            hinge = Vec3(hinge[0] * way, hinge[1], hinge[2])
            whole = Mat4.translateMat(-hinge) * Mat4.rotateMat(root * ofRoot + tip * ofTip, axis) * Mat4.translateMat(hinge) * whole
            self.joints[side * len(self.share) + k].setMatrix(whole)


class ToonThroat(LoosePart):
    farthest = 45.0

    def __init__(self, toon, style):
        LoosePart.__init__(self, toon)
        self.style = style
        self.size = 0.0
        self.sizeSpeed = 0.0
        self.start(None)

    def refresh(self):
        toon = self.toon()
        parts = [ toon.getPart('head', lodName) for lodName in toon.getLODNames()[:2] ]
        if self.nodes and not self.nodes[0].isEmpty() and parts[0].isAncestorOf(self.nodes[0]):
            return
        self.nodes = [ node for part in parts for node in part.findAllMatches('**/throat-*') if not node.isStashed() ]
        self.hidden = not self.nodes
        if self.nodes:
            low, high = self.nodes[0].getTightBounds(self.nodes[0])
            self.middle = (low + high) * 0.5
            self.register()

    def start(self, state):
        self.moves = self.getMoves(state)
        self.last = None
        self.wait = _dice.uniform(0, 1.5) if state in ('stand', 'sit', None) else 0.0
        self.begin()

    def look(self, distance):
        LoosePart.look(self, distance)
        # it also blows up its throat with every word it says
        talks = bool(self.toon().nametag.getChat())
        if talks != (self.moves is self.style.moves['talk']):
            self.start('talk' if talks else self.state)

    def animate(self, dt, push):
        talks = self.moves is self.style.moves['talk']
        if talks:
            self.wait = 0.0
        goal = 0.0
        if talks or self.state not in OnFeet:
            goal = self.getKey(self.getTime(dt))[0]
        A, B, C, D = _spring(4.0, 0.45, dt)
        e = self.size - goal
        speed = self.sizeSpeed + max(-4.0, min(4.0, push[1][2] * -0.15))
        self.size = max(0.0, min(1.35, goal + e * A + speed * B))
        self.sizeSpeed = e * C + speed * D
        # inside the chin when it is empty, a round ball under the chin when it is full
        big = Vec3(1 + 0.75 * self.size, 1 + 0.9 * self.size, 1 + 1.5 * self.size)
        m = self.middle
        for node in self.nodes:
            node.setScale(big)
            node.setPos(m[0] * (1 - big[0]), m[1] * (1 - big[1]) + 0.05 * self.size, m[2] * (1 - big[2]) - 0.1 * self.size)


def refreshTail(toon):
    """Gives a Toon the tail, ears or throat that belong to its animal, body and colour."""
    FastBodies.manager.clear(toon)
    species = toon.style.getAnimal()
    if toon.tail is None and species in TAILS:
        toon.tail = ToonTail(toon)
    if toon.tail:
        toon.tail.refresh()
    if toon.looseHead and toon.looseHead.style is not HEADS.get(species):
        toon.looseHead.destroy()
        toon.looseHead = None
    if toon.looseHead is None and species in HEADS:
        style = HEADS[species]
        toon.looseHead = (ToonThroat if style is ThroatStyle else ToonEars)(toon, style)
    if toon.looseHead:
        toon.looseHead.refresh()


def holdTail(toon):
    """For a Toon made of stone: the tail and ears stay as they are."""
    for part in (toon.tail, toon.looseHead):
        if part in _tails:
            _tails.remove(part)


def removeTail(toon):
    for part in (toon.tail, toon.looseHead):
        if part:
            part.destroy()

    toon.tail = toon.looseHead = None
