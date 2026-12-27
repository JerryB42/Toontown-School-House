"""How bot Toons play the trolley games. Every bot is good at some games and bad at others.

A game is a generator that runs while the game does. It sends what the game of a player would send, and works out where
things are the same way as the players' games: from random numbers that start with the number of the game object.
"""
import math
import random

from direct.distributed.ClockDelta import globalClockDelta
from direct.showbase.RandomNumGen import RandomNumGen
from panda3d.core import Point3

from otp.otpbase.PythonUtil import lerp, lineupPos
from toontown.minigame import (CannonGameGlobals, CatchGameGlobals, IceGameGlobals, PairingGameGlobals, PatternGameGlobals,
                               RaceGameGlobals, RingGameGlobals, RingTrackGroups, TugOfWarGameGlobals)
from toontown.minigame.DropPlacer import RegionDropPlacer
from toontown.toon import BotMoreGamesAI, BotTwoDGameAI
from toontown.toon.BotTimeAI import now, wait
from toontown.toonbase import ToontownGlobals

SEND_SECONDS = 0.2


class Player:
    """A bot in a game: what it can do there, and how good it is."""

    def __init__(self, toon, game):
        self.toon = toon
        self.game = game
        self.id = toon.doId
        # From 0 to 1. The same bot always is about as good at the same game.
        self.skill = random.Random('%s-%d' % (toon.character.seed, game.minigameId)).triangular(0.1, 1, 0.6)
        self.lastStep = self.nextSend = 0
        self.heading = 0

    def do(self, what, *args):
        if not self.game.isDeleted():
            with self.toon.air.actingAs(self.id):
                getattr(self.game, what)(*args)

    def stage(self):
        return None if not hasattr(self.game, 'frameworkFSM') else self.game.frameworkFSM.getCurrentState().getName()

    def state(self):
        return None if not hasattr(self.game, 'gameFSM') else self.game.gameFSM.getCurrentState().getName()

    def time(self):
        return self.game.getCurrentGameTime()

    def number(self):
        return self.game.avIdList.index(self.id)

    def others(self):
        toons = [self.toon.air.doId2do.get(toonId) for toonId in self.game.avIdList if toonId != self.id]
        return [toon for toon in toons if toon]

    def isPlayer(self, toonId):
        return self.toon.bots.isPlayer(toonId)

    def fails(self, often):
        """Whether something goes wrong that goes wrong this often for the worst players."""
        return random.random() < often * (1 - self.skill)

    def off(self, most):
        """How far it is off the mark."""
        return random.gauss(0, most * (1.05 - self.skill))

    # ---- moving

    def place(self, x, y, z=0, heading=0):
        self.toon.setPosHpr(x, y, z, heading, 0, 0)
        self.heading = heading
        self.toon.d_clearSmoothing()
        self.toon.sendCurrentPosition()
        self.lastStep = now()

    def __passed(self):
        passed, self.lastStep = min(now() - self.lastStep, 0.25), now()
        return passed

    def at(self, x, y, z=0, heading=0, pitch=0, roll=0, now=False):
        """Moves to a place that a game worked out by itself."""
        self.toon.setPosHpr(x, y, z, heading, pitch, roll)
        self.heading = heading
        self.__passed()
        if now:
            self.nextSend = 0
        self.__send()

    def __send(self):
        if now() >= self.nextSend:
            self.nextSend = now() + SEND_SECONDS - 0.02
            self.toon.d_broadcastPosHpr()

    def distanceTo(self, x, y):
        return math.hypot(x - self.toon.getX(), y - self.toon.getY())

    def walk(self, x, y, speed, z=0):
        """One step to a place with the arrow keys: straight or diagonal. Returns whether it is there."""
        stride = speed * self.__passed()
        fromX, fromY = self.toon.getX(), self.toon.getY()
        dx, dy = x - fromX, y - fromY
        there = abs(dx) <= stride and abs(dy) <= stride
        if there:
            newX, newY = x, y
        else:
            sideways, ahead = abs(dx) > stride, abs(dy) > stride
            part = stride * (0.7071 if sideways and ahead else 1)
            stepX = math.copysign(part, dx) if sideways else 0
            stepY = math.copysign(part, dy) if ahead else 0
            newX, newY = fromX + stepX, fromY + stepY
            self.heading = math.degrees(math.atan2(-stepX, stepY))
        self.toon.setPosHpr(newX, newY, z, self.heading, 0, 0)
        self.__send()
        return there

    def stand(self, z=0):
        self.__passed()
        self.__send()

    def run(self, x, y, speed, turn=150, z=0):
        """One step to a place like on a street: turns, and runs where it looks."""
        passed = self.__passed()
        wanted = math.degrees(math.atan2(-(x - self.toon.getX()), y - self.toon.getY()))
        error = (wanted - self.heading + 180) % 360 - 180
        self.heading += max(-turn * passed, min(turn * passed, error))
        stride = speed * passed * (1 if abs(error) < 70 else 0.35)
        angle = math.radians(self.heading)
        self.toon.setPosHpr(self.toon.getX() - math.sin(angle) * stride, self.toon.getY() + math.cos(angle) * stride,
                            z, self.heading, 0, 0)
        self.__send()

    def swim(self, x, z, speed):
        stride = speed * self.__passed()
        step = lambda old, new: new if abs(new - old) <= stride else old + math.copysign(stride, new - old)
        self.toon.setPosHpr(step(self.toon.getX(), x), 0, step(self.toon.getZ(), z), 0, 0, 0)
        self.__send()


