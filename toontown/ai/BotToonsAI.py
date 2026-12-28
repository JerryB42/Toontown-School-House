"""The bot Toons of a district: who they are, who is out right now, and when they may help a player.

They only come out on the streets and in the playgrounds that GameBalance names, and only while a player is there.
"""
import base64
import json
import math
import os
import random
import time
import traceback

from direct.directnotify import DirectNotifyGlobal
from direct.showbase.DirectObject import DirectObject
from direct.task import Task
from panda3d.core import Filename, Point3, VirtualFileSystem
from panda3d.toontown import SuitLeg

from otp.otpbase.OTPGlobals import QuietZone
from toontown.ai import BotFriendsAI, StreetMap
from toontown.building import DoorTypes
from toontown.building.DistributedBossElevatorAI import DistributedBossElevatorAI
from toontown.building.DistributedElevatorExtAI import DistributedElevatorExtAI
from toontown.building.GagshopBuildingAI import GagshopBuildingAI
from toontown.coghq.DistributedCogHQDoorAI import DistributedCogHQDoorAI
from toontown.hood import ZoneUtil
from toontown.safezone.DistributedTrolleyAI import DistributedTrolleyAI
from toontown.toon import BotBossAI, BotTrolleyAI, ToonDNA
from toontown.toon.BotToonAI import BotToonAI
from toontown.toonbase import GameBalance, TTLocalizer, ToontownGlobals
from toontown.toonbase.ToontownBattleGlobals import (DROP_TRACK, HEAL_TRACK, LURE_TRACK, SOUND_TRACK, SQUIRT_TRACK,
                                                     THROW_TRACK)

TICK = 0.03
LONGEST_STEP = 0.25
LOOK_AROUND = 1.0
SAVE_SECONDS = 120
# Players leave a street for a shop or a fight elsewhere and come right back.
WAIT_FOR_PLAYERS = 25
LEVELS = ('Off', 'Few', 'Normal', 'Many')
# From this laff on, a Toon carries so many gags.
CARRY = ((100, 80), (85, 70), (70, 60), (55, 50), (40, 40), (28, 30), (20, 25), (0, 20))
MOST_PRACTICE = 9900  # Just short of the big gags.

# SpeedChat: what a player says, and what a bot Toon answers.
GREETINGS, ANSWER_HELLO = {100, 101, 102, 103, 104, 105, 109}, (100, 101, 102, 104)
HOW_ARE_YOU, ANSWER_FINE = {107, 108, 160, 2800}, (303, 309, 315, 300)
GOODBYES, ANSWER_BYE = {200, 201, 202, 203, 204, 205, 207}, (200, 202, 203, 205)
THANKS, ANSWER_THANKS = {500, 505, 509}, (501, 502, 503)
PRAISE, ANSWER_PRAISE = {600, 601, 602, 603, 700, 701, 702, 703, 704}, (500, 300, 307)
COME_ALONG, ANSWER_OK = {1000, 1002, 1005, 1006, 1007, 1009, 1102, 508, 1201}, (3, 1000, 305, 1406)
HELP, ANSWER_HELP = {514, 1410, 1412, 1414, 1413}, (1416, 508, 3)
LEAVE_ME, ANSWER_LEAVE = {504, 901, 902, 905, 1014, 807}, (800, 3, 801)
BE_FRIENDS, ANSWER_FRIENDS = {507}, (3, 305, 309)
ANSWERS = ((GREETINGS, ANSWER_HELLO), (HOW_ARE_YOU, ANSWER_FINE), (GOODBYES, ANSWER_BYE), (THANKS, ANSWER_THANKS),
           (PRAISE, ANSWER_PRAISE), (COME_ALONG, ANSWER_OK), (HELP, ANSWER_HELP), (LEAVE_ME, ANSWER_LEAVE),
           (BE_FRIENDS, ANSWER_FRIENDS))
HEARING = 35
COGS_FOR_PLAYER = 2  # So many free Cogs always stay around a player who has no fight yet.
WALKING_COGS_LEFT = 2  # So many Cogs on a street always stay free for the players.
ALONE_SECONDS = 600
HELP_SECONDS = 60


