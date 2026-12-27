"""What bot Toons do in the big fights against the bosses of the Cogs.

They fill the empty places in the Cog fights, and in the last round they do what players do: get pies, throw them, jump
over shock waves and get hit now and then. The players stay the heroes. Bots never do more than about half of the
damage, and the last hit is never theirs.
"""
import math
import random

from direct.distributed.ClockDelta import globalClockDelta
from panda3d.core import Point3

from toontown.suit import DistributedBossCogAI
from toontown.toon.BotCraneAI import CONTROLS_Y, Operator
from toontown.toon.BotTimeAI import now, wait
from toontown.toonbase import ToontownGlobals

HOW_WE_DO_IT = (1000, 1402, 1406, 1416, 508)
CHEERS = (1401, 1406, 1521, 1554, 505, 506)
WE_DID_IT = (301, 302, 304, 505, 506, 1405, 1408)
DIED_SECONDS = 7
LOST_SECONDS = 20
PIE_GRAVITY = 32.174
PIE_HEIGHT = 2.24
LEAVES_HAND = 16.0 / 24.0
FALLS_BACK = 5
DOWN_SECONDS = 2.4
SHARE = 0.5  # So much of the damage may come from bots.


def bossOf(toon):
    """The boss that this Toon is on the way to, or None."""
    return next((boss for boss in DistributedBossCogAI.AllBossCogs if boss.isToonKnown(toon.doId)), None)


def goAlong(toon, bots, door):
    """From the elevator to the end of the fight."""
    boss, end = bossOf(toon), now() + 5
    while boss is None and now() < end:
        yield
        boss = bossOf(toon)
    if boss is None or boss.dept not in ROOMS:
        toon.goneAt = now()
        return
    mind = toon.mind
    mind.riding = mind.locked = True
    mind.doing = 'at a boss'
    room = toon.inside = toon.ground = ROOMS[boss.dept](toon, bots, boss)
    toon.inventory.maxOutInv(1, 0)
    toon.stopMoving()
    toon.b_setParent(ToontownGlobals.SPHidden)
    toon.b_setAnimState('neutral', 1)
    toon.b_setLocation(toon.air.districtId, boss.zoneId)
    state, act = None, None
    try:
        while True:
            if boss.isDeleted() or not boss.isToonKnown(toon.doId) or not boss.hasToons():
                if toon.getHp() <= 0:
                    toon.leave(DIED_SECONDS, 'Died')
                else:
                    toon.goneAt = now()
                return
            if boss.state != state:
                state = boss.state
                if act:
                    act.close()
                room.reset()
                act = getattr(room, 'in' + state, room.stand)()
            room.tick()
            if act and now() >= room.downUntil:
                try:
                    next(act)
                except StopIteration:
                    act = None
            yield
    finally:
        if act:
            act.close()
        room.leave()
        mind.riding = mind.locked = False
        toon.inside = None


