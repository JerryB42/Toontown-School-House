"""The launcher: makes and remembers accounts, and opens a game for each one."""
import math
import sys
import threading
import time
import zlib

from .games import Games, Signal
from .panel import OPEN, READY
from .servers import PORTS, ServerError, portInUse
from .toons import Toons
from .window import BROWN, GOLD, INKY, PALE, SOFT, WHITE, Window, openWindow

SLOTS = [(96 + across * 227, 320 + down * 176) for down in range(2) for across in range(3)]
ON_PAGE = len(SLOTS) - 1  # The last slot is for a new account.
EDGES = ['#4a0f0b', '#0c3325', '#27144a', '#102350', '#451c0b', '#3f122e']  # Behind the name on each card color.


class Launcher(Window):
    def __init__(self):
        super().__init__('ToontownLauncher', 'Toontown Launcher', 1180, 740, (424, 462))
        if not self.isFirst:
            return
        self.cover = 'launcher-cover'
        self.games = Games()
        self.toons = Toons(self.percent)
        self.known = {}
        self.queued = []
        self.page = 0
        self.chosen = list(self.games.accounts())[:1]
        self.portOpen = False
        threading.Thread(target=self.watchPort, daemon=True).start()
        self.protocol('WM_DELETE_WINDOW', self.leave)
        self.tick()
        self.show('launcher')
        if not self.chosen:
            self.newAccount()

    def tick(self):
        self.after(500, self.tick)
        for name in self.games.closedBadly():
            self.complain('The game for "%s" closed with an error. See logs\\games\\%s.log' % (name, name))
        if self.serverState()[0] and self.queued:
            queued, self.queued = self.queued, []
            for name in queued:
                self.open(name)
        self.known = self.toons.load()
        self.toons.tick()
        self.refresh()

    def watchPort(self):
        """Looking takes a third of a second when nothing is there, so it must not hold up the window."""
        while True:
            self.portOpen = portInUse(PORTS[1])
            time.sleep(1)

    def serverState(self):
        if Signal.exists(READY):
            return True, 'Toon Valley is open', 'green'
        if Signal.exists(OPEN):
            return False, 'Servers starting or stopped', 'amber'
        if self.portOpen:
            return True, 'Toon Valley is open', 'green'  # Started some other way.
        return False, 'Servers off. Play starts them.', 'off'

    # ---- drawing

    def paint(self):
        accounts = self.games.accounts()
        self.chosen = [name for name in self.chosen if name in accounts]
        ready, state, light = self.serverState()
        self.picture('launcher-off' if light == 'off' else 'launcher-on')
        self.paintScreen(accounts, state, light)
        self.spot('play', 'play', self.play, press=3, trim=16, enabled=bool(self.chosen))

        names = list(accounts)
        pages = max(math.ceil(len(names) / ON_PAGE), 1)
        self.page = min(self.page, pages - 1)
        first = self.page * ON_PAGE
        shown = names[first:first + ON_PAGE]
        for row in range(2):
            for slot in range(row * 3, row * 3 + 3):
                x, y = SLOTS[slot]
                if slot == ON_PAGE:
                    self.zone('new', x, y, 206, 138, self.newAccount, ('card-new', 'card-new-hover', x, y, None))
                elif slot < len(shown):
                    self.paintCard(x, y, shown[slot], zlib.crc32(shown[slot].encode()) % len(EDGES))
            self.picture('launcher-lip-%d' % row)
        if pages > 1:
            self.spot('back', 'back', lambda: self.turn(-1, pages), trim=14)
            self.text('%d of %d' % (self.page + 1, pages), 414, 700, 20, GOLD, INKY, 'center')
            self.spot('next', 'next', lambda: self.turn(1, pages), trim=14)
        else:
            self.text('%d account%s' % (len(names), '' if len(names) == 1 else 's'), 414, 700, 20, GOLD, INKY, 'center')
        self.spot('remove', 'remove', self.askRemove, trim=8, enabled=bool(self.chosen))
        self.spot('minimise', 'launcher-min', self.minimise)
        self.spot('close', 'launcher-close', self.leave)

    def paintCard(self, x, y, name, color):
        on = name in self.chosen
        y -= 9 if on else 0
        toon = self.known.get(name) or {}
        lines, size = self.wrap(toon.get('name', 'No toon yet'), 98, 17.5, 3)
        content = [('picture', self.toons.find(toon.get('look'))[0] or 'nobody-card', x - 32, y - 24, None),
                   self.words(name, x + (178 if on else 196), y + 18, 21, WHITE, EDGES[color], 'e', fit=88 if on else 106)]
        for row, line in enumerate(lines):
            content.append(self.words(line, x + 195, y + (64 if len(lines) < 3 else 57) + row * 18, size, BROWN, anchor='e'))
        if self.games.isPlaying(name):
            content.append(('picture', 'stamp-shift', x + 106, y + 97, None))
        else:
            content.append(self.words('Waiting...' if name in self.queued else '%d laff' % toon['laff'] if toon else 'New',
                                      x + 195, y + 113, 15.5, SOFT, anchor='e'))
        if on:
            content.append(('picture', 'check', x + 170, y - 22, None))
        card = 'card-%d%s' % (color, '-on' if on else '')
        self.zone('card ' + name, x, y, 206, 138, lambda: self.choose(name), (card, card + '-hover', x, y, None), content)

    def paintScreen(self, accounts, state, light):
        toons = [self.known.get(name) or {} for name in self.chosen]
        names = [toon.get('name') or name for toon, name in zip(toons, self.chosen)]
        if not names:
            title = "Who's on shift?" if accounts else 'Welcome!'
            note = 'Pick a time card.' if accounts else 'Make your first account.'
        elif len(names) == 1:
            title = names[0]
            note = 'Ready to clock in' if toons[0] else 'Press Play to make a toon'
        else:
            title = ' and '.join(names)
            if self.measure(title, 18) > 216:
                title = '%d toons' % len(names)
            note = 'Ready to clock in'
        if self.queued:
            note = 'Waiting for the servers...'
        self.text(title, 870, 291, 24, '#ffd95a', '#0a0620', fit=216)
        self.text(note, 870, 320, 17, WHITE, '#0a0620', fit=216)
        self.picture('bulb-' + light, 840, 309)
        self.text(state, 894, 349, 16, PALE, '#0a0620', fit=194)

    # ---- accounts

    def turn(self, step, pages):
        self.page = (self.page + step) % pages

    def choose(self, name):
        if name in self.chosen:
            self.chosen.remove(name)
        else:
            self.chosen.append(name)

    def newAccount(self, name=''):
        self.ask('New account', 'Each account has its own toons. Use letters, numbers, dashes or underscores.', 'Add',
                 self.add, hint='Pick a name')
        if name:
            self.setValue('dialog', name)

    def add(self, name):
        try:
            name = self.games.add(name)
        except (ServerError, OSError) as error:
            self.newAccount(name)
            self.complain(str(error))
            return
        self.chosen = [name]
        self.page = list(self.games.accounts()).index(name) // ON_PAGE
        self.say('Added "%s". Press Play to make a toon.' % name)

    def askRemove(self):
        names = self.shorten(', '.join('"%s"' % name for name in self.chosen), 780, 17)
        self.ask('Remove from the rack?', '%s\n\nThe toons are kept. Add the same name again to get them back.' % names,
                 'Remove', self.remove, 'btn-bad')

    def remove(self):
        gone, self.chosen = self.chosen, []
        for name in gone:
            self.games.remove(name)
        self.say('Removed %s.' % ', '.join('"%s"' % name for name in gone))

    # ---- playing

    def play(self):
        if not self.chosen:
            self.complain('Pick a time card first.')
            return
        waiting = [name for name in self.chosen if not self.games.isPlaying(name)]
        if not waiting:
            self.complain('%s already playing.' % ('That account is' if len(self.chosen) == 1 else 'Those accounts are'))
            return
        if self.serverState()[0]:
            for name in waiting:
                self.open(name)
            return
        self.queued += [name for name in waiting if name not in self.queued]
        if Signal.exists(OPEN):
            self.say('The game opens when the servers are ready. If they are stopped, start them in the admin panel.')
        else:
            openWindow('panel')
            self.say('Starting the servers. The game opens when they are ready.')

    def open(self, name):
        try:
            self.games.start(name)
            self.say('Opened the game for "%s". Its window takes a few seconds.' % name)
        except (ServerError, OSError) as error:
            self.complain(str(error))


def main():
    launcher = Launcher()
    if launcher.isFirst:
        launcher.mainloop()


if __name__ == '__main__':
    sys.exit(main())
