"""How bot Toons ride the trolley: with a player when one gets on, or now and then on their own.

BotGamesAI plays the games. This is everything around them: the ride, the waiting, the shop after a game, the way back.
"""
import random
import traceback

from panda3d.core import Point3

from toontown.shtiker.PurchaseManagerAI import PurchaseManagerAI
from toontown.shtiker.PurchaseManagerConstants import PURCHASE_WAITING_STATE
from toontown.toon import BotGamesAI
from toontown.toon.BotTimeAI import now, wait
from toontown.toonbase import ToontownGlobals

RUN_SPEED = 20.0
SEATS = 4
SEATS_ALONE = 2  # So many bots at most sit on a trolley without players.
NEAR = 45
FRIEND_NEAR = 120
PATIENCE = 90
AGAIN = 0.75
HOP_OFF_SECONDS = 2.4
LETS_PLAY = (508, 1000, 1406, 305)
GOOD_GAME = (301, 302, 304, 505, 308, 309)


class Stage:
    """Where a bot is while it plays."""

    def __init__(self, zoneId):
        self.zoneId = zoneId


def playersOnBoard(bots, trolley):
    return [toonId for toonId in trolley.seats if toonId and bots.isPlayer(toonId)]


def friendsOf(toon, bots, aboard):
    """How many others go along with a player on board and will come in a moment. They get their places first."""
    if toon.mind.companion in aboard:
        return 0
    return sum(1 for other in bots.toons if other.mind.companion in aboard and other.street is toon.street and not other.mind.riding
               and not other.mind.isBusy() and not other.getBattleId() and toon.distanceTo(other) < FRIEND_NEAR)


def hasSeatFor(toon, bots, trolley):
    """Whether this bot may get on now. Seats stay free for players who might still come."""
    if trolley.isDeleted() or trolley.getState() not in ('waitEmpty', 'waitCountdown'):
        return False
    taken = [toonId for toonId in trolley.seats if toonId]
    coming = [other for other in bots.toons if other is not toon and other.mind.riding and other.doId not in taken
              and other.street is toon.street and not other.inside]
    aboard = playersOnBoard(bots, trolley)
    if any(bots.isLeftAlone(playerId) for playerId in aboard):
        return False
    waiting = [player for player in bots.playersOn(toon.street.zoneId) if player.doId not in aboard
               and min(toon.street.map.trolley, key=lambda spot: (spot - player.getPos()).length(), default=None)
               and any((spot - player.getPos()).length() < NEAR for spot in toon.street.map.trolley)]
    seats = SEATS - min(len(waiting), 2) if aboard else SEATS_ALONE
    return len(taken) + len(coming) + friendsOf(toon, bots, aboard) < seats


def wantsToRide(mind):
    """Asked again and again. A bot makes up its mind once each time that a player gets on."""
    toon, bots = mind.toon, mind.bots
    trolley = toon.street.trolley
    if not trolley or trolley.isDeleted() or trolley.getState() != 'waitCountdown' or not toon.street.map.trolley \
            or mind.askedToRide == trolley.leavesAt or not playersOnBoard(bots, trolley):
        return False
    mind.askedToRide = trolley.leavesAt
    far = min(toon.distanceTo(spot) for spot in toon.street.map.trolley)
    if far * 1.3 / RUN_SPEED + 1.5 > trolley.leavesAt - now() or not hasSeatFor(toon, bots, trolley):
        return False
    if mind.companion:
        return mind.companion in trolley.seats
    return random.random() < (0.95 if mind.waitingForTrolley else 0.4 + 0.5 * mind.who.sociable)


