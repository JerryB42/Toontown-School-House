from libotp import *
from toontown.toonbase import TTLocalizer
from . import Toon, ToonDNA

FLIPPY = 2001
MELODY = ('css', 'md', 'm', 'f', 23, 0, 23, 23, 0, 11, 0, 11, 0, 10)
SHOPKEEPER = ('cls', 'md', 'm', 'f', 26, 0, 26, 26, 0, 27, 0, 27, 0, 27)


class StageToon(Toon.Toon):
    """A Toon that belongs to a scene (the tutorial, a trolley game, the catalog) and not to a player."""

    def __init__(self, name, properties):
        Toon.Toon.__init__(self)
        self.setName(name)
        self.setPickable(0)
        self.setPlayerType(NametagGroup.CCNonPlayer)
        dna = ToonDNA.ToonDNA()
        dna.newToonFromProperties(*properties)
        self.setDNAString(dna.makeNetString())

    def uniqueName(self, idString):
        return '%s-%s' % (idString, id(self))


def createFlippy():
    from . import NPCToons
    return StageToon(NPCToons.NPCToonDict[FLIPPY][1], NPCToons.NPCToonDict[FLIPPY][2])


def createMelody():
    return StageToon(TTLocalizer.Melody, MELODY)


def createShopkeeper():
    return StageToon(TTLocalizer.Shopkeeper, SHOPKEEPER)