class Room:
    """The place of a boss, for one bot. It is the ground that the bot walks on, too."""

    LAST = 'BattleThree'  # The round in which the boss himself gets hurt.
    HEAD_START = 6  # So much damage may bots do before the players did any.

    def __init__(self, toon, bots, boss):
        self.toon, self.bots, self.boss = toon, bots, boss
        self.zoneId = boss.zoneId
        self.downUntil = 0
        self.later = []  # What happens soon: pies that land, gears that hit.
        self.pie = 0
        self.throwing = False
        self.sawAttack = boss.attackedAt
        self.side = random.uniform(-1, 1)

    # ---- the ground

    def isOpen(self, pos):
        return True

    def heightAt(self, pos):
        return 0

    def zoneAt(self, pos):
        return self.zoneId

    def route(self, start, end, taste=None):
        return [Point3(*end)]

    def index(self, pos):
        return pos

    nearest = pos = index

    # ---- every tick

    def tick(self):
        time = now()
        for entry in [entry for entry in self.later if time >= entry[0]]:
            self.later.remove(entry)
            entry[1]()
        if self.boss.attackedAt != self.sawAttack:
            self.sawAttack = self.boss.attackedAt
            self.attacked(self.boss.attackCode, self.boss.attackAvId)

    def soon(self, seconds, what):
        self.later.append((now() + seconds, what))

    def attacked(self, code, toonId):
        pass

    def reset(self):
        self.toon.mind.locked = True
        self.toon.stopMoving()
        self.throwing = False
        self.later.clear()

    def leave(self):
        self.reset()

    # ---- moving

    def stand(self):
        """The players' games show something, or the others still fight."""
        toon = self.toon
        toon.stopMoving()
        return
        yield

    def free(self):
        """From now on this Toon can walk around."""
        toon = self.toon
        if toon.standsOn != ToontownGlobals.SPRender:
            toon.sendCurrentPosition()
            toon.b_setParent(ToontownGlobals.SPRender)
        toon.b_setAnimState('Happy', 1)
        toon.startMoving()
        toon.mind.locked = False

    def run(self, *spots):
        """Runs over these spots, each an x and a y."""
        toon = self.toon
        toon.turnTo = None
        toon.path = [Point3(x, y, 0) for x, y in spots]
        while toon.path:
            yield

    def face(self, spot, off=0):
        toon = self.toon
        toon.turnTo = heading = self.heading(spot) + off
        end = now() + 2
        while now() < end and toon.turnTo is not None:
            yield
        return heading

    def heading(self, spot):
        return math.degrees(math.atan2(-(spot[0] - self.toon.getX()), spot[1] - self.toon.getY()))

    def cheer(self):
        toon = self.toon
        if random.random() < 0.3 + 0.5 * toon.mind.who.chatty:
            toon.say(CHEERS, random.uniform(0.3, 3))
        while True:
            yield from toon.mind.fidget(random.uniform(2, 6))

    # ---- getting hurt

    def zap(self, code, falls=True):
        """The boss hit this Toon."""
        toon = self.toon
        if self.throwing or toon.getBattleId() > 0 or toon.getHp() <= 0 or now() < self.downUntil:
            return
        x, y, z = toon.getPos()
        toon.stop()
        with toon.air.actingAs(toon.doId):
            self.boss.zapToon(x, y, z, toon.getH() % 360, 0, 0, 0, 1, code, globalClockDelta.getFrameNetworkTime())
        self.downUntil = now() + DOWN_SECONDS
        if falls:
            angle = math.radians(toon.getH())
            x, y = x + math.sin(angle) * FALLS_BACK, y - math.cos(angle) * FALLS_BACK
            if self.isOpen((x, y)):
                toon.setPos(x, y, self.heightAt((x, y)))

    def jumpOver(self, code):
        """A wave runs over the floor, and whoever jumps in time is fine."""
        if random.random() < 0.6:
            self.soon(random.uniform(0.95, 1.1), self.toon.jump)
        else:
            self.soon(1.25, lambda: self.zap(code, falls=False))

    def isPart(self, playerId):
        return playerId in self.boss.involvedToons

    def players(self):
        found = [self.toon.air.doId2do.get(toonId) for toonId in self.boss.withoutBots(self.boss.involvedToons)]
        return [player for player in found if player is not None]

    # ---- throwing pies

    def fly(self, heading, power):
        """The way of a pie: a time, a place, and how high that is over the floor there, again and again."""
        toon, share, angle = self.toon, power / 100.0, math.radians(heading)
        seconds = 1 + 0.5 * share
        forward, up = (100 - 70 * share) / seconds, PIE_GRAVITY * seconds / 2
        for i in range(1, 60):
            time = i * 0.05
            far = forward * time
            x, y = toon.getX() - math.sin(angle) * far, toon.getY() + math.cos(angle) * far
            z = toon.getZ() + PIE_HEIGHT + up * time - PIE_GRAVITY * time * time / 2
            yield time, Point3(x, y, z), z - self.heightAt((x, y))

    def aim(self, target):
        """How hard to throw to hit this place, and how long the pie flies. None if it is too far."""
        far = math.hypot(target[0] - self.toon.getX(), target[1] - self.toon.getY())
        rise, best = target[2] - self.toon.getZ() - PIE_HEIGHT, None
        for power in range(0, 101, 4):
            share = power / 100.0
            seconds = 1 + 0.5 * share
            time = far * seconds / (100 - 70 * share)
            miss = abs(PIE_GRAVITY * (seconds * time - time * time) / 2 - rise)
            if best is None or miss < best[0]:
                best = miss, power, time
        return best[1:] if best[0] < 4 else None

    def throw(self, target, code, landed=None, hold=None):
        """Throws a pie at this place. If it should miss, code is None. landed() is called when it hits."""
        toon = self.toon
        while toon.isInAir():
            yield
        toon.stop()
        off = random.choice((-1, 1)) * random.uniform(9, 16) if code is None else random.uniform(-1.5, 1.5)
        heading = yield from self.face(target, off)
        self.throwing = True
        try:
            self.pie = (self.pie + 1) % 256
            place = [toon.getX(), toon.getY(), toon.getZ(), heading % 360, 0, 0]
            toon.sendUpdate('presentPie', place + [globalClockDelta.getFrameNetworkTime(bits=32)])
            yield from wait(hold or random.uniform(0.5, 1.5))
            power, seconds = self.aim(target) or (0, 1)
            spot = Point3(*target)
            if code is None:
                code = ToontownGlobals.PieCodeNotBossCog
                seconds, spot, _ = next((step for step in self.fly(heading, power) if step[2] <= 0), (2.9, None, 0))
            toon.sendUpdate('tossPie', place + [self.pie, power, globalClockDelta.getFrameNetworkTime(bits=32)])
            if toon.numPies != ToontownGlobals.FullPies:
                toon.setNumPies(max(0, toon.numPies - 1))
            self.soon(LEAVES_HAND + seconds, lambda pie=self.pie: self.land(pie, spot, code, landed))
            yield from wait(LEAVES_HAND + 0.35)
        finally:
            self.throwing = False

    def land(self, pie, spot, code, landed):
        if spot is None:
            return
        if landed and not landed():
            code = ToontownGlobals.PieCodeNotBossCog
        self.toon.sendUpdate('pieSplat', [spot[0], spot[1], spot[2], pie, code, globalClockDelta.getFrameNetworkTime(bits=32)])

    def mayHit(self):
        """Whether another hit of a bot is fine. The last one is for a player."""
        boss = self.boss
        done, more = boss.getBossDamage() - boss.startDamage, boss.getHit(self.hitPower())
        return boss.botDamage + more <= done * SHARE + self.HEAD_START and boss.getBossDamage() + more * 2 < boss.bossMaxDamage

    def hitPower(self):
        return 1

    def hitBoss(self):
        toon, boss = self.toon, self.boss
        if boss.state != self.LAST or not self.isPart(toon.doId) or not self.mayHit():
            return False
        before = boss.getBossDamage()
        with toon.air.actingAs(toon.doId):
            boss.hitBoss(1)
        boss.botDamage += max(0, boss.getBossDamage() - before)
        return True

    def helpSomebody(self):
        """Throws a pie at a player who is hurt, which makes them laugh. Returns whether it did."""
        hurt = [player for player in self.players() if 0 < player.getHp() < player.getMaxHp() * 0.45
                and 8 < self.toon.distanceTo(player) < 65]
        if not hurt or random.random() > 0.45:
            return False
        player = min(hurt, key=lambda player: player.getHp() / player.getMaxHp())
        spot = Point3(player.getX(), player.getY(), player.getZ() + 2.5)

        def landed():
            if player.isDeleted() or (player.getPos() + Point3(0, 0, 2.5) - spot).length() > 5:
                return False
            with self.toon.air.actingAs(self.toon.doId):
                self.boss.hitToon(player.doId)
            return True

        yield from self.throw(spot, ToontownGlobals.PieCodeToon, landed)
        return True


