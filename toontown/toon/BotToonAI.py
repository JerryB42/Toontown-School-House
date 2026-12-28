"""A Toon that the server plays: it walks a street, says things from the SpeedChat menu and fights Cogs.

This is its body. BotMindAI decides what it does, BotToonsAI who comes and how many. Players' games see an ordinary Toon.
"""
import math
import random

from direct.distributed.ClockDelta import globalClockDelta
from panda3d.core import NodePath, Point3
from panda3d.direct import DCPacker

from otp.otpbase import OTPGlobals
from otp.otpbase.OTPGlobals import AccessFull
from toontown.battle import BotFighterAI
from toontown.battle.BattleBase import BattleBase
from toontown.toon import BotMindAI, BotOrders, Experience, InventoryBase
from toontown.toon.DistributedToonAI import DistributedToonAI
from toontown.toonbase import GameBalance, ToontownGlobals

RUN_SPEED = OTPGlobals.ToonForwardSpeed  # As fast as the players.
SPEEDS_UP = 90.0
LOOKS_AHEAD = 8.0
JUMP_FORCE = 24.0
GRAVITY = 64.348
CLOSE_ENOUGH = 2.5
SEND_SECONDS = 0.1
TELEPORT_IN_SECONDS = 2.8
TELEPORT_OUT_SECONDS = 3.6
TUNNEL_IN_SECONDS = 3.9
TUNNEL_OUT_SECONDS = 3.4
SAD_SECONDS = 5.5
SPEAK_GAP = 5.0
# Their setters would start timers for catalogs that nobody reads.
SKIPPED_FIELDS = ('setDNAString', 'setCatalogSchedule', 'setDeliverySchedule', 'setGiftSchedule', 'setAwardSchedule')

WON = (301, 302, 304, 506, 1408)
WON_TOGETHER = (301, 302, 304, 505, 506, 1405, 1408)
TIRED = (410, 1414, 207)


def turnBetween(old, new):
    return (new - old + 180) % 360 - 180


