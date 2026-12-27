"""More trolley games for the bot Toons, see BotGamesAI: the maze, the treasure dive, the slingshot, the vines, the Cog
thieves, the photos and the map of the trolley holidays. BotTwoDGameAI has the one with the platforms.
"""
import math
import random
from collections import deque

from direct.distributed.ClockDelta import globalClockDelta
from direct.showbase.RandomNumGen import RandomNumGen

from toontown.minigame import (CogThiefGameGlobals, MazeData, MazeGameGlobals, TargetGameGlobals, TravelGameGlobals,
                               VineGameGlobals)
from toontown.toon.BotTimeAI import now, wait


def shared(game, name, make):
    """Something about a game that all its bots use together."""
    if not hasattr(game, name):
        setattr(game, name, make())
    return getattr(game, name)


def longStamp():
    return globalClockDelta.localToNetworkTime(globalClock.getFrameTime(), bits=32)


def easeInOut(t):
    return t * t * (3 - 2 * t)


# ---- the maze

MAZE_SPEED = 8.0
TOUCHED_BY_COG = 2.9
MAZE_FLIGHT = 3.13
MAZE_LOOKS = 500  # Spots at most that it thinks about at once.
STEPS = ((0, 1), (0, -1), (-1, 0), (1, 0))
OPPOSITE = (1, 0, 3, 2)


class MazeCog:

    def __init__(self, number, maze, dice, period, difficulty):
        self.dice, self.period, self.difficulty, self.maze = RandomNumGen(dice), int(period), difficulty, maze
        x, y = (int(part * size) for part, size in zip(MazeGameGlobals.SUIT_START_POSITIONS[number], maze.size))
        count = limit = toggle = direction = 0
        while not maze.isOpen(x, y):
            stepX, stepY = ((-1, 0), (0, -1), (1, 0), (0, 1))[direction]
            x, y = x + stepX, y + stepY
            count += 1
            if count > limit:
                count, direction, toggle = 0, (direction + 1) % 4, toggle + 1
                if not toggle & 1:
                    limit += 1
        self.at = self.to = (x, y)
        self.direction = 1
        self.taken = [self.to]
        self.nextTic = int(number * MazeGameGlobals.SUIT_TIC_FREQ / 20)
        self.movedAt = None

    def think(self, tic, others):
        self.at = self.to
        self.direction = self.__choose(others)
        self.to = self.__spot(self.direction)
        self.taken = [self.at, self.to]
        self.movedAt = tic
        self.nextTic += self.period

    def __spot(self, direction):
        return self.at[0] + STEPS[direction][0], self.at[1] + STEPS[direction][1]

    def __choose(self, others):
        free = lambda direction: self.maze.isOpen(*self.__spot(direction)) and self.__spot(direction) not in others
        if not self.dice.randrange(MazeGameGlobals.WALK_SAME_DIRECTION_PROB) and free(self.direction):
            return self.direction
        back = OPPOSITE[self.direction]
        if self.difficulty >= 0.5 and not self.dice.randrange(MazeGameGlobals.WALK_TURN_AROUND_PROB) and free(back):
            return back
        choices = [direction for direction in range(4) if direction != back]
        while choices:
            direction = self.dice.choice(choices)
            if free(direction):
                return direction
            choices.remove(direction)
        return back

    def pos(self, seconds):
        """Where it is at this time of the game, if it goes on to the spot it walks to and waits there."""
        if self.movedAt is None:
            part = 0
        else:
            part = max(0, min(1, (seconds * MazeGameGlobals.SUIT_TIC_FREQ - self.movedAt) / self.period))
        x, y = self.maze.pos(self.at)
        toX, toY = self.maze.pos(self.to)
        return x + (toX - x) * part, y + (toY - y) * part


class Maze:
    """The walls, and the Cogs, which walk exactly as in the players' games."""

    def __init__(self, game):
        data = MazeData.mazeData[MazeGameGlobals.getMazeName(game.doId, game.numPlayers, MazeData.mazeNames)]
        self.size = data['width'], data['height']
        self.origin = data['originX'], data['originY']
        self.walls = data['collisionTable']
        self.treasures = [spot[:2] for spot in data['treasurePosList']]
        self.starts = [[(0, 3), 0], [(0, -3), 180], [(3, 0), 270], [(-3, 0), 90]]
        dice = RandomNumGen(game.doId)
        dice.shuffle(self.starts)
        self.toonDice = [RandomNumGen(dice) for _ in range(game.numPlayers)]
        zone, count = game.getSafezoneId(), 4 * game.numPlayers
        slower = MazeGameGlobals.SLOWER_SUIT_PERIODS_CURVE if game.getDifficulty() < 0.5 \
            else MazeGameGlobals.SLOWER_SUIT_PERIODS
        periods = slower[zone][count] + MazeGameGlobals.FASTER_SUIT_PERIODS_CURVE[zone][count]
        dice.shuffle(periods)
        self.cogs = [MazeCog(i, self, dice, periods[i], game.getDifficulty()) for i in range(count)]
        self.goals = {}

    def isOpen(self, x, y):
        width, height = self.size
        return 0 < x < width and 0 < y < height and not (self.walls[y][x] or self.walls[y - 1][x]
                                                         or self.walls[y][x - 1] or self.walls[y - 1][x - 1])

    def pos(self, spot):
        return (spot[0] - self.origin[0]) * MazeData.CELL_WIDTH, (spot[1] - self.origin[1]) * MazeData.CELL_WIDTH

    def spot(self, x, y):
        return round(x / MazeData.CELL_WIDTH + self.origin[0]), round(y / MazeData.CELL_WIDTH + self.origin[1])

    def update(self, seconds):
        until = int(seconds * MazeGameGlobals.SUIT_TIC_FREQ)
        while True:
            tic = min(cog.nextTic for cog in self.cogs)
            if tic > until:
                return
            moving = [cog for cog in self.cogs if cog.nextTic == tic]
            for cog in moving[1:]:
                cog.taken = [cog.to]
            for cog in moving:
                cog.think(tic, [spot for other in self.cogs if other is not cog for spot in other.taken])


