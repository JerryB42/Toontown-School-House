"""How a bot Toon works a crane in the fight against the C.F.O.

The player's game that works a crane does all the physics itself and only tells the others what happens. For bots, the
server does that: the magnet hangs on its cable like a pendulum, and whoever moves the crane back and forth at the right
moments swings it higher and higher, until a letting go throws the goon or the safe at the head of the boss.
"""
import math
import random

from direct.distributed.ClockDelta import globalClockDelta
from panda3d.core import Point3, Vec3

from toontown.toon.BotTimeAI import now, wait
from toontown.toonbase import ToontownGlobals

GRAVITY = 32.0
HINGE_Y, HINGE_Z = -17.6, 38.5  # Seen from the crane, where the arm turns.
CONTROLS_Y = -4.9
CABLE = 20.0
NEAREST, FARTHEST, TURNS = 8.0, 25.0, 45.0  # How far the crane goes along the arm, and how far the arm turns.
THROW = 1.5  # Things fly away so much faster than the magnet swings.
GRIP = 4.0  # From the end of the cable to where things stick.
MIDDLE = 4.0  # The middle of a goon or a safe is that high above its feet.
GRABS = 5.5
SEND_SECONDS = 0.2
STEP = 1.0 / 60
ENOUGH = 27  # Nobody swings faster than this at the lowest point.
SWING_AGAIN = 26  # After so many seconds, a bot lets go even if that will not hit anything.


class Magnet:
    """The end of the cable, seen from the hinge. All sizes in feet, all angles in degrees."""

    def __init__(self):
        self.h, self.y = 0.0, 20.0
        self.pos = Point3(0, 20, -1 - CABLE)
        self.speed = Vec3(0, 0, 0)

    def top(self):
        angle = math.radians(self.h)
        return Point3(-math.sin(angle) * self.y, math.cos(angle) * self.y, -1)

    def step(self, dt, turns=0.0, slides=0.0):
        self.h = max(-TURNS, min(TURNS, self.h + turns * dt))
        self.y = max(NEAREST, min(FARTHEST, self.y + slides * dt))
        top, old = self.top(), Point3(self.pos)
        self.speed.setZ(self.speed[2] - GRAVITY * dt)
        self.speed *= 1 - 0.1 * dt
        way = old + self.speed * dt - top
        if way.length() > CABLE:
            way *= CABLE / way.length()
        self.pos = top + way
        self.speed = (self.pos - old) / dt

    def links(self):
        """What the players' games want to know about the cable."""
        top = self.top()
        top.setZ(0)
        return [tuple(top + (self.pos - top) * ((i + 1) / 3.0)) for i in range(3)]

    def held(self, below):
        """The feet of something that sticks to the magnet."""
        way = self.pos - self.top()
        way.normalize()
        return self.pos + way * (GRIP + below)


def flies(feet, speed, head, body, seconds=2.5):
    """Where something hits the boss that flies away now: a part of him ('head', 'body' or None), the time, and how
    straight it hits. The places of his parts are the middles, with their radius as the fourth number."""
    pos, speed = Point3(feet[0], feet[1], feet[2] + MIDDLE), Vec3(speed)
    for i in range(int(seconds / STEP)):
        speed.setZ(speed[2] - GRAVITY * STEP)
        pos += speed * STEP
        if pos[2] < MIDDLE - HINGE_Z:
            return None, i * STEP, 0
        for name, part in (('head', head), ('body', body)):
            if (pos - Point3(*part[:3])).length() < part[3] + MIDDLE:
                way = Vec3(speed)
                way.normalize()
                return name, i * STEP, way[1]
    return None, seconds, 0


def pump(magnet, speed):
    """How to move the crane so that the magnet swings higher."""
    ahead, energy = magnet.pos[1] - magnet.top()[1], magnet.speed.lengthSquared() / 2 + GRAVITY * (magnet.pos[2] + 1 + CABLE)
    if energy > ENOUGH ** 2 / 2:
        return 0
    return -speed if ahead > 0 else speed


