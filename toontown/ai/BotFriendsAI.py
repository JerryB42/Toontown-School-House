"""Bot Toons as friends of players.

A bot Toon says yes when a player wants to be friends. From then on it is online now and then, like any friend, whether
or not it is around: the player can teleport to it, whisper to it and call it for help. A friend that is online but not
around waits in the quiet zone. Friends get stronger from the fights that they win together with players.
"""
import json
import random
import time

from direct.distributed.PyDatagram import PyDatagram
from direct.distributed.MsgTypes import CLIENTAGENT_DECLARE_OBJECT
from panda3d.core import Point3

from otp.otpbase import OTPGlobals
from otp.otpbase.OTPGlobals import QuietZone
from toontown.ai import StreetMap
from toontown.hood import ZoneUtil
from toontown.toon import BotOrders, ToonDNA
from toontown.toonbase.ToontownBattleGlobals import LAST_REGULAR_GAG_LEVEL
from toontown.toon.BotTimeAI import now, wait
from toontown.toon.BotToonAI import BotToonAI
from toontown.toon.BotTrolleyAI import Stage
from toontown.toonbase import GameBalance, ToontownGlobals

SLOT_SECONDS = 40 * 60  # So long a friend stays online or offline.
ONLINE = 0.72
TELEPORT_OUT, TELEPORT_IN = 3.6, 2.8
VISIT = 0.1  # How likely an online friend comes by, each time that it thinks about it.
GOES_ALONG = 60 * 60  # Until the player tells it to stop.
WAITS_FOR_VISIT, VISIT_SECONDS = 40, 4 * 60
LOST = 60

HELLO = (101, 102, 104)
STRONGER = (301, 302, 304)


class Elsewhere:
    """Where friends are while they are online but not around."""
    zoneId = 0
    isPlayground = isHeadquarters = isLobby = False
    map = planner = trolley = hood = None
    seenFrom = {}


ELSEWHERE = Elsewhere()


def isBotId(toonId):
    return GameBalance.BOT_FIRST_ID <= toonId < GameBalance.BOT_FIRST_ID + 1000 * len(GameBalance.BOT_LAFF)