def maze(me):
    game = me.game
    while me.state() != 'play':
        yield
    field = shared(game, 'botMaze', lambda: Maze(game))
    (x, y), heading = field.starts[me.number()] if game.numPlayers > 1 else ((0, 0), 180)
    me.place(x, y, 0, heading)
    yield from wait(random.uniform(0.2, 1))
    path, sees, rests = [], 3 + 5 * me.skill, now() + random.uniform(3, 12)
    while me.state() == 'play':
        yield
        if me.state() != 'play':
            return
        seconds = me.time()
        field.update(seconds)
        x, y = me.toon.getX(), me.toon.getY()
        if any(math.hypot(cogX - x, cogY - y) < TOUCHED_BY_COG for cogX, cogY in (cog.pos(seconds) for cog in field.cogs)):
            yield from __mazeFlight(me, field)
            path = []
            continue
        for number, (treasureX, treasureY) in enumerate(field.treasures):
            if not game.takenTable[number] and abs(treasureX - x) < 1.6 and abs(treasureY - y) < 1.6:
                me.do('claimTreasure', number)
                if me.state() != 'play':
                    return
        if now() > rests:
            # Somebody who plays badly stops and looks where to go.
            rests = now() + random.uniform(4, 15) * (0.4 + me.skill)
            if me.fails(0.9):
                yield from wait(random.uniform(0.3, 1.2))
                me.stand()
        if not path:
            path = __mazePath(me, field, seconds, sees)
        if path and me.walk(*field.pos(path[0]), MAZE_SPEED):
            path.pop(0)
            # Looks again at every spot, because the Cogs walk on, but keeps to its way if that is still good.
            if any(math.dist(field.pos(spot), cog.pos(seconds)) < 4.5 for spot in path[:3] for cog in field.cogs):
                path = []
        elif not path:
            me.stand()


def __mazePath(me, field, seconds, sees):
    """The way to the nearest treasure on which no Cog is in the way."""
    start = field.spot(me.toon.getX(), me.toon.getY())
    left = {field.spot(*spot) for spot, taken in zip(field.treasures, me.game.takenTable) if not taken}
    x, y = field.pos(start)
    near = [cog for cog in field.cogs if math.dist(cog.pos(seconds), (x, y)) < 2 * sees + 6]
    step = MazeData.CELL_WIDTH / MAZE_SPEED
    cameFrom, line, best = {start: None}, deque([(start, 0)]), None
    order = [(stepX, stepY) for stepX, stepY in STEPS]
    random.shuffle(order)
    while line and len(cameFrom) < MAZE_LOOKS:
        spot, steps = line.popleft()
        if steps and spot in left:
            best = spot
            break
        for stepX, stepY in order:
            new = spot[0] + stepX, spot[1] + stepY
            if new in cameFrom or not field.isOpen(*new):
                continue
            if steps < sees:
                pos, when = field.pos(new), seconds + (steps + 1) * step
                if any(math.dist(cog.pos(when), pos) < 3.6 or math.dist(field.pos(cog.to), pos) < 3 for cog in near):
                    continue
            cameFrom[new] = spot
            line.append((new, steps + 1))
    if best is None:
        # Nothing to get, or Cogs everywhere: away from them.
        best = max(cameFrom, key=lambda spot: min((math.dist(cog.pos(seconds), field.pos(spot)) for cog in near), default=0)
                   - 0.3 * math.dist(field.pos(spot), (x, y)))
    path = []
    while best is not None and best != start:
        path.insert(0, best)
        best = cameFrom[best]
    return path[:12]


def __mazeFlight(me, field):
    """A Cog threw the Toon through the air. The players' games know where it lands from the same dice."""
    dice = field.toonDice[me.number()]
    while True:
        spot = dice.randint(2, field.size[0] - 1), dice.randint(2, field.size[1] - 1)
        if field.isOpen(*spot):
            break
    for dots in ((1, 8), (0, 2), (1, 3), (0, 2)):
        dice.randrange(*dots)
    me.game.sendUpdate('hitBySuit', [me.id, globalClockDelta.getRealNetworkTime()])
    yield from wait(MAZE_FLIGHT)
    x, y = field.pos(spot)
    me.place(x, y, 0, me.heading)


# ---- the treasure dive

