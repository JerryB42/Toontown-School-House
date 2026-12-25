"""
What an admin can do to a toon that is online. The admin panel and the in-game
commands both use these. Each one returns a sentence that says what happened.
"""
from direct.distributed.MsgTypes import CLIENTAGENT_EJECT
from direct.distributed.PyDatagram import PyDatagram

from otp.ai.AdminLink import AdminError
from otp.otpbase import OTPGlobals

from toontown.hood import ZoneUtil
from toontown.toonbase import ToontownGlobals, TTLocalizer

# Every place a toon can be sent, and the name the game's teleport code knows it by.
PLACES = {
    'Toontown Central': 'TTC',
    "Donald's Dock": 'DD',
    'Daisy Gardens': 'DG',
    "Minnie's Melodyland": 'MML',
    'The Brrrgh': 'TB',
    "Donald's Dreamland": 'DDL',
    'Goofy Speedway': 'GSW',
    "Chip 'n Dale's Acorn Acres": 'OZ',
    "Chip 'n Dale's MiniGolf": 'GZ',
    'Sellbot HQ': 'SBHQ',
    'Cashbot HQ': 'CBHQ',
    'Lawbot HQ': 'LBHQ',
    'Bossbot HQ': 'BBHQ',
}
MAX_MESSAGE = 200


def hoodName(zoneId):
    return ToontownGlobals.hoodNameMap[ZoneUtil.getHoodId(zoneId)][-1]


def isPrivate(toon):
    """In an area made for one group: a trolley game, a building, a boss, a party, an estate or the tutorial."""
    return toon.zoneId >= ToontownGlobals.DynamicZonesBegin


def whereIs(toon):
    zoneId = ZoneUtil.getCanonicalZoneId(toon.zoneId)  # New toons start in a separate copy of Toontown Central.
    try:
        if zoneId < 1000:
            return 'Between areas'
        if toon.isInEstate():
            return 'An estate'
        if isPrivate(toon):
            return 'Private area (game, building, boss or party)'
        name = hoodName(zoneId)
        street = TTLocalizer.GlobalStreetNames.get(ZoneUtil.getBranchZone(zoneId))
        if street and street[-1] != TTLocalizer.GlobalStreetNames[ToontownGlobals.ToontownCentral][-1]:
            name = street[-1] if name in street[-1] else '%s, %s' % (street[-1], name)
        return name
    except Exception:
        return 'Zone %s' % zoneId


def heal(toon):
    if toon.hpOwnedByBattle:
        raise AdminError('%s is in the middle of a battle round. Try again when it ends.' % toon.getName())
    missing = toon.getMaxHp() - max(toon.getHp(), 0)
    if missing <= 0:
        return '%s already has full laff.' % toon.getName()
    toon.toonUp(missing)
    return '%s now has %d of %d laff.' % (toon.getName(), toon.getHp(), toon.getMaxHp())


def giveBeans(toon, amount):
    if amount < 1:
        raise AdminError('Enter 1 or more jellybeans.')
    space = max(toon.getMaxMoney() - toon.getMoney(), 0) + max(toon.getMaxBankMoney() - toon.getBankMoney(), 0)
    given = min(amount, space)
    if not given:
        raise AdminError("%s's jar and bank are both full." % toon.getName())
    toon.addMoney(given)
    result = 'Gave %s %d jellybeans.' % (toon.getName(), given)
    if given < amount:
        result += ' The jar and bank are now full.'
    return result


def fillGags(toon):
    toon.inventory.NPCMaxOutInv()
    toon.b_setInventory(toon.inventory.makeNetString())
    return "Filled %s's gag pouch." % toon.getName()


def teleport(toon, place):
    if place not in PLACES:
        raise AdminError('There is no place called %s.' % place)
    if toon.getHp() <= 0:
        raise AdminError('%s is sad, so they cannot leave the playground. Heal them first.' % toon.getName())
    if toon.getBattleId():
        raise AdminError('%s is in a battle, so they cannot teleport right now.' % toon.getName())
    if toon.zoneId < 1000:
        raise AdminError('%s is changing areas. Try again in a moment.' % toon.getName())
    if isPrivate(toon) and not toon.isInEstate():
        raise AdminError('%s is in a game, building, boss fight, party or the tutorial, so they cannot teleport right '
                         'now.' % toon.getName())
    toon.d_doTeleport(PLACES[place])
    return 'Sending %s to %s. If a pop-up is open in their game, they need to close it first.' % (toon.getName(), place)


def message(toon, text):
    text = ' '.join(text.split())
    if not text:
        raise AdminError('Type a message first.')
    if len(text.encode('utf-8')) > MAX_MESSAGE:
        raise AdminError('That message is too long. Keep it under %d letters.' % MAX_MESSAGE)
    toon.d_setSystemMessage(0, text)
    return 'Sent the message to %s.' % toon.getName()


def kick(toon, reason=''):
    datagram = PyDatagram()
    datagram.addServerHeader(toon.GetPuppetConnectionChannel(toon.doId), toon.air.ourChannel, CLIENTAGENT_EJECT)
    datagram.addUint16(OTPGlobals.BootedKickedForMaintenance)
    datagram.addString(' '.join(reason.split())[:MAX_MESSAGE])
    toon.air.send(datagram)
    return 'Removed %s from the game.' % toon.getName()
