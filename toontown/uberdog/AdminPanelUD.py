"""UberDOG's side of the admin panel: accounts, their toons, names, ranks and bans."""
import re

from direct.directnotify import DirectNotifyGlobal
from direct.showbase.DirectObject import DirectObject

from otp.ai.AdminLink import AdminError, AdminLink
from otp.otpbase import OTPGlobals
from otp.uberdog.GameServicesManagerUD import newAccountFields

ACCOUNT_NAME = re.compile(r'[a-z0-9_-]{1,20}')


class AdminPanelUD(DirectObject):
    notify = DirectNotifyGlobal.directNotify.newCategory('AdminPanelUD')

    def __init__(self, air):
        self.air = air
        self.creating = set()
        # Sent by the in-game SetAccessLevel command.
        air.netMessenger.accept('setAccountRank', self, self.setAccountRank)
        # Sent by the district once a toon who is online has their new name.
        air.netMessenger.accept('nameUsed', self, self.nameUsed)
        self.link = AdminLink('uberdog', {
            'accounts': self.accounts,
            'createAccount': self.createAccount,
            'setRank': self.setRank,
            'ban': self.ban,
            'kick': self.kick,
            'judgeName': self.judgeName,
        })

    @property
    def manager(self):
        return self.air.gameServicesManager

    def savedAccounts(self):
        saved = self.manager.accountDb.dbm
        return {name.decode('utf-8'): int(saved[name]) for name in saved.keys()}

    def query(self, doId, dclassName, callback):
        """Calls callback with the object's fields, or None if it is missing or something else."""

        def answer(dclass, fields):
            callback(fields if dclass == self.air.dclassesByName[dclassName] else None)

        self.air.dbInterface.queryObject(self.air.dbId, doId, answer)

    # ---- looking

    def accounts(self, reply):
        accounts = []
        waiting = [1]

        def done():
            waiting[0] -= 1
            if not waiting[0]:
                reply(accounts)

        def addToon(account, slot, toonId):
            waiting[0] += 1

            def answer(fields):
                if fields:
                    account['toons'].append({
                        'toonId': toonId, 'slot': slot,
                        'name': fields.get('setName', ('?',))[0],
                        # The name they typed, while it waits for someone to look at it.
                        'wish': fields.get('WishName', ('',))[0]
                        if fields.get('WishNameState', ('',))[0] == 'PENDING' else '',
                        'hp': fields.get('setHp', (0,))[0],
                        'maxHp': fields.get('setMaxHp', (0,))[0],
                        'beans': fields.get('setMoney', (0,))[0],
                        'bank': fields.get('setBankMoney', (0,))[0],
                        'look': [bytes(fields['setDNAString'][0]).hex()]
                                + [fields.get(wear, (0, 0, 0)) for wear in ('setHat', 'setGlasses', 'setBackpack',
                                                                            'setShoes')],
                    })
                done()

            self.query(toonId, self.manager.avatarDclass, answer)

        def addAccount(name, accountId):
            waiting[0] += 1

            def answer(fields):
                if fields:
                    account = {
                        'accountId': accountId, 'name': name, 'toons': [],
                        'rank': OTPGlobals.getRankName(fields.get('ACCESS_LEVEL', 'NO_ACCESS')),
                        'created': fields.get('CREATED', ''),
                        'lastLogin': fields.get('LAST_LOGIN', ''),
                    }
                    accounts.append(account)
                    for slot, toonId in enumerate(fields['ACCOUNT_AV_SET']):
                        if toonId:
                            addToon(account, slot, toonId)
                done()

            self.query(accountId, 'AccountUD', answer)

        for name, accountId in self.savedAccounts().items():
            addAccount(name, accountId)
        done()

    # ---- changing

    def createAccount(self, reply, name):
        """Makes an account before its first login. Does nothing if it is already there."""
        if not ACCOUNT_NAME.fullmatch(name):
            raise AdminError('Use 1 to 20 letters, numbers, dashes or underscores.')
        if name in self.savedAccounts() or name in self.creating:
            reply(False)
            return
        self.creating.add(name)

        def created(accountId):
            self.creating.discard(name)
            if not accountId:
                self.notify.warning('The database could not create the account %s.' % name)
                reply(False)
            elif name in self.savedAccounts():
                # Its player logged in first, so keep the one they are using.
                reply(False)
            else:
                self.manager.accountDb.storeAccountID(name, accountId, reply)

        self.air.dbInterface.createObject(self.air.dbId, self.air.dclassesByName['AccountUD'],
                                          newAccountFields(name, OTPGlobals.RANKS['Player']), created)

    def saveLevel(self, accountId, levelName, done):
        def answer(fields):
            if fields:
                self.air.dbInterface.updateObject(self.air.dbId, accountId, self.air.dclassesByName['AccountUD'],
                                                  {'ACCESS_LEVEL': levelName})
            done(bool(fields))

        self.query(accountId, 'AccountUD', answer)

    def setAccountRank(self, accountId, rank, reply=None):
        levelName = OTPGlobals.RANKS[rank]

        def done(found):
            if found:
                self.air.writeServerEvent('account-rank', accountId, rank)
                self.air.netMessenger.send('accountRankChanged', [accountId, OTPGlobals.AccessLevelName2Int[levelName]])
            if reply:
                reply(found)

        self.saveLevel(accountId, levelName, done)

    def setRank(self, reply, accountId, rank):
        if rank not in OTPGlobals.RANKS:
            raise AdminError('There is no rank called %s.' % rank)
        self.setAccountRank(accountId, rank, reply)

    def ban(self, reply, accountId, reason=''):
        def done(found):
            if found:
                self.air.writeServerEvent('account-banned', accountId, reason)
                self.manager.killAccount(accountId, reason, OTPGlobals.BootedBanned)
            reply(found)

        self.saveLevel(accountId, OTPGlobals.BANNED, done)

    def kick(self, reply, accountId, reason=''):
        self.manager.killAccount(accountId, reason, OTPGlobals.BootedKickedForMaintenance)
        reply(True)

    # ---- names

    def updateName(self, toonId, old, new):
        toonClass = self.air.dclassesByName[self.manager.avatarDclass]
        self.air.dbInterface.updateObject(self.air.dbId, toonId, toonClass, new, old)

    def judgeName(self, reply, toonId, name, approve):
        """Approve or turn down a typed name. The player is told right away, or when they next pick a toon."""

        def answer(fields):
            if not fields or fields['WishNameState'] != ('PENDING',) or fields['WishName'] != (name,):
                reply(AdminError('That name is not waiting any more.'))
                return
            self.updateName(toonId, {'WishNameState': ('PENDING',)},
                            {'WishNameState': ('APPROVED' if approve else 'REJECTED',)})
            self.air.writeServerEvent('avatar-name-judged', toonId, name, 'approved' if approve else 'rejected')
            self.air.netMessenger.send('nameJudged', [toonId, name, approve])
            reply('"%s" is approved.' % name if approve else 'Turned down "%s".' % name)

        self.query(toonId, self.manager.avatarDclass, answer)

    def nameUsed(self, toonId, name):
        """The toon has the name already, so there is nothing left to tell them when they pick a toon."""
        self.updateName(toonId, {'WishNameState': ('APPROVED',), 'WishName': (name,)},
                        {'WishNameState': ('LOCKED',), 'WishName': ('',)})