SWIM_SPEED, DRIFT = 8.0, 0.8
SWIM_TURN = 80.0
FROZEN = 3.1
FISH = {0: (8, 1.2, 0), 1: (12, 1.0, 0), 2: (20, 3.0, 6), 3: (10, 0.8, 0), 4: (20, 1.7, 0), 5: (5, 1.4, 0)}
SLOW_FISH = (2, 4)
SPAWN_HEIGHTS = (25, 16, 6, -4, -15, -23)
FISH_START, FISH_WAY, FISH_LAG = 30, 50, 1.25


def fishPos(game, fish, when):
    """Where a fish is, or None when it is gone. The same sums as in the players' games."""
    seconds = when - fish['time']
    size = FISH[fish['kind']]
    lasts = size[0] * FISH_LAG * (1 if fish['kind'] in SLOW_FISH else game.getSpeedMult())
    if fish['gone'] or not 0 <= seconds <= lasts:
        return None
    side = 1 if fish['spawner'] % 2 == 0 else -1
    part = seconds / lasts
    height = SPAWN_HEIGHTS[fish['spawner']]
    if fish['kind'] == 1:
        turn = seconds / (5 * game.getSpeedMult() * FISH_LAG) % 1
        height += math.sin(easeInOut(turn) * 2 * math.pi + fish['offset'] * 3) * 3
    elif fish['kind'] not in SLOW_FISH:
        height += (fish['offset'] - 4) / 2 * part
    return side * (FISH_WAY * part - FISH_START), height + size[2], size[1] + (1.2 if fish['kind'] == 3 else 0)


def diving(me):
    game = me.game
    while me.state() != 'swimming':
        yield
    me.roll = 0
    me.place(-10 + me.number() * 5, -1, 36, 180)
    goals = shared(game, 'botGoals', dict)
    yield from wait(random.uniform(0.2, 1.5))
    passedFish, last, middle = set(), now(), random.uniform(-3, 3)
    thinks, detour = 0, None
    while me.state() == 'swimming':
        yield
        if me.state() != 'swimming':
            return
        passed, last = min(now() - last, 0.25), now()
        x, z = me.toon.getX(), me.toon.getZ()
        chest = next((chest for chest in game.chests if chest['holder'] == me.id), None)
        if chest:
            goal = middle, 34
            if z > 31.3 and abs(x) < 5:
                me.do('treasureRecovered')
                goals.pop(me.id, None)
                middle = random.uniform(-3, 3)
                continue
        else:
            chest = game.chests[goals[me.id]] if me.id in goals else None
            if chest is None or chest['holder'] or game.chestPos(chest)[1] > z + 8:
                wanted = [i for botId, i in goals.items() if botId != me.id]
                free = [chest for chest in game.chests if not chest['holder']]
                if not free:
                    goals.pop(me.id, None)
                    __swim(me, (x + me.off(4), min(20, z)), passed, 0.3)
                    continue
                chest = min(free, key=lambda chest: abs(game.chestPos(chest)[0] - x) + 40 * (chest['number'] in wanted)
                            + abs(me.off(6)))
                goals[me.id] = chest['number']
            goal = game.chestPos(chest)
            if math.hypot(goal[0] - x, goal[1] - z) < 2 and now() > chest['freeAt']:
                me.do('pickupTreasure', chest['number'])
                yield from wait(random.uniform(0, 0.5 - 0.4 * me.skill))
                continue
        hit, near = None, []
        for fish in game.fish:
            pos = fishPos(game, fish, now())
            if pos is None or fish['id'] in passedFish:
                continue
            far = math.hypot(pos[0] - x, pos[1] - z)
            if far < pos[2] + 1.1:
                hit = fish
                break
            if far < pos[2] + 16 and fish['noticed'].setdefault(me.id, not me.fails(0.5)):
                near.append(fish)
        crab = next((number for number in game.crabs if math.dist(game.crabPos(number), (x, z)) < 2.2), None)
        if hit or crab is not None:
            status = 'treasure' if any(chest['holder'] == me.id for chest in game.chests) else 'normal'
            if hit:
                passedFish.add(hit['id'])
                me.do('handleFishCollision', me.id, hit['number'], hit['spawner'], status)
            else:
                me.do('handleCrabCollision', me.id, status)
            yield from wait(FROZEN)
            last = now()
            continue
        if near and now() > thinks:
            thinks = now() + 0.2 + 0.2 * (1 - me.skill)
            detour = __around(me, goal, near)
        elif not near:
            detour = None
        __swim(me, detour or goal, passed)


def __around(me, goal, fishes):
    """Looks ahead, as players do, and finds a way around the fish. Returns None if there is nothing in the way."""
    x, z = me.toon.getX(), me.toon.getZ()
    carries = any(chest['holder'] == me.id for chest in me.game.chests)
    ways = [None] + [(x + 9 * math.sin(i * math.pi / 5), z + 9 * math.cos(i * math.pi / 5)) for i in range(10)]
    best = None
    for way in ways:
        spot, bad = (x, z, me.roll), 0
        for i in range(1, 11):
            spot = __swum(*spot, way or goal, 0.18, 1.0, carries)
            for fish in fishes:
                pos = fishPos(me.game, fish, now() + i * 0.18)
                if pos:
                    room = math.hypot(pos[0] - spot[0], pos[1] - spot[1]) - pos[2] - 1.1
                    if room < 1.6:
                        bad += (1.6 - room) * (12 if room < 0.4 else 4) * (1.6 - i * 0.1)
        bad += math.hypot(goal[0] - spot[0], goal[1] - spot[1])
        if best is None or bad < best[0]:
            best = bad, way
    return best[1]