def ride(mind):
    """Runs to the trolley, gets on, plays, and comes back."""
    toon, bots = mind.toon, mind.bots
    trolley = toon.street.trolley
    mind.riding, mind.doing = True, 'running to the trolley'
    try:
        yield from wait(random.uniform(0, 0.8))
        spot = random.choice(toon.street.map.trolley)
        toon.go(spot)
        while toon.path or toon.isInAir():
            if not hasSeatFor(toon, bots, trolley):
                return
            yield
        if toon.distanceTo(spot) > 9 or not hasSeatFor(toon, bots, trolley):
            return
        mind.locked = True
        toon.stopMoving()
        with toon.air.actingAs(toon.doId):
            trolley.requestBoard()
        if trolley.findAvatar(toon.doId) is None:
            toon.startMoving()
            return
        mind.doing = 'on the trolley'
        if random.random() < 0.2 + 0.4 * mind.who.chatty:
            toon.say(LETS_PLAY, random.uniform(0.5, 2.5))
        while mind.game is None:
            if trolley.isDeleted() or trolley.findAvatar(toon.doId) is None:
                # No player was on board. The bots are just gone, and others come.
                toon.goneAt = now()
                return
            if (mind.companion or mind.order) and trolley.accepting and not playersOnBoard(bots, trolley):
                if (yield from __hopOff(mind, trolley)):
                    return
                continue
            yield
        while mind.game:
            game, mind.game = mind.game, None
            yield from __play(mind, game)
            yield from __shop(mind)
        yield from __comeBack(mind)
    finally:
        mind.riding = mind.locked = False
        mind.game = toon.inside = None


def __hopOff(mind, trolley):
    """The player that it goes along with hopped off, or somebody told it something: it stays here. Returns whether it is off."""
    toon = mind.toon
    yield from wait(random.uniform(1, 1.6))  # It sits down first.
    seat = trolley.findAvatar(toon.doId)
    if seat is None or not trolley.accepting or playersOnBoard(mind.bots, trolley):
        return False
    with toon.air.actingAs(toon.doId):
        trolley.requestExit()
    yield from wait(HOP_OFF_SECONDS)
    spots = toon.street.map.trolley
    spot = spots[min(seat, len(spots) - 1)]
    toon.setPosHpr(spot[0], spot[1], spot[2], toon.getH(), 0, 0)
    toon.sendCurrentPosition()
    toon.b_setAnimState('Happy', 1)
    toon.startMoving()
    return True


def takeAlong(bots, game, botIds):
    """The trolley arrives: these bots are in the zone of the game before the players look around there."""
    for botId in botIds:
        toon = bots.air.doId2do[botId]
        toon.mind.game = game
        toon.inside = Stage(game.zoneId)
        toon.b_setParent(ToontownGlobals.SPHidden)
        toon.b_setLocation(bots.air.districtId, game.zoneId)


def __play(mind, game):
    mind.doing = 'playing a trolley game'
    me = BotGamesAI.Player(mind.toon, game)
    yield from wait(random.uniform(0.5, 2))
    me.do('setAvatarJoined')
    while me.stage() == 'frameworkWaitClientsJoin':
        yield
    yield from wait(random.uniform(0.5, 3))
    me.do('setAvatarReady')
    while me.stage() == 'frameworkWaitClientsReady':
        yield
    if game.minigameId != ToontownGlobals.TravelGameId:
        # There everybody just sits, where the games of the players put them.
        mind.toon.startMoving()
    playing = BotGamesAI.GAMES[game.minigameId](me)
    while me.stage() == 'frameworkGame':
        if playing:
            try:
                next(playing)
            except StopIteration:
                playing = None
            except Exception:
                # The players' game goes on without this one.
                mind.bots.notify.warning('%s got lost in %s' % (mind.toon.getName(), game.__class__.__name__))
                mind.bots.notify.warning(traceback.format_exc())
                playing = None
        yield
    if playing:
        playing.close()
    mind.toon.stopMoving()
    if me.stage() == 'frameworkWaitClientsExit':
        yield from wait(random.uniform(0.3, 1.2))
        me.do('setAvatarExited')
    while me.stage() == 'frameworkWaitClientsExit':
        yield


