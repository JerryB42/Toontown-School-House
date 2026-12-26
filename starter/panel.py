"""The admin panel. It runs the servers for as long as it is open."""
import math
import os
import sys
import threading
import time
from datetime import datetime

from . import adminlog
from .games import Games, Signal
from .link import PanelLink
from .servers import FAILED, RESTARTING, ROOT, RUNNING, STARTING, STOPPED, ServerError, ServerManager
from .toons import Toons
from .pages import Pages
from .window import BROWN, GOLD, INKY, RED, SOFT, TYPEWRITER, WHITE, Window, openWindow

RANKS = {
    'Player': 'Plays the game. No commands.',
    'Moderator': 'Can kick, message, teleport and look up players.',
    'Admin': 'Can use every command except changing ranks.',
    'Owner': 'Can do everything, including changing ranks.',
}
JOBS = {'astron': 'Passes messages', 'uberdog': 'Looks after accounts', 'district': 'Runs the town'}
# What each state is called here, which light it gets, and which picture.
STATES = {RUNNING: ('Awake', 'green', 'on'), STARTING: ('Waking up', 'amber', 'amber'),
          RESTARTING: ('Restarting', 'amber', 'amber'), FAILED: ('Failed', 'red', 'red'), STOPPED: ('Asleep', 'off', 'off')}
EDGES = {'astron': '#170f2b', 'uberdog': '#30160b', 'district': '#091f17'}
READY = 'ToontownServersReady'
OPEN = 'ToontownPanel'

LOG_LINES, LOG_SIZE, LOG_WIDTH = 17, 14, 632
PLAYER_ROWS, ACCOUNT_ROWS = 7, 7
TOON_CARDS = 6
PAGES = 'Server', 'Players', 'Accounts', 'Names', 'Commands', 'World'
NAV_TOP, NAV_STEP = 277, 46
CHOICES_SHOWN = 13  # In a list that pops up.


def friendlyTime(text):
    """Turns the time the server saved, like "Fri Dec 25 20:01:02 2026", into a shorter one."""
    try:
        return datetime.strptime(text, '%a %b %d %H:%M:%S %Y').strftime('%d %b %Y, %H:%M')
    except ValueError:
        return text


def count(number, thing):
    return '%d %s%s' % (number, thing, '' if number == 1 else 's')