def __swum(x, z, roll, goal, passed, speed, carries):
    """Where somebody is after a moment, who turns towards a place and swims where the head points."""
    wanted = math.degrees(math.atan2(-(goal[0] - x), -(goal[1] - z)))
    error = (wanted - roll + 180) % 360 - 180
    roll += max(-SWIM_TURN * passed, min(SWIM_TURN * passed, error))
    speed *= SWIM_SPEED if abs(error) < 90 else SWIM_SPEED / 3
    angle = math.radians(roll)
    return max(-20, min(20, x - math.sin(angle) * speed * passed)), \
        max(-38, min(36, z + (-math.cos(angle) * speed + (-DRIFT if carries else DRIFT)) * passed)), roll


def __swim(me, goal, passed, speed=1.0):
    """Swims as with the arrow keys, with some drift."""
    carries = any(chest['holder'] == me.id for chest in me.game.chests)
    x, z, me.roll = __swum(me.toon.getX(), me.toon.getZ(), me.roll, goal, passed, speed, carries)
    me.at(x, -2, z, 180, 180, me.roll)


# ---- the slingshot

BAND_PULL = 0.12
LEAST_POWER, MOST_POWER = 40, 120
STEER = 15.0
FIELD_SIDE = TargetGameGlobals.MAX_FIELD_SPAN
FIELD_END = 3 * TargetGameGlobals.ENVIRON_LENGTH


class Flight:
    """A Toon in the air: first it flies, then it hangs on the umbrella, then it bounces and rolls."""

    def __init__(self, x, power, sideways):
        self.x, self.y, self.z = x - sideways, -power * BAND_PULL, 1.0
        self.ahead, self.side, self.up = power, -sideways * 7, power * 0.5
        self.state = 'fly'
        self.driftX = self.driftY = 0

    def open(self):
        self.state = 'fall'
        self.ahead *= 0.5

    def step(self, dt, left=0, ahead=0):
        lift, gravity = 0, 12.5
        if self.state == 'fall':
            self.ahead -= self.ahead * 0.11 * dt
            self.side -= self.side * 0.11 * dt
            if self.z > 350:
                self.ahead -= (self.z - 350) * dt * 0.05
            self.driftX = max(-STEER, min(STEER, self.driftX + left * STEER * dt))
            self.driftY = max(-STEER, min(STEER, self.driftY + ahead * STEER * dt))
            lift, gravity = max(0, (self.ahead - 30) / 30), 4
        else:
            self.ahead -= self.ahead * 0.1 * dt
            self.side -= self.side * 0.1 * dt
        self.y = min(FIELD_END, self.y + dt * self.ahead)
        if self.state in ('fall', 'bounce'):
            self.y = max(15, self.y) + self.driftY * dt
            self.x += self.driftX * dt
        if self.state in ('fly', 'fall'):
            self.x += dt * self.side
        self.x = max(-FIELD_SIDE, min(FIELD_SIDE, self.x))
        self.up += (lift - gravity) * dt
        self.z += self.up * dt
        if self.z < 0.1:
            self.z = 0.1
            self.state = 'bounce'
            self.ahead *= 0.5
            self.driftX *= 0.5
            self.driftY *= 0.5
            self.up = -(self.up * 0.5 - math.copysign(1, self.up))
            if abs(self.up) < 1:
                self.state = 'done'

    def lands(self, opensAt=None):
        """Where this ends if nobody steers."""
        flight = Flight.__new__(Flight)
        flight.__dict__.update(self.__dict__)
        seconds = 0
        while flight.state != 'done' and seconds < 60:
            if flight.state == 'fly' and opensAt is not None and seconds >= opensAt:
                flight.open()
            flight.step(0.1)
            seconds += 0.1
        return flight.x, flight.y


def slingshot(me):
    game = me.game
    while me.state() != 'fly':
        yield
    placeX = me.number() * 14 - 14 * (game.numPlayers - 1) / 2 + 10
    while me.state() is not None and me.stage() == 'frameworkGame':
        turn = game.round
        yield from __shot(me, placeX, turn == 2)
        me.do('setPlayerDone')
        while me.stage() == 'frameworkGame' and (game.round == turn or me.state() != 'fly'):
            yield


