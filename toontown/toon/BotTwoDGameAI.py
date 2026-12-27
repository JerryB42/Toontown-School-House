"""How bot Toons play the trolley game with the platforms.

A bot thinks a few jumps ahead: it tries out runs and jumps, with everything that moves where it will be by then, and
takes the way that gets it on the quickest. Bad players do not see every Cog, stop more often, and miss jumps.
"""
import heapq
import math
import random

from direct.distributed.ClockDelta import globalClockDelta

from toontown.minigame import ToonBlitzGlobals
from toontown.toon.BotTimeAI import now, wait

SPEED, JUMP_FORCE, GRAVITY = 12.0, 30.0, 64.348
STEP = 0.05
WALK_STEPS = 5
LENGTHS = {ToonBlitzGlobals.BLOCK_H24: 24.0, ToonBlitzGlobals.BLOCK_H12: 12.0, ToonBlitzGlobals.BLOCK_H6: 6.0,
           ToonBlitzGlobals.BLOCK_H3: 3.0}
TOP = 0.78  # The Toons walk so high above the place of a block.
HEAD = 4.8
PULLED_UP = 1.2  # Toons that are so far below a platform still get on it.
EDGE = 0.4
START_X = -48.0
BOTTOM = -2.0
COG_WIDE, COG_HIGH = 2.8, 3.7
STOMPER_FALLS = 0.95  # Of its period. Then everybody below is flat.
STOMPER_WIDE = 2.9
LOOK_AHEAD, GO_AHEAD = 42.0, 26.0
TRIES, TRIES_AT_ONCE = 700, 6
SHOT_REACH, SHOT_SECONDS = 10.0, 0.35
TREASURE_REACH = 2.5
VICTORY_X = 43.0
SAVED_ABOVE = 3.2  # So high above the ground are the places where Toons come back.
# Direction, whether it jumps, and for how many steps it holds the key.
MOVES = ((1, False, 99), (0, False, 99), (-1, False, 99), (1, True, 99), (1, True, 10), (1, True, 5), (-1, True, 99),
         (-1, True, 8), (0, True, 99))


def backAndForth(start, end, seconds, time, smooth=False):
    turn = time / seconds % 2
    part = turn if turn < 1 else 2 - turn
    if smooth:
        part = part * part * (3 - 2 * part)
    return start[0] + (end[0] - start[0]) * part, start[1] + (end[1] - start[1]) * part


class Platform:

    def __init__(self, offset, kind, places):
        self.length = LENGTHS[kind]
        self.start = places[0][0] + offset, places[0][2] + TOP
        self.moves = len(places) == 3
        self.end = (places[1][0] + offset, places[1][2] + TOP) if self.moves else self.start
        self.seconds = places[2] if self.moves else 1
        self.left = min(self.start[0], self.end[0])
        self.right = max(self.start[0], self.end[0]) + self.length

    def pos(self, time):
        return backAndForth(self.start, self.end, self.seconds, time) if self.moves else self.start


class Enemy:

    def __init__(self, section, number, offset, places):
        self.section, self.number = section, number
        self.start = places[0][0] + offset, places[0][2]
        self.end = places[1][0] + offset, places[1][2]
        self.seconds = places[2]
        self.left, self.right = min(self.start[0], self.end[0]), max(self.start[0], self.end[0])
        self.died = None

    def pos(self, time):
        return backAndForth(self.start, self.end, self.seconds, time, self.start[0] == self.end[0])


