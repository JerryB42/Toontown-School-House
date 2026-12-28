"""The other Toons of an account at home: while one of them plays, the others run around the estate.

They are made from what the database knows about them, with numbers of their own, and never leave the estate. The map of
the estate is ai/streetmaps/16000.json.
"""
import math
import random
import traceback
from types import SimpleNamespace

from direct.directnotify import DirectNotifyGlobal
from direct.task import Task
from panda3d.core import Point3

from toontown.ai.StreetMap import StreetMap
from toontown.estate import HouseGlobals
from toontown.toon import BotPlaygroundAI
from toontown.toon.BotMindAI import BotMindAI
from toontown.toon.BotTimeAI import now, wait
from toontown.toon.BotToonAI import BotToonAI
from toontown.toonbase import GameBalance, ToontownGlobals

TICK = 0.03
LONGEST_STEP = 0.25
WAITS = 0.5  # So long after the player it looks whether everybody is still right here.
YARD = 48  # So far from its own house a Toon mostly stays.
SEES = 26
GREETS_AGAIN = 90
HELLO = (100, 101, 102, 103, 104)
LOOKS = ('setDNAString', 'setName', 'setMaxHp', 'setHat', 'setGlasses', 'setBackpack', 'setShoes', 'setNametagStyle')

nextNumber = 0


class Grounds:
    """The estate, as far as a bot Toon needs to know about its street."""
    isPlayground = True
    isHeadquarters = isLobby = False
    planner = trolley = hood = None
    map = None

    def __init__(self, zoneId):
        if Grounds.map is None:
            Grounds.map = StreetMap(ToontownGlobals.MyEstate)
        self.zoneId = zoneId

    def zoneAt(self, pos):
        return self.zoneId


class HomeMind(BotMindAI):
    """What a Toon does at home."""

    def __init__(self, toon, home):
        BotMindAI.__init__(self, toon, toon.air.botToons)
        self.home = home
        self.nextLook = now() + random.uniform(1, 3)
        self.metAt = {}
        self.rested = False  # Whether the last thing it did was standing around.

    def step(self, time):
        if self.plan is None:
            self.plan = self.__choose()
        if time >= self.nextLook and not self.isBusy():
            self.nextLook = time + 0.4
            self.__greet(time)
        try:
            next(self.plan)
        except StopIteration:
            self.plan = None

    def __choose(self):
        who = self.who
        self.rested = not self.rested and random.random() < 0.4
        if not self.rested:
            return self.__runAbout()  # Never standing around twice in a row.
        plans = [(BotPlaygroundAI.hangOut(self), 1.4 + who.lazy)]
        others = [other for other in self.home.toons if other is not self.toon and not other.mind.isBusy()
                  and not other.mind.rested]
        if others:
            plans.append((BotPlaygroundAI.talkWith(self, random.choice(others), 1), 0.6 + 1.2 * who.sociable))
        return random.choices([plan for plan, _ in plans], [weight for _, weight in plans])[0]

    def change(self, plan):
        # Somebody wants to talk, or a player is here. It stands still for that, so it runs somewhere next.
        self.rested = True
        BotMindAI.change(self, plan)

    def __runAbout(self):
        """Mostly around its own house, sometimes over to the pond or to the others."""
        self.doing = 'running around at home'
        for _ in range(random.choice((1, 2, 2, 3))):
            spot = self.home.spotNear(self.toon.house, YARD if random.random() < 0.85 else 400, self.toon)
            if not spot:
                return
            self.toon.go(spot)
            while self.toon.path:
                yield
            if random.random() < 0.6:
                yield from self.fidget(random.uniform(0.5, 4))

    def __greet(self, time):
        for player in self.home.players():
            if self.toon.distanceTo(player) < SEES and time >= self.metAt.get(player.doId, 0) and self.talkingTo is None:
                self.metAt[player.doId] = time + GREETS_AGAIN * random.uniform(1, 2)
                self.change(self.__sayHello(player))
                return

    def __sayHello(self, player):
        toon, self.doing = self.toon, 'saying hello'
        yield from wait(random.uniform(0.2, 0.8))
        while toon.isInAir():
            yield
        toon.turnTo = math.degrees(math.atan2(-(player.getX() - toon.getX()), player.getY() - toon.getY()))
        yield from wait(0.5)
        toon.say(HELLO)
        BotPlaygroundAI.emote(toon, BotPlaygroundAI.WAVE)
        yield from wait(3)