class VicePresident(Room):
    """A big round room. The lower floor is in the middle, ramps go up to the ring around it, and a long way goes down."""

    TOP = 18.0
    CAGE = (0, 78)

    def heightAt(self, pos):
        x, y = abs(pos[0]), pos[1]
        if self.boss.state in ('BattleThree', 'NearVictory', 'Victory', 'Reward', 'Epilogue'):
            if x < 18 and -12 < y < 24:
                return (y + 12) / 2.0
        elif 24 < x < 60 and -54 < y < -18:
            return (x - 24) / 2.0
        if y < -58:
            return max(-6.6, (y + 58) * 0.18)
        return 0.0 if x < 60 and x + y < 48 and y < 24 else self.TOP

    def route(self, start, end, taste=None):
        lane = max(-12, min(12, end[0]))
        way = []
        if (start[1] > 26) != (end[1] > 26):
            way = [Point3(lane, 29, 0), Point3(lane, -15, 0)]
            way = [spot for spot in way if min(start[1], end[1]) < spot[1] < max(start[1], end[1])]
            if start[1] < end[1]:
                way.reverse()
        return way + [Point3(*end)]

    def inRollToBattleTwo(self):
        """The boss rolls up one of the ramps, and everybody runs after him."""
        self.free()
        toon, side = self.toon, 1 if self.boss.arenaSide else -1
        yield from wait(random.uniform(0.3, 5))
        if random.random() < 0.3:
            toon.say(HOW_WE_DO_IT, random.uniform(0.2, 2))
        lane = random.uniform(-27, -22)
        way = [(side * random.uniform(18, 22), lane)]
        if toon.getX() * side < 0:
            way.insert(0, (0, random.uniform(-14, -9)))
        yield from self.run(*way)
        yield from toon.mind.fidget(random.uniform(0.2, 4))
        yield from self.run((side * random.uniform(62, 65), lane), (side * random.uniform(60, 65), random.uniform(6, 12)),
                            (side * random.uniform(30, 40), random.uniform(28, 36)))
        yield from self.cheer()

    def bossSpot(self):
        """Where the players' games have him: every hit drives him back, down the ramp and to the edge."""
        points = [Point3(0, 60, 0), Point3(0, -110, 0), Point3(0, -175, 0)]
        far = self.boss.getBossDamage() / float(self.boss.bossMaxDamage) * 236.6
        y = max(points[2][1], points[0][1] - far)
        return Point3(0, y, self.heightAt((0, y)))

    def goodSpot(self):
        """Somewhere in front of him, not too close."""
        boss, far = self.bossSpot(), random.uniform(30, 46)
        y = boss[1] + far
        wide = 26 if y > 40 else 12
        return Point3(max(-wide, min(wide, self.side * wide + random.uniform(-5, 5))), y, 0)

    def inBattleThree(self):
        toon, boss = self.toon, self.boss
        self.free()
        yield from wait(random.uniform(0.5, 4))
        yield from self.getPies()
        spot = None
        while True:
            away = toon.getY() - self.bossSpot()[1]
            if spot is None or not 26 < away < 52 or random.random() < 0.2:
                spot = self.goodSpot()
                toon.go(spot)
                while toon.path:
                    yield
            if (yield from self.helpSomebody()):
                continue
            if self.isOpenInFront():
                boss.botAtDoor = now()
                yield from self.throw(self.bossSpot() + Point3(0, 3, 2.8), ToontownGlobals.PieCodeBossInsides, self.stun, 0.3)
                continue
            dizzy = boss.attackCode == ToontownGlobals.BossCogDizzyNow
            hits = random.random() < 0.75 and (not dizzy or self.mayHit())
            yield from self.throw(self.bossSpot() + Point3(0, 3.5, random.uniform(7, 10)),
                                  ToontownGlobals.PieCodeBossCog if hits else None, self.hit if hits else None)
            yield from wait(random.uniform(0.1, 0.8) if dizzy else random.uniform(0.6, 3.5))

    def getPies(self):
        toon = self.toon
        angle = random.uniform(0, math.tau)
        yield from self.run((self.CAGE[0] + math.cos(angle) * 4, self.CAGE[1] + math.sin(angle) * 4))
        yield from wait(random.uniform(0, 0.5))
        toon.jump()
        yield from wait(0.35)
        with toon.air.actingAs(toon.doId):
            self.boss.touchCage()
        while toon.isInAir():
            yield

    def isOpenInFront(self):
        """Whether he threw his front door open for his gears, so that a pie could get in."""
        boss = self.boss
        since = now() - boss.strafedAt
        shuts = 5.7 - 4.0 * boss.getBossDamage() / 100.0
        return boss.strafeSide == 0 and 0.2 < since < shuts - 2.9 and now() - boss.botAtDoor > 14 \
            and boss.attackCode != ToontownGlobals.BossCogDizzyNow and random.random() < 0.4

    def stun(self):
        boss = self.boss
        if boss.state != 'BattleThree' or not self.isPart(self.toon.doId):
            return False
        if boss.attackCode != ToontownGlobals.BossCogDizzyNow:
            with self.toon.air.actingAs(self.toon.doId):
                boss.hitBossInsides()
        return True

    def hit(self):
        # Pies on his coat do nothing while he is awake, but they do hit him.
        return self.boss.attackCode != ToontownGlobals.BossCogDizzyNow or self.hitBoss()

    def tick(self):
        Room.tick(self)
        boss, toonId = self.boss, self.toon.doId
        if boss.state == 'BattleThree':
            isNear = self.toon.distanceTo(self.bossSpot()) < 45
            if isNear != (toonId in boss.nearToons):
                boss.nearToons.append(toonId) if isNear else boss.nearToons.remove(toonId)

    def leave(self):
        Room.leave(self)
        if self.toon.doId in self.boss.nearToons:
            self.boss.nearToons.remove(self.toon.doId)

    def attacked(self, code, toonId):
        if self.boss.state != 'BattleThree':
            return
        luck = random.random()
        if code == ToontownGlobals.BossCogAreaAttack:
            self.jumpOver(code)
        elif code == ToontownGlobals.BossCogDirectedAttack and toonId == self.toon.doId:
            if luck < 0.5:
                self.soon(1.9, lambda: self.zap(code))
        elif code in (ToontownGlobals.BossCogFrontAttack, ToontownGlobals.BossCogRecoverDizzyAttack):
            if luck < 0.3 and self.toon.distanceTo(self.bossSpot()) < 32:
                self.soon(1.9, lambda: self.zap(code))

    def inNearVictory(self):
        """One more pie and he falls over the edge. That one is for a player."""
        toon = self.toon
        self.free()
        yield from wait(random.uniform(0.2, 1.5))
        toon.go(Point3(random.uniform(-16, 16), random.uniform(-138, -126), 0))
        while toon.path:
            yield
        yield from self.face((0, -175))
        yield from self.cheer()

    def inVictory(self):
        self.free()
        self.toon.say(WE_DID_IT, random.uniform(0.5, 3))
        yield from self.cheer()