class World:
    """All sections of one game in a row."""

    def __init__(self, game):
        self.game = game
        self.platforms = [Platform(START_X, *block) for block in ToonBlitzGlobals.BlockListStart]
        self.walls, self.enemies, self.stompers, self.treasures, self.saves = [], [], [], [], []
        offset = START_X + 24
        for number, (kind, enemies, treasures, spawns, stompers) in enumerate(game.sectionsSelected):
            attributes = ToonBlitzGlobals.SectionTypes[kind]
            self.__addBlocks(offset, attributes[2])
            for index, enemy in enumerate(enemies):
                self.enemies.append(Enemy(number, index, offset, attributes[3][enemy][1]))
            for index, (treasure, _) in enumerate(treasures):
                x, _, z = attributes[4][treasure][0]
                self.treasures.append((number, index, x + offset, z))
            for spawn in spawns:
                places = attributes[5][spawn]
                self.saves.append(((places[0][0] + offset, places[0][2]), (places[-1][0] + offset, places[-1][2])))
            for stomper in stompers:
                _, (x, _, z), seconds = attributes[6][stomper]
                self.stompers.append((x + offset, z, seconds))
                self.platforms.append(Platform(offset, ToonBlitzGlobals.BLOCK_H12, [(x - 6, 0, z + 5.55 - TOP)]))
            offset += attributes[1]
        self.__addBlocks(offset, ToonBlitzGlobals.BlockListEnd)
        self.end = offset + VICTORY_X

    def __addBlocks(self, offset, blocks):
        for kind, places in blocks:
            if kind in LENGTHS:
                self.platforms.append(Platform(offset, kind, places))
            else:
                x, _, z = places[0]
                self.walls.append((x + offset - 0.8, x + offset + 0.8, z - 12, z))

    def isAlive(self, enemy):
        return self.game.enemyHealthTable[enemy.section][enemy.number] > 0

    def update(self, time):
        for enemy in self.enemies:
            if enemy.died is None and not self.isAlive(enemy):
                enemy.died = time, enemy.pos(time)

    def left(self):
        """The treasures that nobody has yet: section, number, x and z."""
        taken, time = self.game.treasureTakenTable, self.game.getCurrentGameTime()
        there = [treasure for treasure in self.treasures if not taken[treasure[0]][treasure[1]]]
        for enemy in self.enemies:
            if enemy.died and time > enemy.died[0] + 2.4:
                number = len(self.game.sectionsSelected[enemy.section][2]) + enemy.number
                if not taken[enemy.section][number]:
                    there.append((enemy.section, number, enemy.died[1][0], enemy.died[1][1] + 1.5))
        return there

    def hits(self, x, z, time, enemies):
        for enemy in enemies:
            if enemy.left - COG_WIDE < x < enemy.right + COG_WIDE:
                enemyX, enemyZ = enemy.pos(time)
                if abs(enemyX - x) < COG_WIDE and abs(enemyZ - z) < COG_HIGH:
                    return enemy
        return None

    def squashes(self, x, z, time, before):
        for stomperX, stomperZ, seconds in self.stompers:
            if abs(stomperX - x) < STOMPER_WIDE and stomperZ - 9 < z < stomperZ \
                    and (time / seconds - STOMPER_FALLS) // 1 != (before / seconds - STOMPER_FALLS) // 1:
                return True
        return False

    def nearby(self, x, reach=30):
        return [platform for platform in self.platforms if platform.left - reach < x < platform.right + reach]


class Body:
    """A Toon that runs, jumps and falls."""

    __slots__ = ('x', 'z', 'time', 'on', 'speed')

    def __init__(self, x, z, time, on=None, speed=0.0):
        self.x, self.z, self.time, self.on, self.speed = x, z, time, on, speed

    def copy(self):
        return Body(self.x, self.z, self.time, self.on, self.speed)

    def step(self, direction, platforms, walls):
        time, self.time = self.time, self.time + STEP
        x = self.x + direction * SPEED * STEP
        if self.on is not None and self.on.moves:
            x += self.on.pos(self.time)[0] - self.on.pos(time)[0]
        for left, right, bottom, top in walls:
            if left < x < right and bottom - 2 < self.z < top:
                x = self.x
        self.x = x
        if self.on is not None:
            left, top = self.on.pos(self.time)
            if left - EDGE < x < left + self.on.length + EDGE:
                self.z = top
                return
            for platform in platforms:
                left, top = platform.pos(self.time)
                if abs(top - self.z) < 0.6 and left - EDGE < x < left + platform.length + EDGE:
                    self.on, self.z = platform, top
                    return
            self.on, self.speed = None, 0.0
        z = self.z + self.speed * STEP - GRAVITY * STEP * STEP / 2
        self.speed -= GRAVITY * STEP
        best = None
        for platform in platforms:
            left, top = platform.pos(self.time)
            if not left - EDGE < x < left + platform.length + EDGE:
                continue
            if self.speed > 0:
                if self.z + HEAD < platform.pos(time)[1] <= z + HEAD:
                    # Bumped its head.
                    self.speed, z = 0.0, self.z
            elif z <= top and self.z >= platform.pos(time)[1] - PULLED_UP and (best is None or top > best[1]):
                best = platform, top
        if best:
            self.on, self.z = best
            self.speed = 0.0
        else:
            self.z = z