class Street:
    """A street or a playground: somewhere that bots can be."""
    maps = {}

    def __init__(self, air, zoneId):
        self.zoneId = zoneId
        true = ZoneUtil.getCanonicalZoneId(zoneId)
        if true not in self.maps:
            self.maps[true] = StreetMap.StreetMap(true)
        self.map = self.maps[true]
        # New Toons live in Welcome Valley, a copy of Toontown Central with other zone numbers.
        self.trueZone = lambda zone: ZoneUtil.getTrueZoneId(int(zone), zoneId)
        self.planner = air.suitPlanners.get(zoneId)  # The Cogs of a street.
        self.isHeadquarters = true in GameBalance.BOT_HEADQUARTERS
        self.isPlayground = true % 1000 == 0 or self.isHeadquarters  # One open place, all of it in sight.
        self.isLobby = self.isHeadquarters and true % 1000 == 100
        self.hood = next((hood for hood in air.hoods
                          if hood.zoneId == (ZoneUtil.getHoodId(zoneId) if self.isHeadquarters else zoneId)), None)
        self.elevators = self.__findElevators(air) if self.isHeadquarters else {}
        self.hqDoors = {door.getDoorIndex(): door for door in air.doFindAllInstances(DistributedCogHQDoorAI)
                        if door.zoneId == zoneId and door.getDoorType() == DoorTypes.INT_COGHQ}
        self.trolley = next((trolley for trolley in air.doFindAllInstances(DistributedTrolleyAI)
                             if trolley.zoneId == zoneId), None)
        self.seenFrom = {}
        if self.isPlayground:
            self.seenFrom[zoneId] = {zoneId}
        else:
            self.__findSights(air.dnaDataMap[true])

    def newGround(self):
        return StreetMap.Stairs(self.map) if self.map.stairs else self.map

    def __findElevators(self, air):
        """The elevators and carts of a Cog HQ stay where they are."""
        found = {}
        for elevator in air.doFindAllInstances(DistributedElevatorExtAI):
            if elevator.zoneId != self.zoneId:
                continue
            key = next((getattr(elevator, name) for name in ('entranceId', 'mintId', 'countryClubId')
                        if hasattr(elevator, name)), 0)
            if key in self.map.elevators:
                found[elevator] = self.map.elevators[key]
        return found

    def __findSights(self, group):
        if type(group).__name__ == 'DNAVisGroup':
            self.seenFrom[self.trueZone(group.getName().split(':')[0])] = {
                self.trueZone(group.getVisibleName(i)) for i in range(group.getNumVisibles())}
        for i in range(group.getNumChildren()):
            self.__findSights(group.at(i))

    def zoneAt(self, pos):
        zoneId = self.map.zoneAt(pos)
        return zoneId and self.trueZone(zoneId)