class ChiefFinancialOfficer(Room):
    """A round vault with four cranes. Bots jump on goons, so that they can be picked up. When enough cranes are free for
    the players, up to two bots work one, too, and get off when a player comes over."""

    CENTER = (120, -315)
    INSIDE, OUTSIDE = 15.5, 40
    LANE = (19, 25)  # Nothing but goons is ever in the way here.
    GEARS_TAKE = 4.9
    STUNNED = 3  # With so many goons asleep, bots leave the others alone.
    HURT = 0.6
    HEAD_START = 45
    CAN_GRAB = ('Stunned', 'Free', 'Initial', 'WaitFree')
    OPERATORS = 2  # So many bots work cranes at the same time.

    def __init__(self, toon, bots, boss):
        Room.__init__(self, toon, bots, boss)
        self.crane = None  # The crane that it works or runs to.
        self.operates = False
        self.force = 1  # What the next hit would do.
        self.seenBy = set()  # The goons that this Toon stands in front of.
        self.goon = None
        self.dodges = False

    def isOpen(self, pos):
        far = math.hypot(pos[0] - self.CENTER[0], pos[1] - self.CENTER[1])
        if not self.INSIDE < far < self.OUTSIDE:
            return False
        if any(math.hypot(pos[0] - x, pos[1] - y) < 5 for x, y, *_ in ToontownGlobals.CashbotBossCranePosHprs):
            return False
        return not any(safe.getZ() < 5 and safe.state != 'Grabbed' and math.hypot(pos[0] - safe.getX(), pos[1] - safe.getY()) < 6.5
                       for safe in self.boss.safes or ())

    def isClear(self, start, end):
        steps = int(math.hypot(end[0] - start[0], end[1] - start[1]) / 2) + 1
        return all(self.isOpen((start[0] + (end[0] - start[0]) * i / steps, start[1] + (end[1] - start[1]) * i / steps))
                   for i in range(1, steps + 1))

    def around(self, angle, far):
        return Point3(self.CENTER[0] + math.cos(angle) * far, self.CENTER[1] + math.sin(angle) * far, 0)

    def angleOf(self, pos):
        return math.atan2(pos[1] - self.CENTER[1], pos[0] - self.CENTER[0])

    def __laneFrom(self, pos, lane):
        """The angle where the way from this place meets the lane, and the corners on this way."""
        angle = self.angleOf(pos)
        for off in (0, 0.15, -0.15, 0.35, -0.35, 0.6, -0.6):
            if self.isClear(pos, self.around(angle + off, lane)):
                return angle + off, []
        # The controls of a crane are behind its post.
        for off in random.choice(((0.2, -0.2), (-0.2, 0.2))) + (0.3, -0.3):
            corner = self.around(angle + off, 35.5)
            if self.isClear(pos, corner) and self.isClear(corner, self.around(angle + off, lane)):
                return angle + off, [corner]
        return angle, []

    def route(self, start, end, taste=None):
        if self.isClear(start, end):
            return [Point3(*end)]
        lane = random.uniform(*self.LANE)
        (first, out), (last, back) = self.__laneFrom(start, lane), self.__laneFrom(end, lane)
        turn = (last - first + math.pi) % math.tau - math.pi
        steps = int(abs(turn) / 0.5) + 1
        return out + [self.around(first + turn * i / steps, lane) for i in range(steps + 1)] + back + [Point3(*end)]

    # ---- the goons

    def where(self, goon):
        """Where a goon is now, and how much of its way it has done. It only tells the players' games where it goes."""
        if not goon.isWalking:
            return goon.getPos(), 0
        way, took = goon.target - goon.getPos(), goon.arrivalTime - goon.departureTime
        walks = max(way.length() / goon.velocity, 0.01)
        share = max(0, min(1, 1 - (goon.arrivalTime - now()) / walks))
        return goon.getPos() + way * share, share * took

    def isSeenBy(self, goon):
        spot, _ = self.where(goon)
        toon, angle = self.toon, math.radians(goon.getH())
        x, y = toon.getX() - spot[0], toon.getY() - spot[1]
        far = math.hypot(x, y)
        ahead = -math.sin(angle) * x + math.cos(angle) * y
        return far < goon.attackRadius and ahead > far * math.cos(math.radians(goon.hFov / 2.0))

    def watchGoons(self):
        """Players who run into the light of a goon get hurt, unless they jump over it."""
        toon = self.toon
        for goon in self.boss.goons or ():
            if goon.state != 'Walk' or not self.isSeenBy(goon):
                self.seenBy.discard(goon.doId)
            elif goon.doId not in self.seenBy:
                self.seenBy.add(goon.doId)
                if toon.isInAir():
                    continue
                if random.random() < 0.65:
                    toon.jump()
                    continue
                toon.stop()
                self.downUntil = now() + 1.2
                with toon.air.actingAs(toon.doId):
                    goon.requestBattle(self.where(goon)[1])
                return

    def nextGoon(self):
        goons = self.boss.goons or []
        if sum(goon.state in ('Stunned', 'Grabbed', 'Dropped') for goon in goons) >= self.STUNNED:
            return None
        taken = [other.inside.goon for other in self.bots.toons if isinstance(other.inside, ChiefFinancialOfficer)
                 and other is not self.toon]
        free = [goon for goon in goons if goon.state == 'Walk' and goon not in taken and self.isOpen(self.where(goon)[0])]
        return min(free, key=lambda goon: self.toon.distanceTo(self.where(goon)[0]), default=None)

    def stomp(self, goon):
        """Runs after a goon, better from behind, and jumps on its head."""
        toon, end, looked = self.toon, now() + 14, 0
        while goon.state == 'Walk' and now() < end and not self.dodges:
            spot, _ = self.where(goon)
            if toon.distanceTo(spot) < 7 and not toon.isInAir():
                toon.path = [Point3(spot[0], spot[1], 0)]
                toon.jump()
                yield from wait(0.75)
                if goon.state != 'Walk':
                    return
                spot, time = self.where(goon)
                if toon.distanceTo(spot) < 5.5:
                    with toon.air.actingAs(toon.doId):
                        goon.requestStunned(time)
                    if random.random() < 0.3 * toon.mind.who.chatty:
                        toon.say(CHEERS, random.uniform(0.3, 1))
                    toon.stop()
                    yield from wait(random.uniform(0.3, 1.2))
                    return
            elif now() > looked + 0.7 and not toon.isInAir():
                looked = now()
                angle = math.radians(goon.getH())
                behind = Point3(spot[0] + math.sin(angle) * 4, spot[1] - math.cos(angle) * 4, 0)
                toon.go(behind if self.isOpen(behind) else spot)
            yield

    # ---- the treasures that goons leave behind

    def treasureFor(self):
        toon, boss = self.toon, self.boss
        if toon.getHp() > toon.getMaxHp() * self.HURT or not boss.treasures \
                or any(player.getHp() < player.getMaxHp() * 0.75 for player in self.players()):
            return None
        near = [treasure for treasure in boss.treasures.values() if self.isOpen(treasure.finalPosition)]
        return min(near, key=lambda treasure: toon.distanceTo(treasure.finalPosition), default=None)

    def grab(self):
        """Whoever runs over a treasure has it."""
        toon = self.toon
        if toon.getHp() >= toon.getMaxHp():
            return
        for treasure in list(self.boss.treasures.values()):
            if toon.distanceTo(treasure.finalPosition) < 2.5:
                with toon.air.actingAs(toon.doId):
                    treasure.requestGrab()
                return

    # ---- the round

    def tick(self):
        Room.tick(self)
        if self.boss.state == 'BattleThree' and now() >= self.downUntil and self.toon.getHp() > 0 and not self.operates:
            self.watchGoons()
            self.grab()

    def attacked(self, code, toonId):
        if self.boss.state == 'BattleThree' and code == ToontownGlobals.BossCogSlowDirectedAttack \
                and toonId == self.toon.doId and not self.operates:
            if random.random() < 0.6:
                self.soon(random.uniform(3.4, 4.1), self.dodge)
            else:
                self.soon(self.GEARS_TAKE, lambda: self.zap(code))

    def dodge(self):
        self.dodges = True

    def zap(self, code, falls=True):
        if not self.operates:
            Room.zap(self, code, falls)

    # ---- the cranes

    def hitPower(self):
        return self.force

    def say(self):
        self.toon.say(CHEERS, random.uniform(0.3, 1.5))

    def onFoot(self):
        """The players who do not work a crane right now."""
        busy = {crane.avId for crane in self.boss.cranes or ()}
        return [player for player in self.players() if player.getHp() > 0 and player.doId not in busy]

    def controls(self, crane):
        return Operator(self, crane).world(0, CONTROLS_Y - 1.2)

    def wantsCraneBack(self, crane):
        """Whether a player comes over to this crane, or there are not enough others."""
        spot, onFoot = self.controls(crane), self.onFoot()
        free = [other for other in self.boss.cranes if not other.avId]
        return len(free) < len(onFoot) \
            or any(math.hypot(player.getX() - spot[0], player.getY() - spot[1]) < 8 for player in onFoot)

    def craneFor(self):
        """A free crane that no player needs, with something good near it."""
        others = [other.inside.crane for other in self.bots.toons if other is not self.toon
                  and isinstance(other.inside, ChiefFinancialOfficer) and other.inside.boss is self.boss and other.inside.crane]
        free = [crane for crane in self.boss.cranes or () if not crane.avId and crane not in others]
        if len(others) >= self.OPERATORS or len(free) <= len(self.onFoot()):
            return None
        good = [crane for crane in free if not self.wantsCraneBack(crane) and self.isOpen(self.controls(crane))
                and (Operator(self, crane).nextThing() or self.toon.distanceTo(self.controls(crane)) < 30)]
        return min(good, key=lambda crane: self.toon.distanceTo(self.controls(crane)), default=None)

    def workCrane(self, crane):
        toon, operator = self.toon, Operator(self, crane)
        self.crane, spot = crane, self.controls(crane)
        try:
            end = now() + 18
            while toon.distanceTo(spot) > 3 and now() < end and not self.dodges and not crane.avId:
                if now() > self.downUntil:
                    yield from self.runTo(spot, 10)
                yield
            while toon.isInAir():
                yield
            if self.dodges or toon.distanceTo(spot) > 3 or crane.isDeleted() or crane.avId or self.wantsCraneBack(crane):
                return
            toon.stopMoving()
            toon.mind.locked = self.operates = True
            toon.b_setAnimState('neutral', 1)
            place = operator.world(0, CONTROLS_Y)
            toon.setPosHpr(place[0], place[1], 0, operator.heading, 0, 0)
            toon.sendCurrentPosition()
            with toon.air.actingAs(toon.doId):
                crane.requestControl()
            if crane.avId == toon.doId:
                crane.sendUpdate('clearSmoothing', [0])
                yield from operator.work(random.uniform(35, 100))
        finally:
            self.leaveCrane()
        toon.setPosHpr(spot[0], spot[1], 0, operator.heading, 0, 0)
        self.free()

    def leaveCrane(self):
        crane, self.crane, self.operates = self.crane, None, False
        if crane and not crane.isDeleted() and crane.avId == self.toon.doId:
            with self.toon.air.actingAs(self.toon.doId):
                crane.requestFree()

    def inBattleThree(self):
        toon = self.toon
        # The film before this round puts everybody around the boss.
        spots = ToontownGlobals.CashbotToonsBattleThreeStartPosHpr
        x, y, z, h, *_ = spots[self.boss.involvedToons.index(toon.doId) % len(spots)] if self.isPart(toon.doId) else spots[0]
        toon.setPosHpr(x, y, z, h, 0, 0)
        toon.sendCurrentPosition()
        self.free()
        yield from wait(random.uniform(0.5, 3))
        if random.random() < 0.3:
            toon.say(HOW_WE_DO_IT, 0)
        while True:
            self.goon = None
            treasure = self.treasureFor()
            crane = self.craneFor() if not self.dodges and random.random() < 0.6 else None
            if crane:
                yield from self.workCrane(crane)
            elif self.dodges:
                self.dodges = False
                angle = self.angleOf(toon.getPos()) + random.choice((-1, 1)) * random.uniform(0.6, 1)
                yield from self.runTo(self.around(angle, random.uniform(18, 27)), 5)
            elif treasure and random.random() < 0.8:
                yield from self.runTo(Point3(*treasure.finalPosition), 8)
            else:
                self.goon = self.nextGoon() if random.random() < 0.7 else None
                if self.goon:
                    yield from self.stomp(self.goon)
                else:
                    spot = self.around(self.angleOf(toon.getPos()) + random.uniform(-1.6, 1.6), random.uniform(18, 34))
                    if self.isOpen(spot):
                        yield from self.runTo(spot, 9)
                    yield from self.look(random.uniform(0.5, 4))
            yield

    def runTo(self, spot, seconds):
        toon, end = self.toon, now() + seconds
        toon.go(spot)
        while toon.path and now() < end and not self.dodges:
            yield
        toon.stop()

    def look(self, seconds):
        """Looks at the boss, or at a player on a crane."""
        end = now() + seconds
        for _ in self.toon.mind.fidget(seconds):
            if now() > end or self.dodges:
                return
            yield

    def reset(self):
        Room.reset(self)
        self.leaveCrane()
        self.goon, self.dodges = None, False