def move(world, body, what, platforms, enemies, careful=True):
    """Tries one of the MOVES. Returns the body after it and the steps on the way, or None if that ends badly."""
    direction, jumps, holds = what
    body, steps = body.copy(), []
    if jumps:
        body.on, body.speed = None, JUMP_FORCE
    for count in range(80):
        before = body.time
        body.step(direction if count < holds else 0, platforms, world.walls)
        steps.append((body.x, body.z, body.on is None, direction if count < holds else 0))
        if body.z < BOTTOM or careful and (world.hits(body.x, body.z, body.time, enemies)
                                           or world.squashes(body.x, body.z, body.time, before)):
            return None
        if body.on is not None and (jumps or count + 1 >= WALK_STEPS):
            return body, steps
    return None


def plan(world, body, seen, goal=None, tries=TRIES):
    """Looks for the quickest way to the right, or past a treasure. Returns the steps, or None."""
    target = min(body.x + LOOK_AHEAD, world.end)
    platforms = {}
    done, count = {}, 0

    def left(x):
        return max(0, abs(goal[0] - x) - 2) / SPEED if goal else max(0, target - x) / SPEED

    line = [(left(body.x), 0, body, None, None)]
    best = None
    while line and count < tries:
        _, _, body, came, steps = heapq.heappop(line)
        node = body, came, steps
        if not goal and body.x >= target or goal and steps and any(
                math.dist((x, z + 2), goal) < TREASURE_REACH - 0.4 for x, z, _, _ in steps):
            best = node
            break
        place = round(body.x / 40)
        if place not in platforms:
            platforms[place] = world.nearby(place * 40, 45)
        near = platforms[place]
        if best is None or not goal and body.x > best[0].x:
            best = node
        for what in MOVES:
            result = move(world, body, what, near, seen)
            if result is None:
                continue
            new, newSteps = result
            key = id(new.on), round(new.x - new.on.pos(new.time)[0]), round(new.time * 4)
            if key in done:
                continue
            done[key] = True
            count += 1
            heapq.heappush(line, (new.time + 1.15 * left(new.x) + (0.02 if what[1] else 0), count, new, node, newSteps))
            if count % TRIES_AT_ONCE == 0:
                yield None
    if best is None or goal and best[2] is None:
        return None
    if goal and not any(math.dist((x, z + 2), goal) < TREASURE_REACH for x, z, _, _ in best[2] or ()):
        return None
    parts = []
    while best[1] is not None:
        parts.insert(0, best[2])
        best = best[1]
    if not goal:
        # The end of the way may look different from close up.
        start, short = best[0].x, []
        for part in parts:
            short.append(part)
            if part[-1][0] > start + GO_AHEAD:
                break
        parts = short
    return [step for part in parts for step in part]


