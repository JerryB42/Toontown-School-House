"""A Toon that the server plays: it walks a street, says things from the SpeedChat menu and fights Cogs.

This is its body. BotMindAI decides what it does, BotToonsAI who comes and how many. Players' games see an ordinary Toon.
"""
import math
import random

from direct.distributed.ClockDelta import globalClockDelta
from panda3d.core import NodePath, Point3
from panda3d.direct import DCPacker

from otp.otpbase.OTPGlobals import AccessFull
from toontown.battle import BotFighterAI
from toontown.battle.BattleBase import BattleBase
from toontown.toon import BotMindAI, Experience, InventoryBase
from toontown.toon.DistributedToonAI import DistributedToonAI
from toontown.toonbase import GameBalance, ToontownGlobals

RUN_SPEED = 16.0
JUMP_FORCE = 24.0
GRAVITY = 64.348
CLOSE_ENOUGH = 2.5
SEND_SECONDS = 0.2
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
        self.turning = 0
        self.sway = 0
        self.nextSway = 0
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
        self.dna.newToonRandom(seed=who.seed, gender=who.gender)
        self.setMaxHp(who.laff)
        self.setHp(who.laff)
        self.setTrackAccess(list(who.tracks))
        self.experience = Experience.Experience(None, self)
        self.experience.experience = list(who.experience)
        self.setMaxCarry(who.carry)
        self.inventory = InventoryBase.InventoryBase(self)
        self.inventory.maxOutInv(1, 0)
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

    def setWhisperSCEmoteFrom(self, fromId, emote):
        self.bots.friends.whispered(self, self.air.getAvatarIdFromSender(), 0)

    def setWhisperFrom(self, fromId, text, accountId):
        self.bots.friends.whisperedText(self, self.air.getAvatarIdFromSender(), text)

    setWhisperWLFrom = setWhisperFrom

    def setWhisperSCCustomFrom(self, fromId, phrase):
        self.bots.friends.whispered(self, self.air.getAvatarIdFromSender(), 0)

    def setWhisperSCToontaskFrom(self, fromId, taskId, toNpcId, toonProgress, index):
        self.bots.friends.whispered(self, self.air.getAvatarIdFromSender(), 0)

    def battleSOS(self, requesterId):
        player = self.air.doId2do.get(self.air.getAvatarIdFromSender())
        if player:
            self.bots.friends.call(self, player)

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

    def go(self, pos):
        """Runs to pos. The path is empty again when it is there, or when there is no way."""
        self.path = self.ground.route(self.getPos(), pos, random.random())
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
        while self.path and math.hypot(self.path[0][0] - x, self.path[0][1] - y) < CLOSE_ENOUGH:
            self.path.pop(0)
        if self.path:
            wanted = math.degrees(math.atan2(-(self.path[0][0] - x), self.path[0][1] - y))
            far = math.hypot(self.path[0][0] - x, self.path[0][1] - y)
            if now >= self.nextSway:
                self.nextSway = now + random.uniform(0.7, 2.5)
                self.sway = random.uniform(-9, 9) if random.random() < 0.6 else 0
            error = turnBetween(heading, wanted + (self.sway if far > 14 else 0))
            # Players hold an arrow key until they face the right way, then let go: straight runs and round turns.
            if self.turning and (abs(error) < 4 or error * self.turning < 0):
                self.turning = 0
            elif not self.turning and abs(error) > (7 if far < 25 else 11):
                self.turning = 1 if error > 0 else -1
            speed = self.character.turnSpeed * (1.6 if abs(error) > 60 or far < 9 else 1)
            heading += self.turning * min(abs(error), speed * dt)
            # Somebody who stands still turns around first; somebody who runs makes a bow.
            self.running = abs(error) < (100 if self.running else 50) and not (far < 7 and abs(error) > 45)
            stride = min(RUN_SPEED * dt, far) if self.running else 0
        else:
            self.running, self.turning = False, 0
            if self.turnTo is not None:
                error = turnBetween(heading, self.turnTo)
                heading += max(-self.character.turnSpeed * dt, min(self.character.turnSpeed * dt, error))
                if abs(error) < 1:
                    self.turnTo = None
        if stride:
            angle = math.radians(heading)
            newX, newY = x - math.sin(angle) * stride, y + math.cos(angle) * stride
            if ground.isOpen((newX, newY)) or not ground.isOpen((x, y)):
                x, y = newX, newY
                self.stuckSince = None
            else:
                # Ran into something: turn on the spot, and look for another way if that does not help.
                self.running = False
                self.stuckSince = self.stuckSince or now
                heading += turnBetween(heading, wanted) * 0.5
                if now > self.stuckSince + 0.8:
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
        with self.air.actingAs(self.doId):
            cog.requestBattle(pos[0], pos[1], pos[2], self.getH() + 180, 0, 0)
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
        self.fighter.think(battle, now)

    def __spotIn(self, battle, toonId):
        """Where the players' games put this Toon in the fight."""
        center = NodePath('battle')
        center.setPos(battle.pos)
        if battle.streetBattle or hasattr(battle, 'bossCogId'):
            center.headsUp(Point3(battle.initialSuitPos))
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