class BotToonAI(DistributedToonAI):
    isBot = True

    def __init__(self, air, bots, character):
        DistributedToonAI.__init__(self, air)
        self.bots = bots
        self.character = character
        self.path = []
        self.turnTo = None
        self.running = False
        self.speed = 0
        self.hurry = 1.0  # More than 1 when it has to keep up with somebody who sprints.
        self.turnRate = 0
        self.pace = None
        self.isTight = False
        self.nextSend = 0
        self.jumped = None
        self.stuckSince = None
        self.goneAt = None
        self.lastWords = 0
        self.toSay = None
        self.fighter = None
        self.fightSpot = None
        self.besideOther = None  # In a Cog HQ: its spot in the last fight, and the one of the player it is with.
        self.foughtInside = False
        self.standsOn = None
        self.withPlayer = self.withOthers = False
        self.inside = None  # The Cog building it is in.
        self.doId = GameBalance.BOT_FIRST_ID + character.number
        self.__becomeCharacter()
        self.mind = BotMindAI.BotMindAI(self, bots)

    def __becomeCharacter(self):
        packer = DCPacker()
        for index in range(self.dclass.getNumInheritedFields()):
            field = self.dclass.getInheritedField(index)
            if field.isRequired() and field.hasDefaultValue() and field.getName() not in SKIPPED_FIELDS:
                packer.setUnpackData(field.getDefaultValue())
                packer.beginUnpack(field)
                field.receiveUpdate(packer, self)
                packer.endUnpack()
        who = self.character
        self.setName(who.name)
        who.dress(self.dna)
        self.setMaxHp(who.laff)
        self.setHp(who.laff)
        self.setTrackAccess(list(who.tracks))
        self.experience = Experience.Experience(None, self)
        self.experience.experience = list(who.experience)
        self.setMaxCarry(who.carry)
        self.inventory = InventoryBase.InventoryBase(self)
        self.inventory.maxOutInv(1, 0)
        self.gagAsk = None  # The player who asked for a kind of gag, and its track.
        self.cogAsk = None  # The player who asked to attack a Cog, and that Cog. It ends with the Cog.
        self.setTutorialAck(1)
        # Its Cog disguises, which only show in the lobbies of the bosses.
        rank = max(0, min(7, (who.laff - 45) // 11))
        self.setCogTypes([rank] * 4)
        self.setCogLevels([rank + who.number % 4] * 4)

    # ---- not a player

    def isPlayerControlled(self):
        return False

    def getGameAccess(self):
        return AccessFull

    def _doPlayerEnter(self):
        pass

    def _doPlayerExit(self):
        pass

    def _announceArrival(self):
        pass

    def _announceExit(self):
        pass

    def getNPCFriendsDict(self):
        # Sent to players when this Toon appears, as a list of pairs.
        return list(self.NPCFriendsDict.items())

    def getKartAccessoriesOwned(self):
        return self.accessories

    # ---- coming and going

    def appear(self, pos, heading, zoneId, parent=ToontownGlobals.SPRender):
        """Enters the game without any show; the mind does the rest."""
        self.generateWithRequiredAndId(self.doId, self.air.districtId, zoneId)
        self.setPosHpr(pos[0], pos[1], pos[2], heading, 0, 0)
        self.b_setParent(parent)
        self.sendCurrentPosition()
        # Whispers go to the owner of a Toon, which is the player's game for all others.
        self.air.setOwner(self.doId, self.air.ourChannel)

    def b_setParent(self, parentToken):
        self.standsOn = parentToken
        DistributedToonAI.b_setParent(self, parentToken)

    def startMoving(self):
        self.nextSend = 0
        self.startPosHprBroadcast(period=SEND_SECONDS)

    def wantSmoothPosBroadcastTask(self):
        # A separate timer would send positions between two steps, and the players would see it stutter.
        return False

    def stopMoving(self):
        self.path = []
        self.turnTo = None
        self.running = False
        self.jumped = None
        self.stopPosHprBroadcast()

    def leave(self, seconds=TELEPORT_OUT_SECONDS, state='TeleportOut'):
        if self.goneAt is None:
            self.stopMoving()
            self.b_setAnimState(state, 1)
            self.goneAt = globalClock.getFrameTime() + seconds

    def tunnelIn(self, tunnel):
        """Comes running out of a tunnel, as players do. Takes TUNNEL_IN_SECONDS."""
        _, pos, heading = tunnel
        side = random.uniform(-3, 3)
        self.b_setAnimState('run', 1)
        self.sendUpdate('setTunnelIn', [globalClockDelta.getRealNetworkTime(), side, pos[0], pos[1], pos[2], heading])
        angle = math.radians(heading)
        return Point3(pos[0] + math.cos(angle) * side - math.sin(angle) * 5,
                      pos[1] + math.sin(angle) * side + math.cos(angle) * 5, pos[2])

    def tunnelOut(self, tunnel):
        """Runs into a tunnel and is gone after TUNNEL_OUT_SECONDS."""
        _, pos, heading = tunnel
        x, y, angle = self.getX() - pos[0], self.getY() - pos[1], math.radians(heading)
        self.stopMoving()
        self.b_setAnimState('run', 1)
        self.sendUpdate('setTunnelOut', [globalClockDelta.getRealNetworkTime(),
                                         max(-6, min(6, x * math.cos(angle) + y * math.sin(angle))),
                                         -x * math.sin(angle) + y * math.cos(angle), pos[0], pos[1], pos[2], heading])
        self.goneAt = globalClock.getFrameTime() + TUNNEL_OUT_SECONDS

    def delete(self):
        self.stopPosHprBroadcast()
        self.fighter = None
        DistributedToonAI.delete(self)

    # ---- talking

    def say(self, phrases, delay=0):
        """Says one of these SpeedChat lines, unless this Toon just said something."""
        now = globalClock.getFrameTime()
        if now + delay - self.lastWords >= SPEAK_GAP:
            self.lastWords = now + delay
            self.toSay = (now + delay, random.choice(phrases))

    def __speak(self, now):
        if self.toSay and now >= self.toSay[0]:
            self.sendUpdate('setSC', [self.toSay[1]])
            self.toSay = None

    def sendEmote(self, number):
        self.sendUpdate('setEmoteState', [number, 1, globalClockDelta.getFrameNetworkTime()])

    # ---- what players' games send to it

    def setWhisperSCFrom(self, fromId, phrase):
        self.bots.friends.whispered(self, self.air.getAvatarIdFromSender(), phrase)

    def __notAnOrder(self, *args):
        """Bot Toons only understand the lines of their whisper panel."""

    setWhisperSCEmoteFrom = setWhisperFrom = setWhisperWLFrom = __notAnOrder
    setWhisperSCCustomFrom = setWhisperSCToontaskFrom = __notAnOrder

    def battleSOS(self, requesterId):
        self.bots.friends.whispered(self, self.air.getAvatarIdFromSender(), BotOrders.HELP)

    def teleportQuery(self, requesterId):
        self.bots.friends.visit(self, self.air.getAvatarIdFromSender())

    def distanceTo(self, thing):
        pos = thing.getPos() if hasattr(thing, 'getPos') else thing
        return math.hypot(pos[0] - self.getX(), pos[1] - self.getY())

    # ---- every tick

    def step(self, dt):
        now = globalClock.getFrameTime()
        self.__speak(now)
        if self.goneAt is not None:
            if now >= self.goneAt:
                self.bots.remove(self)
            return
        if self.getBattleId() > 0:
            self.__fight(now)
            return
        if self.fighter:
            self.__leaveFight(now)
            return
        self.mind.step(now)
        if self.goneAt is None and not self.mind.locked and self.getBattleId() <= 0:
            self.__move(now, dt)

    # ---- moving like somebody at a keyboard

    def go(self, pos, pace=None):
        """Runs to pos. The path is empty again when it is there, or when there is no way. Somebody who runs beside
        another Toon has a pace, and always the same taste, because it looks for its way again and again."""
        self.path = self.ground.route(self.getPos(), pos, random.random() if pace is None else self.character.number)
        self.pace = pace
        self.turnTo = None

    def stop(self):
        self.path = []
        self.running = False

    def jump(self):
        if self.jumped is None:
            self.jumped = globalClock.getFrameTime()
            self.b_setAnimState('jumpAirborne', 1)

    def isInAir(self):
        return self.jumped is not None

    def __move(self, now, dt):
        ground = self.ground
        heading, stride = self.getH(), 0
        x, y = self.getX(), self.getY()
        if self.path:
            aim = self.__aim(x, y)
        if self.path:
            wanted = math.degrees(math.atan2(-(aim[0] - x), aim[1] - y))
            error = turnBetween(heading, wanted)
            heading += self.__turnStep(error, dt, 1 + min(1, abs(error) / 60))
            # Somebody who stands still turns around first. Somebody who runs makes a bow, a little slower.
            most = 60 if not self.running or self.isTight else 125 if self.pace is None else 181
            running = abs(error) < most
            if running and not self.running:
                self.speed = RUN_SPEED * self.hurry * 0.6
            self.running = running
            most = RUN_SPEED * (1 - 0.45 * min(1, max(0, abs(error) - 35) / 55)) if running else 0
            most *= max(self.hurry, self.pace or 1) if self.hurry > 1 else self.pace or 1
            self.speed += max(-SPEEDS_UP * dt, min(SPEEDS_UP * dt, most - self.speed))
            far = math.hypot(self.path[-1][0] - x, self.path[-1][1] - y) if len(self.path) == 1 else 99
            stride = min(self.speed * dt, far) if running else 0
        else:
            self.running, self.speed = False, 0
            if self.turnTo is not None:
                error = turnBetween(heading, self.turnTo)
                heading += self.__turnStep(error, dt, 1)
                if abs(error) < 1:
                    self.turnTo = None
            else:
                self.turnRate = 0
        if stride:
            angle = math.radians(heading)
            newX, newY = x - math.sin(angle) * stride, y + math.cos(angle) * stride
            if ground.isOpen((newX, newY)) or not ground.isOpen((x, y)):
                x, y = newX, newY
                self.stuckSince = None
            else:
                self.stuckSince = self.stuckSince or now
                error = turnBetween(heading, wanted)
                beside = self.__slideAlong(x, y, heading, error, stride) if now < self.stuckSince + 0.8 else None
                heading += max(-300 * dt, min(300 * dt, error))
                if beside:
                    x, y = beside
                else:
                    self.running = False  # Ran into something: turns on the spot.
                if now > self.stuckSince + 0.8:
                    # That does not help, so it looks for another way.
                    self.stuckSince = None
                    end = self.path[-1]
                    x, y = ground.pos(ground.nearest(Point3(x, y, 0))).getXy()
                    self.path = ground.route(Point3(x, y, 0), end, random.random())
            if self.running and self.jumped is None and random.random() < self.character.jumpy * 0.35 * dt:
                self.jump()
        self.setPosHpr(x, y, self.__height(ground.heightAt((x, y)), now), heading, 0, 0)
        zoneId = self.inside.zoneId if self.inside else self.street.zoneAt((x, y))
        if zoneId:
            self.moveToZone(zoneId)
        if now >= self.nextSend and self.posHprBroadcastStarted():
            self.nextSend = now + SEND_SECONDS - 0.02
            self.d_broadcastPosHpr()

    def __slideAlong(self, x, y, heading, error, stride):
        """Where a wall leads somebody who runs along it, or None."""
        side = 1 if error > 0 else -1
        for turn in (20, 45, 70, -20, -45):
            angle = math.radians(heading + turn * side)
            spot = x - math.sin(angle) * stride * 0.8, y + math.cos(angle) * stride * 0.8
            if self.ground.isOpen(spot):
                return spot
        return None

    def __aim(self, x, y):
        """Where it runs to right now: a little ahead on its way, so that it cuts the corners in a bow."""
        path, straight = self.path, getattr(self.ground, 'isStraight', None)
        far = math.hypot(path[0][0] - x, path[0][1] - y)
        self.isTight = False
        while far < CLOSE_ENOUGH:
            if len(path) > 1 and far > 0.8 and straight and not straight((x, y, path[0][2]), path[1]):
                # A gap in a wall: it has to go all the way to the corner first.
                self.isTight = True
                return path[0]
            path.pop(0)
            if not path:
                return None
            far = math.hypot(path[0][0] - x, path[0][1] - y)
        if len(path) == 1 or far >= LOOKS_AHEAD or not straight:
            return path[0]
        corner, after = path[0], path[1]
        leg = max(0.01, math.hypot(after[0] - corner[0], after[1] - corner[1]))
        share = min(1, (LOOKS_AHEAD - far) / leg)
        aim = Point3(corner[0] + (after[0] - corner[0]) * share, corner[1] + (after[1] - corner[1]) * share, corner[2])
        if not straight((x, y, corner[2]), aim):
            return corner
        if far < LOOKS_AHEAD * 0.5:
            path.pop(0)
        return aim

    def __turnStep(self, error, dt, hurry):
        """How far it turns in this step. It does not start or stop turning all at once."""
        most = self.character.turnSpeed * hurry
        wanted = max(-most, min(most, error * 5))
        self.turnRate += max(-900 * dt, min(900 * dt, wanted - self.turnRate))
        step = self.turnRate * dt
        return error if step * error > 0 and abs(step) > abs(error) else step

    def __height(self, floor, now):
        if floor is None:
            floor = self.getZ() if self.jumped is None else -0.5
        if self.jumped is None:
            return floor
        seconds = now - self.jumped
        up = JUMP_FORCE * seconds - GRAVITY * seconds * seconds / 2
        if up > 0 or seconds < 0.1:
            return floor + max(0, up)
        self.jumped = None
        self.b_setAnimState('Happy', 1)
        return floor

    def moveToZone(self, zoneId):
        if zoneId and zoneId != self.zoneId:
            self.b_setLocation(self.air.districtId, zoneId)

    # ---- fighting

    def join(self, battle):
        """Joins a fight. Returns whether that worked."""
        battle.signupToon(self.doId, *self.getPos())
        if self.doId not in battle.toons:
            return False
        self.b_setAnimState('off', 1)
        if not self.isWithLeader():
            self.moveToZone(battle.zoneId)
        return True

    def isWithLeader(self):
        """Whether it runs after a player in a factory or such."""
        return bool(self.inside) and self.mind.leader is not None

    def meet(self, cog):
        """Runs into a Cog. Returns whether that started a fight."""
        pos = self.bots.cogPos(cog)
        self.stop()
        # As players do: the fight moves the Toon from now on, and afterwards it stands and runs again.
        self.b_setAnimState('off', 1)
        with self.air.actingAs(self.doId):
            cog.requestBattle(pos[0], pos[1], pos[2], self.getH() + 180, 0, 0)
        if self.getBattleId() <= 0:
            self.b_setAnimState('Happy', 1)
        return self.getBattleId() > 0

    def __fight(self, now):
        battle = self.air.doId2do.get(self.getBattleId())
        if battle is None:
            self.b_setBattleId(0)  # The fight went away without an end, as when somebody skips a round of a boss.
            return
        if not self.fighter:
            self.stopMoving()
            if not self.inside:
                self.mind.fightBegins()
            self.fighter = BotFighterAI.BotFighterAI(self, self.bots)
            self.withPlayer = self.withOthers = False
        self.withOthers = self.withOthers or len(battle.activeToons) > 1
        self.withPlayer = self.withPlayer or any(self.bots.isPlayer(toonId) for toonId in battle.activeToons)
        if self.doId in battle.activeToons:
            self.fightSpot = self.__spotIn(battle, self.doId)
            if self.isWithLeader() and self.mind.leader in battle.activeToons:
                self.besideOther = self.fightSpot, self.__spotIn(battle, self.mind.leader)
        elif battle.streetBattle and self.doId in battle.pendingToons + battle.joiningToons:
            self.fightSpot = self.__spotIn(battle, self.doId, waiting=True)
        self.fighter.think(battle, now)

    def __spotIn(self, battle, toonId, waiting=False):
        """Where the players' games put this Toon in the fight."""
        center = NodePath('battle')
        center.setPos(battle.pos)
        if battle.streetBattle or hasattr(battle, 'bossCogId'):
            center.headsUp(Point3(battle.initialSuitPos))
        if waiting:
            spot, heading = BattleBase.toonPendingPoints[min((battle.pendingToons + battle.joiningToons).index(toonId), 3)]
        else:
            toons = min(len(battle.activeToons), 4)
            spot, heading = BattleBase.toonPoints[toons - 1][min(battle.activeToons.index(toonId), toons - 1)]
        toon = center.attachNewNode('toon')
        toon.setPosHpr(spot, (heading, 0, 0))
        top = NodePath('top')
        center.reparentTo(top)
        return toon.getPos(top), toon.getH(top)

    def __leaveFight(self, now):
        ranAway, self.fighter = self.fighter.ranAway, None
        if ranAway:
            # Their games already showed this Toon jumping into a hole.
            self.bots.remove(self)
            return
        withLeader = self.isWithLeader()
        if self.fightSpot and not withLeader:
            pos, heading = self.fightSpot
            self.setPosHpr(pos[0], pos[1], pos[2], heading, 0, 0)
            self.fightSpot = None
        self.fightSpot = None
        self.b_setParent(ToontownGlobals.SPRender)
        if withLeader:
            self.foughtInside = True
        elif self.inside:
            self.sendCurrentPosition()
        else:
            self.startMoving()
        if self.getHp() <= 0:
            self.leave(SAD_SECONDS, 'Died')
            return
        self.b_setAnimState('Happy', 1)
        if self.getHp() < self.getMaxHp() * 0.35:
            if random.random() < 0.5:
                self.say(TIRED, 0.5)
        elif random.random() < 0.25 + 0.4 * self.character.chatty:
            self.say(WON_TOGETHER if self.withOthers else WON, random.uniform(0.3, 1.5))
        if not self.inside:
            self.mind.fightEnds(self.withPlayer)
        if self.withPlayer:
            self.bots.friends.wonTogether(self)