def __shot(me, placeX, first):
    toon, game = me.toon, me.game
    toon.b_setAnimState('SitStart', 1)
    me.place(placeX, 0, 1)
    yield from wait(random.uniform(1, 3) if first else random.uniform(2.5, 3.5))
    target, power, sideways, opensAt = yield from __aim(me, placeX)
    began, pulls = now(), random.uniform(2.5, 6)
    while now() < began + pulls:
        part = min(1, (now() - began) / pulls)
        pull = power * min(1, part * 1.15) + 2 * math.sin(now() * 9)
        me.at(placeX - sideways * min(1, part * 1.5), -pull * BAND_PULL, 1)
        yield
    flight = Flight(placeX, power, sideways)
    toon.b_setAnimState('swim', 1)
    last, start, blind = now(), now(), me.off(10)
    while flight.state != 'done':
        yield
        passed, last = min(now() - last, 0.25), now()
        if flight.state == 'fly' and now() - start >= opensAt:
            flight.open()
            toon.b_setAnimState('jumpAirborne', 1)
        left = ahead = 0
        if flight.state == 'fall' and me.skill > 0.25:
            # Steers so that it comes down on the target.
            endX, endY = flight.lands()
            tooFar = endX - target[0] - blind, endY - target[1] - 0.6 * blind
            left, ahead = (0 if abs(far) < 3 else math.copysign(1, -far) for far in tooFar)
        wasDown = flight.state == 'bounce'
        while passed > 0:
            flight.step(min(passed, 0.034), left, ahead)
            passed -= 0.034
        if flight.state in ('bounce', 'done') and not wasDown:
            toon.b_setAnimState('neutral', 1)
        me.at(flight.x, flight.y, flight.z)
    before = game.scoreDict[me.id]
    me.do('setScore', flight.x, flight.y)
    hit = any(math.dist(target[:2], (flight.x, flight.y)) < game.targetSize[target[2]] for target in game.targetsPlaced)
    yield from wait(0.7)
    toon.b_setAnimState('victory' if hit or game.scoreDict[me.id] > before else 'Sad', 1)
    yield from wait(4.3)


def __aim(me, placeX):
    """Which target, how hard, how far to the side, and when to open the umbrella."""
    game, best = me.game, None
    most = 60 + 60 * min(1, me.skill + 0.3)
    choices = random.sample(game.targetsPlaced, min(len(game.targetsPlaced), 4 + round(8 * me.skill)))
    for power in range(LEAST_POWER, int(most), 10):
        for share in (0.6, 0.75, 0.9):
            opensAt = share * power / 12.5
            ahead = Flight(placeX, power, 0).lands(opensAt)[1]
            side = placeX - Flight(placeX, power, 1).lands(opensAt)[0]
            for target in choices:
                sideways = max(-TargetGameGlobals.MAX_LAT, min(TargetGameGlobals.MAX_LAT, (placeX - target[0]) / side))
                miss = math.hypot(ahead - target[1], placeX - sideways * side - target[0])
                worth = game.targetValue[target[2]] * max(0, 1 - miss / 80)
                if best is None or worth > best[0]:
                    best = worth, target, power, sideways, opensAt
            yield
    _, target, power, sideways, opensAt = best
    return (target, max(LEAST_POWER, min(MOST_POWER, power + me.off(12))),
            max(-TargetGameGlobals.MAX_LAT, min(TargetGameGlobals.MAX_LAT, sideways + me.off(0.8))),
            max(1, opensAt + me.off(0.8)))


# ---- the vines

JUMP_SPEED, VINE_GRAVITY, CLIMB = 64.0, 32.0, 0.25
GRAB = 1.9
VINE_STEP = 1 / 30
FALLING_SPIDER, FALLING_BAT = 2, 3
LAST_VINE = VineGameGlobals.NumVines - 1


class Vines:
    """The vines, spiders, bats and bananas, at the same places as in the players' games."""

    def __init__(self, game):
        self.vines = [vine for section in game.vineSections for vine in VineGameGlobals.CourseSections[section]]
        dice = RandomNumGen(game.doId)
        self.bats = []
        info = VineGameGlobals.BatInfo[game.getSafezoneId()]
        for bat in info:
            laps, seconds, first = [], bat[1], True
            while seconds < VineGameGlobals.GameDuration:
                height = dice.randrange(VineGameGlobals.BatMinHeight, VineGameGlobals.BatMaxHeight)
                part = 0.25 if first and len(bat) >= 3 else 1
                laps.append((seconds, bat[0] * part, 600 * part, height))
                seconds, first = seconds + bat[0] * part, False
            self.bats.append(laps)
        self.bananas = []
        for i in range(LAST_VINE):
            self.bananas.append((i * VineGameGlobals.VineXIncrement + 15, dice.randrange(10, 25)))
            dice.randrange(12, 18)

    def __links(self, number, seconds):
        length, most, period, _ = self.vines[number]
        turn = seconds % period / period * 2
        angle = most * (2 * easeInOut(turn) - 1) if turn < 1 else most * (1 - 2 * easeInOut(turn - 1))
        end, middle = math.radians(angle), math.radians(angle * 2 / 3)
        third = length * 2 / 3
        return ((0, 0), (0, -length / 3), (math.sin(middle) * third, -math.cos(middle) * third),
                (math.sin(end) * length, -math.cos(end) * length))

    def point(self, number, t, seconds):
        """The place on a vine, and which way a jump to the right goes from there."""
        a, b, c, d = self.__links(number, seconds)
        s = 1 - t
        x, z = (s * s * s * a[i] + 3 * s * s * t * b[i] + 3 * s * t * t * c[i] + t * t * t * d[i] for i in (0, 1))
        wayX, wayZ = (s * s * (b[i] - a[i]) + 2 * s * t * (c[i] - b[i]) + t * t * (d[i] - c[i]) for i in (0, 1))
        size = math.hypot(wayX, wayZ) or 1
        return (x + number * VineGameGlobals.VineXIncrement, z + VineGameGlobals.VineHeight), (-wayZ / size, wayX / size)

    def caught(self, number, x, z, seconds):
        """Which part of a vine a Toon at this place gets hold of, or None."""
        if abs(x - number * VineGameGlobals.VineXIncrement) > self.vines[number][0]:
            return None
        spots = [(math.dist(self.point(number, t / 12, seconds)[0], (x, z)), t / 12) for t in range(1, 13)]
        far, t = min(spots)
        return t if far < GRAB else None

    def danger(self, x, z, seconds, radius=2.9):
        for bat in self.bats:
            for start, lasts, fromX, height in bat:
                if start <= seconds < start + lasts:
                    batX = fromX - (fromX + VineGameGlobals.VineXIncrement) * (seconds - start) / lasts
                    if math.dist((batX, height), (x, z)) < radius:
                        return FALLING_BAT
        number = round(x / VineGameGlobals.VineXIncrement)
        for vine in (number - 1, number, number + 1):
            if 0 <= vine < len(self.vines) and self.vines[vine][3]:
                turn = seconds % self.vines[vine][3] / self.vines[vine][3] * 2
                t = easeInOut(turn) if turn < 1 else 1 - easeInOut(turn - 1)
                if math.dist(self.point(vine, t, seconds)[0], (x, z)) < radius:
                    return FALLING_SPIDER
        return None

    def jump(self, number, t, seconds):
        """Flies from a vine to the next. Returns where it gets hold of that, and after how long, or None."""
        (x, z), (wayX, wayZ) = self.point(number, t, seconds)
        speedX, speedZ = wayX * JUMP_SPEED * t, wayZ * JUMP_SPEED * t
        if speedX < 8:
            return None
        for step in range(1, 90):
            speedZ -= VINE_GRAVITY * VINE_STEP
            x, z = x + speedX * VINE_STEP, z + speedZ * VINE_STEP
            if z < 0 or x > (number + 2) * VineGameGlobals.VineXIncrement:
                return None
            if self.danger(x, z, seconds + step * VINE_STEP):
                return None
            grip = self.caught(number + 1, x, z, seconds + step * VINE_STEP)
            if grip is not None:
                return grip, step * VINE_STEP
        return None