class Crowded(Room):
    """A room with boxes that stand in the way: tables, or the parts of the walls that stick out."""

    def boxes(self):
        """Each box is the x and y of its middle, half its width and half its depth, with room for a Toon."""
        return ()

    def isOpen(self, pos):
        return not any(abs(pos[0] - x) < wide and abs(pos[1] - y) < deep for x, y, wide, deep in self.boxes())

    def isClear(self, start, end, boxes=None):
        for x, y, wide, deep in self.boxes() if boxes is None else boxes:
            first, last = 0.0, 1.0
            for where, goes, middle, half in ((start[0], end[0] - start[0], x, wide), (start[1], end[1] - start[1], y, deep)):
                half -= 0.05
                if abs(goes) < 0.001:
                    if abs(where - middle) >= half:
                        break
                    continue
                a, b = sorted(((middle - half - where) / goes, (middle + half - where) / goes))
                first, last = max(first, a), min(last, b)
                if first >= last:
                    break
            else:
                return False
        return True

    def route(self, start, end, taste=None):
        """The shortest way around the corners of the boxes."""
        boxes, start, end = self.boxes(), Point3(*start), Point3(*end)
        if self.isClear(start, end, boxes):
            return [end]
        spots = [Point3(x + a * (wide + 0.8), y + b * (deep + 0.8), 0) for x, y, wide, deep in boxes for a in (-1, 1) for b in (-1, 1)]
        left = [spot for spot in spots if self.isOpen(spot)]
        ways = [(0.0, 0, start, ())]
        number = 0
        while ways:
            best = min(ways)
            ways.remove(best)
            far, _, spot, way = best
            if way and spot not in left and spot is not end:
                continue
            way += (spot,)
            if spot is end:
                return list(way[1:])
            if spot in left:
                left.remove(spot)
            for other in left + [end]:
                if self.isClear(spot, other, boxes):
                    number += 1
                    ways.append((far + (other - spot).length(), number, other, way))
        return [end]