class Character:
    """One of the Toons in the cast. The same number always gives the same Toon, and every neighborhood has its own."""

    def __init__(self, number, names, hoodId, fightsWon=0):
        self.number = number
        self.seed = 'afterhours-%d' % number
        dice = random.Random(self.seed)
        self.gender = dice.choice('mf')
        self.name = names.make(dice, self.gender)
        self.laff = int(dice.triangular(*GameBalance.BOT_LAFF[hoodId]))
        # Friends of players get stronger.
        self.laff = max(self.laff, min(137, self.laff + min(GameBalance.BOT_FRIEND_GROWS, fightsWon // 2)))
        self.carry = next(carry for laff, carry in CARRY if self.laff >= laff)
        self.tracks = [0] * 7
        self.experience = [0] * 7
        practice = (self.laff - 13) ** 2
        for track in (THROW_TRACK, SQUIRT_TRACK):
            self.tracks[track] = 1
            self.experience[track] = min(MOST_PRACTICE, 5 + int(practice * dice.uniform(1.8, 3)))
        others = [HEAL_TRACK, SOUND_TRACK] if self.laff < 40 else [HEAL_TRACK, SOUND_TRACK, LURE_TRACK, DROP_TRACK]
        dice.shuffle(others)
        for laff, track in zip((18, 38, 56, 80), others):
            if self.laff >= laff:
                self.tracks[track] = 1
                self.experience[track] = min(MOST_PRACTICE, 5 + int((self.laff - laff * 0.6) ** 2 * dice.uniform(0.8, 1.6)))
        # What it is like, from 0 to 1.
        self.fighter, self.jumpy, self.chatty, self.sociable, self.lazy = (dice.random() for _ in range(5))
        self.turnSpeed = dice.uniform(85, 130)

    def dress(self, dna):
        """Its look. Some are one of the animals that came later, all others look the way they always did."""
        dna.newToonRandom(seed=self.seed, gender=self.gender)
        animal = random.Random(self.seed + '-animal').choice(ToonDNA.toonSpeciesTypes)
        if animal in ToonDNA.NewAnimalNames:
            dna.head = animal + dna.head[1:]


class Names:
    """The words of the Pick-A-Name page."""

    def __init__(self):
        files = VirtualFileSystem.getGlobalPtr()
        name = 'phase_3/etc/' + TTLocalizer.NameShopNameMaster
        path = next(path for path in ('/' + name, 'resources/' + name, name) if files.exists(Filename(path)))
        self.words = [[] for _ in range(9)]
        for line in bytes(files.readFile(Filename(path), True)).decode('utf-8').splitlines():
            parts = line.strip().split('*')
            if len(parts) == 3 and parts[0].isdigit():
                self.words[int(parts[1])].append(parts[2].strip())

    def make(self, dice, gender):
        other = 0 if gender == 'm' else 1
        while True:
            title = dice.choice(self.words[other] + self.words[2]) if dice.random() < 0.3 else ''
            first = dice.choice(self.words[3 + other] + self.words[5]) if dice.random() < 0.85 else ''
            last = ''
            if dice.random() < 0.75 or not first:
                start = dice.choice(self.words[6] + self.words[7])
                end = dice.choice(self.words[8])
                last = start + (end.capitalize() if start in self.words[6] else end)
            name = ' '.join(word for word in (title, first, last) if word)
            if 5 <= len(name) <= 24:
                return name


class BotToonsAI(DirectObject):
    notify = DirectNotifyGlobal.directNotify.newCategory('BotToonsAI')
    def __init__(self, air):
        self.air = air
        air.dclassesByName['BotToonAI'] = air.dclassesByName['DistributedToonAI']
        self.toons = []
        self.streets = {}
        self.emptySince = {}
        self.awake = set()  # Streets with players, from their first look at them on.
        self.nextVisitor = {}
        self.alone = {}
        self.calledForHelp = {}
        self.casts = {}
        self.names = None
        self.level = GameBalance.BOT_LEVEL
        self.friends = BotFriendsAI.BotFriendsAI(self)
        self.seen = {}  # By player, then by character: when they last met.
        self.path = os.path.join(simbase.config.GetString('server-data-folder', ''), 'bot-toons.json')
        self.__load()
        self.lastSave = self.lastLook = time.time()
        self.changed = False
        self.accept('speedchat-phrase-said', self.__heard)
        air.netMessenger.accept('botDetails', self, self.__describeTo)

    def start(self):
        self.lastTick = globalClock.getFrameTime()
        taskMgr.add(self.__tick, 'bot-toons')

    def stop(self):
        taskMgr.remove('bot-toons')
        self.ignoreAll()
        for toon in self.toons[:]:
            self.remove(toon)

    # ---- what is kept between restarts

    def __load(self):
        try:
            with open(self.path, encoding='utf-8') as saved:
                saved = json.load(saved)
            self.level = saved['level'] if saved['level'] in LEVELS else self.level
            self.seen = {int(playerId): {int(number): when for number, when in met.items()}
                         for playerId, met in saved['seen'].items()}
            self.friends.grown = {int(number): won for number, won in saved.get('grown', {}).items()}
        except FileNotFoundError:
            pass
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            self.notify.warning('could not read %s: %s' % (self.path, error))

    def __save(self):
        self.lastSave, self.changed = time.time(), False
        try:
            os.makedirs(os.path.dirname(self.path) or '.', exist_ok=True)
            with open(self.path + '.new', 'w', encoding='utf-8') as saved:
                json.dump({'level': self.level, 'seen': self.seen, 'grown': self.friends.grown}, saved)
            os.replace(self.path + '.new', self.path)
        except OSError as error:
            self.notify.warning('could not save %s: %s' % (self.path, error))

    # ---- who is who

    def isBot(self, toonId):
        return getattr(self.air.doId2do.get(toonId), 'isBot', False)

    def isPlayer(self, toonId):
        toon = self.air.doId2do.get(toonId)
        return toon is not None and not getattr(toon, 'isBot', False)

    def toonOf(self, number):
        return next((toon for toon in self.toons if toon.character.number == number), None)

    def characterOf(self, number, new=False):
        hoodId = list(GameBalance.BOT_LAFF)[number // 1000]
        cast = self.__castOf(hoodId)
        if new:
            cast[number % 1000] = Character(number, self.names, hoodId, self.friends.grown.get(number, 0))
        return cast[number % 1000]

    def isOutside(self, player):
        return player.zoneId - player.zoneId % 100 in self.streets and player.doId in self.air.doId2do

    def playersOn(self, streetId, inside=False):
        found = []
        for player in self.air.getPlayers():
            zoneId = player.zoneId or 0
            if zoneId - zoneId % 100 == streetId or inside and ZoneUtil.getBranchZone(zoneId) == streetId:
                found.append(player)
        return found

    def playersNear(self, street, pos, feet):
        return [player for player in self.playersOn(street.zoneId)
                if math.hypot(player.getX() - pos[0], player.getY() - pos[1]) < feet and not self.isLeftAlone(player.doId)]

    def isLeftAlone(self, playerId):
        """Whether this player asked the bots to go away."""
        return self.alone.get(playerId, 0) > time.time()

    def nearestPlayer(self, toon):
        players = self.playersOn(toon.street.zoneId)
        return min(players, key=toon.distanceTo) if players else None

    def isPlace(self, streetId):
        """Whether bot Toons know their way there."""
        true = ZoneUtil.getCanonicalZoneId(streetId)
        return true in GameBalance.BOT_STREETS + GameBalance.BOT_PLAYGROUNDS + GameBalance.BOT_HEADQUARTERS \
            and StreetMap.hasMap(true)

    def withoutBots(self, toonIds):
        """The players among these. A factory or a mint only knows about them; bots come after them on their own."""
        return [toonId for toonId in toonIds if not self.isBot(toonId)]

    def streetOf(self, zoneId):
        return zoneId - zoneId % 100

    def isSeen(self, zoneId):
        street = self.streets[zoneId - zoneId % 100]
        return any(zoneId in street.seenFrom.get(player.zoneId, ()) for player in self.playersOn(street.zoneId))

    # ---- coming and going

    def setLevel(self, level):
        self.level = level
        self.__save()

    def __tick(self, task):
        passed = globalClock.getFrameTime() - self.lastTick
        if passed < TICK:
            return Task.cont
        self.lastTick += passed
        now = time.time()
        if now - self.lastLook >= LOOK_AROUND:
            self.lastLook = now
            for streetId in dict.fromkeys([*self.air.suitPlanners, *(hood.zoneId for hood in self.air.hoods),
                                           *GameBalance.BOT_HEADQUARTERS]):
                if not self.isPlace(streetId):
                    continue
                try:
                    self.__lookAt(streetId, now)
                except Exception:
                    self.notify.warning('bot Toons could not come to %s' % streetId)
                    self.notify.warning(traceback.format_exc())
            try:
                self.friends.look(now)
            except Exception:
                self.notify.warning('something is wrong with the friends')
                self.notify.warning(traceback.format_exc())
            if self.changed and now - self.lastSave > SAVE_SECONDS:
                self.__save()
        for toon in self.toons[:]:
            try:
                toon.step(min(passed, LONGEST_STEP))
            except Exception:
                # One confused bot must never hurt the players' game.
                self.notify.warning('bot Toon %s got stuck' % toon.getName())
                self.notify.warning(traceback.format_exc())
                self.remove(toon)
        return Task.cont

    def __lookAt(self, streetId, now):
        here = [toon for toon in self.toons if toon.street.zoneId == streetId and not toon.inside]
        players = self.playersOn(streetId)
        if not self.playersOn(streetId, inside=True):
            since = self.emptySince.setdefault(streetId, now)
            if now - since > WAIT_FOR_PLAYERS:
                self.awake.discard(streetId)
                for toon in [toon for toon in self.toons if toon.street.zoneId == streetId
                             and not (toon.mind.riding and toon.inside)]:
                    # One that goes along with a player comes after them.
                    if toon.mind.companion not in self.air.doId2do:
                        self.remove(toon)
            return
        self.emptySince.pop(streetId, None)
        for player in players:
            met = self.seen.setdefault(player.doId, {})
            for toon in here:
                if toon.zoneId in toon.street.seenFrom.get(player.zoneId, ()):
                    met[toon.character.number] = int(now)
                    self.changed = True
        most = GameBalance.BOT_TOONS[self.level]
        if most:
            most = min(most + len(players) - 1, GameBalance.BOT_MOST)
            if streetId % 1000 == 0 or streetId in GameBalance.BOT_HEADQUARTERS:
                most = round(most * GameBalance.BOT_CROWD)
            elif self.isInvaded():
                most = round(most * GameBalance.BOT_INVASION)
        if len(here) > most:
            # Friends who go along with a player stay.
            others = [toon for toon in here if not toon.mind.companion and toon.mind.doing != 'waiting for a friend']
            for toon in others[-(len(here) - most):]:
                toon.mind.stayUntil = 0
        elif not most:
            self.awake.discard(streetId)
        elif players and streetId not in self.awake:
            # Some have been here all along: they are there or around the corner when the first player comes.
            self.awake.add(streetId)
            for i in range(math.ceil(most * (0.8 if streetId % 1000 == 0 else 0.6)) - len(here)):
                self.__bring(streetId, random.choice(players), players, 'in sight' if i % 2 == 0 else 'around the corner')
        elif players and len(here) < most and now >= self.nextVisitor.get(streetId, 0):
            self.nextVisitor[streetId] = now + random.uniform(2, 9) / (3 if self.isInvaded() else 1)
            self.__bring(streetId, random.choice(players), players)

    def __castOf(self, hoodId):
        if hoodId not in self.casts:
            self.names = self.names or Names()
            first = 1000 * list(GameBalance.BOT_LAFF).index(hoodId)
            self.casts[hoodId] = [Character(first + i, self.names, hoodId, self.friends.grown.get(first + i, 0))
                                  for i in range(GameBalance.BOT_CAST)]
        return self.casts[hoodId]

    def __chooseCharacter(self, streetId, players):
        """Someone these players have not met for the longest time."""
        cast = self.__castOf(ZoneUtil.getCanonicalHoodId(streetId))
        out = {toon.character.number for toon in self.toons}
        lastMet = [(max(self.seen.get(player.doId, {}).get(who.number, 0) for player in players), random.random(), who)
                   for who in cast if who.number not in out and GameBalance.BOT_FIRST_ID + who.number not in self.air.doId2do]
        lastMet.sort(key=lambda entry: entry[:2])
        return lastMet[0][2]

    def streetFor(self, streetId):
        street = self.streets.get(streetId)
        if not street or street.planner is not self.air.suitPlanners.get(streetId) \
                or street.isPlayground and street.hood not in self.air.hoods:
            street = self.streets[streetId] = Street(self.air, streetId)
        return street

    def __bring(self, streetId, player, players, onlyWay=None):
        street = self.streetFor(streetId)
        ground = street.map
        away = lambda pos: math.hypot(pos[0] - player.getX(), pos[1] - player.getY())
        hidden = lambda pos: not self.isSeen(street.zoneAt(pos))
        if street.isPlayground:
            # A playground is one open place. The first ones just are there when a player comes.
            corner = onlyWay and ground.randomSpot(lambda pos: away(pos) > 20)
        else:
            corner = ground.randomSpot(lambda pos: 60 < away(pos) < 230 and hidden(pos)) or ground.randomSpot(hidden)
        if onlyWay == 'in sight':
            # The player's screen is still black.
            onlyWay = 'around the corner'
            if not street.isPlayground:
                corner = ground.randomSpot(lambda pos: away(pos) > 35 and self.isInView(player, pos, street), tries=200) or corner
        ways = [('around the corner', corner, 4)]
        if not street.isLobby or not street.hqDoors:
            ways.append(('teleport', ground.randomSpot(lambda pos: 25 < away(pos) < 130), 2.5))
        doors = [door for door in ground.doors if away(door.pos) < 220 and self.shopDoor(street, door)]
        if doors:
            ways.append(('door', random.choice(doors), 2.5))
        tunnels = [tunnel for tunnel in ground.tunnels if away(tunnel[1]) < 300]
        if tunnels:
            ways.append(('tunnel', random.choice(tunnels), 3.5))
        ways = [way for way in ways if way[1] and onlyWay in (None, way[0])]
        if not ways:
            return
        how, place, _ = random.choices(ways, [weight for _, _, weight in ways])[0]
        toon = BotToonAI(self.air, self, self.__chooseCharacter(streetId, players))
        toon.street, toon.ground = street, street.newGround()
        toon.mind.stayUntil = globalClock.getFrameTime() + 60 * random.uniform(*GameBalance.BOT_STAY)
        if street.isPlayground and not street.isHeadquarters:
            self.__wearOut(toon)
        toon.mind.arrive(how, place)
        if how != 'door':
            self.dressUp(toon)  # The door gives them their disguise.
        self.toons.append(toon)

    def dressUp(self, toon):
        """In the lobbies of the bosses everybody wears a Cog disguise."""
        dept = ToontownGlobals.cogHQZoneId2deptIndex(toon.street.zoneId) if toon.street.isLobby else -1
        if toon.getCogIndex() != dept:
            toon.b_setCogIndex(dept)

    def __wearOut(self, toon):
        """Many come to a playground because they are hurt or out of gags."""
        if random.random() < 0.4:
            toon.setHp(max(1, int(toon.getMaxHp() * random.uniform(0.05, 0.8))))
            toon.startToonUp(GameBalance.HEAL_SECONDS)
        if random.random() < 0.4:
            for track in toon.inventory.inventory:
                for level, many in enumerate(track):
                    track[level] = random.randint(0, many)

    def remove(self, toon):
        if toon in self.toons:
            self.toons.remove(toon)
            try:
                toon.mind.cancel()
            except Exception:
                self.notify.warning('%s left in the middle of something' % toon.getName())
                self.notify.warning(traceback.format_exc())
            toon.requestDelete()

    # ---- places to go

    def errandFor(self, toon):
        """Somewhere to run to. Often in the part of the street where players are, so that they see Toons around."""
        ground, players = toon.street.map, self.playersOn(toon.street.zoneId)
        lonely = [player for player in players if not self.hasCompany(player, toon)]
        if lonely or players and random.random() < GameBalance.BOT_NEAR_PLAYERS:
            player = random.choice(lonely or players)
            spot = ground.randomSpot(lambda pos: self.isInView(player, pos, toon.street) and toon.distanceTo(pos) > 30
                                     and math.hypot(pos[0] - player.getX(), pos[1] - player.getY()) > 18, tries=150)
            if spot:
                return spot
        return ground.randomSpot(lambda pos: 40 < toon.distanceTo(pos) < 260)

    def isInView(self, player, pos, street):
        """Whether pos is close to this player and in a part of the street that they can see."""
        return math.hypot(pos[0] - player.getX(), pos[1] - player.getY()) < 125 \
            and street.zoneAt(pos) in street.seenFrom.get(player.zoneId, ())

    def hasCompany(self, player, besides):
        """Whether enough bots are around this player or on their way there. About half of them should be."""
        street = besides.street
        others = [toon for toon in self.toons if toon is not besides and toon.street is street and not toon.inside]
        near = [toon for toon in others if toon.goneAt is None and toon.zoneId != QuietZone and
                self.isInView(player, toon.path[-1] if toon.path else toon.getPos(), street)]
        return len(near) >= max(1, math.ceil(len(others) / 2 / max(1, len(self.playersOn(street.zoneId)))))

    def beside(self, street, pos, feet):
        """An open spot about that far from pos, which nothing hides from it."""
        if street.map.isUpstairs(pos):
            return street.map.besideUpstairs(pos, feet)
        for _ in range(12):
            angle, far = random.uniform(0, math.tau), feet * random.uniform(0.7, 1.1)
            spot = Point3(pos[0] + math.cos(angle) * far, pos[1] + math.sin(angle) * far, pos[2])
            index = street.map.index(spot[0], spot[1])
            if index is not None and street.map.room[index] >= 2 and street.map.isStraight(spot, pos, room=0, misses=2):
                return spot
        return None

    def friendFor(self, toon):
        """Another bot to run around with for a while."""
        friends = [other for other in self.toons if other is not toon and other.street is toon.street
                   and other.goneAt is None and not other.mind.isBusy() and not other.getBattleId()
                   and other.mind.doing in ('running around', 'hanging out')
                   and toon.distanceTo(other) < 160]
        return random.choice(friends) if friends else None

    def shopDoor(self, street, door):
        """The real door that belongs to a door on the map, if Toons can use it now."""
        if street.isHeadquarters:
            return street.hqDoors.get(door.index)
        manager = self.air.buildingManagers.get(street.zoneId)
        if not manager or not manager.isValidBlockNumber(door.block):
            return None
        building = manager.getBuilding(door.block)
        if not getattr(building, 'isToonBlock', lambda: True)():
            return None
        real = getattr(building, 'door', None) or getattr(building, 'door%d' % door.index, None)
        return None if real is None or real.isLockedDoor() else real

    def doorFor(self, toon):
        doors = [door for door in toon.street.map.doors
                 if toon.distanceTo(door.pos) < 170 and self.shopDoor(toon.street, door)]
        return random.choice(doors) if doors else None

    def tunnelFor(self, toon):
        tunnels = [tunnel for tunnel in toon.street.map.tunnels if toon.distanceTo(tunnel[1]) < 420]
        return random.choice(tunnels) if tunnels else None

    # ---- playgrounds

    def __hasHurtPlayers(self, street):
        return any(player.getHp() < player.getMaxHp() for player in self.playersOn(street.zoneId))

    def isThere(self, treasure, toon):
        """Whether nobody took this treasure yet, and no player needs it."""
        planner = toon.street.hood.treasurePlanner
        return bool(planner) and treasure in planner.treasures and not self.__hasHurtPlayers(toon.street)

    def treasureFor(self, toon):
        planner = toon.street.hood.treasurePlanner
        if not planner or self.__hasHurtPlayers(toon.street):
            return None
        near = [treasure for treasure in planner.treasures
                if treasure and toon.street.map.isOpen(treasure.getPosition())]
        return min(near, key=lambda treasure: toon.distanceTo(Point3(*treasure.getPosition())), default=None)

    def gagShopFor(self, toon):
        manager = self.air.buildingManagers.get(toon.street.zoneId)
        for door in toon.street.map.doors if manager else ():
            if manager.isValidBlockNumber(door.block) and self.shopDoor(toon.street, door) \
                    and isinstance(manager.getBuilding(door.block), GagshopBuildingAI):
                return door
        return None

    def fishingSpotFor(self, toon):
        """A free spot at the pond, as long as enough others stay free for players."""
        street = toon.street
        spots = [spot for pond in street.hood.fishingPonds if pond.zoneId == street.zoneId
                 for spot in pond.spots.values()]
        taken = {other.mind.fishingAt for other in self.toons if other is not toon}
        free = [spot for spot in spots if not spot.avId and spot.doId not in taken]
        if len(free) <= len(spots) / 2:
            return None
        ground, players = street.map, self.playersOn(street.zoneId)
        where = lambda spot: Point3(*spot.getPosHpr()[:3])
        free = [spot for spot in free if (ground.pos(ground.nearest(where(spot))) - where(spot)).length() < 12
                and all((player.getPos() - where(spot)).length() > 15 for player in players)]
        return random.choice(free) if free else None

    # ---- fights

    def isInvaded(self):
        return bool(self.air.suitInvasionManager.getInvading())

    def cogPos(self, cog, later=0):
        """Where a Cog is, or will be in some seconds if it walks on."""
        leg = cog.legList.getLeg(cog.currentLeg)
        seconds = globalClock.getFrameTime() - cog.pathStartTime - leg.getStartTime() + later
        return leg.getPosAtTime(max(0, min(seconds, leg.getLegTime())))

    def fightsOn(self, street):
        return list(street.planner.battleMgr.cellId2battle.values()) if street.planner else []

    def __playersIn(self, battle):
        return [self.air.doId2do[toonId] for toonId in battle.toons if self.isPlayer(toonId)]

    def isCalledTo(self, battle):
        return any(self.calledForHelp.get(player.doId, 0) > time.time() for player in self.__playersIn(battle))

    def wantsHelp(self, battle, toon):
        if battle.isDeleted() or not battle.isJoinable():
            return False
        coming = [other for other in self.toons if other is not toon and other.doId not in battle.toons
                  and (other.mind.helping == battle.doId or other.mind.companion in battle.toons)]
        if toon.mind.companion in battle.toons:
            # A player that called a friend wants that one, also in the last place.
            return len(battle.toons) + len([other for other in coming if other.mind.companion in battle.toons]) < 4
        toons = len(battle.toons) + len(coming)
        if toons >= 3:
            return False  # The last place is for a player.
        players = self.__playersIn(battle)
        if players:
            return not any(self.alone.get(player.doId, 0) > time.time() for player in players)
        # They like to finish their own fights; only the sociable ones jump in when it is not needed.
        return toon.mind.isFit() and self.__mayFight(toon) \
            and (len(battle.suits) > toons or toon.character.sociable > 0.75 and toons < 2)

    def cogsTaken(self, planner):
        """How many Cogs of a street are in fights with only bots."""
        return sum(len(battle.suits) for battle in planner.battleMgr.cellId2battle.values()
                   if battle.toons and not self.__playersIn(battle))

    def placesForCogs(self, planner):
        """Where the next Cogs should land: around players without a fight who see too few Cogs. A list for each player."""
        street = self.streets.get(planner.zoneId)
        if not street or not any(toon.street is street for toon in self.toons):
            return []
        places = []
        walking = [self.cogPos(cog) for cog in planner.suitList
                   if cog.pathState == 1 and not planner.battleMgr.cellHasBattle(cog.zoneId)]
        for player in self.playersOn(planner.zoneId):
            if not player.getBattleId() and sum(self.isInView(player, pos, street) for pos in walking) < COGS_FOR_PLAYER:
                places.append([point for point in planner.streetPointList if self.isInView(player, point.getPos(), street)
                               and math.dist((*point.getPos(),), (*player.getPos(),)) > 25])
        return places

    def __spares(self, free, cog, street):
        """Whether enough other Cogs stay around every player who has no fight yet."""
        pos = self.cogPos(cog)
        for player in self.playersOn(street.zoneId):
            if not player.getBattleId() and self.isInView(player, pos, street):
                if sum(self.isInView(player, self.cogPos(other), street) for other in free) <= COGS_FOR_PLAYER:
                    return False
        return True

    def __mayFight(self, toon):
        """Not all of them at once: about half of them stay out of their own fights, so that the street looks alive."""
        others = [other for other in self.toons if other is not toon and other.street is toon.street and not other.inside]
        busy = [other for other in others if other.getBattleId() > 0 or other.mind.hunting or other.mind.helping]
        share = 0.8 if self.isInvaded() else 0.5
        return len(busy) < int((len(others) + 2) * share)

    def openAt(self, street, pos):
        """This spot, if a Toon can stand there."""
        index = None if street.map.isUpstairs(pos) else street.map.index(pos[0], pos[1])
        return pos if index is not None and street.map.room[index] >= 2 else None

    def cogToldFor(self, toon):
        """The nearest Cog for a Toon that a player sent to fight."""
        if not toon.street.planner:
            return None
        free = [cog for cog in toon.street.planner.suitList if self.isFree(cog, toon, told=True)]
        near = min(free, key=lambda cog: toon.distanceTo(self.cogPos(cog)), default=None)
        return near if near and toon.distanceTo(self.cogPos(near)) < 260 else None

    def isFree(self, cog, toon, told=False):
        """Whether a bot may walk into this Cog: nobody else wants it, and there is room for a fight."""
        planner = toon.street.planner
        if planner is None or cog.isDeleted() or cog not in planner.suitList or cog.pathState != 1 or cog.legType != SuitLeg.TWalk \
                or ZoneUtil.getCanonicalZoneId(cog.zoneId) not in planner.battlePosDict \
                or planner.battleMgr.cellHasBattle(cog.zoneId):
            return False
        if any(other is not toon and other.mind.hunting == cog.doId for other in self.toons):
            return False
        pos = self.cogPos(cog)
        return told or all(player.getBattleId() or math.hypot(player.getX() - pos[0], player.getY() - pos[1]) > GameBalance.BOT_COG_DISTANCE
                   for player in self.playersOn(toon.street.zoneId))

    def __mostFights(self):
        return round(GameBalance.BOT_FIGHTS * (GameBalance.BOT_INVASION if self.isInvaded() else 1))

    def cogFor(self, toon, far):
        """A Cog that this Toon may hunt, or None."""
        if not toon.street.planner:
            return None
        fights = [battle for battle in self.fightsOn(toon.street) if not self.__playersIn(battle)]
        hunters = [other for other in self.toons if other.street is toon.street and other.mind.hunting]
        here = [other for other in self.toons if other.street is toon.street and not other.inside]
        if not self.__mayFight(toon) or len(fights) + len(hunters) >= min(self.__mostFights(), 1 + len(here) // 3):
            return None
        free = [cog for cog in toon.street.planner.suitList if self.isFree(cog, toon)]
        if len(free) - len(hunters) <= WALKING_COGS_LEFT:
            return None
        near = [cog for cog in free if toon.distanceTo(self.cogPos(cog)) < far and self.__spares(free, cog, toon.street)]
        players = self.playersOn(toon.street.zoneId)
        # Rather one that the players can see it fight.
        far = lambda pos: min([math.hypot(player.getX() - pos[0], player.getY() - pos[1]) for player in players] or [0])
        price = lambda pos: toon.distanceTo(pos) * random.uniform(0.6, 1.4) + max(0, far(pos) - 80)
        return min(near, key=lambda cog: price(self.cogPos(cog))) if near else None

    # ---- the trolley

    def playGame(self, game, toonIds):
        """The trolley brought these bots to a game, together with players."""
        BotTrolleyAI.takeAlong(self, game, toonIds)

    # ---- Cog buildings

    def elevatorsOn(self, street):
        """The elevators of Cog buildings that wait for Toons. Field Offices are not for bots."""
        if street.isHeadquarters:
            return [elevator for elevator in street.elevators if not elevator.isDeleted() and self.knowsWayIn(elevator)]
        manager = self.air.buildingManagers.get(street.zoneId)
        elevators = [getattr(building, 'elevator', None) for building in manager.getBuildings()] if manager else []
        return [elevator for elevator in elevators if type(elevator) is DistributedElevatorExtAI
                and self.elevatorDoor(street, elevator)]

    def elevatorDoor(self, street, elevator):
        """The elevator stands where the door of the shop was."""
        if street.isHeadquarters:
            return street.elevators.get(elevator)
        return next((door for door in street.map.doors if door.block == elevator.bldg.block), None)

    def knowsWayIn(self, elevator):
        return not isinstance(elevator, DistributedBossElevatorAI) \
            or ToontownGlobals.cogHQZoneId2dept(elevator.zone) in BotBossAI.ROOMS

    def hasPlayersAt(self, elevator, street):
        """Whether a player who does not want to be alone stands in front of this Cog building."""
        if elevator.isDeleted() or elevator.getState() not in ('waitEmpty', 'waitCountdown'):
            return False
        door = self.elevatorDoor(street, elevator)
        return any(math.hypot(player.getX() - door.pos[0], player.getY() - door.pos[1]) < 32 and not player.getBattleId()
                   and self.alone.get(player.doId, 0) < time.time() for player in self.playersOn(street.zoneId))

    def gatheringsOn(self, toon):
        """The elevators near this Toon where a player waits and not enough others do."""
        return [elevator for elevator in self.elevatorsOn(toon.street)
                if toon.distanceTo(self.elevatorDoor(toon.street, elevator).pos) < 170
                and sum(other.mind.waitingAt == elevator.doId for other in self.toons) < len(elevator.seats) // 2
                and self.hasPlayersAt(elevator, toon.street)]

    def wantsRiders(self, elevator, toon):
        if elevator.isDeleted() or elevator.getState() != 'waitCountdown' or toon.getHp() < elevator.minLaff:
            return False
        inside = [toonId for toonId in elevator.seats if toonId]
        players = [toonId for toonId in inside if self.isPlayer(toonId)]
        coming = [other for other in self.toons if other is not toon and other.mind.boarding == elevator.doId
                  and other.doId not in inside]
        # The last seat is for a player, or for a friend that goes along with one.
        free = 1 if len(elevator.seats) == 4 else 3
        if toon.mind.companion in players:
            free = 0
        elif free == 1 and toon.street.isHeadquarters:
            free = min(1, sum(player.doId not in players for player in self.playersOn(toon.street.zoneId)))
        seats = len(elevator.seats) - free
        return bool(players) and len(inside) + len(coming) < seats \
            and not any(self.alone.get(playerId, 0) > time.time() for playerId in players)

    # ---- talking with players

    def isCall(self, phrase):
        return phrase in HELP or phrase in COME_ALONG

    def isGoodbye(self, phrase):
        return phrase in GOODBYES or phrase in LEAVE_ME

    def answersTo(self, phrase):
        return next((answers for said, answers in ANSWERS if phrase in said), None)

    def callForHelp(self, playerId):
        self.alone.pop(playerId, None)
        self.calledForHelp[playerId] = time.time() + HELP_SECONDS

    def __heard(self, playerId, zoneId, phrase):
        player = self.air.doId2do.get(playerId)
        if player is None or not self.isPlayer(playerId):
            return
        if phrase in LEAVE_ME:
            self.alone[playerId] = time.time() + ALONE_SECONDS
            self.calledForHelp.pop(playerId, None)
        elif self.isCall(phrase):
            self.callForHelp(playerId)
        near = [toon for toon in self.toons if toon.goneAt is None and (toon.inside or not toon.mind.locked) and
                (toon.getBattleId() and toon.getBattleId() == player.getBattleId()
                 or not toon.getBattleId() and toon.distanceTo(player) < HEARING
                 and (not toon.inside or toon.zoneId == player.zoneId))]
        near.sort(key=lambda toon: toon.distanceTo(player))
        if phrase in LEAVE_ME:
            for toon in self.toons:
                if toon.mind.companion == playerId:
                    toon.mind.companion = None
                    toon.mind.change(None)
        # They answer while they go on with what they do. Only "Follow me" and calls for help change their plans.
        for answers in [answers for said, answers in ANSWERS if phrase in said][:1]:
            for i, toon in enumerate(near[:3]):
                if i and random.random() > 0.3:
                    continue
                toon.mind.greeted.add(playerId)
                toon.lastWords = 0
                toon.say(answers, random.uniform(0.7, 2.4) + i)
                if phrase in COME_ALONG and not player.getBattleId() and not toon.getBattleId() and not toon.inside:
                    toon.mind.follow(player, BotFriendsAI.GOES_ALONG if self.friends.isFriend(toon, player)
                                     else random.uniform(60, 120))

    def __describeTo(self, playerId, toonId):
        """A player clicked on a bot Toon to see its laff and gags."""
        if not BotFriendsAI.isBotId(toonId):
            return
        # A friend that is offline has no Toon in the game.
        toon = self.air.doId2do.get(toonId) or BotToonAI(self.air, self, self.characterOf(toonId - GameBalance.BOT_FIRST_ID))
        details = [
            ['setName', toon.getName()],
            ['setExperience', base64.b64encode(toon.experience.makeNetString()).decode()],
            ['setTrackAccess', toon.getTrackAccess()],
            ['setTrackBonusLevel', [-1] * 7],
            ['setInventory', base64.b64encode(toon.inventory.makeNetString()).decode()],
            ['setHp', toon.getHp()],
            ['setMaxHp', toon.getMaxHp()],
            ['setDefaultShard', self.air.districtId],
            ['setLastHood', ZoneUtil.getHoodId(toon.zoneId or 0)],
        ]
        self.air.netMessenger.send('botDetailsFound', [playerId, toonId, json.dumps(details)])

    # ---- for the admin panel

    def describe(self):
        out = []
        for toon in self.toons:
            doing = 'fighting Cogs' if toon.getBattleId() > 0 else 'leaving' if toon.goneAt is not None else toon.mind.doing
            out.append({'name': toon.getName(), 'hp': toon.getHp(), 'maxHp': toon.getMaxHp(), 'doing': doing,
                        'where': TTLocalizer.GlobalStreetNames[ZoneUtil.getCanonicalZoneId(toon.street.zoneId)][-1]
                        if toon.street.zoneId else 'somewhere else'})
        return {'level': self.level, 'out': out, 'cast': GameBalance.BOT_CAST,
                'streets': [TTLocalizer.GlobalStreetNames[zoneId][-1] for zoneId in GameBalance.BOT_STREETS]}