def vine(me):
    game, toon = me.game, me.toon
    while me.state() != 'play':
        yield
    field = shared(game, 'botVines', lambda: Vines(game))
    number, t = 0, VineGameGlobals.VineStartingT
    yield from wait(random.uniform(0.5, 2.5))
    while me.state() == 'play' and number < LAST_VINE:
        plan = yield from __planJump(me, field, number, t)
        if plan is None:
            plan = 0.75, me.time() + random.uniform(1, 3)
        grip, when = plan
        # Climbs there and holds on until the right moment.
        climbs = 0
        while me.state() == 'play' and me.time() < when:
            step = grip - t
            wanted = 0 if abs(step) < 0.02 else math.copysign(1, step)
            if wanted != climbs or wanted and now() >= me.nextSend:
                climbs, me.nextSend = wanted, now() + 0.2
                game.sendUpdate('setNewVineT', [me.id, max(0, min(1, t)), int(climbs)])
            before = now()
            yield
            t = max(0, min(1, t + climbs * CLIMB * min(now() - before, 0.25)))
            danger = field.danger(*field.point(number, t, me.time())[0], me.time(), 2.6)
            if danger:
                break
        else:
            danger = None
        if me.state() != 'play':
            return
        (x, z), (wayX, wayZ) = field.point(number, t, me.time())
        speedX, speedZ = wayX * JUMP_SPEED * t, wayZ * JUMP_SPEED * t
        if danger:
            speedX, speedZ = 0, -0.1
            game.sendUpdate('setFallingFromVine', [me.id, number, 1, x, z, speedX, speedZ, danger])
        else:
            game.sendUpdate('setJumpingFromVine', [me.id, number, 1, x, z, speedX, speedZ])
        last, caught = me.time(), None
        while me.state() == 'play' and z > 0:
            yield
            passed, last = min(me.time() - last, 0.25), me.time()
            while passed > 0 and caught is None and z > 0:
                dt = min(passed, VINE_STEP)
                passed -= dt
                speedZ -= VINE_GRAVITY * dt
                x, z = x + speedX * dt, z + speedZ * dt
                if danger:
                    continue
                danger = field.danger(x, z, last - passed)
                if danger:
                    speedX, speedZ = 0, -0.1
                    game.sendUpdate('setFallingFromMidair', [me.id, 1, x, z, speedX, speedZ, danger])
                    continue
                banana = round((x - 15) / VineGameGlobals.VineXIncrement)
                if 0 <= banana < LAST_VINE and not game.takenTable[banana] and math.dist(field.bananas[banana], (x, z)) < 3:
                    me.do('claimTreasure', banana)
                caught = field.caught(number + 1, x, z, last - passed)
            if caught is not None:
                break
        if me.state() != 'play':
            return
        if caught is not None:
            number, t = number + 1, caught
        else:
            if danger == FALLING_SPIDER and field.vines[number][3]:
                number = max(0, number - 1)
            t = VineGameGlobals.VineFellDownT
        me.do('setNewVine', me.id, number, t, 1)
        game.sendUpdate('setNewVine', [me.id, number, t, 1])