class HomeToonAI(BotToonAI):
    def __init__(self, air, home, avatar, house):
        global nextNumber
        dice = random.Random(avatar['avId'])
        character = SimpleNamespace(
            number=0, name='Toon', seed=str(avatar['avId']), gender='m', laff=15, tracks=[0, 0, 0, 0, 1, 1, 0],
            experience=[0] * 7, carry=20, turnSpeed=dice.uniform(85, 130),
            dress=lambda dna: dna.newToonRandom(seed=avatar['avId']),  # Its own looks come right after this.
            **{name: dice.random() for name in ('fighter', 'jumpy', 'chatty', 'sociable', 'lazy')})
        BotToonAI.__init__(self, air, air.botToons, character)
        self.realId = avatar['avId']
        self.house = house
        self.doId = GameBalance.HOME_FIRST_ID + nextNumber
        nextNumber = (nextNumber + 1) % GameBalance.HOME_NUMBERS
        for field in LOOKS:
            if field in avatar:
                getattr(self, field)(*avatar[field])
        self.setHp(self.getMaxHp())
        self.street = home.grounds
        self.ground = home.grounds.map
        self.mind = HomeMind(self, home)


class EstateToonsAI:
    notify = DirectNotifyGlobal.directNotify.newCategory('EstateToonsAI')

    def __init__(self, manager, estate, avatars):
        self.manager, self.air, self.estate = manager, manager.air, estate
        self.air.dclassesByName['HomeToonAI'] = self.air.dclassesByName['DistributedToonAI']
        self.toons = []
        self.isSeen = False
        self.last, self.nextLook = now(), 0
        try:
            self.grounds = Grounds(estate.zoneId)
        except Exception:
            # The player waits for the estate, with or without the others.
            self.notify.warning('no map of the estate')
            self.notify.warning(traceback.format_exc())
            return
        for index, avatar in avatars.items():
            if not avatar or avatar['avId'] in self.air.doId2do:
                continue
            try:
                self.__bring(avatar, Point3(*HouseGlobals.houseDrops[index][:3]))
            except Exception:
                self.notify.warning('Toon %s could not come home' % avatar['avId'])
                self.notify.warning(traceback.format_exc())
        if self.toons:
            taskMgr.add(self.__tick, estate.uniqueName('home-toons'))

    def __bring(self, avatar, house):
        toon = HomeToonAI(self.air, self, avatar, house)
        spot = self.spotNear(house, 34) or self.spotNear(house, 400)
        toon.appear(spot, random.uniform(0, 360), self.estate.zoneId)
        toon.b_setAnimState('Happy', 1)
        toon.startMoving()
        self.toons.append(toon)

    def players(self):
        return [player for player in self.manager.estate2toons.get(self.estate, ()) if not player.isDeleted()
                and player.zoneId == self.estate.zoneId]

    def spotNear(self, pos, feet, runner=None):
        """An open spot around pos. For somebody who runs there, not right where they are."""
        ground = self.grounds.map
        return ground.randomSpot(lambda spot: math.hypot(spot[0] - pos[0], spot[1] - pos[1]) < feet
                                 and (runner is None or runner.distanceTo(spot) > 18)
                                 and not any(toon.distanceTo(spot) < 6 for toon in self.toons), tries=250)

    def __tick(self, task):
        passed = now() - self.last
        if passed < TICK:
            return Task.cont
        self.last = now()
        if self.last >= self.nextLook:
            self.nextLook = self.last + WAITS
            for toon in [toon for toon in self.toons if toon.realId in self.air.doId2do]:
                self.__remove(toon)  # This one is playing now.
            self.isSeen = bool(self.players())
        if self.isSeen:
            for toon in self.toons[:]:
                try:
                    toon.step(min(passed, LONGEST_STEP))
                except Exception:
                    self.notify.warning('%s got stuck at home' % toon.getName())
                    self.notify.warning(traceback.format_exc())
                    self.__remove(toon)
        return Task.cont

    def __remove(self, toon):
        self.toons.remove(toon)
        toon.mind.cancel()
        toon.requestDelete()

    def stop(self):
        taskMgr.remove(self.estate.uniqueName('home-toons'))
        for toon in self.toons[:]:
            self.__remove(toon)