class BotFriendsAI:
    def __init__(self, bots):
        self.bots = bots
        self.air = bots.air
        self.grown = {}  # By character: the fights that it won together with friends.
        self.told = {}  # By player and character: whether the player's game shows it as online.
        self.greeted = set()
        self.lost = {}  # By character: since when the player that it goes along with is out of reach.
        self.later = []
        self.air.netMessenger.accept('botFriends', self, self.sendList)

    # ---- who is whose friend

    def numbersOf(self, player):
        return [friend[0] - GameBalance.BOT_FIRST_ID for friend in player.getFriendsList() if isBotId(friend[0])]

    def isFriend(self, toon, player):
        return toon.character.number in self.numbersOf(player)

    def playersOf(self, toon):
        return [player for player in self.air.getPlayers() if self.isFriend(toon, player)]

    def __onlineOf(self, numbers, time_):
        slot = lambda number: int((time_ + number * 977) // SLOT_SECONDS)
        luck = lambda number: random.Random('online-%d-%d' % (number, slot(number))).random()
        online = {number for number in numbers if luck(number) < ONLINE}
        # Somebody always is.
        return online or set(numbers and [min(numbers, key=lambda number: random.Random(
            'first-%d-%d' % (number, time_ // SLOT_SECONDS)).random())])

    # ---- every second

    def look(self, time_):
        self.__doLater()
        self.__obeyLater()
        wanted, here = set(), set()
        for player in self.air.getPlayers():
            here.add(player.doId)
            numbers = self.numbersOf(player) if self.bots.level != 'Off' else []
            online = self.__onlineOf(numbers, time_)
            wanted |= online
            for number in numbers:
                isOn = number in online or self.bots.toonOf(number) is not None
                if self.told.get((player.doId, number), isOn) != isOn:
                    self.told[player.doId, number] = isOn
                    self.air.netMessenger.send('botFriendTold', [player.doId, GameBalance.BOT_FIRST_ID + number, isOn])
            if numbers and player.doId not in self.greeted:
                self.greeted.add(player.doId)
                self.__after(8, self.sendList, player.doId)
                self.__after(random.uniform(20, 45), self.__sayHello, player.doId)
        self.told = {key: isOn for key, isOn in self.told.items() if key[0] in here}
        self.greeted &= here
        for number in wanted:
            if not self.bots.toonOf(number) and GameBalance.BOT_FIRST_ID + number not in self.air.doId2do:
                self.__comeOnline(number)
        for toon in self.bots.toons[:]:
            if toon.street is ELSEWHERE and toon.character.number not in wanted:
                self.bots.remove(toon)
            elif toon.mind.companion and toon.street is not ELSEWHERE and not toon.mind.riding:
                self.__stayTogether(toon, time_)

    def __after(self, seconds, what, *args):
        self.later.append((time.time() + seconds, what, args))

    def __doLater(self):
        due = [entry for entry in self.later if entry[0] <= time.time()]
        self.later = [entry for entry in self.later if entry[0] > time.time()]
        for _, what, args in due:
            what(*args)

    # ---- the friends list

    def sendList(self, playerId, tries=8):
        """The player's game asked for the names and faces of all friends."""
        player = self.air.doId2do.get(playerId)
        if player is None:
            # Their game asks for the list a moment before they come into the district.
            if tries:
                self.__after(1.5, self.sendList, playerId, tries - 1)
            return
        if not self.bots.isPlayer(playerId):
            return
        numbers = self.numbersOf(player)
        if not numbers:
            return
        online = self.__onlineOf(numbers, time.time()) if self.bots.level != 'Off' else set()
        details, ids = [], []
        for number in numbers:
            who, toonId = self.bots.characterOf(number), GameBalance.BOT_FIRST_ID + number
            dna = ToonDNA.ToonDNA()
            who.dress(dna)
            details.append([toonId, who.name, dna.makeNetString().hex()])
            self.told[playerId, number] = number in online or self.bots.toonOf(number) is not None
            if self.told[playerId, number]:
                ids.append(toonId)
            self.__declare(player, toonId)
        # In small parts, because one message can't be long.
        for i in range(0, len(details), 8):
            part = details[i:i + 8]
            self.air.netMessenger.send('botFriendsFound', [playerId, json.dumps(part), [
                toonId for toonId, _, _ in part if toonId in ids]])

    def __declare(self, player, toonId):
        """Lets the player's game send whispers to a Toon that it does not see."""
        dg = PyDatagram()
        dg.addServerHeader(player.GetPuppetConnectionChannel(player.doId), self.air.ourChannel, CLIENTAGENT_DECLARE_OBJECT)
        dg.addUint32(toonId)
        dg.addUint16(self.air.dclassesByName['DistributedToonAI'].getNumber())
        self.air.send(dg)

    def ask(self, manager, player, toon, context):
        """A player wants to be friends. It takes a moment to answer, as everybody does."""
        def consider():
            if context in manager.requests:
                manager.sendUpdateToAvatarId(player.doId, 'friendConsidering', [
                    10 if self.bots.isLeftAlone(player.doId) else 1, context])

        def answer():
            asked = manager.requests.pop(context, None)
            if not asked or asked[1] == 'cancelled' or self.bots.isLeftAlone(player.doId) or player.isDeleted():
                return
            if len(player.getFriendsList()) >= OTPGlobals.MaxFriends:
                manager.sendUpdateToAvatarId(player.doId, 'friendResponse', [0, context])
                return
            manager.sendUpdateToAvatarId(player.doId, 'friendResponse', [1, context])
            self.__declare(player, toon.doId)
            player.extendFriendsList(toon.doId, 0)
            player.d_setFriendsList(player.getFriendsList())
            self.told[player.doId, toon.character.number] = True
            self.greeted.add(player.doId)
            self.air.questManager.toonMadeFriend(player, toon)
            if not toon.isDeleted():
                toon.say(STRONGER, 1)

        self.__after(random.uniform(1, 2.5), consider)
        self.__after(random.uniform(3.5, 6), answer)

    # ---- coming and going

    def __comeOnline(self, number):
        toon = BotToonAI(self.air, self.bots, self.bots.characterOf(number))
        toon.street, toon.ground = ELSEWHERE, None
        toon.inside = Stage(QuietZone)
        toon.appear(Point3(0, 0, 0), 0, QuietZone, ToontownGlobals.SPHidden)
        toon.mind.locked = True
        toon.mind.plan = self.__waitElsewhere(toon)
        self.bots.toons.append(toon)

    def __waitElsewhere(self, toon):
        toon.mind.doing = 'online'
        while True:
            yield from wait(random.uniform(20, 60))
            players = [player for player in self.playersOf(toon) if self.placeOf(player) and not player.getBattleId()
                       and not self.bots.isLeftAlone(player.doId)]
            if players and random.random() < VISIT:
                player = random.choice(players)
                yield from self.__comeTo(toon, self.placeOf(player), player)
                toon.say(HELLO, random.uniform(0.5, 1.5))
                return

    def placeOf(self, player):
        """The street or playground that a player is in, if bot Toons can go there."""
        streetId = self.bots.streetOf(player.zoneId or 0)
        return streetId if self.bots.isPlace(streetId) else None

    def __placeFor(self, toon, player):
        """Where a friend is when a player looks for it. It stays the same for a while."""
        number = toon.character.number
        places = [zoneId for zoneId in GameBalance.BOT_PLAYGROUNDS + GameBalance.BOT_STREETS if StreetMap.hasMap(zoneId)
                  and (zoneId in self.air.suitPlanners or any(hood.zoneId == zoneId for hood in self.air.hoods))
                  and ZoneUtil.getHoodId(zoneId) in player.getHoodsVisited()]
        home = [zoneId for zoneId in places if ZoneUtil.getHoodId(zoneId) == list(GameBalance.BOT_LAFF)[number // 1000]]
        if not places:
            return None
        return random.Random('place-%d-%d' % (number, time.time() // SLOT_SECONDS)).choice(home or places)

    def __comeTo(self, toon, streetId, player=None, companion=0):
        """Teleports to a street or a playground, next to a player if there is one."""
        mind = toon.mind
        mind.locked = True
        if companion:
            # From now on, so that the player can still call it off.
            mind.companion, mind.companionUntil = player.doId, now() + companion
        if toon.street is not ELSEWHERE:
            toon.stopMoving()
            toon.b_setAnimState('TeleportOut', 1)
            yield from wait(TELEPORT_OUT)
        street = self.bots.streetFor(streetId)
        ground, spot = street.map, None
        if player and not player.isDeleted() and self.bots.streetOf(player.zoneId) == streetId:
            far = lambda pos: (pos - player.getPos()).length()
            spot = self.bots.beside(street, player.getPos(), 17) or ground.randomSpot(lambda pos: 10 < far(pos) < 60, tries=250)
        spot = spot or ground.randomSpot(street.zoneAt)
        toon.street, toon.ground, toon.inside = street, street.newGround(), None
        self.bots.emptySince[streetId] = time.time()
        toon.setPosHpr(spot[0], spot[1], spot[2], random.uniform(0, 360), 0, 0)
        if player and not player.isDeleted():
            toon.lookAt(player.getX(), player.getY(), spot[2])
        toon.b_setAnimState('TeleportIn', 1)
        toon.b_setLocation(self.air.districtId, street.zoneAt(spot) or street.zoneId)
        self.bots.dressUp(toon)
        toon.sendCurrentPosition()
        toon.b_setParent(ToontownGlobals.SPRender)
        mind.stayUntil = now() + 60 * random.uniform(*GameBalance.BOT_STAY)
        mind.doing = 'arriving'
        yield from wait(TELEPORT_IN)
        toon.b_setAnimState('Happy', 1)
        toon.startMoving()
        mind.locked = False

    def __isBusy(self, toon):
        """Whether it can do nothing else right now."""
        return toon.goneAt is not None or toon.getBattleId() > 0 or toon.street is not ELSEWHERE and toon.mind.isBusy()

    def __stayTogether(self, toon, time_):
        """A friend that goes along with a player comes after them to the next street."""
        number, player = toon.character.number, self.air.doId2do.get(toon.mind.companion)
        if player is None or self.bots.streetOf(player.zoneId or 0) == toon.street.zoneId \
                or ZoneUtil.getBranchZone(player.zoneId or 0) == toon.street.zoneId:
            self.lost.pop(number, None)
            return
        since = self.lost.setdefault(number, time_)
        if time_ - since > LOST or now() > toon.mind.companionUntil:
            toon.mind.companion = None
            self.lost.pop(number, None)
        elif time_ - since > 4 and self.placeOf(player) and not self.__isBusy(toon):
            self.lost.pop(number, None)
            self.__start(toon, self.__comeTo(toon, self.placeOf(player), player, toon.mind.companionUntil - now()))

    def __start(self, toon, plan):
        toon.mind.cancel()
        toon.mind.plan = plan
        next(plan)

    # ---- visits

    def visit(self, toon, playerId):
        """A player asks where this friend is, to teleport there."""
        player = self.air.doId2do.get(playerId)
        if player is None or not self.bots.isPlayer(playerId):
            return
        answer = lambda *where: player.sendUpdateToAvatarId(playerId, 'teleportResponse', [toon.doId, *where])
        if not self.isFriend(toon, player) or self.__isBusy(toon):
            answer(0, 0, 0, 0)
            return
        if toon.street is ELSEWHERE:
            streetId = self.__placeFor(toon, player)
            if not streetId:
                answer(0, 0, 0, 0)
                return
            self.__start(toon, self.__receive(toon, player, streetId))
        else:
            toon.mind.change(self.__receive(toon, player))
        answer(1, self.air.districtId, ZoneUtil.getHoodId(toon.street.zoneId), toon.zoneId)

    def __receive(self, toon, player, streetId=None):
        """Waits for a player who teleports here, and goes along with them."""
        if streetId:
            yield from self.__comeTo(toon, streetId)
        toon.mind.doing = 'waiting for a friend'
        end = now() + WAITS_FOR_VISIT
        while now() < end and not player.isDeleted():
            self.bots.emptySince[toon.street.zoneId] = time.time()
            if self.bots.streetOf(player.zoneId or 0) == toon.street.zoneId and toon.distanceTo(player) < 60:
                yield from wait(random.uniform(2.5, 4))
                toon.say(HELLO)
                toon.mind.companion, toon.mind.companionUntil = player.doId, now() + VISIT_SECONDS
                return
            yield from toon.mind.fidget(1)

    # ---- whispers

    def __whisper(self, toon, player, phrases, delay=0):
        phrase = random.choice(phrases)

        def send():
            if not player.isDeleted():
                player.sendUpdateToAvatarId(player.doId, 'setWhisperSCFrom', [toon.doId, phrase])

        self.__after(delay or random.uniform(1, 3), send)

    def __sayHello(self, playerId):
        """A friend that is online says hello when a player comes into the game."""
        player = self.air.doId2do.get(playerId)
        if player is None or not self.bots.isPlayer(playerId):
            return
        friends = [toon for toon in self.bots.toons if toon.street is ELSEWHERE and self.isFriend(toon, player)]
        if friends and random.random() < 0.7:
            self.__whisper(random.choice(friends), player, HELLO, 0.1)

    def whispered(self, toon, playerId, order):
        """A player told a bot Toon something with its whisper panel."""
        player = self.air.doId2do.get(playerId)
        if player is None or not self.bots.isPlayer(playerId) or order not in BotOrders.ORDERS:
            return
        if order in BotOrders.GAG_ORDERS:
            self.__askForGags(toon, player, order)
            return
        if order in BotOrders.COG_ORDERS:
            self.__askForCog(toon, player, order)
            return
        self.bots.alone.pop(playerId, None)
        toon.mind.order = None
        self.__obey(toon, player, order)

    def __askForGags(self, toon, player, order):
        """From now on it plays this kind of gag in fights with this player. It counts at once, also in the middle of a fight."""
        track = BotOrders.GAG_ORDERS.index(order)
        answer = BotOrders.GAG_ANSWERS[track]
        if order == BotOrders.ANY_ORDER:
            toon.gagAsk = None
        elif order == BotOrders.MATCH_ORDER:
            toon.gagAsk = player.doId, BotOrders.MATCH
        elif not toon.hasTrackAccess(track):
            answer = BotOrders.NO_SUCH_GAGS
        else:
            toon.gagAsk = player.doId, track
            if not [level for level in range(LAST_REGULAR_GAG_LEVEL + 1) if toon.inventory.numItem(track, level) > 0]:
                answer = BotOrders.OUT_OF_GAGS
        self.__whisper(toon, player, (answer,), random.uniform(0.5, 1.2))

    def __askForCog(self, toon, player, order):
        """It attacks this Cog until the Cog is gone, with the kind of gag that it was asked for, if there is one."""
        number = BotOrders.COG_ORDERS.index(order)
        battle = self.air.doId2do.get(toon.getBattleId()) if toon.getBattleId() > 0 else None
        cogs = battle.activeSuits if battle and player.doId in battle.activeToons else []
        answer = BotOrders.NO_COG
        if number < len(cogs):
            toon.cogAsk = player.doId, cogs[number].doId
            answer = BotOrders.GET_COG
        self.__whisper(toon, player, (answer,), random.uniform(0.5, 1.2))

    def __obeyLater(self):
        """Those who were in a fight or in a shop when a player told them something do it now."""
        for toon in self.bots.toons[:]:
            if toon.mind.order and not self.__isBusy(toon):
                order, playerId = toon.mind.order
                toon.mind.order = None
                player = self.air.doId2do.get(playerId)
                if player and not player.isDeleted():
                    self.__obey(toon, player, order)

    def __obey(self, toon, player, order):
        mind, playerId = toon.mind, player.doId
        answer = lambda phrase: self.__whisper(toon, player, (phrase,), random.uniform(0.5, 1.2))
        busy, streetId = self.__isBusy(toon), self.placeOf(player)
        if order == BotOrders.STOP:
            if toon.gagAsk and toon.gagAsk[0] == playerId:
                toon.gagAsk = None
            if mind.companion != playerId and not mind.standing:
                answer(BotOrders.NOT_WITH_YOU)
                return
            mind.companion = None
            if not busy:
                mind.change(None)
            answer(BotOrders.SEE_YOU)
        elif toon.goneAt is not None or busy and mind.doing == 'going home':
            answer(BotOrders.NO_WAY)
        elif toon.getBattleId() > 0 and toon.getBattleId() == player.getBattleId() and order == BotOrders.HELP:
            answer(BotOrders.ALREADY_THERE)
        elif busy:
            mind.order = order, playerId
            answer(BotOrders.AFTER_FIGHT if toon.getBattleId() > 0 else BotOrders.AFTER_THIS)
        elif order == BotOrders.WAIT:
            if toon.street.zoneId != streetId:
                answer(BotOrders.NOT_WITH_YOU)
                return
            mind.companion = None
            mind.obey(mind.standStill(player))
            answer(BotOrders.WAITING)
        elif not streetId:
            answer(BotOrders.NO_WAY)
        elif toon.street.zoneId != streetId:
            # It comes first, and does the rest there.
            mind.order = order, playerId
            answer(BotOrders.COMING)
            self.__start(toon, self.__comeTo(toon, streetId, player, GOES_ALONG))
        elif order == BotOrders.DANCE:
            mind.obey(mind.dance())
        else:
            mind.companion, mind.companionUntil = playerId, now() + GOES_ALONG
            words, plan = self.__planFor(toon, player, order)
            answer(words)
            mind.obey(plan or mind.goAlong(player, GOES_ALONG))

    def __planFor(self, toon, player, order):
        """What it answers, and what it does. Without a plan it just goes along."""
        mind, street = toon.mind, toon.street
        if order == BotOrders.HELP:
            battle = self.air.doId2do.get(player.getBattleId()) if player.getBattleId() > 0 else None
            if battle is None:
                return BotOrders.NO_FIGHT, None
            if len(battle.toons) >= 4:
                return BotOrders.FIGHT_FULL, None
            self.bots.callForHelp(player.doId)
            return BotOrders.TO_YOUR_FIGHT, mind.help(battle)
        if order == BotOrders.FIGHT:
            if not mind.isFit():
                return BotOrders.TOO_HURT, None
            cog = self.bots.cogToldFor(toon)
            return (BotOrders.GET_COG, mind.hunt(cog)) if cog else (BotOrders.NO_COG, None)
        if order == BotOrders.BUILDING:
            doors = [self.bots.elevatorDoor(street, elevator) for elevator in self.bots.elevatorsOn(street)
                     if elevator.getState() in ('waitEmpty', 'waitCountdown')]
            if not doors:
                return BotOrders.NO_BUILDING, None
            door = min(doors, key=lambda door: toon.distanceTo(door.pos))
            spot = self.bots.beside(street, door.out(12), 6) or door.out(12)
            return BotOrders.KNOW_BUILDING, mind.lead(spot, player)
        if order == BotOrders.TROLLEY:
            if not street.trolley or street.trolley.isDeleted() or not street.map.trolley:
                return BotOrders.NO_TROLLEY, None
            stop = min(street.map.trolley, key=toon.distanceTo)
            return BotOrders.KNOW_TROLLEY, mind.lead(self.bots.beside(street, stop, 10) or Point3(*stop), player)
        return BotOrders.BEHIND_YOU, None

    # ---- getting stronger

    def wonTogether(self, toon):
        """This Toon won a fight together with players."""
        number = toon.character.number
        if not self.playersOf(toon):
            return
        self.grown[number] = self.grown.get(number, 0) + 1
        self.bots.changed = True
        laff = self.bots.characterOf(number, new=True).laff
        if laff > toon.getMaxHp():
            toon.b_setMaxHp(laff)
            toon.b_setHp(min(laff, toon.getHp() + laff // 4))
            toon.say(STRONGER, 2)
