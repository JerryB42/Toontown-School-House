"""The district's side of the admin panel: the toons that are online now."""
from direct.showbase.DirectObject import DirectObject

from otp.ai.AdminLink import AdminError, AdminLink
from otp.avatar.DistributedPlayerAI import DistributedPlayerAI
from otp.otpbase import OTPGlobals

from toontown.ai import AdminActions


class AdminPanelAI(DirectObject):
    def __init__(self, air):
        self.air = air
        air.netMessenger.accept('accountRankChanged', self, self.accountRankChanged)
        self.link = AdminLink('district', {
            'players': self.players,
            'places': lambda reply: reply(list(AdminActions.PLACES)),
            'heal': self.onToon(AdminActions.heal),
            'giveBeans': self.onToon(AdminActions.giveBeans),
            'fillGags': self.onToon(AdminActions.fillGags),
            'teleport': self.onToon(AdminActions.teleport),
            'message': self.onToon(AdminActions.message),
            'kick': self.onToon(AdminActions.kick),
        })

    def onlineToons(self):
        return [do for do in list(self.air.doId2do.values())
                if isinstance(do, DistributedPlayerAI) and do.isPlayerControlled()]

    def accountRankChanged(self, accountId, accessLevel):
        for toon in self.onlineToons():
            if toon.DISLid == accountId:
                toon.b_setAccessLevel(accessLevel)
                toon.d_setSystemMessage(0, 'Your rank is now %s.' % OTPGlobals.getRankName(accessLevel))

    def onToon(self, action):
        def run(reply, toonId, **args):
            toon = self.air.doId2do.get(toonId)
            if not isinstance(toon, DistributedPlayerAI) or not toon.isPlayerControlled():
                raise AdminError('That toon is not online any more.')
            reply(action(toon, **args))

        return run

    def players(self, reply):
        reply([{
            'toonId': toon.doId,
            'accountId': toon.DISLid,
            'name': toon.getName(),
            'rank': OTPGlobals.getRankName(toon.getAccessLevel()),
            'hp': toon.getHp(),
            'maxHp': toon.getMaxHp(),
            'beans': toon.getMoney(),
            'bank': toon.getBankMoney(),
            'where': AdminActions.whereIs(toon),
            'battle': bool(toon.getBattleId()),
            'look': [bytes(toon.getDNAString()).hex(), toon.getHat(), toon.getGlasses(), toon.getBackpack(),
                     toon.getShoes()],
        } for toon in self.onlineToons()])