class Runner:
    """One bot in the game."""

    def __init__(self, me, world):
        self.me, self.world, self.toon = me, world, me.toon
        x, _, z = ToonBlitzGlobals.ToonStartingPosition
        self.x, self.z = x + me.number(), z - 0.81
        self.back = self.x, self.z + SAVED_ABOVE
        self.inAir, self.direction = False, 1
        self.safeUntil = self.nextShot = 0
        self.shots = []
        self.blind = set()  # The Cogs it does not see coming.
        self.looked = set()

    def time(self):
        return self.me.time()

    def tell(self, what):
        stamp = globalClockDelta.getRealNetworkTime()
        self.me.do(what, self.me.id, stamp)
        self.me.game.sendUpdate(what, [self.me.id, stamp])

    def show(self, x, z, inAir, direction):
        self.x, self.z = x, z
        if direction:
            self.direction = direction
        if inAir != self.inAir:
            self.inAir = inAir
            self.toon.b_setAnimState('jumpAirborne' if inAir else 'Happy', 1)
        self.me.at(x, 0, z, -90 * self.direction)

    def look(self, before):
        """What happens at the place where it is now. Returns 'hit', 'squashed' or None."""
        world, time = self.world, self.time()
        world.update(time)
        for section, number, x, z in world.left():
            if math.dist((x, z), (self.x, self.z + 2)) < TREASURE_REACH:
                self.me.do('claimTreasure', section, number)
        for save, load in world.saves:
            if abs(save[0] - self.x) < 3 and abs(save[1] - SAVED_ABOVE - self.z) < 4:
                self.back = load
        alive = [enemy for enemy in world.enemies if world.isAlive(enemy)]
        for shot in self.shots[:]:
            if now() >= shot[0]:
                self.shots.remove(shot)
                if world.isAlive(shot[1]):
                    self.me.do('claimEnemyShot', shot[1].section, shot[1].number)
        if now() >= self.nextShot:
            for enemy in alive:
                x, z = enemy.pos(time)
                ahead = (x - self.x) * self.direction
                if 1 < ahead < SHOT_REACH and abs(z - self.z - 1) < 2.4:
                    self.me.game.sendUpdate('showShootGun', [self.me.id, globalClockDelta.getRealNetworkTime()])
                    self.shots.append((now() + SHOT_SECONDS, enemy))
                    self.nextShot = now() + random.uniform(0.6, 0.9) + 0.9 * (1 - self.me.skill)
                    break
        if now() < self.safeUntil:
            return None
        if world.hits(self.x, self.z, time, alive):
            return 'hit'
        if world.squashes(self.x, self.z, time, before):
            return 'squashed'
        return None

    def seen(self):
        """The Cogs that it reckons with."""
        for enemy in self.world.enemies:
            if enemy not in self.looked and abs(enemy.left - self.x) < 60:
                self.looked.add(enemy)
                if self.me.fails(0.35):
                    self.blind.add(enemy)
        return [enemy for enemy in self.world.enemies if self.world.isAlive(enemy) and enemy not in self.blind]

    def ground(self):
        """What it stands on."""
        body = Body(self.x, self.z, self.time())
        for platform in self.world.nearby(self.x):
            left, top = platform.pos(body.time)
            if left - EDGE - 0.3 < self.x < left + platform.length + EDGE + 0.3 and abs(top - self.z) < 1.5:
                body.on, body.z = platform, top
                return body
        return body


def twoD(me):
    game = me.game
    while me.state() != 'play':
        yield
    if not hasattr(game, 'botWorld'):
        game.botWorld = World(game)
    world = game.botWorld
    toon = Runner(me, world)
    toon.show(toon.x, toon.z, False, 1)
    lasts = ToonBlitzGlobals.GameDuration[game.getSafezoneId()]
    playing = __play(me, toon, world)
    while me.state() == 'play' and me.time() < lasts:
        try:
            next(playing)
        except StopIteration:
            return
        yield
    playing.close()
    if me.state() == 'play':
        me.do('reportDone')