class Operator:
    """One bot at the controls of one crane."""

    def __init__(self, room, crane):
        self.room, self.crane, self.toon, self.boss = room, crane, room.toon, room.boss
        self.home = Point3(*ToontownGlobals.CashbotBossCranePosHprs[crane.index][:3])
        self.heading = ToontownGlobals.CashbotBossCranePosHprs[crane.index][3]
        self.magnet = Magnet()
        self.skill = random.Random('%s-crane' % self.toon.character.seed).triangular(0.1, 1, 0.6)
        self.held = None  # What sticks to the magnet.
        self.last = now()
        self.nextSend, self.changes, self.moved = 0, 0, (0, 0)

    # ---- places

    def world(self, x, y, z=0):
        """A place in the room, from one that is seen from the crane."""
        angle = math.radians(self.heading)
        return Point3(self.home[0] + x * math.cos(angle) - y * math.sin(angle),
                      self.home[1] + x * math.sin(angle) + y * math.cos(angle), z)

    def local(self, pos):
        angle = math.radians(self.heading)
        x, y = pos[0] - self.home[0], pos[1] - self.home[1]
        return Point3(x * math.cos(angle) + y * math.sin(angle), y * math.cos(angle) - x * math.sin(angle), pos[2])

    def way(self, pos):
        """Where the arm must point and how far the crane must go to be over a place, and how much is missing then."""
        spot = self.local(pos)
        x, y = spot[0], spot[1] - HINGE_Y
        h, far = math.degrees(math.atan2(-x, y)), math.hypot(x, y)
        h, far = max(-TURNS, min(TURNS, h)), max(NEAREST, min(FARTHEST, far))
        angle = math.radians(h)
        return h, far, math.hypot(-math.sin(angle) * far - x, math.cos(angle) * far - y)

    def parts(self):
        """The head and the body of the boss, seen from the hinge."""
        middle = self.local(self.boss.getPos())
        low = self.boss.attackCode in (ToontownGlobals.BossCogDizzy, ToontownGlobals.BossCogDizzyNow)
        x, y = middle[0], middle[1] - HINGE_Y
        return (x, y, (15.7 if low else 20.0) - HINGE_Z, 3.0), (x, y, (6.3 if low else 10.6) - HINGE_Z, 7.0)

    # ---- moving

    def tick(self, turns=0.0, slides=0.0):
        """Moves the crane since the last time."""
        time = now()
        steps = int(min(time - self.last, 0.5) / STEP)
        self.last = time if time - self.last > 0.5 else self.last + steps * STEP
        if (turns, slides) != self.moved:
            self.moved = turns, slides
            self.changes = self.changes + 1 & 255
        for _ in range(steps):
            self.magnet.step(STEP, turns, slides)
        self.send()

    def send(self):
        if now() < self.nextSend:
            return
        self.nextSend = now() + SEND_SECONDS - 0.02
        self.crane.sendUpdate('setCablePos', [self.changes, self.magnet.y, self.magnet.h, self.magnet.links(),
                                              globalClockDelta.getFrameNetworkTime()])

    def stands(self):
        """Whether this Toon still works the crane."""
        return not self.crane.isDeleted() and self.crane.avId == self.toon.doId and self.boss.state == 'BattleThree'

    def moveTo(self, h, y, close=0.6):
        """Turns the arm and slides the crane, as somebody does who holds arrow keys."""
        magnet = self.magnet
        while self.stands():
            turns, slides = h - magnet.h, y - magnet.y
            if abs(turns) < 1.5 * close and abs(slides) < close:
                self.tick()
                return
            self.tick(math.copysign(min(20, abs(turns) * 10), turns) if abs(turns) >= 1 else 0,
                      math.copysign(min(10, abs(slides) * 10), slides) if abs(slides) >= 0.4 else 0)
            yield

    # ---- things

    def grab(self, thing):
        """Goes over a goon or a safe and picks it up. Returns whether it did."""
        end = now() + 14
        while self.stands() and now() < end and self.isGood(thing):
            h, y, missing = self.way(thing.getPos())
            yield from self.moveTo(h, y)
            if not self.stands() or not self.isGood(thing):
                return False
            # The magnet still swings a little. It takes whatever comes close enough.
            spot = self.magnet.pos
            pos = self.local(thing.getPos())
            if math.hypot(spot[0] - pos[0], spot[1] + HINGE_Y - pos[1]) < GRABS + missing:
                with self.toon.air.actingAs(self.toon.doId):
                    thing.requestGrab()
                if thing.state == 'Grabbed' and thing.avId == self.toon.doId:
                    self.held = thing
                    self.changes = self.changes + 1 & 255
                    return True
                return False
            self.tick()
            yield
        return False

    def isGood(self, thing):
        return not thing.isDeleted() and thing.state in self.room.CAN_GRAB

    def below(self, thing):
        """How far the feet of a thing hang under the magnet."""
        return 8.2 if thing in self.boss.safes else 2.2 * thing.scale

    def power(self, thing):
        """How much a good throw with this hurts."""
        if thing in self.boss.safes:
            return 50 if self.boss.attackCode == ToontownGlobals.BossCogDizzy else 0
        return int(25 * thing.scale)

    def swing(self):
        """Swings the magnet until letting go hits the head, and lets go."""
        thing, magnet = self.held, self.magnet
        end, soonest = now() + SWING_AGAIN, now() + random.uniform(2, 6)
        yield from self.moveTo(random.uniform(-1.5, 1.5), random.uniform(10, 16), close=2)
        while self.stands() and thing.state == 'Grabbed' and now() < end:
            self.tick(0, pump(magnet, 11))
            if now() > soonest and magnet.speed[1] > 0:
                head, body = self.parts()
                part, _, straight = flies(magnet.held(self.below(thing)), magnet.speed * THROW, head, body)
                if part == 'head' and straight > 0.6:
                    late = abs(random.gauss(0, 0.22)) * (1.4 - self.skill)
                    until = now() + late
                    while now() < until:
                        self.tick(0, pump(magnet, 11))
                        yield
                    break
            yield
        if not self.stands() or thing.state != 'Grabbed':
            self.held = None
            return
        self.held = None
        self.changes = self.changes + 1 & 255
        with self.toon.air.actingAs(self.toon.doId):
            thing.requestDrop()
        if thing.state == 'Dropped':
            yield from self.fall(thing)

    def fall(self, thing):
        """A thing flies through the room. The magnet goes on swinging."""
        magnet, toon, air = self.magnet, self.toon, self.toon.air
        pos, speed = magnet.held(self.below(thing)), magnet.speed * THROW
        speed[0] = max(-40, min(40, speed[0]))
        last, floor, hit = now(), -HINGE_Z, False
        heading = self.heading
        end = now() + 6
        while not thing.isDeleted() and thing.state == 'Dropped' and thing.avId == toon.doId and now() < end:
            time = now()
            head, body = self.parts()
            while last < time and pos[2] > floor:
                last += STEP
                speed[2] -= GRAVITY * STEP
                pos += speed * STEP
                middle = Point3(pos[0], pos[1], pos[2] + MIDDLE)
                for part in (head, body):
                    away = middle - Point3(*part[:3])
                    if away.length() < part[3] + MIDDLE and speed.dot(away) < 0:
                        if part is head and not hit:
                            hit = True
                            if self.strikes(thing, speed[1] / max(speed.length(), 0.01)):
                                return
                        away.normalize()
                        speed -= away * speed.dot(away) * 1.25
                        speed *= 0.7
            pos[2] = max(pos[2], floor)
            self.show(thing, pos, heading)
            if self.stands():
                self.tick()
            if pos[2] <= floor:
                break
            yield
        if thing.isDeleted() or thing.state != 'Dropped' or thing.avId != toon.doId:
            return
        with air.actingAs(toon.doId):
            thing.hitFloor()
        speed[2], last, end = 0, now(), now() + 1
        while not thing.isDeleted() and thing.state == 'SlidingFloor' and thing.avId == toon.doId:
            dt, last = now() - last, now()
            pos += speed * dt
            speed *= max(0, 1 - 3 * dt)
            self.show(thing, pos, heading)
            if self.stands():
                self.tick()
            if now() > end:
                spot = self.inRoom(pos)
                with air.actingAs(toon.doId):
                    thing.requestFree(spot[0], spot[1], 0, heading % 360)
                return
            yield

    def inRoom(self, pos):
        """A place in the room for one that is seen from the hinge, and never one behind the walls or in the boss."""
        spot = self.world(pos[0], pos[1] + HINGE_Y, pos[2] + HINGE_Z)
        middle = self.boss.getPos()
        x, y = spot[0] - middle[0], spot[1] - middle[1]
        far = math.hypot(x, y) or 1
        right = max(13.0, min(43.0, far)) / far if spot[2] < 3 else min(43.0, far) / far
        return Point3(middle[0] + x * right, middle[1] + y * right, spot[2])

    def show(self, thing, pos, heading):
        spot = self.inRoom(pos)
        thing.setPosHpr(spot[0], spot[1], spot[2], heading, 0, 0)
        thing.sendUpdate('setSmPosHpr', [spot[0], spot[1], spot[2], heading % 360, 0, 0,
                                         globalClockDelta.getFrameNetworkTime()])

    def strikes(self, thing, straight):
        """The thing hits the head. Returns whether that was its end."""
        room, boss, isSafe = self.room, self.boss, thing in self.boss.safes
        dizzy = boss.attackCode == ToontownGlobals.BossCogDizzy
        if straight < (ToontownGlobals.CashbotBossSafeKnockImpact if isSafe else ToontownGlobals.CashbotBossGoonImpact):
            return False
        if isSafe and not boss.heldObject and not dizzy:
            return False  # That would only give him a helmet.
        room.force = self.power(thing)
        if not boss.heldObject and not room.mayHit():
            return False
        before = boss.getBossDamage()
        with self.toon.air.actingAs(self.toon.doId):
            thing.hitBoss(min(1.0, straight))
        boss.botDamage += max(0, boss.getBossDamage() - before)
        return not isSafe

    # ---- the plan

    def nextThing(self):
        """What to pick up now, or None if nothing good is near."""
        boss, room = self.boss, self.room
        dizzy = boss.attackCode == ToontownGlobals.BossCogDizzy
        goons = [goon for goon in boss.goons or () if goon.state == 'Stunned']
        things = [safe for safe in boss.safes or () if safe.index] if boss.heldObject or dizzy else []
        good = []
        for thing in things + goons:
            room.force = self.power(thing)
            if not self.isGood(thing) or thing in goons and boss.heldObject or not boss.heldObject and not room.mayHit():
                continue
            missing = self.way(thing.getPos())[2]
            if missing < (6.5 if thing in things else 4):
                good.append(thing)
        return min(good, key=lambda thing: abs(self.way(thing.getPos())[0] - self.magnet.h), default=None)

    def work(self, seconds):
        """Works the crane for a while, or until somebody else wants to have it."""
        end, idle = now() + seconds, now()
        yield from wait(random.uniform(0.6, 1.5))
        self.last = now()
        while self.stands() and not self.room.wantsCraneBack(self.crane):
            thing = self.nextThing()
            if thing:
                if (yield from self.grab(thing)):
                    yield from self.swing()
                    if random.random() < 0.25 * self.toon.mind.who.chatty:
                        self.room.say()
                    if now() > end:
                        return
                idle = now()
            elif now() > idle + 30 or now() > end:
                return
            elif random.random() < 0.02:
                yield from self.moveTo(random.uniform(-40, 40), random.uniform(12, 23))
            self.tick()
            yield
