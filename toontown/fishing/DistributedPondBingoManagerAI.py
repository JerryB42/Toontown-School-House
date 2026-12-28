import random

from direct.directnotify import DirectNotifyGlobal
from direct.distributed.ClockDelta import globalClockDelta
from direct.distributed.DistributedObjectAI import DistributedObjectAI

from toontown.fishing import BingoGlobals, FishGlobals
from toontown.fishing.BlockoutBingo import BlockoutBingo
from toontown.fishing.DiagonalBingo import DiagonalBingo
from toontown.fishing.FourCornerBingo import FourCornerBingo
from toontown.fishing.NormalBingo import NormalBingo
from toontown.fishing.ThreewayBingo import ThreewayBingo
from toontown.toonbase import GameBalance

CARDS = {BingoGlobals.NORMAL_CARD: NormalBingo,
         BingoGlobals.FOURCORNER_CARD: FourCornerBingo,
         BingoGlobals.DIAGONAL_CARD: DiagonalBingo,
         BingoGlobals.THREEWAY_CARD: ThreewayBingo,
         BingoGlobals.BLOCKOUT_CARD: BlockoutBingo}
FISH = (FishGlobals.FishItem, FishGlobals.FishItemNewEntry, FishGlobals.FishItemNewRecord)


class DistributedPondBingoManagerAI(DistributedObjectAI):
    """Runs Fish Bingo at one pond: a break, a card, the prize, and again until the holiday ends."""
    notify = DirectNotifyGlobal.directNotify.newCategory('DistributedPondBingoManagerAI')

    def __init__(self, air, pond):
        DistributedObjectAI.__init__(self, air)
        self.pond = pond
        self.card = None
        self.cardId = 0
        self.typeId = BingoGlobals.NORMAL_CARD
        self.tileSeed = 0
        self.jackpot = 0
        self.state = 'Off'
        self.stateTime = 0
        self.closing = False

    def getPondDoId(self):
        return self.pond.doId

    def delete(self):
        taskMgr.remove(self.uniqueName('bingo'))
        if self.card:
            self.card.destroy()
            self.card = None
        self.pond.bingoManager = None
        DistributedObjectAI.delete(self)

    # ---- The rounds

    def start(self):
        self.pond.bingoManager = self
        self.__setState('Intro', BingoGlobals.INTRO_SESSION, self.__break)

    def __setState(self, state, seconds, then):
        self.state = state
        self.stateTime = globalClockDelta.getRealNetworkTime()
        self.tellFishers('setState', [state, self.stateTime])
        taskMgr.remove(self.uniqueName('bingo'))
        taskMgr.doMethodLater(seconds, then, self.uniqueName('bingo'))

    def __break(self, task=None):
        if self.closing:
            self.__setState('CloseEvent', BingoGlobals.CLOSE_EVENT_TIMEOUT, self.__close)
        else:
            self.__setState('WaitCountdown', BingoGlobals.TIMEOUT_SESSION, self.__play)

    def __play(self, task=None):
        self.__newCard()
        self.tellFishers('setCardState', self.__getCardState())
        self.__setState('Playing', BingoGlobals.getGameTime(self.typeId), self.__timeUp)

    def __timeUp(self, task=None):
        if self.card.checkForBingo():
            self.__win()
        else:
            self.__setState('GameOver', BingoGlobals.REWARD_TIMEOUT, self.__break)

    def __win(self):
        for av in self.getFishers():
            av.addMoney(self.jackpot)
        self.__setState('Reward', BingoGlobals.REWARD_TIMEOUT, self.__break)

    def __close(self, task=None):
        self.requestDelete()

    # ---- The card

    def __newCard(self):
        fishers = max(1, len(self.getFishers()))
        if self.card:
            self.card.destroy()
        types, weights = zip(*GameBalance.BINGO_CARDS)
        self.typeId = random.choices(types, weights)[0]
        if self.typeId == BingoGlobals.BLOCKOUT_CARD and fishers < GameBalance.BINGO_BLOCKOUT_TOONS:
            self.typeId = BingoGlobals.NORMAL_CARD
        self.jackpot = BingoGlobals.getJackpot(self.typeId)
        self.cardId = (self.cardId + 1) % 65536
        self.tileSeed = random.randrange(65536)
        self.card = CARDS[self.typeId]()
        self.card.generateCard(self.tileSeed, self.pond.getArea())
        # Some squares are already marked when only one or two Toons are fishing. Never enough to win with.
        middle = self.card.getCardSize() // 2
        cells = [cell for cell in range(self.card.getCardSize()) if cell != middle and self.card.checkForColor(cell)]
        free = min(GameBalance.BINGO_FREE_SQUARES.get(fishers, 0), len(cells) // 2)
        for cell in random.sample(cells, free):
            state = self.card.getGameState()
            self.card.setGameState(state | 1 << cell)
            if self.card.checkForBingo():
                self.card.setGameState(state)

    def __getCardState(self):
        return [self.cardId, self.typeId, self.tileSeed, self.card.getGameState()]

    # ---- The Toons

    def getSpots(self):
        return [spot for spot in self.pond.spots.values() if spot.avId]

    def getFishers(self):
        return [self.air.doId2do[spot.avId] for spot in self.getSpots() if spot.avId in self.air.doId2do]

    def tellFishers(self, field, args):
        # These fields are not broadcast, so every Toon at the pond gets its own message.
        for spot in self.getSpots():
            self.sendUpdateToAvatarId(spot.avId, field, args)

    def toonSatDown(self, avId):
        """Shows the running game to a Toon that just took a spot."""
        if self.state in ('Off', 'Intro', 'CloseEvent'):
            return
        if self.card:
            self.sendUpdateToAvatarId(avId, 'setCardState', self.__getCardState())
        self.sendUpdateToAvatarId(avId, 'setState', [self.state, self.stateTime])
        if self.state == 'Playing' and self.card.checkForBingo():
            self.sendUpdateToAvatarId(avId, 'enableBingo', [])

    def cardUpdate(self, cardId, cellId, genus, species):
        avId = self.air.getAvatarIdFromSender()
        spot = self.pond.hasToon(avId)
        if not spot:
            self.air.writeServerEvent('suspicious', avId, 'Toon tried to play bingo without fishing!')
            return
        if self.state != 'Playing' or cardId != self.cardId or cellId >= self.card.getCardSize():
            return
        caught = spot.lastFish
        if caught[0] == FishGlobals.BootItem:
            fish = FishGlobals.BingoBoot
        elif caught[0] in FISH:
            fish = (caught[1], caught[2])
        else:
            return
        if fish != (genus, species):
            self.air.writeServerEvent('suspicious', avId, 'Toon tried to mark a fish they did not catch!')
            return
        if not self.card.cellUpdateCheck(cellId, genus, species):
            return
        spot.lastFish = [None, None, None]
        self.tellFishers('updateGameState', [self.card.getGameState(), cellId])
        if self.card.checkForBingo():
            self.tellFishers('enableBingo', [])

    def handleBingoCall(self, cardId):
        avId = self.air.getAvatarIdFromSender()
        if not self.pond.hasToon(avId):
            self.air.writeServerEvent('suspicious', avId, 'Toon called bingo without fishing!')
        elif self.state == 'Playing' and cardId == self.cardId and self.card.checkForBingo():
            self.__win()