def __play(me, toon, world):
    yield from __stand(toon, random.uniform(0.3, 1.5))
    tried, tripped = set(), None
    while True:
        body = toon.ground()
        if toon.x >= world.end - 0.5 and body.on is not None:
            toon.tell('toonVictory')
            return
        if body.on is None:
            tripped = yield from __fall(toon, world)
        else:
            body.time += 0.25
            way = None
            treasures = [treasure for treasure in world.left() if treasure[:2] not in tried
                         and abs(treasure[2] - toon.x) < 18 and abs(treasure[3] - toon.z) < 14]
            if treasures and random.random() < 0.35 + 0.5 * me.skill:
                treasure = min(treasures, key=lambda treasure: math.dist(treasure[2:], (toon.x, toon.z)))
                tried.add(treasure[:2])
                way = yield from __think(toon, plan(world, body, toon.seen(), treasure[2:], TRIES // 4))
            if not way:
                body = toon.ground()
                if body.on is None:
                    continue
                body.time += 0.25
                way = yield from __think(toon, plan(world, body, toon.seen()))
            if way:
                tripped = yield from __follow(toon, world, way, body.time)
            else:
                # No way without being hit. Waits, or takes the risk after a while.
                tripped = yield from __stand(toon, random.uniform(0.2, 0.8))
                if random.random() < 0.3:
                    toon.blind.update(world.enemies)
        if tripped:
            yield from __trip(me, toon, tripped)
            tripped = None
        elif random.random() < 0.7 * (1.1 - me.skill) and toon.ground().on is not None:
            tripped = yield from __stand(toon, random.uniform(0.2, 0.6) + 1.2 * random.random() * (1 - me.skill))
            if tripped:
                yield from __trip(me, toon, tripped)
                tripped = None


def __think(toon, thinking):
    """Stands and thinks. The world goes on meanwhile."""
    while True:
        try:
            next(thinking)
        except StopIteration as result:
            return result.value
        before = toon.time()
        yield
        body = toon.ground()
        toon.show(toon.x, body.z, False, 0)
        if toon.look(before):
            return None


def __stand(toon, seconds):
    end, on = now() + seconds, toon.ground().on
    at = toon.x - on.pos(toon.time())[0] if on else 0
    while now() < end:
        before = toon.time()
        yield
        if on:
            left, top = on.pos(toon.time())
            toon.show(left + at, top, False, 0)
        happened = toon.look(before)
        if happened:
            return happened


def __follow(toon, world, way, start):
    slips = random.randrange(len(way)) if toon.me.fails(0.12) else None
    while True:
        before = toon.time()
        yield
        at = (toon.time() - start) / STEP
        if at < 0:
            on = toon.ground()
            toon.show(toon.x, on.z, False, 0)
        else:
            if at >= len(way) - 1:
                toon.show(*way[-1])
                return toon.look(before)
            first, second, part = way[int(at)], way[int(at) + 1], at % 1
            toon.show(first[0] + (second[0] - first[0]) * part, first[1] + (second[1] - first[1]) * part, first[2],
                      second[3])
            if slips is not None and at > slips and first[2]:
                # Let go of the key too soon.
                return (yield from __fall(toon, world))
        happened = toon.look(before)
        if happened:
            return happened


def __fall(toon, world, direction=0):
    body = Body(toon.x, toon.z, toon.time())
    platforms = world.nearby(toon.x, 40)
    while True:
        before = toon.time()
        yield
        while body.time + STEP <= toon.time():
            body.step(direction, platforms, world.walls)
        toon.show(body.x, body.z, body.on is None, direction)
        if body.z < BOTTOM:
            return 'fell'
        if body.on is not None:
            return None
        happened = toon.look(before)
        if happened:
            return happened


def __trip(me, toon, what):
    if what == 'fell':
        toon.tell('toonFellDown')
        yield from wait(1.2)
    elif what == 'hit':
        toon.tell('toonHitByEnemy')
        toon.blind.clear()  # Now it watches out.
        toon.safeUntil = now() + 5.5
        start, x = now(), toon.x
        while now() < start + 0.75:
            toon.me.at(x - 9 * toon.direction * (now() - start) / 0.75, 0, toon.z, -90 * toon.direction)
            yield
        toon.x = x - 9 * toon.direction
        yield from wait(3.3)
        if toon.ground().on is None:
            if (yield from __fall(toon, toon.world)) == 'fell':
                toon.tell('toonFellDown')
                yield from wait(1.2)
            else:
                return
        else:
            return
    else:
        toon.tell('toonSquished')
        toon.safeUntil = now() + 4.5
        yield from wait(2.6)
        return
    toon.inAir = True
    x, z = toon.back
    toon.show(x + random.uniform(-0.5, 0.5), z - SAVED_ABOVE, False, 1)
    toon.safeUntil = now() + 1.5
    me.nextSend = 0
    yield from wait(random.uniform(0.3, 1))