def __shop(mind):
    """The page with the jellybeans after a game. Ends when everybody made up their mind; then mind.game may be new."""
    toon = mind.toon
    mind.doing = 'counting jellybeans'
    toon.b_setParent(ToontownGlobals.SPHidden)
    end, shop = now() + 10, None
    while not shop:
        if now() > end:
            return
        shop = next((shop for shop in toon.air.doFindAllInstances(PurchaseManagerAI)
                     if shop.zoneId == toon.zoneId and not shop.isShutdown and toon.doId in shop.getInvolvedPlayerIds()), None)
        yield
    mind.gamesPlayed += 1
    decides, hurries = now() + random.uniform(2.5, 9), False
    while now() < decides and shop.receivingButtons:
        if not hurries and not any(state == PURCHASE_WAITING_STATE and mind.bots.isPlayer(playerId)
                                   for playerId, state in zip(shop.playerIds, shop.playerStates)):
            # Everybody waits for the bots.
            hurries, decides = True, min(decides, now() + random.uniform(0.3, 1.5))
        yield
    if shop.receivingButtons and not shop.isDeleted():
        with toon.air.actingAs(toon.doId):
            # Nobody leaves in the middle of a trip on the Trolley Tracks.
            if shop.metagameRound > -1 or random.random() < AGAIN ** mind.gamesPlayed + 0.15:
                shop.requestPlayAgain()
            else:
                shop.requestExit()
    end = now() + PATIENCE
    while shop.receivingButtons and not shop.isDeleted() and now() < end:
        yield
    yield from wait(random.uniform(0.2, 1))
    if not shop.isShutdown and not shop.isDeleted():
        with toon.air.actingAs(toon.doId):
            shop.setInventory(toon.inventory.makeNetString(), toon.getMoney(), 1)
    while not shop.isShutdown and not shop.isDeleted() and now() < end:
        yield


def isNobodyThere(mind):
    """Whether nobody waits for it at the place that it came from. A player that it goes along with comes back as well."""
    air, street = mind.toon.air, mind.toon.street
    return street.hood not in air.hoods or mind.companion not in air.doId2do and not mind.bots.playersOn(street.zoneId, inside=True)


def __comeBack(mind):
    """Teleports back to the playground, as players do, or is gone if nobody is there."""
    toon, street = mind.toon, mind.toon.street
    if isNobodyThere(mind):
        # The player comes back in a moment as well.
        yield from wait(random.uniform(1, 4))
        if isNobodyThere(mind):
            toon.goneAt = now()
            return
    mind.doing = 'arriving'
    door = street.map.trolley[0]
    pos = street.map.randomSpot(lambda pos: 12 < (pos - door).length() < 70, tries=200) or Point3(door)
    toon.setPosHpr(pos[0], pos[1], pos[2], random.uniform(0, 360), 0, 0)
    toon.b_setAnimState('TeleportIn', 1)
    toon.b_setLocation(toon.air.districtId, street.zoneId)
    toon.sendCurrentPosition()
    toon.b_setParent(ToontownGlobals.SPRender)
    toon.inside = None
    yield from wait(2.8)
    toon.b_setAnimState('Happy', 1)
    toon.startMoving()
    mind.stayUntil = max(mind.stayUntil, now() + random.uniform(20, 120))
    if random.random() < 0.5 * mind.who.chatty:
        toon.say(GOOD_GAME, random.uniform(0.3, 2))


def waitForTrolley(mind):
    """Stands around at the trolley. Goes with a player, or alone after a while."""
    toon, bots = mind.toon, mind.bots
    trolley = toon.street.trolley
    mind.waitingForTrolley, mind.doing = True, 'waiting for the trolley'
    try:
        spot = bots.beside(toon.street, random.choice(toon.street.map.trolley), 14)
        if not spot:
            return
        toon.go(spot)
        while toon.path:
            yield
        end = now() + random.uniform(8, 35)
        while now() < end:
            yield from mind.fidget(random.uniform(1, 4))
    finally:
        mind.waitingForTrolley = False
    if random.random() < 0.6 and not bots.playersNear(toon.street, toon.street.map.trolley[0], NEAR) \
            and hasSeatFor(toon, bots, trolley):
        yield from ride(mind)