class ChiefJustice(Crowded):
    """The courtroom. First everybody shoots Toons into the jury box, then they throw evidence on the scale."""

    HEAD_START = 60
    CANNON = 1.9  # How high the barrel turns.
    BARREL = 6
    SPEED = 80
    GRAVITY = 32.0
    TURNS = 15.0
    MOVES = 70.0  # The jury box moves for so long.
    SEATS = 4  # Bots leave the other seats to the players.
    WALLS = ((-3, 12, 9.5, 9.5), (-3, 90, 27, 21), (75, 16, 29, 38.5), (56, 100, 16, 17.5), (-32, -52, 14, 13.5), (32, -52, 14, 13.5))
    ROOM = -76, 74, -36, 104

    def boxes(self):
        if self.boss.state == 'BattleTwo':
            return ()
        gavels = ToontownGlobals.LawbotBossGavelPosHprs[:len(self.boss.gavels or ())]
        return self.WALLS + tuple((x, y, 4.5, 4.5) for x, y, *_ in gavels)

    def isOpen(self, pos):
        left, right, near, far = self.ROOM
        return left < pos[0] < right and near < pos[1] < far and Crowded.isOpen(self, pos)

    # ---- the cannons

    def chairSpot(self, index, time):
        """Where a chair of the jury box is, so many seconds after the round began."""
        g = ToontownGlobals
        first, last = (g.LawbotBossChairRow1PosA, g.LawbotBossChairRow1PosB) if index < 6 else (g.LawbotBossChairRow2PosA, g.LawbotBossChairRow2PosB)
        first, last = Point3(*first), Point3(*last)
        away = Point3(*g.LawbotBossJuryBoxRelativeEndPos) * (1 - min(1, time / self.MOVES))
        return first + (last - first) * (index % 6) / 5.0 - away + Point3(0, 0, 2)

    def aimCannon(self, x, y, index, time):
        """The turn and the angle that hit this chair, and how long the flight takes."""
        flight = 2.5
        for _ in range(3):
            spot = self.chairSpot(index, time + flight)
            far = math.hypot(spot[0] - x, spot[1] - y)
            before = None
            for angle in range(10, 86):
                rad = math.radians(angle)
                flight = (far - self.BARREL * math.cos(rad)) / (self.SPEED * math.cos(rad))
                high = self.CANNON + (self.BARREL + self.SPEED * flight) * math.sin(rad) - self.GRAVITY * flight * flight / 2
                if high >= spot[2]:
                    break
                before = high
            else:
                return None
            if before is not None:
                angle -= (high - spot[2]) / (high - before)
                rad = math.radians(angle)
                flight = (far - self.BARREL * math.cos(rad)) / (self.SPEED * math.cos(rad))
        # The cannons look along the x axis.
        return math.degrees(math.atan2(spot[1] - y, spot[0] - x)), angle, flight

    def inBattleTwo(self):
        toon, boss, began = self.toon, self.boss, now()
        ids = sorted(boss.involvedToons)
        if not boss.cannons or toon.doId not in ids or ids.index(toon.doId) >= len(boss.cannons):
            return
        cannon = boss.cannons[ids.index(toon.doId)]
        x, y = cannon.posHpr[:2]
        toon.setPosHpr(x + 8, y, 0, 90, 0, 0)
        toon.sendCurrentPosition()
        self.free()
        yield from wait(random.uniform(0.3, 2))
        yield from self.run((x + 2.8, y))
        while cannon.avId:
            yield from wait(1)
        toon.stopMoving()
        toon.mind.locked = True
        with toon.air.actingAs(toon.doId):
            cannon.requestEnter()
        aims = [0.0, 10.0]
        try:
            yield from wait(random.uniform(0.5, 1.5))
            while boss.getCannonBallsLeft(toon.doId) > 0 and cannon.avId == toon.doId:
                yield from self.shoot(cannon, aims, began, ids)
        finally:
            if not cannon.isDeleted() and cannon.avId == toon.doId:
                with toon.air.actingAs(toon.doId):
                    cannon.requestLeave()
            toon.setPosHpr(x + 4, y - 3, 0, -90, 0, 0)
            toon.b_setParent(ToontownGlobals.SPRender)
            toon.sendCurrentPosition()
        self.free()
        yield from self.cheer()

    def shoot(self, cannon, aims, began, ids):
        toon, boss = self.toon, self.boss
        x, y = cannon.posHpr[:2]
        chairs = [chair for chair in boss.chairs or () if chair.state != 'ToonJuror']
        if not chairs:
            yield from wait(1)
            return
        ours = [i for i, toonId in enumerate(ids) if toonId not in boss.withoutBots(ids)]
        seated = sum(chair.state == 'ToonJuror' and chair.toonJurorIndex in ours for chair in boss.chairs)
        chair = min(random.sample(chairs, min(3, len(chairs))), key=lambda chair: abs(self.chairSpot(chair.index, now() - began)[1] - y))
        hits = seated < self.SEATS and random.random() < 0.7
        off = 0 if hits else random.choice((-1, 1)) * random.uniform(4, 8)
        while True:
            aim = self.aimCannon(x, y, chair.index, now() - began + 0.4)
            if aim is None:
                return
            goal, near = (max(-55, min(50, aim[0] + off)), max(10, min(85, aim[1]))), True
            for i in (0, 1):
                turn = goal[i] - aims[i]
                step = self.TURNS * 0.4
                near = near and abs(turn) <= step
                aims[i] += max(-step, min(step, turn))
            with toon.air.actingAs(toon.doId):
                cannon.setCannonPosition(*aims)
            yield from wait(0.4)
            if near:
                break
        yield from wait(random.uniform(0.1, 0.8))
        with toon.air.actingAs(toon.doId):
            cannon.setCannonLit(*aims)
        yield from wait(aim[2])
        if hits and boss.chairs and chair.state != 'ToonJuror':
            with toon.air.actingAs(toon.doId):
                boss.hitChair(chair.index, cannon.index)
        yield from wait(1.1)
        with toon.air.actingAs(toon.doId):
            cannon.setLanded()
        yield from wait(random.uniform(0.2, 1))

    # ---- the scale

    def panSpot(self):
        """The pan of the Toons. It goes down when they win."""
        middle = ToontownGlobals.LawbotBossInitialDamage
        share = max(-1, min(1, (self.boss.getBossDamage() - middle) / float(middle)))
        return Point3(5 - 1.9 * share * share, 12, 8.1 - 4.5 * share)

    def hitPower(self):
        return self.boss.weightPerToon.get(self.toon.doId, 1)

    def getEvidence(self):
        toon = self.toon
        toon.go(Point3(random.uniform(46, 60), 81, 0))
        while toon.path:
            yield
        with toon.air.actingAs(toon.doId):
            self.boss.touchWitnessStand()
        yield from wait(random.uniform(0.1, 0.6))

    def stunLawyer(self):
        """A pie stops a Cog for a while."""
        near = [lawyer for lawyer in self.boss.lawyers if not lawyer.stunned and 12 < self.toon.distanceTo(lawyer) < 65
                and self.isClear(self.toon.getPos(), lawyer.getPos(), self.WALLS[:1])]
        if not near:
            return False
        lawyer = random.choice(near)

        def landed():
            if lawyer.isDeleted() or self.boss.state != 'BattleThree':
                return False
            lawyer.hitByToon()
            return True

        yield from self.throw(lawyer.getPos() + Point3(0, 0, 4), ToontownGlobals.PieCodeLawyer, landed)
        return True

    def inBattleThree(self):
        toon = self.toon
        toon.setPosHpr(random.uniform(-24, 18), random.uniform(-20, -6), 0, random.uniform(-40, 40), 0, 0)
        toon.sendCurrentPosition()
        self.free()
        yield from wait(random.uniform(0.3, 3))
        spot = None
        while True:
            if toon.numPies <= 0:
                yield from self.getEvidence()
                spot = None
            if spot is None or random.random() < 0.15:
                spot = Point3(random.uniform(16, 42), random.uniform(-16, 42), 0)
                if not self.isOpen(spot):
                    spot = None
                    yield
                    continue
                toon.go(spot)
                while toon.path:
                    yield
            if (yield from self.helpSomebody()):
                continue
            if random.random() < 0.25 and (yield from self.stunLawyer()):
                continue
            hits = self.mayHit() and random.random() < 0.85
            yield from self.throw(self.panSpot() + Point3(0, 0, random.uniform(-1.5, 1.5)),
                                  ToontownGlobals.PieCodeDefensePan if hits else None, self.hitBoss if hits else None)
            yield from wait(random.uniform(0.2, 2.2))

    def tick(self):
        Room.tick(self)
        aimed = self.boss.aimedAt.pop(self.toon.doId, None)
        if aimed and random.random() < 0.35:
            self.soon(2.6, lambda: self.zap(ToontownGlobals.BossCogLawyerAttack))

    def attacked(self, code, toonId):
        if self.boss.state == 'BattleThree' and code == ToontownGlobals.BossCogAreaAttack:
            self.jumpOver(code)