def __planJump(me, field, number, t):
    """Looks for a hold and a moment from which a jump reaches the next vine. Good players are ready sooner."""
    begins = me.time() + random.uniform(0.3, 0.8) + 1.8 * (1 - me.skill)
    period, step, best = field.vines[number][2], 0.1, None
    for grip in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        ready = max(begins, me.time() + abs(grip - t) / CLIMB + 0.1)
        run = []
        for i in range(int(2 * period / step)):
            when = ready + i * step
            if field.jump(number, grip, when):
                run.append(when)
            elif run:
                break
        if run:
            # The middle of the time in which it works. Longer is safer, sooner is better.
            worth = min(len(run), 6) * 0.35 - (run[0] - begins) * 0.4
            if best is None or worth > best[0]:
                best = worth, grip, run[len(run) // 2]
        yield
    if best is None:
        return None
    return best[1], best[2] + me.off(0.16)


# ---- the Cogs that steal barrels

THIEF_SPEED = CogThiefGameGlobals.ToonSpeed
PIE_AHEAD, PIE_UP = 60.0, 9.65
PIE_LEAVES = 16 / 24
PIE_GRAVITY = 32.17
PIE_FROM = 0.97, 2.24
PIE_HITS = 2.1
COG_HITS = 2.4
THIEF_LIES = 7.0


class Thieves:
    """Where the Cogs are. The game only says when one gets a new goal."""

    def __init__(self, game):
        self.game = game
        self.known = {}
        self.pos = {}
        self.aims = {}
        self.last = None
        self.speed = CogThiefGameGlobals.calculateCogSpeed(game.numPlayers, game.getSafezoneId())

    def goal(self, number):
        info = self.game.cogInfo[number]
        if info['goal'] == CogThiefGameGlobals.BarrelGoal:
            return self.game.barrelInfo[info['goalId']]['pos']
        if info['goal'] == CogThiefGameGlobals.RunAwayGoal:
            return CogThiefGameGlobals.CogReturnPositions[self.game.chooseReturnPos(number, info['pos'])]
        if info['goal'] == CogThiefGameGlobals.ToonGoal:
            toon = self.game.air.doId2do.get(info['goalId'])
            return toon.getPos() if toon else None
        return None

    def update(self):
        if self.last == now():
            return
        passed, self.last = min(now() - (self.last or now()), 0.25), now()
        for number, info in self.game.cogInfo.items():
            known = info['goal'], info['goalId'], tuple(info['pos'])
            if self.known.get(number) != known:
                self.known[number] = known
                self.pos[number] = info['pos'][0], info['pos'][1]
            self.pos[number] = self.__moved(number, passed)

    def __moved(self, number, seconds):
        x, y = self.pos[number]
        goal = self.goal(number)
        if goal is None:
            return x, y
        far = math.hypot(goal[0] - x, goal[1] - y)
        stride = min(far, self.speed * seconds)
        return (x, y) if far < 0.01 else (x + (goal[0] - x) / far * stride, y + (goal[1] - y) / far * stride)

    def soon(self, number, seconds):
        return self.__moved(number, seconds)

    def isThere(self, number):
        x, y = self.pos[number]
        return self.game.cogInfo[number]['goal'] != CogThiefGameGlobals.NoGoal and abs(x) < 33 and abs(y) < 25


def cogThief(me):
    game = me.game
    x, y, _ = CogThiefGameGlobals.ToonStartingPositions[me.number()]
    me.place(x, y, 0, math.degrees(math.atan2(-x, y)))
    while me.state() != 'play':
        yield
    field = shared(game, 'botThieves', lambda: Thieves(game))
    nextPie, pies = now() + random.uniform(1, 3), []
    while me.state() == 'play':
        yield
        if me.state() != 'play':
            return
        field.update()
        __moveThiefPies(me, field, pies)
        hits = [number for number in field.pos if field.isThere(number)
                and math.dist(field.pos[number], me.toon.getPos().getXy()) < COG_HITS]
        if hits:
            for what in (me.do, lambda name, *args: game.sendUpdate(name, list(args))):
                what('hitBySuit', me.id, longStamp(), hits[0], *field.pos[hits[0]], 0)
            field.aims.pop(me.id, None)
            yield from wait(THIEF_LIES)
            x, y, _ = CogThiefGameGlobals.ToonStartingPositions[me.number()]
            me.place(x, y, 0, me.heading)
            continue
        aim = __thief(me, field)
        if aim is None:
            __guard(me, field)
            continue
        spot = field.soon(aim, PIE_LEAVES + math.dist(field.pos[aim], me.toon.getPos().getXy()) / PIE_AHEAD)
        far = me.distanceTo(*spot)
        nearest = min((me.distanceTo(*field.pos[number]) for number in field.pos if field.isThere(number)), default=99)
        if nearest < 6 and me.skill > 0.3:
            # Steps back from a Cog that comes too close, but stays on the field.
            back = min(field.pos, key=lambda number: me.distanceTo(*field.pos[number]))
            awayX, awayY = me.toon.getX() - field.pos[back][0], me.toon.getY() - field.pos[back][1]
            size = math.hypot(awayX, awayY) or 1
            me.walk(max(-24, min(24, me.toon.getX() + awayX / size * 4)),
                    max(-17, min(17, me.toon.getY() + awayY / size * 4)), THIEF_SPEED)
            if now() < nextPie:
                continue
        elif far > 20:
            me.walk(max(-24, min(24, spot[0])), max(-17, min(17, spot[1])), THIEF_SPEED)
            continue
        if now() < nextPie:
            __guard(me, field)
            continue
        heading = math.degrees(math.atan2(-(spot[0] - me.toon.getX()), spot[1] - me.toon.getY())) + me.off(9)
        me.at(me.toon.getX(), me.toon.getY(), 0, heading, now=True)
        game.sendUpdate('throwingPie', [me.id, longStamp(), heading, me.toon.getX(), me.toon.getY(), 0])
        pies.append([now() + PIE_LEAVES, me.toon.getX(), me.toon.getY(), math.radians(heading), now() + PIE_LEAVES])
        nextPie = now() + random.uniform(1.0, 1.5) + 1.2 * (1 - me.skill)
        until = now() + random.uniform(0.3, 0.7)
        while now() < until and me.state() == 'play':
            field.update()
            __moveThiefPies(me, field, pies)
            me.stand()
            yield


def __thief(me, field):
    """The Cog it throws at: one that runs off with a barrel first, then one that comes near. Every bot takes another."""
    others = [aim for botId, aim in field.aims.items() if botId != me.id]
    best = None
    for number, pos in field.pos.items():
        if not field.isThere(number):
            continue
        carries = me.game.cogInfo[number]['barrel'] != CogThiefGameGlobals.NoBarrelCarried
        worth = me.distanceTo(*pos) + (25 if number in others else 0) - (14 if carries else 0) \
            + 0.4 * math.hypot(*pos) - (4 if field.aims.get(me.id) == number else 0)
        if best is None or worth < best[0]:
            best = worth, number
    if best is None:
        field.aims.pop(me.id, None)
        return None
    field.aims[me.id] = best[1]
    return best[1]


def __guard(me, field):
    """Waits on its side of the barrels."""
    x, y, _ = CogThiefGameGlobals.ToonStartingPositions[me.number()]
    if me.distanceTo(x * 0.6, y * 0.6) > 5:
        me.walk(x * 0.6, y * 0.6, THIEF_SPEED)
    else:
        me.stand()


def __moveThiefPies(me, field, pies):
    for pie in pies[:]:
        # A pie flies some feet between two looks, so this goes there in small steps.
        while pie in pies and pie[4] <= now():
            pie[4] += 0.03
            __moveThiefPie(me, field, pies, pie)


def __moveThiefPie(me, field, pies, pie):
    leaves, x, y, angle, time = pie
    seconds = time - leaves
    height = PIE_FROM[1] + PIE_UP * seconds - PIE_GRAVITY * seconds * seconds / 2
    if height < 0:
        pies.remove(pie)
        return
    far = PIE_FROM[0] + PIE_AHEAD * seconds
    x, y = x - math.sin(angle) * far, y + math.cos(angle) * far
    for number, pos in field.pos.items():
        if field.isThere(number) and height < 7 and math.dist(pos, (x, y)) < PIE_HITS:
            pies.remove(pie)
            for what in (me.do, lambda name, *args: me.game.sendUpdate(name, list(args))):
                what('pieHitSuit', me.id, longStamp(), number, pos[0], pos[1], 0)
            break


# ---- the photos

def photo(me):
    """Nobody sees what the others take pictures of. Only their stars show."""
    game = me.game
    while me.state() != 'play':
        yield
    for _ in range(game.data['FILMCOUNT']):
        yield from wait(random.uniform(3, 7) + 4 * (1 - me.skill))
        if me.state() != 'play':
            return
        subject, pose = random.choice(game.assignmentData)[:2]
        me.do('newClientPhotoScore', subject, pose, max(1, min(5, round(1 + 3 * me.skill + me.off(1.5)))))


# ---- the map on trolley holidays

def travel(me):
    game, board = me.game, TravelGameGlobals.BoardLayouts[me.game.boardIndex]
    while me.stage() == 'frameworkGame':
        while me.state() != 'waitClientsChoices' or game.avatarChoices.get(me.id) != (-1, 0):
            if me.stage() != 'frameworkGame':
                return
            yield
        yield from wait(random.uniform(2, 8))
        if me.state() != 'waitClientsChoices' or game.avatarChoices.get(me.id) != (-1, 0):
            continue
        goal, links = game.avIdBonuses[me.id][0], board[game.currentSwitch]['links']
        ways = [direction for direction, link in enumerate(links) if goal in __leaves(board, link)]
        votes, left = game.currentVotes[me.id], __rounds(board, game.currentSwitch)
        if len(ways) == 1 and not me.fails(0.4):
            direction = ways[0]
            share = 1 if left <= 1 else random.uniform(0.6, 1.5) / left
        else:
            # Its own goal does not depend on this one.
            direction, share = random.randrange(len(links)), random.choice((0, 0, 0.1, 0.2))
        me.do('setAvatarChoice', max(0, min(votes, round(votes * share))), direction)
        yield


def __leaves(board, switch):
    links = board[switch]['links']
    return set().union(*(__leaves(board, link) for link in links)) if links else {switch}


def __rounds(board, switch):
    links = board[switch]['links']
    return 1 + max(__rounds(board, link) for link in links) if links else 0
