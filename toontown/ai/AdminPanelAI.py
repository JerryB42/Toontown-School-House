"""The district's side of the admin panel: the toons that are online now."""
from direct.showbase.DirectObject import DirectObject

from otp.ai.AdminLink import AdminError, AdminLink
from otp.avatar.DistributedPlayerAI import DistributedPlayerAI
from otp.otpbase import OTPGlobals

from toontown.ai import AdminActions, WorldActions
from toontown.spellbook import MagicWordGuide, MagicWordRunner
from toontown.spellbook.MagicWordConfig import EXEC_LOC_CLIENT


class AdminPanelAI(DirectObject):
    def __init__(self, air):
        self.air = air
        air.netMessenger.accept('accountRankChanged', self, self.accountRankChanged)
        air.netMessenger.accept('nameJudged', self, self.nameJudged)
        self.link = AdminLink('district', {
            'players': self.players,
            'places': lambda reply: reply(list(AdminActions.PLACES)),
            'heal': self.onToon(AdminActions.heal),
            'giveBeans': self.onToon(AdminActions.giveBeans),
            'fillGags': self.onToon(AdminActions.fillGags),
            'teleport': self.onToon(AdminActions.teleport),
            'message': self.onToon(AdminActions.message),
            'kick': self.onToon(AdminActions.kick),
            'commands': lambda reply: reply(MagicWordGuide.describe()),
            'run': self.run,
            'announce': self.announce,
            'choices': self.onTown(WorldActions.choices),
            'world': self.onTown(WorldActions.world),
            'startInvasion': self.onTown(WorldActions.startInvasion),
            'stopInvasion': self.onTown(WorldActions.stopInvasion),
            'setHoliday': self.onTown(WorldActions.setHoliday),
            'startFireworks': self.onTown(WorldActions.startFireworks),
            'stopFireworks': self.onTown(WorldActions.stopFireworks),
            'buildings': self.onTown(WorldActions.buildings),
            'bots': self.onTown(WorldActions.bots),
            'setBots': self.onTown(WorldActions.setBots),
            'takeBuilding': self.onTown(WorldActions.takeBuilding),
            'freeBuilding': self.onTown(WorldActions.freeBuilding),
        })

    def onlineToons(self):
        return [do for do in list(self.air.doId2do.values())
                if isinstance(do, DistributedPlayerAI) and do.isPlayerControlled()]

    def accountRankChanged(self, accountId, accessLevel):
        for toon in self.onlineToons():
            if toon.DISLid == accountId:
                toon.b_setAccessLevel(accessLevel)
                toon.d_setSystemMessage(0, 'Your rank is now %s.' % OTPGlobals.getRankName(accessLevel))

    def nameJudged(self, toonId, name, approved):
        """A typed name was approved or turned down. If its toon is not playing, they see it when they pick a toon."""
        toon = self.air.doId2do.get(toonId)
        if toon not in self.onlineToons():
            return
        if approved:
            toon.b_setName(name)
            toon.d_setSystemMessage(0, 'Your name was approved! You are now %s.' % name)
            self.air.netMessenger.send('nameUsed', [toonId, name])
        else:
            toon.d_setSystemMessage(0, 'Sorry, the name "%s" was not approved. You can choose another one where you '
                                       'pick your toon.' % name)

    def getToon(self, toonId):
        toon = self.air.doId2do.get(toonId)
        if toon not in self.onlineToons():
            raise AdminError('That toon is not online any more.')
        return toon

    def onToon(self, action):
        return lambda reply, toonId, **args: reply(action(self.getToon(toonId), **args))

    def onTown(self, action):
        return lambda reply, **args: reply(action(self.air, **args))

    def announce(self, reply, text):
        toons = self.onlineToons()
        if not toons:
            raise AdminError('Nobody is online.')
        for toon in toons:
            AdminActions.message(toon, text)
        reply('Sent the message to %s.' % ('everyone' if len(toons) > 1 else toons[0].getName()))

    def run(self, reply, text, toonId=None):
        """Runs a Magic Word as if the toon had used it on themselves, without looking at their rank."""
        try:
            info, values = MagicWordRunner.readWord(text)
        except MagicWordRunner.WordError as error:
            raise AdminError(str(error))
        if info['needsToon'] and toonId is None:
            raise AdminError('Pick a player to run this on first.')
        targets = [self.getToon(toonId).doId] if toonId is not None else []
        if info['execLocation'] == EXEC_LOC_CLIENT:
            self.air.magicWordManager.sendClientCommand(toonId, info['classname'].lower(), info['classname'], targets,
                                                        values, lastClickedAvId=toonId)
            reply('Sent to their game.')
        else:
            reply(MagicWordRunner.runWord(self.air, info, values, toonId, targets) or 'Done.')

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