class ChiefExecutiveOfficer(Crowded):
    """The banquet hall. Everybody serves food to the Cogs first, and later sprays water at the boss from the tables."""

    LAST = 'BattleFour'
    TABLES = ((-55.4, 155.4), (-1, 155.4), (57.1, 155.4), (-29.6, 197.9), (28, 197.9), (-56.6, 238.5), (-1, 238.6),
              (57.1, 238.6), (-31.3, 281.4), (26.4, 281.4), (-56.1, 323.9), (-1, 323.9), (57.1, 323.9))
    CHAIRS = ((12.4, 2.9), (12.4, -2.4), (3, -12.1), (-2.5, -12.1), (-12.4, -2.4), (-12.4, 2.9), (-2.5, 12.4), (3, 12.4))
    WALLS = ((-122, 28, 100, 50), (125, 28, 100, 50))
    BELTS = (-103, 104)
    BELT = 61.8, 124.4  # From here to there.
    BOTTLE = 3.62 + 2.19
    TURNS = 30.0
    REACH = 185
    HURT = 0.5
    BOSS_ROLLS = 13.0

    def __init__(self, toon, bots, boss):
        Room.__init__(self, toon, bots, boss)
        self.table = None
        self.flees = None

    def tables(self):
        return [Point3(*spot, 0) for spot in self.TABLES[:len(self.boss.tables)]]

    def boxes(self):
        half = 10.9 if self.boss.state == 'BattleTwo' else 7.3
        return self.WALLS + tuple((x, y, half, half) for x, y, _ in self.tables())

    def isOpen(self, pos):
        return -104.5 < pos[0] < 105.5 and 20 < pos[1] < 350 and Crowded.isOpen(self, pos)

    def onBelt(self, began, speed, taken):
        """What lies on the belts now: the belt, the place on it, the number and how far it is."""
        first, last = self.BELT
        rides = (last - first) / speed
        gap, round_, time = rides / 4, rides + 0.5, now() - began
        for i in range(4):
            if time < gap * i:
                continue
            rounds, rest = divmod(time - gap * i, round_)
            if rest < rides:
                for belt in (0, 1):
                    if (belt, int(rounds) * 4 + i + 1) not in taken:
                        yield belt, i, int(rounds) * 4 + i + 1, first + speed * rest

    # ---- waiters

    def getFood(self, began, belt):
        toon, boss = self.toon, self.boss
        spot = random.uniform(84, 112)
        yield from self.goThere(Point3(self.BELTS[belt], spot, 0))
        toon.turnTo = 90 if belt == 0 else -90
        while not boss.toonFoodStatus.get(toon.doId):
            for side, i, number, y in self.onBelt(began, 5.0, boss.takenFood):
                if side == belt and abs(y - spot) < 2:
                    with toon.air.actingAs(toon.doId):
                        boss.requestGetFood(belt, i, number)
                    break
            yield

    def goThere(self, spot):
        self.toon.go(spot)
        while self.toon.path and self.flees is None:
            yield

    def hungry(self):
        """The seats of Cogs that want food, and that nobody else is on the way to."""
        taken = [other.inside.table for other in self.bots.toons if isinstance(other.inside, ChiefExecutiveOfficer)]
        for table in self.boss.tables:
            for seat in range(table.numDiners):
                if table.getDinerStatus(seat) in (table.HUNGRY, table.ANGRY) and (table.index, seat) not in taken:
                    yield table, seat

    def inBattleTwo(self):
        toon, boss, began = self.toon, self.boss, now()
        index = boss.involvedToons.index(toon.doId) if self.isPart(toon.doId) else 0
        toon.setPosHpr(-14 + index * 4, 25, 0, 0, 0, 0)
        toon.sendCurrentPosition()
        self.free()
        yield from wait(random.uniform(0.3, 3))
        while True:
            self.table = None
            yield from self.getFood(began, 0 if toon.getX() + random.uniform(-40, 40) < 0 else 1)
            yield from wait(random.uniform(0.2, 1.5))
            while boss.toonFoodStatus.get(toon.doId):
                seats = list(self.hungry())
                if not seats:
                    yield from wait(1)
                    continue
                spot = lambda seat: self.tables()[seat[0].index] + Point3(*self.CHAIRS[seat[1]], 0)
                seat = min(seats, key=lambda seat: toon.distanceTo(spot(seat)) - 50 * (seat[0].getDinerStatus(seat[1]) == seat[0].ANGRY))
                self.table = seat[0].index, seat[1]
                yield from self.goThere(spot(seat))
                with toon.air.actingAs(toon.doId):
                    boss.requestServeFood(*self.table)
                self.table = None
                yield from wait(random.uniform(0.3, 1))
            yield from toon.mind.fidget(random.uniform(0, 3))

    # ---- the boss

    def bossSpot(self):
        """He rolls from table to table."""
        boss, tables = self.boss, self.tables()
        spot = tables[boss.curTable] if 0 <= boss.curTable < len(tables) else Point3(0, 355, 0)
        if boss.movingToTable and 0 <= boss.tableDest < len(tables):
            way = tables[boss.tableDest] - spot
            far = way.length()
            if far > 1:
                spot += way * min(1, max(0, now() - boss.attackedAt - 1.5) * self.BOSS_ROLLS / far)
        return spot

    def hitPower(self):
        return 2

    def freeTable(self):
        """The best table to spray from, if enough of them are left for the players."""
        toon, boss, tables = self.toon, self.boss, self.tables()
        taken = [other.inside.table for other in self.bots.toons if isinstance(other.inside, ChiefExecutiveOfficer)]
        free = [table for table in boss.tables if table.state == 'Free' and not table.avId and table.index not in taken]
        players = [playerId for playerId in boss.withoutBots(boss.involvedToons) if not boss.isToonOnTable(playerId)]
        he = self.bossSpot()
        good = [table for table in free if table.index not in (boss.curTable, boss.tableDest)
                and 18 < (tables[table.index] - he).length() < self.REACH]
        if not good or len(free) <= len(players):
            return None
        return min(good, key=lambda table: (tables[table.index] - he).length() + toon.distanceTo(tables[table.index]) / 2 + random.uniform(0, 30))

    def spray(self, table):
        """Jumps on a table and sprays water until the boss comes, or until this Toon wants to go somewhere else."""
        toon, boss, middle = self.toon, self.boss, self.tables()[table.index]
        way = toon.getPos() - middle
        way.setZ(0)
        way *= 8 / max(1, abs(way[0]), abs(way[1]))
        yield from self.goThere(middle + way)
        if table.state != 'Free' or toon.distanceTo(middle) > 13 or self.flees is not None:
            return
        toon.stopMoving()
        toon.mind.locked = True
        with toon.air.actingAs(toon.doId):
            table.requestControl()
        if table.avId != toon.doId:
            self.free()
            return
        heading, end, hurt = getattr(table, 'pitcherHeading', 0), now() + random.uniform(30, 80), False
        toon.setPosHpr(middle[0], middle[1], 0, heading, 0, 0)
        try:
            yield from wait(2)
            while now() < end and self.flees is None:
                if table.state == 'Flat':
                    if not hurt:
                        hurt = True
                        toon.d_squish(20)
                        boss.damageToon(toon, max(1, int(20 * boss.getDamageMultiplier() * boss.getGroup()[3])))
                    yield
                    continue
                if table.avId != toon.doId:
                    return
                hurt = False
                loads, off = now() + random.uniform(2.5, 5), random.uniform(-1, 1)
                hits = self.mayHit() and random.random() < 0.85
                while table.state == 'Controlled' and self.flees is None:
                    he = self.bossSpot()
                    wanted = math.degrees(math.atan2(-(he[0] - middle[0]), he[1] - middle[1])) + (off if hits else 14 * math.copysign(1, off))
                    turn = (wanted - heading + 180) % 360 - 180
                    if abs(turn) < 1 and now() > loads:
                        break
                    if abs(turn) >= 1:
                        heading += max(-self.TURNS * 0.2, min(self.TURNS * 0.2, turn))
                        table.pitcherHeading = heading
                        table.sendUpdate('setPitcherPos', [0, heading, globalClockDelta.getFrameNetworkTime()])
                    yield from wait(0.2)
                else:
                    continue
                self.fire(table, middle, heading, he, hits)
                yield from wait(random.uniform(0.8, 2))
        finally:
            zapped = self.flees == 'zapped'
            if table.avId == toon.doId and not table.isDeleted():
                with toon.air.actingAs(toon.doId):
                    table.requestFree(1 if zapped else 0)
            angle = math.radians(heading)
            toon.setPosHpr(middle[0] + math.sin(angle) * 10, middle[1] - math.cos(angle) * 10, 0, heading, 0, 0)
        yield from wait(1.5)
        toon.sendCurrentPosition()
        self.free()

    def fire(self, table, middle, heading, he, hits):
        toon, boss, angle = self.toon, self.boss, math.radians(heading)
        ahead = Point3(-math.sin(angle), math.cos(angle), 0)
        start = middle + ahead * 0.8 + Point3(0, 0, self.BOTTLE)
        far = max(5, (he - middle).length() - 5.5) if hits else 90
        end = start + ahead * far
        table.sendUpdate('firingWater', [*start, *end])
        if hits and self.hitBoss():
            table.sendUpdate('waterHitBoss', [table.index])

    def getToonup(self):
        """The belts bring treats now."""
        toon, boss, tries = self.toon, self.boss, 0
        shut = boss.doneOvertimeOneAttack, boss.doneOvertimeTwoAttack
        while tries < 3 and self.flees is None:
            tries += 1
            treats = [treat for treat in self.onBelt(boss.toonupsSince, 1.0, boss.toonupsGranted) if not shut[treat[0]] and 80 < treat[3] < 108]
            if not treats:
                return
            belt, i, number, y = min(treats, key=lambda treat: toon.distanceTo(Point3(self.BELTS[treat[0]], treat[3], 0)))
            yield from self.goThere(Point3(self.BELTS[belt], y + 8, 0))
            end = now() + 12
            while now() < end and self.flees is None:
                here = next((treat[3] for treat in self.onBelt(boss.toonupsSince, 1.0, boss.toonupsGranted) if treat[0] == belt and treat[2] == number), None)
                if here is None:
                    break
                if abs(here - toon.getY()) < 2:
                    with toon.air.actingAs(toon.doId):
                        boss.requestGetToonup(belt, i, number)
                    break
                yield
            yield from wait(random.uniform(0.3, 1))

    def inBattleFour(self):
        toon, boss = self.toon, self.boss
        toon.setPosHpr(random.uniform(-26, 26), random.uniform(95, 125), 0, random.uniform(-30, 30), 0, 0)
        toon.sendCurrentPosition()
        self.free()
        yield from wait(random.uniform(0.3, 3))
        while True:
            self.table, fled, self.flees = None, self.flees, None
            hurt = toon.getHp() < toon.getMaxHp() * self.HURT and not any(player.getHp() < player.getMaxHp() * 0.6 for player in self.players())
            table = self.freeTable()
            if fled == 'runs':
                yield from self.wander()
            elif hurt and random.random() < 0.6:
                yield from self.getToonup()
            elif table:
                self.table = table.index
                yield from self.spray(table)
            else:
                yield from self.wander()
                yield from toon.mind.fidget(random.uniform(0.5, 3))
            yield

    def wander(self):
        toon = self.toon
        spot = Point3(max(-90, min(90, toon.getX() + random.uniform(-45, 45))), max(92, min(340, toon.getY() + random.uniform(-45, 45))), 0)
        if self.isOpen(spot):
            yield from self.goThere(spot)

    def attacked(self, code, toonId):
        boss, toon, g, luck = self.boss, self.toon, ToontownGlobals, random.random()
        if boss.state != 'BattleFour':
            return
        onTable = boss.isToonOnTable(toon.doId)
        if code == g.BossCogMoveAttack:
            if onTable and boss.getToonTableIndex(toon.doId) == boss.tableDest and luck < 0.8:
                self.soon(random.uniform(0.8, 2.6), lambda: self.flee('runs'))
        elif code == g.BossCogGearDirectedAttack and toonId == toon.doId:
            if luck < 0.45:
                self.soon(2, lambda: self.hurtBy(code))
        elif code == g.BossCogGolfAttack and toonId == toon.doId:
            if luck < 0.4:
                self.soon(3, lambda: self.hurtBy(code))
            else:
                self.soon(random.uniform(1.2, 2.2), lambda: self.flee('runs'))
        elif code == g.BossCogGolfAreaAttack and luck < 0.25:
            self.soon(4.1, lambda: self.hurtBy(code))
        elif code == g.BossCogRecoverDizzyAttack and luck < 0.3 and toon.distanceTo(self.bossSpot()) < 30:
            self.soon(1.9, lambda: self.hurtBy(code))

    def flee(self, why):
        self.flees = why

    def hurtBy(self, code):
        if self.boss.isToonOnTable(self.toon.doId):
            self.flees = 'zapped'
        self.zap(code)

    def reset(self):
        Room.reset(self)
        self.table = self.flees = None


ROOMS = {'s': VicePresident, 'm': ChiefFinancialOfficer, 'l': ChiefJustice, 'c': ChiefExecutiveOfficer}