# ---- the race with the numbers

def race(me):
    game, first = me.game, True
    while True:
        while me.state() != 'waitClientsChoices' or game.avatarChoices.get(me.id) != -1:
            yield
        # The players' games still show the last move.
        yield from wait(random.uniform(1.5, 6) if first else random.uniform(5, 9.5))
        first = False
        if me.state() == 'waitClientsChoices' and game.avatarChoices.get(me.id) == -1:
            me.do('setAvatarChoice', __raceChoice(me))


def __raceChoice(me):
    game = me.game
    left = RaceGameGlobals.NumberToWin - game.avatarPositions[me.id]
    chance = game.chancePositions[me.id] - game.avatarPositions[me.id]
    if 0 < chance <= 4 and random.random() < 0.3 + 0.4 * me.skill:
        return chance
    if left <= 3 and not me.fails(0.8):
        return random.randint(left, 4)
    # Everybody wants the 4, and then nobody moves. Good players take the 3 or the 2 more often.
    return random.choices((1, 2, 3, 4), (1, 2 + me.skill, 3 + 2 * me.skill, 7 - 3 * me.skill))[0]


# ---- the cannons

SPEED, GRAVITY = 94.0, 32.0
TOWER_HEIGHT = 43.85
BARREL = 6.0


def __tower(game):
    dice, deep = RandomNumGen(game.doId), CannonGameGlobals.TowerYRange
    y, x = dice.randint(int(deep * 0.3), deep), dice.randint(0, deep // 2) - deep // 4
    return x * (y / deep), y - deep // 2


def __flight(start, x, y, high):
    """Turn and height of a barrel that shoots a Toon to a place as high as the tower, and how long it flies."""
    turn = math.degrees(math.atan2(-(x - start[0]), y - start[1]))
    angle = 45.0
    for _ in range(6):
        # The Toon's head sticks out of the barrel, so where it starts depends on where it aims.
        out, up = BARREL * math.cos(math.radians(angle)), BARREL * math.sin(math.radians(angle))
        far, rise = math.hypot(x - start[0], y - start[1]) - out, TOWER_HEIGHT - start[2] - up
        under = SPEED ** 4 - GRAVITY * (GRAVITY * far * far + 2 * rise * SPEED * SPEED)
        if under < 0:
            return None
        angle = math.degrees(math.atan2(SPEED * SPEED + (1 if high else -1) * math.sqrt(under), GRAVITY * far))
    return turn, angle, far / (SPEED * math.cos(math.radians(angle)))


def cannon(me):
    game, players = me.game, me.game.numPlayers
    towerX, towerY = __tower(game)
    start = (me.number() * 12 - (players - 1) * 12 / 2, -int(CannonGameGlobals.TowerYRange / 2 * 1.3), 20)
    aim, high = [0.0, float(CannonGameGlobals.CANNON_ANGLE_MIN)], random.random() < 0.35
    # Feels its way to the tower: every shot lands closer than the one before.
    miss, angle = 75 - 40 * me.skill, random.uniform(0, 360)
    yield from wait(random.uniform(0.5, 3))
    while me.state() == 'play':
        hits = miss < 11
        far = random.uniform(0, 5) if hits else max(17, miss)
        x, y = towerX + math.sin(angle) * far * 0.35, towerY + math.cos(angle) * far
        if hits:
            x, y = towerX + math.sin(angle) * far, towerY + math.cos(angle) * far
        shot = __flight(start, x, y, high) or __flight(start, towerX, towerY - far, high)
        if not shot:
            shot = random.uniform(-10, 10), random.uniform(35, 55), 6
            hits = False
        turn = max(CannonGameGlobals.CANNON_ROTATION_MIN, min(CannonGameGlobals.CANNON_ROTATION_MAX, shot[0]))
        up = max(CannonGameGlobals.CANNON_ANGLE_MIN, min(CannonGameGlobals.CANNON_ANGLE_MAX, shot[1]))
        yield from __aim(me, aim, (turn, up))
        yield from wait(random.uniform(0.2, 1.8))
        if me.state() != 'play':
            return
        me.do('setCannonLit', turn, up)
        if hits and (turn, up) == shot[:2]:
            me.do('setToonWillLandInWater', me.time() + CannonGameGlobals.FUSE_TIME + shot[2])
            return
        yield from wait(shot[2] + 3.5)
        miss *= random.uniform(0.45, 0.85)
        angle += random.uniform(100, 260)


def __aim(me, aim, goal):
    last, send = now(), 0
    while aim[0] != goal[0] or aim[1] != goal[1]:
        step, last = CannonGameGlobals.CANNON_ANGLE_VEL * (now() - last), now()
        for i in (0, 1):
            aim[i] += max(-step, min(step, goal[i] - aim[i]))
        if now() >= send:
            send = now() + 0.5
            me.do('setCannonPosition', *aim)
        yield
    me.do('setCannonPosition', *aim)


# ---- tag

TAG_EDGE = 46
TAG_STARTS = ((0, 10, 180), (10, 0, 90), (0, -10, 0), (-10, 0, -90))


def tag(me):
    game, toon = me.game, me.toon
    x, y, heading = TAG_STARTS[me.number()]
    me.place(x, y, 0, heading)
    toon.b_setAnimState('Happy', 1)
    toon.b_setParent(ToontownGlobals.SPRender)
    goal, think, prey, waitFor = None, 0, None, now() + random.uniform(0.2, 0.8)
    while me.state() == 'play':
        isIt = game.itAvId == me.id
        speed = 16 * (0.86 + 0.14 * me.skill) * (1.3 if isIt else 1)
        others = me.others()
        if now() < waitFor or not others:
            me.stand()
            yield
            continue
        if isIt:
            if not prey or now() > think:
                think = now() + random.uniform(1, 3)
                prey = min(others, key=lambda other: toon.distanceTo(other) * random.uniform(0.6, 1.4))
            goal = prey.getX(), prey.getY()
            near = [other for other in others if toon.distanceTo(other) < 3.2]
            if near and game.tagBack:
                me.do('tag', near[0].doId)
                prey, think = None, 0
                waitFor = now() + random.uniform(0.1, 0.4)
        else:
            it, prey = toon.air.doId2do.get(game.itAvId), None
            danger = it and toon.distanceTo(it) < 14 + 12 * me.skill
            if now() > think or danger and think - now() > 0.4 or not goal or me.distanceTo(*goal) < 2.5:
                think = now() + (random.uniform(0.25, 0.6) if danger else random.uniform(1, 2.5))
                goal = __flee(me, it) if danger else __tagTreasure(me) or (random.uniform(-38, 38), random.uniform(-38, 38))
            for treasure in list(game.tagTreasurePlanner.treasures):
                if treasure and me.distanceTo(*treasure.getPosition()[:2]) < 2.8:
                    with toon.air.actingAs(me.id):
                        treasure.requestGrab()
        me.run(max(-TAG_EDGE, min(TAG_EDGE, goal[0])), max(-TAG_EDGE, min(TAG_EDGE, goal[1])), speed, 170)
        yield


def __flee(me, it):
    """The way that leads farthest from the one who is it, without ending in a corner."""
    best, x, y = None, me.toon.getX(), me.toon.getY()
    for _ in range(10):
        angle = random.uniform(0, math.tau)
        spot = x + math.cos(angle) * 18, y + math.sin(angle) * 18
        if max(abs(spot[0]), abs(spot[1])) < TAG_EDGE:
            far = math.hypot(spot[0] - it.getX(), spot[1] - it.getY()) - 0.15 * math.hypot(*spot)
            if best is None or far > best[0]:
                best = far, spot
    return best[1] if best else (0, 0)


def __tagTreasure(me):
    spots = [treasure.getPosition()[:2] for treasure in me.game.tagTreasurePlanner.treasures if treasure]
    return min(spots, key=lambda spot: me.distanceTo(*spot) * random.uniform(0.8, 1.2), default=None)


# ---- the dance

STEP_SECONDS = (1.0, 0.9, 0.8, 0.7)  # How long a step of the leader takes in each round.


def pattern(me):
    game, done = me.game, 0
    while me.state() is not None:
        while me.state() != 'waitClientsReady' or me.id in game.readyClients:
            yield
        yield from wait(random.uniform(0.2, 1))
        if me.state() == 'waitClientsReady':
            me.do('reportPlayerReady')
        while me.state() != 'waitForResults' or game.round == done:
            yield
        done = game.round
        step = STEP_SECONDS[min(done, 4) - 1]
        yield from wait(0.7 + len(game.pattern) * step + 0.6)
        began, pressed = now(), []
        yield from wait(random.uniform(0.2, 1.2 - 0.5 * me.skill))
        for button in list(game.pattern):
            wrong = me.fails(0.05 + 0.02 * len(game.pattern))
            if wrong:
                button = random.choice([other for other in range(4) if other != button])
            pressed.append(button)
            me.do('reportButtonPress', button, int(wrong))
            if wrong or len(pressed) == len(game.pattern):
                break
            yield from wait(random.uniform(0.25, 0.55) + 0.5 * (1 - me.skill) * random.random())
        seconds = now() - began
        yield from wait(step)
        if me.state() == 'waitForResults' and game.round == done:
            me.do('reportPlayerPattern', pressed, seconds)


# ---- tug of war

RATES = ((8, 6), (5, 7), (6, 8), (6, 10), (7, 11), (8, 12))


def tugOfWar(me):
    game = me.game
    while me.state() != 'waitClientsReady':
        yield
    side = 0
    if game.gameType == TugOfWarGameGlobals.TOON_VS_TOON:
        # The players' games decide who stands where.
        while not game.switched:
            yield
        side = 0 if me.number() < (1 if game.numPlayers == 2 else 2) else 1
    yield from wait(random.uniform(0.3, 1.2))
    me.do('reportPlayerReady', side)
    while me.state() != 'waitForResults' or not any(me.isPlayer(toonId) for toonId in game.keyRateDict):
        yield
    began, rate, change = now(), 0, 0
    while me.state() == 'waitForResults':
        seconds, ideal, last = now() - began, RATES[-1][1], True
        for i, (long, wanted) in enumerate(RATES):
            if seconds < long:
                ideal, last = wanted, i == len(RATES) - 1
                break
            seconds -= long
        if now() > change:
            change = now() + random.uniform(0.6, 1.5)
            rate = max(0, round(ideal * (0.9 + 0.1 * me.skill) + me.off(1.9)))
        if last:
            force = 0.75 * rate
        else:
            force = (4 + 0.4 * ideal) * math.exp(-(rate - ideal) ** 2 / (2 * (0.25 * ideal) ** 2))
        me.do('reportCurrentKeyRate', rate, force)
        yield from wait(TugOfWarGameGlobals.SEND_UPDATE - 0.03)


# ---- swimming through rings

RING_FIRST, RING_EVERY = 6.0, 3.0
SWIM_SPEED = 10.0


def ring(me):
    game, dice = me.game, RandomNumGen(me.game.doId)
    groups = [RingTrackGroups.getRandomRingTrackGroup(kind, game.numPlayers, dice)
              for kind in dice.choice(RingGameGlobals.difficultyPatterns[game.getSafezoneId()])]
    number, wide = me.number(), RingGameGlobals.RING_RADIUS * 1.025

    def ringAt(group, seconds):
        at = (seconds / group.period + group.tOffset) % 1.0
        at = 1.0 - at if group.reverseFlag else at
        x, z = group.tracks[number].eval((at + group.trackTOffsets[number]) % 1.0)
        return x * RingGameGlobals.MAX_TOONXZ, z * RingGameGlobals.MAX_TOONXZ

    me.place(lineupPos(number, game.numPlayers, 4.0), 0)
    for i, group in enumerate(groups):
        arrives = RING_FIRST + RING_EVERY * i
        sees = arrives - RING_EVERY + random.uniform(0.2, 0.5) + 0.9 * (1 - me.skill)
        offX, offZ = me.off(2.2), me.off(2.2)
        while me.time() < arrives:
            if me.time() > sees:
                x, z = ringAt(group, arrives if me.skill > 0.6 else me.time() + 0.3)
                me.swim(max(-10, min(10, x + offX)), max(-10, min(10, z + offZ)), SWIM_SPEED)
            else:
                me.stand()
            yield
        x, z = ringAt(group, arrives)
        me.do('setToonGotRing', int(math.hypot(me.toon.getX() - x, me.toon.getZ() - z) <= wide))


# ---- catching fruit

class Drops:
    """What falls when and where, and where Cogs walk, worked out like DistributedCatchGame does it."""

    def __init__(self, game):
        self.notify = game.notify
        self.randomNumGen = dice = RandomNumGen(game.doId)
        players, hard = game.numPlayers, game.getDifficulty()
        self.speed = lerp(16.0, 25.0, hard)
        scale = math.sqrt((1.0, 1.0, 1.5, 2.0)[players - 1])
        self.wide, self.high = 20 * scale / 2, 15 * scale / 2
        onScreen = math.hypot(20, 15) / self.speed / (1.0 / 3 * 0.85 * 2)
        self.FirstDropDelay, self.FasterDropDelay = 0.5, int(2.0 / 3 * CatchGameGlobals.GameDuration)
        self.FasterDropPeriodMult = 0.5
        self.BaselineDropDuration = self.MaxDropDuration = 2 * onScreen
        self.DropPeriod = onScreen / ((players - 1.0) * 0.75 + 1.0)
        self.DropRows, self.DropColumns = ((5, 5), (5, 5), (6, 6), (7, 7))[players - 1]
        counter, drops = RegionDropPlacer(self, players, []), 0
        while not counter.doneDropping():
            counter.stepT()
            drops += 1
        fruits = int(drops * 0.75)
        names = ['fruit'] * fruits + ['anvil'] * int(drops - fruits)
        dice.shuffle(names)
        placer = RegionDropPlacer(self, players, names)
        self.falling = []
        while not placer.doneDropping():
            seconds, name, (column, row) = placer.getNextDrop()
            x = (column / (self.DropColumns - 1.0) * 2 - 1) * self.wide
            y = (row / (self.DropRows - 1.0) * 2 - 1) * self.high
            lands = seconds + onScreen + onScreen * (0.4 if name == 'anvil' else 1.0)
            self.falling.append((len(self.falling), name, x, y, seconds + onScreen * 0.6, lands))
        # Cogs that cross the field.
        self.cogs, begins, dice = [], 0.0, RandomNumGen(dice)
        edge = self.wide * (2.5, 2.5, 2.3, 2.1)[players - 1]
        while begins < CatchGameGlobals.GameDuration:
            dice.random()
            begins += lerp(5.0, 3.0, hard)
            start = (-edge, lerp(-self.high, self.high, dice.random()))
            end = (edge, lerp(-self.high, self.high, dice.random()))
            if dice.choice([0, 1]):
                start, end = end, start
            self.cogs.append((begins, start, end, math.dist(start, end) / (self.speed / 2)))

    def cogsAt(self, seconds):
        for begins, start, end, long in self.cogs:
            part = (seconds - begins) / long
            if 0 < part < 1:
                yield start[0] + (end[0] - start[0]) * part, start[1] + (end[1] - start[1]) * part


FRUITS = {ToontownGlobals.ToontownCentral: 'apple', ToontownGlobals.MoonlightDock: 'orange',
          ToontownGlobals.BlossomGardens: 'pear', ToontownGlobals.Melodyland: 'coconut',
          ToontownGlobals.TheBrrrgh: 'watermelon', ToontownGlobals.Dreamland: 'pineapple'}
STUNNED = 2.6


def catch(me):
    game, drops = me.game, Drops(me.game)
    speed = drops.speed * (0.8 + 0.2 * me.skill)
    me.place(lineupPos(me.number(), game.numPlayers, 4.0), 0, 0, 180)
    goal, down, passed = None, 0, set()
    while me.state() == 'play' and me.time() < drops.falling[-1][5] + 0.3:
        seconds = me.time()
        if seconds < down:
            me.stand()
            yield
            continue
        taken = game.caughtList
        gone = lambda drop: drop[0] < len(taken) and taken[drop[0]] or seconds > drop[5]
        for drop in drops.falling:
            number, name, x, y, seen, lands = drop
            if gone(drop) or lands - seconds > 0.14 or me.distanceTo(x, y) > 1.5:
                continue
            me.do('claimCatch', number, CatchGameGlobals.Name2DOTypeId[FRUITS[game.getSafezoneId()] if name == 'fruit' else name])
            if name == 'anvil':
                down = seconds + STUNNED
        if any(me.distanceTo(*cog) < 1.6 for cog in drops.cogsAt(seconds)):
            game.sendUpdate('hitBySuit', [me.id, globalClockDelta.getRealNetworkTime()])
            down = seconds + STUNNED
        if not goal or gone(goal):
            goal = __nextFruit(me, drops, seconds, gone, passed, speed)
        if goal:
            me.walk(goal[2] + 0.3, goal[3], speed)
        else:
            me.stand()
        yield
    me.do('reportDone')


def __nextFruit(me, drops, seconds, gone, passed, speed):
    """The next fruit that it can reach in time and that nobody else stands under."""
    best = None
    for drop in drops.falling:
        number, name, x, y, seen, lands = drop
        if name == 'anvil' or number in passed or seen > seconds or gone(drop):
            continue
        if me.fails(0.35):
            passed.add(number)  # Did not see it.
            continue
        far = me.distanceTo(x, y)
        if far / speed > lands - seconds or any(math.hypot(other.getX() - x, other.getY() - y) < min(far, 2)
                                                for other in me.others()):
            continue
        if best is None or lands < best[5]:
            best = drop
    return best


# ---- finding pairs of cards

CARD_WALK = 11.0
CARD_STARTS = ((0, 0, -45), (1, 1, 135), (1, 0, 45), (0, 1, -135))


def pairing(me):
    game = me.game
    columns, cards = 8, len(game.cards)
    deep = 5.0 if cards <= 4 * columns else 4.0
    pos = lambda card: (card % columns * 4.0, card // columns * deep)
    isRight, isBack, heading = CARD_STARTS[me.number()]
    me.place(isRight * 28.0, isBack * 4 * deep, 0, heading)
    glow = [column + half * 4 + row * columns for column in range(4) for half in range(2) for row in range(5)
            if column + half * 4 + row * columns < cards]
    knows, open_ = {}, set()
    yield from wait(random.uniform(0.3, 1.5))
    end = game.gameDuration - 0.5
    while me.state() == 'play' and me.time() < end and len(game.inactiveList) < cards:
        card = __nextCard(me, knows)
        if card is None:
            yield from wait(0.5)
            continue
        x, y = pos(card)
        x, y = x + random.uniform(-0.5, 0.5), y + random.uniform(-0.5, 0.5)
        while me.state() == 'play' and not me.walk(x, y, CARD_WALK):
            open_ = __remember(me, knows, open_)
            if card in game.inactiveList or game.isCardFaceUp(card):
                break
            yield
        yield from wait(random.uniform(0.15, 0.5) + 0.5 * (1 - me.skill))
        if me.state() != 'play':
            return
        if card not in game.inactiveList and game.isCardFaceDown(card):
            me.do('openCardRequest', card, glow[int(me.time() / 0.5) % len(glow)])
        me.toon.d_broadcastPosHpr()
        thinks = now() + random.uniform(0.7, 1.6) + 0.8 * (1 - me.skill)
        while now() < thinks and me.state() == 'play':
            open_ = __remember(me, knows, open_)
            yield
    while me.state() == 'play' and me.time() < end and len(game.inactiveList) < cards:
        yield
    if me.state() == 'play':
        me.do('reportDone')


def __remember(me, knows, before):
    """Looks at the cards that just were turned, and forgets some."""
    game = me.game
    up = {card for toonsCards in game.faceUpDict.values() for card in toonsCards}
    for card in up - before:
        if not me.fails(0.75):
            knows[card] = game.cards[card].rank
    if knows and random.random() < 0.0015 * (1 - me.skill):
        del knows[random.choice(list(knows))]
    return up


def __nextCard(me, knows):
    game = me.game
    left = [card for card in range(len(game.cards)) if card not in game.inactiveList]
    shut = [card for card in left if game.isCardFaceDown(card)]
    if not shut:
        return None
    mine = game.faceUpDict[me.id]
    for card in left:
        # Somebody else's card is open, and it knows where the other one is.
        if card not in shut and card not in mine:
            for other in shut:
                if knows.get(other) == game.cards[card].rank:
                    return other
    near = lambda card: math.hypot(card % 8 * 4 - me.toon.getX(), card // 8 * 4 - me.toon.getY()) * random.uniform(0.5, 1.5)
    ranks = [knows.get(card) for card in shut]
    # Turns one of a pair that it knows, so that others can turn the second one.
    pairs = [card for card in shut if knows.get(card) is not None and ranks.count(knows[card]) > 1]
    if pairs and random.random() < 0.5:
        return min(pairs, key=near)
    return min([card for card in shut if card not in knows] or shut, key=near)


# ---- tires on the ice

FORCE_PER_FOOT = 3.6


def ice(me):
    game = me.game
    scored = -1
    while me.state() is not None:
        if me.state() == 'scoreMatch' and scored != game.curMatch:
            scored = game.curMatch
            yield from wait(1)
            me.do('reportScoringMovieDone')
        elif me.state() == 'waitClientsChoices' and game.avatarChoices.get(me.id, (0, 0))[0] == -1:
            match = game.curMatch, game.curRound
            yield from wait(random.uniform(2, 8))
            if me.state() == 'waitClientsChoices' and (game.curMatch, game.curRound) == match \
                    and game.avatarChoices.get(me.id, (0, 0))[0] == -1:
                me.do('setAvatarChoice', *__iceShot(me))
        yield


def __iceShot(me):
    """How hard and which way to push the tire so that it stops in the middle."""
    game = me.game
    if game.curRound:
        x, y = game.finalEndingPositions[me.number()][:2]
    else:
        x, y = IceGameGlobals.StartingPositions[me.number()].getXy()
    far = math.hypot(x, y)
    if far < 1.5:
        return 0, 0
    heading = math.degrees(math.atan2(x, -y)) + me.off(14)
    return max(5, min(100, far * FORCE_PER_FOOT * (1 + me.off(0.3)))), heading


GAMES = {ToontownGlobals.RaceGameId: race, ToontownGlobals.CannonGameId: cannon, ToontownGlobals.TagGameId: tag,
         ToontownGlobals.PatternGameId: pattern, ToontownGlobals.RingGameId: ring,
         ToontownGlobals.TugOfWarGameId: tugOfWar, ToontownGlobals.CatchGameId: catch,
         ToontownGlobals.PairingGameId: pairing, ToontownGlobals.IceGameId: ice,
         ToontownGlobals.MazeGameId: BotMoreGamesAI.maze, ToontownGlobals.DivingGameId: BotMoreGamesAI.diving,
         ToontownGlobals.TargetGameId: BotMoreGamesAI.slingshot, ToontownGlobals.VineGameId: BotMoreGamesAI.vine,
         ToontownGlobals.CogThiefGameId: BotMoreGamesAI.cogThief, ToontownGlobals.PhotoGameId: BotMoreGamesAI.photo,
         ToontownGlobals.TravelGameId: BotMoreGamesAI.travel, ToontownGlobals.TwoDGameId: BotTwoDGameAI.twoD}