class Panel(Pages, Window):
    def __init__(self):
        super().__init__(OPEN, 'Toontown Admin Panel', 1280, 820, (718, 480))
        if not self.isFirst:
            return
        self.cover = 'panel-cover'
        self.link = PanelLink()
        self.manager = ServerManager(environment=self.link.environment())
        self.games = Games()
        self.toons = Toons(self.percent)
        self.ready = None
        self.closing = False
        self.asked = {}
        self.players = {}
        self.accounts = {}
        self.places = []

        self.page = 'Server'
        self.logs = {server.label: self.manager.logPath(server.key) for server in self.manager.servers}
        self.logs = {name: self.logs[name] for name in ('Toon Valley', 'UberDOG', 'Astron')}
        self.logs['Admin'] = adminlog.PATH
        self.logName = 'Toon Valley'
        self.logLetters = int(LOG_WIDTH / (self.measure('n' * 100, LOG_SIZE, TYPEWRITER) / 100))
        self.logShown = None
        self.logText = []
        self.logBack = 0  # How many lines the reader has scrolled up.
        self.chosen = []
        self.account = None
        self.picking = None  # The list of choices that is open, see pick().
        self.firstPlayer = self.firstAccount = 0

        self.startPages()

        self.protocol('WM_DELETE_WINDOW', self.leave)
        self.protocol('WM_SAVE_YOURSELF', lambda: self.manager.quit(4))  # Windows is shutting down.
        self.manager.start()
        self.tick()
        self.setValue('beans', '100')
        self.show('panel')

    # ---- keeping the window up to date

    def tick(self):
        if self.closing:
            return
        self.after(250, self.tick)
        self.link.deliver()
        self.watchServers()
        self.readLog()
        if self.every('players', 1):
            if self.link.isConnected('district'):
                self.link.request('district', 'players', self.gotPlayers)
                if not self.places:
                    self.link.request('district', 'places', self.gotPlaces)
            elif self.players:
                self.gotPlayers([], None)
        self.askPages()
        if self.link.isConnected('uberdog') and self.every('accounts', 3 if self.page in ('Accounts', 'Names') else 8):
            self.link.request('uberdog', 'accounts', self.gotAccounts)
        self.toons.tick()
        self.refresh()

    def every(self, name, seconds):
        now = time.monotonic()
        if now - self.asked.get(name, 0) < seconds:
            return False
        self.asked[name] = now
        return True

    def watchServers(self):
        ready = self.manager.isReady()
        if ready and not self.ready:
            self.ready = Signal(READY)
        elif not ready and self.ready:
            self.ready.close()
            self.ready = None
        for name in self.games.closedBadly():
            self.complain('The game for "%s" closed with an error. See logs\\games\\%s.log' % (name, name))

    def readLog(self):
        if self.page != 'Server' or self.logBack:
            return  # The reader scrolled up, so leave the text still until they come back down.
        path = self.logs[self.logName]
        try:
            info = path.stat()
            stamp = (path, info.st_size, info.st_mtime_ns)
        except OSError:
            stamp = (path, 0, 0)
        if stamp == self.logShown:
            return
        self.logShown = stamp
        try:
            with open(path, 'rb') as log:
                log.seek(max(0, stamp[1] - 100000))
                lines = log.read().decode('utf-8', 'replace').splitlines()[-500:]
        except OSError:
            lines = ['Nothing here yet.']
        self.logText = []
        for line in lines:
            bad = any(word in line for word in ('Error', 'Exception', 'ERROR', 'FATAL', 'Traceback'))
            line = line.replace('\t', '    ')
            for start in range(0, max(len(line), 1), self.logLetters):
                self.logText.append((line[start:start + self.logLetters], bad))

    def gotPlaces(self, result, error):
        if result:
            self.places = result

    def gotPlayers(self, result, error):
        if error:
            return
        known = {account['accountId'] for account in self.accounts.values()}
        if any(player['accountId'] not in known for player in result) and self.every('names', 3):
            self.link.request('uberdog', 'accounts', self.gotAccounts)
        self.players = {str(player['toonId']): player
                        for player in sorted(result, key=lambda player: player['name'].lower())}
        self.chosen = [key for key in self.chosen if key in self.players]
        if not self.chosen and self.picking and self.picking['name'] == 'place':
            self.picking = None

    def gotAccounts(self, result, error):
        if error:
            return
        for account in result:
            account['toons'].sort(key=lambda toon: toon['slot'])
        self.accounts = {str(account['accountId']): account
                         for account in sorted(result, key=lambda account: account['name'])}
        if self.account not in self.accounts:
            self.account = next(iter(self.accounts), None)
        known = {account['name'] for account in result}
        for name in self.games.accounts():
            if name not in known:
                # Made in the launcher and never played, so give it a place to keep its rank.
                self.link.request('uberdog', 'createAccount', lambda *answer: self.asked.pop('accounts', None),
                                  name=name)
        self.toons.save({account['name']: {'name': toon['name'], 'look': toon['look'], 'laff': toon['maxHp']}
                         for account in result for toon in [self.mainToon(account)] if toon})

    def online(self, account):
        """The toon this account is playing right now, as the district sees it."""
        return next((player for player in self.players.values() if player['accountId'] == account['accountId']), None)

    def mainToon(self, account):
        playing = self.online(account)
        toons = account['toons']
        return next((toon for toon in toons if playing and toon['toonId'] == playing['toonId']),
                    toons[0] if toons else None)

    # ---- drawing

    def paint(self):
        stopped = self.manager.isStopped()
        self.covered = bool(self.dialog) or self.picking
        page = 'Empty' if self.page == 'Players' and not self.players else self.page
        self.picture('panel-' + page.lower())
        for row, name in enumerate(PAGES):
            content = []
            number = len(self.players) if name == 'Players' else len(self.wishes()) if name == 'Names' else 0
            if number:
                y = NAV_TOP + row * NAV_STEP + 9
                content = [('picture', 'count', 214, y, None),
                           self.words(str(number), 232, y + 15, 16, WHITE, '#5c0d08', 'center')]
            on = name == self.page
            card = 'nav-%d%s' % (row, '-on' if on else '')
            self.spot('page ' + name, card, lambda name=name: self.open(name), content, trim=9)
        self.spot('launcher', 'opener', self.openLauncher, trim=8)
        self.spot('minimise', 'panel-min', self.minimise)
        self.spot('close', 'panel-close', self.leave)
        if stopped:
            self.knob('start', 1192, 340, self.startOrStop, 'Start', key='power', size=18)
        else:
            self.knob('stop', 1192, 340, self.startOrStop, 'Stop', key='power', size=18)
        self.knob('restart', 1192, 470, self.restart, 'Restart', enabled=not stopped, size=18)
        self.knob('backup', 1192, 600, self.backUp, 'Back up', size=18)
        getattr(self, 'paint' + page)(stopped)
        if self.picking:
            self.paintPicking()

    def open(self, page):
        self.page = page
        self.picking = None
        self.asked.clear()

    def note(self, text):
        """The line next to the page's sign."""
        self.text(text, 742, 187, 19, '#ffe27a', INKY, fit=300)

    def paintServer(self, stopped):
        online = len(self.players)
        self.note(count(online, 'toon') + ' on the night shift' if online else 'Everything is asleep' if stopped
                  else 'Nobody is playing yet' if self.manager.isReady() else 'Waking up...')
        problems = []
        for place, server in enumerate(self.manager.servers):
            x, edge = 334 + place * 262, EDGES[server.key]
            state, light, look = STATES[server.state]
            if server.state == STARTING:
                state += '... %ds' % (time.monotonic() - server.since)
            self.picture('%s-%s' % (server.key, look), x, 212)
            self.text(server.label, x + 106, 247, 24, '#ffe27a', edge, fit=130)
            self.picture('bulb-' + light, x + 75, 240)
            self.text(state, x + 132, 280, 18, WHITE, edge, fit=106)
            self.text(JOBS[server.key], x + 106, 307, 14, WHITE, edge, fit=132)
            if server.error:
                problems.append(server.error)

        for place, name in enumerate(self.logs):
            tab = 'tab-%d%s' % (place, '-on' if name == self.logName else '')
            self.spot('log ' + name, tab, lambda name=name: self.pickLog(name))
        self.zone('logs folder', 868, 380, 152, 28, self.openLogs, light='#4a72cf',
                  content=[self.words('Open folder', 976, 394, 16, '#fdf0c6', INKY, 'e'),
                           ('picture', 'knob-folder', 967, 360, None)], press=0)

        top, lines = 427, LOG_LINES
        if problems:
            top, lines = top + 95, lines - 5
        most = max(len(self.logText) - lines, 0)
        self.logBack = min(self.logBack, most)
        end = len(self.logText) - self.logBack
        for row, (line, bad) in enumerate(self.logText[max(end - lines, 0):end]):
            if line:
                self.text(line, 380, top + row * 19, LOG_SIZE, '#c3231a' if bad else '#2f2114', family=TYPEWRITER)
        if problems:
            self.picture('notice', 362, 418)
            self.text('\n'.join(problems), 378, 460, 15, '#6b120b', wrap=628)
        self.scrollbar(364, top - 6, lines * 19, most - self.logBack, lines, len(self.logText))
        self.wheel(330, 362, 700, 412, self.scrollLog)

    def paintPlayers(self, stopped):
        self.note('%d online' % len(self.players))
        for name, x in (('Toon', 407), ('Laff', 566), ('Where', 664)):
            self.text(name, x, 229, 17, '#ffd95a', '#1c0b04')
        names = {account['accountId']: account['name'] for account in self.accounts.values()}
        keys = list(self.players)
        self.firstPlayer = min(self.firstPlayer, max(len(keys) - PLAYER_ROWS, 0))
        for row, key in enumerate(keys[self.firstPlayer:self.firstPlayer + PLAYER_ROWS]):
            self.paintPlayer(246 + row * 73, key, names.get(self.players[key]['accountId'], '...'))
        self.scrollbar(787, 250, 496, self.firstPlayer, PLAYER_ROWS, len(keys))
        self.wheel(330, 204, 466, 572, self.scrollPlayers)
        self.paintToon()

    def paintPlayer(self, y, key, account):
        player = self.players[key]
        x = 342
        part = min(max(player['hp'], 0) / max(player['maxHp'], 1), 1)
        where = ('In a battle: ' if player['battle'] else '') + player['where']
        content = [
            ('picture', self.toons.find(player['look'])[2] or 'nobody-face', x + 9, y + 11, None),
            self.words(player['name'], x + 65, y + 25, 18, BROWN, fit=152),
            self.words('%s, %s' % (account, player['rank']), x + 65, y + 47, 14, SOFT, fit=152),
            self.words('%d / %d' % (player['hp'], player['maxHp']), x + 224, y + 25, 16, BROWN),
            ('picture', 'meter-%d' % (math.ceil(part * 20)), x + 224, y + 40, None),
            self.words(where, x + 322, y + 36, 14.5, BROWN, wrap=112)]
        row = 'row-players-on' if key in self.chosen else 'row-players'
        self.zone('player ' + key, x, y, 440, 64, lambda: self.pickPlayer(key), (row, row + '-hover', x, y, None), content,
                  press=0)

    def paintToon(self):
        chosen = [self.players[key] for key in self.chosen]
        if len(chosen) == 1:
            toon = chosen[0]
            self.picture(self.toons.find(toon['look'])[1] or 'nobody-stage', 826, 248)
            title = toon['name']
            detail = '%d / %d laff, %s, %d in the bank' % (toon['hp'], toon['maxHp'], count(toon['beans'], 'bean'),
                                                           toon['bank'])
        else:
            if chosen:
                self.text(str(len(chosen)), 955, 366, 120, GOLD, INKY, 'center')
            else:
                self.picture('nobody-stage', 826, 248)
            title = '%d toons chosen' % len(chosen) if chosen else 'Pick a toon'
            detail = ', '.join(toon['name'] for toon in chosen) or 'Hold Ctrl to pick more than one.'
        self.text(title, 955, 507, 23, BROWN, anchor='center', fit=268)
        self.text(detail, 955, 530, 14.5, SOFT, anchor='center', fit=270)
        ready = bool(chosen)
        for name, x, command in (('heal', 868, lambda: self.onPlayers('heal', 'Heal')),
                                 ('gags', 955, lambda: self.onPlayers('fillGags', 'Fill gags')),
                                 ('kick', 1042, self.askKick)):
            self.knob(name, x, 575, command, enabled=ready)
        for label, x in (('Heal', 868), ('Fill gags', 955), ('Kick', 1042)):
            self.text(label, x, 620, 16, BROWN, anchor='center')
        self.entry('beans', 824, 636, 122, '100', self.giveBeans)
        self.button('Give beans', 954, 636, 132, self.giveBeans, enabled=ready)
        self.entry('message', 824, 680, 174, 'Message', self.sendMessage)
        self.button('Send', 1006, 680, 80, self.sendMessage, enabled=ready)
        self.button('Teleport...', 824, 724, 262, self.openPlaces, 'btn-blue', enabled=ready, key='Teleport')

    # ---- lists that pop up to choose from

    def pick(self, name, options, command, x, y):
        """Opens a list at x, y. options is a list of (value, label), and command(value) runs for the one picked."""
        self.picking = {'name': name, 'options': options, 'command': command, 'x': x, 'y': y, 'first': 0}

    def picked(self, value):
        command, self.picking = self.picking['command'], None
        command(value)

    def closePicking(self):
        self.picking = None

    def scrollPicking(self, steps):
        most = max(len(self.picking['options']) - CHOICES_SHOWN, 0)
        self.picking['first'] = min(max(self.picking['first'] + int(steps), 0), most)

    def paintPicking(self):
        name, options, x, y, first = (self.picking[key] for key in ('name', 'options', 'x', 'y', 'first'))
        self.zone('close picking', 0, 0, *self.size, self.closePicking)
        self.picture('places', x, y)
        for row, (value, label) in enumerate(options[first:first + CHOICES_SHOWN]):
            top = y + 22 + row * 32
            self.zone('%s %s' % (name, value), x + 12, top, 264, 31, lambda value=value: self.picked(value), light='#ffd95a',
                      content=[self.words(label, x + 26, top + 15, 17, BROWN, fit=236)], press=0)
        self.scrollbar(x + 276, y + 24, 412, first, CHOICES_SHOWN, len(options))
        self.wheel(0, 0, *self.size, self.scrollPicking)

    def paintEmpty(self, stopped):
        self.note('Nobody is online')
        self.text("Nobody's playing", 718, 500, 34, GOLD, INKY, 'center')
        self.text('The servers are asleep. Start them and players show up here.' if stopped else
                  'Toons show up here as soon as they are in the game.' if self.manager.isReady() else
                  'The servers are waking up. This takes about half a minute.', 718, 538, 18, WHITE, INKY, 'center')
        if stopped:
            self.button('Start servers', 638, 562, 160, self.startOrStop, 'btn-go')

    def paintAccounts(self, stopped):
        self.note(count(len(self.accounts), 'account'))
        keys = list(self.accounts)
        self.firstAccount = min(self.firstAccount, max(len(keys) - ACCOUNT_ROWS, 0))
        for row, key in enumerate(keys[self.firstAccount:self.firstAccount + ACCOUNT_ROWS]):
            self.paintAccountRow(217 + row * 71, key)
        self.scrollbar(593, 220, 486, self.firstAccount, ACCOUNT_ROWS, len(keys))
        self.wheel(330, 204, 272, 512, self.scrollAccounts)
        self.entry('account', 343, 721, 158, 'New account', self.addAccount)
        self.button('Add', 509, 721, 80, self.addAccount, 'btn-go')
        if self.account in self.accounts:
            self.paintFile(self.accounts[self.account])
        else:
            self.text('Accounts show up here when\nthe servers are running.', 859, 470, 21, SOFT, anchor='center',
                      justify='center')

    def paintAccountRow(self, y, key):
        account = self.accounts[key]
        x = 342
        toon = self.mainToon(account)
        content = [
            ('picture', toon and self.toons.find(toon['look'])[2] or 'nobody-face', x + 9, y + 11, None),
            self.words(account['name'], x + 65, y + 25, 19, BROWN, fit=172),
            self.words(count(len(account['toons']), 'toon'), x + 65, y + 47, 14.5, SOFT),
            self.words(account['rank'], x + 237, y + 47, 14.5, RED if account['rank'] == 'Banned' else SOFT, anchor='e')]
        row = 'row-accounts-on' if key == self.account else 'row-accounts'
        self.zone('account ' + key, x, y, 248, 64, lambda: setattr(self, 'account', key), (row, row + '-hover', x, y, None),
                  content, press=0)

    def paintFile(self, account):
        x = 632
        banned = account['rank'] == 'Banned'
        playing = self.online(account)
        inGame = playing or self.games.isPlaying(account['name'])
        self.text(account['name'], x, 257, 32, BROWN, fit=236)
        self.picture('stamp-' + ('banned' if banned else 'playing' if playing else 'picking' if inGame else 'offline'),
                     x - 8, 277)
        last = friendlyTime(account['lastLogin'])
        self.text(playing['where'] if playing else 'Last login %s' % last if last else 'Never logged in', x, 340, 15.5,
                  SOFT, fit=240)
        for name, label, across, command, enabled in (
                ('play', 'Play', 906, self.openGame, not banned and not inGame),
                ('kick', 'Kick', 981, self.kickAccount, bool(inGame)),
                ('unban', 'Unban', 1056, self.unban, True) if banned else ('ban', 'Ban', 1056, self.askBan, True)):
            self.knob(name, across, 280, command, enabled=enabled, key='account ' + label)
        for label, across in (('Play', 906), ('Kick', 981), ('Unban' if banned else 'Ban', 1056)):
            self.text(label, across, 326, 17, BROWN, anchor='center')

        self.text('Toons', x, 370, 20, BROWN)
        for place, toon in enumerate(account['toons'][:TOON_CARDS]):
            left, top = 628 + place % 3 * 155, 386 + place // 3 * 67
            self.picture('toon', left, top)
            self.picture(self.toons.find(toon['look'])[2] or 'nobody-face', left + 6, top + 7)
            lines, size = self.wrap(toon['name'], 90, 15.5, 2)
            for line, text in enumerate(lines):
                self.text(text, left + 58, top + (15 if len(lines) > 1 else 22) + line * 16, size, BROWN)
            self.text('%d laff' % toon['maxHp'], left + 58, top + (48 if len(lines) > 1 else 42), 13.5, SOFT)
        if not account['toons']:
            self.text('None yet. Play this account to make one.', x, 400, 17, SOFT)

        self.text('Rank', x, 540, 20, BROWN)
        for row, (rank, meaning) in enumerate(RANKS.items()):
            y = 558 + row * 49
            style = 'rank-on' if rank == account['rank'] else 'rank'
            self.zone('rank ' + rank, 630, y, 456, 44, lambda rank=rank: self.setRank(rank),
                      (style, style + '-hover', 630, y, None),
                      [self.words(rank, 674, y + 21, 18, BROWN), self.words(meaning, 768, y + 21, 14.5, SOFT, fit=308)])

    # ---- scrolling and choosing

    def scrollLog(self, steps):
        self.logBack = max(self.logBack - int(steps) * 3, 0)

    def scrollPlayers(self, steps):
        self.firstPlayer = max(self.firstPlayer + int(steps), 0)

    def scrollAccounts(self, steps):
        self.firstAccount = max(self.firstAccount + int(steps), 0)

    def pickLog(self, name):
        self.logName, self.logBack = name, 0
        self.readLog()

    def pickPlayer(self, key):
        if not self.ctrl:
            self.chosen = [key]
        elif key in self.chosen:
            self.chosen.remove(key)
        else:
            self.chosen.append(key)

    def escape(self):
        if self.picking and not self.dialog:
            self.closePicking()
            self.refresh()
        super().escape()

    # ---- the Server page

    def openLauncher(self):
        openWindow('launcher')

    def ifOkToDisconnect(self, title, button, command):
        """Do it right away if nobody is playing. Otherwise ask first."""
        if not self.players:
            command()
            return
        self.ask(title, 'This disconnects:\n%s' % self.shorten(
            ', '.join(player['name'] for player in self.players.values()), 1100, 17), button, command, 'btn-bad')

    def startOrStop(self):
        if self.manager.isStopped():
            self.manager.start()
        else:
            self.ifOkToDisconnect('Stop the servers?', 'Stop', self.manager.stop)

    def restart(self):
        self.ifOkToDisconnect('Restart the servers?', 'Restart', self.manager.restart)

    def backUp(self):
        self.say('Saving a copy of every toon...')

        def work():
            try:
                done = (self.say, 'Saved %s' % self.manager.backUpToons().relative_to(ROOT))
            except (ServerError, OSError) as error:
                done = (self.complain, 'No backup made. %s' % error)
            self.link.answers.put((lambda *answer: done[0](done[1]), None, None))

        threading.Thread(target=work, daemon=True).start()

    def openLogs(self):
        (ROOT / 'logs').mkdir(exist_ok=True)
        os.startfile(ROOT / 'logs')

    # ---- the Players page

    def onPlayers(self, action, label, **args):
        chosen = [self.players[key] for key in self.chosen if key in self.players]
        if not chosen:
            self.complain('Pick a toon in the list first.')
            return
        detail = ' '.join(str(value) for value in args.values())
        for player in chosen:
            self.link.request('district', action,
                              self.report(('%s %s' % (label, detail)).strip(), player['name']),
                              toonId=player['toonId'], **args)

    def report(self, action, target, success=None):
        """A callback that shows how an action went and writes it to the admin log."""

        def show(result, error):
            text = error or success or str(result)
            adminlog.write('Panel', action, target, text)
            self.asked.clear()
            if error:
                self.complain(text)
            else:
                self.say(text)

        return show

    def giveBeans(self):
        try:
            amount = int(self.value('beans'))
        except ValueError:
            self.complain('Type how many jellybeans to give, like 100.')
            return
        self.onPlayers('giveBeans', 'Give jellybeans', amount=amount)

    def openPlaces(self):
        if self.places:
            self.pick('place', [(place, place) for place in self.places], self.teleport, 811, 300)

    def teleport(self, place):
        self.onPlayers('teleport', 'Teleport', place=place)

    def sendMessage(self):
        self.onPlayers('message', 'Message', text=self.value('message'))
        self.setValue('message', '')

    def askKick(self):
        names = self.shorten(', '.join(self.players[key]['name'] for key in self.chosen), 390, 17)
        self.ask('Kick them out?', '%s\nThey can come back any time. You can give a reason:' % names, 'Kick', self.kickPlayers,
                 'btn-bad', hint='Reason')

    def kickPlayers(self, reason=''):
        self.onPlayers('kick', 'Kick', reason=reason.strip())

    # ---- the Accounts page

    def onAccount(self, action, label, success, **args):
        account = self.accounts[self.account]

        def done(result, error):
            if not error and result is False:
                error = 'The account "%s" was not found.' % account['name']
            self.report(label, account['name'], success % account['name'])(result, error)

        self.link.request('uberdog', action, done, accountId=account['accountId'], **args)

    def setRank(self, rank):
        account = self.accounts[self.account]
        if account['rank'] == 'Banned':
            self.complain('"%s" is banned. Unban the account first.' % account['name'])
        elif account['rank'] != rank:
            self.onAccount('setRank', 'Set rank to ' + rank, '"%s" is now ' + rank + '.', rank=rank)

    def kickAccount(self):
        self.onAccount('kick', 'Kick', 'Removed "%s" from the game.')

    def askBan(self):
        self.ask('Ban "%s"?' % self.accounts[self.account]['name'],
                 'They are removed from the game and cannot log in again until you unban them. Their toons are kept.',
                 'Ban', self.ban, 'btn-bad')

    def ban(self):
        self.onAccount('ban', 'Ban', '"%s" is banned.')

    def unban(self):
        self.onAccount('setRank', 'Unban', '"%s" can play again, as a Player.', rank='Player')

    def addAccount(self):
        try:
            name = self.games.add(self.value('account'))
        except (ServerError, OSError) as error:
            self.complain(str(error))
            return
        self.setValue('account', '')
        self.link.request('uberdog', 'createAccount', self.report('New account', name, 'Made the account "%s".' % name),
                          name=name)

    def openGame(self):
        name = self.accounts[self.account]['name']
        try:
            self.games.start(name)
            self.say('Opened the game for "%s". Its window takes a few seconds.' % name)
        except (ServerError, OSError) as error:
            self.complain(str(error))

    # ---- closing

    def leave(self):
        if not self.closing:
            self.ifOkToDisconnect('Close the panel and stop the servers?', 'Close', self.quitNow)

    def quitNow(self):
        self.closing = True
        if self.ready:
            self.ready.close()
        self.say('Stopping the servers...')
        self.update()
        self.manager.quit()
        self.destroy()


def main():
    panel = Panel()
    if panel.isFirst:
        panel.mainloop()


if __name__ == '__main__':
    sys.exit(main())
