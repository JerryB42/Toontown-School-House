"""The Names, Commands and World pages of the admin panel."""
from .window import BROWN, GOLD, INKY, RED, SOFT, TYPEWRITER, WHITE

NAME_ROWS, WORD_ROWS, BUILDING_ROWS, SUGGESTIONS, BOT_ROWS = 7, 11, 8, 6, 9
EVERYTHING = 'All groups'
CORPS = [('c', 'Bossbots'), ('l', 'Lawbots'), ('m', 'Cashbots'), ('s', 'Sellbots')]
BUILDINGS = {'toon': 'Toon building', 'cogs': '%s building, %s', 'office': '%s Field Office, %s', 'changing': 'Changing right now'}


def plural(number, thing):
    return '%d %s%s' % (number, thing, '' if number == 1 else 's')


class Pages:
    """Part of the Panel window. Everything here uses its link, players, accounts and report()."""

    def startPages(self):
        self.firstName = self.firstWord = self.firstBuilding = 0
        # Commands
        self.words_ = {}  # By name.
        self.groups = []
        self.group = EVERYTHING
        self.word = None
        self.values = []  # What was picked for the arguments that have choices.
        self.runOn = None
        self.said_ = []  # The last things that were run, with their answers.
        self.lines = []  # The command lines from before, for the up arrow.
        self.line = None
        # World
        self.world = {}
        self.choices = {}
        self.side = 'Holidays'
        self.cog = self.playground = self.show_ = self.street = self.block = None
        self.corp = 's'
        self.skelecog = False
        self.buildings = []
        self.bots = {}

    def askPages(self):
        if not self.link.isConnected('district'):
            self.world, self.buildings, self.bots = {}, [], {}
            return
        if not self.words_ and self.every('commands', 5):
            self.link.request('district', 'commands', self.gotCommands)
            self.link.request('district', 'choices', self.gotChoices)
        if self.page == 'World' and self.every('world', 1):
            self.link.request('district', 'world', self.gotWorld)
            if self.side == 'Buildings' and self.street:
                street = self.street
                self.link.request('district', 'buildings', lambda *answer: self.gotBuildings(street, *answer),
                                  streetId=street)
            elif self.side == 'Bots':
                self.link.request('district', 'bots', self.gotBots)

    def gotBots(self, result, error):
        if result:
            self.bots = result

    def gotCommands(self, result, error):
        if result:
            self.words_ = {word['name']: word for word in result['words']}
            self.groups = result['groups']
            if self.word not in self.words_:
                self.chooseWord('SetHP')

    def gotChoices(self, result, error):
        if result:
            self.choices = result
            self.cog = self.cog or result['cogs'][0][0]
            self.playground = self.playground or result['playgrounds'][0][0]
            self.show_ = self.show_ or result['shows'][0]
            self.street = self.street or result['streets'][0][0]

    def gotWorld(self, result, error):
        if result:
            self.world = result

    def gotBuildings(self, street, result, error):
        if result is not None and street == self.street:
            self.buildings = result

    def chooser(self, name, label, x, y, width, options, command, enabled=True, up=False):
        """A box that opens a list to choose from."""
        content = [self.words(label, x + 12, y + 20, 16, BROWN if enabled else '#5d584c', fit=width - 46)]
        if not enabled:
            self.picture('pick-off', x, y, width)
            self.drawing += content
            return
        left = min(x, self.size[0] - 176 - 300)
        self.zone('choose ' + name, x, y, width, 40,
                  lambda: self.pick(name, options(), command, left, 300 if up else min(y + 44, 330)),
                  ('pick', 'pick-hover', x, y, width), content)

    # ---- the Names page

    def wishes(self):
        """Every typed name that is waiting: (account, toon)."""
        return [(account, toon) for account in self.accounts.values() for toon in account['toons'] if toon.get('wish')]

    def paintNames(self, stopped):
        waiting = self.wishes()
        self.note('%s waiting' % plural(len(waiting), 'name') if waiting else 'No names to look at')
        if not waiting:
            self.text('No names are waiting', 718, 440, 34, GOLD, INKY, 'center')
            self.text('When a player types their own name for a toon, it shows up here.\n'
                      'Names put together from the list are fine already, so they skip this.', 718, 500, 18, WHITE, INKY,
                      'center', justify='center')
        self.firstName = min(self.firstName, max(len(waiting) - NAME_ROWS, 0))
        for row, (account, toon) in enumerate(waiting[self.firstName:self.firstName + NAME_ROWS]):
            x, y = 342, 222 + row * 77
            self.picture('row-names', x, y)
            self.picture(self.toons.find(toon['look'])[2] or 'nobody-face', x + 11, y + 11)
            self.text(toon['wish'], x + 72, y + 26, 22, BROWN, fit=404)
            self.text('Now called %s. Account: %s' % (toon['name'], account['name']), x + 72, y + 49, 14.5, SOFT, fit=404)
            self.button('Approve', x + 488, y + 15, 118, lambda toon=toon: self.judgeName(toon, True), 'btn-go',
                        key='approve %s' % toon['toonId'])
            self.button('Turn down', x + 618, y + 15, 118, lambda toon=toon: self.judgeName(toon, False), 'btn-bad',
                        key='reject %s' % toon['toonId'])
        self.scrollbar(1096, 224, 530, self.firstName, NAME_ROWS, len(waiting))
        self.wheel(330, 204, 776, 572, self.scrollNames)

    def scrollNames(self, steps):
        self.firstName = max(self.firstName + int(steps), 0)

    def judgeName(self, toon, approve):
        name = toon['wish']
        toon['wish'] = ''  # Out of the list right away, so it cannot be clicked twice.
        self.link.request('uberdog', 'judgeName', self.report('Approve name' if approve else 'Turn down name',
                                                              '%s (%s)' % (name, toon['name'])),
                          toonId=toon['toonId'], name=name, approve=approve)

    # ---- the Commands page

    def paintCommands(self, stopped):
        self.note(plural(len(self.words_), 'command') if self.words_ else 'The servers are asleep' if stopped
                  else 'Waking up...')
        self.entry('search', 343, 217, 274, 'Search')
        self.chooser('group', self.group, 343, 263, 274, lambda: [(name, name) for name in [EVERYTHING] + self.groups],
                     self.chooseGroup)
        found = self.findWords()
        self.firstWord = min(self.firstWord, max(len(found) - WORD_ROWS, 0))
        for row, word in enumerate(found[self.firstWord:self.firstWord + WORD_ROWS]):
            x, y = 341, 313 + row * 35
            on = word['name'] == self.word
            look = 'row-word-on' if on else 'row-word'
            self.zone('word ' + word['name'], x, y, 270, 31, lambda name=word['name']: self.chooseWord(name),
                      (look, look.replace('-on', '') + '-hover' if not on else look, x, y, 270),
                      [self.words(word['name'], x + 18, y + 18, 17, BROWN, fit=160),
                       self.words(word['rank'], x + 260, y + 18, 13, SOFT, anchor='e')], press=0)
        if self.words_ and not found:
            self.text('Nothing like that.', 480, 460, 20, GOLD, INKY, 'center')
        self.scrollbar(619, 314, 380, self.firstWord, WORD_ROWS, len(found))
        self.wheel(330, 204, 300, 502, self.scrollWords)
        if self.word in self.words_:
            self.paintWord(self.words_[self.word])
        self.paintLine()

    def findWords(self):
        search = self.value('search').lower().split()
        found = []
        for word in self.words_.values():
            if self.group not in (EVERYTHING, word['group']) and not search:
                continue
            text = ' '.join([word['name'], word['about'], word['group']] + word['aliases']).lower()
            if all(part in text for part in search):
                found.append(word)
        if search:  # The ones with it in their name go first.
            found.sort(key=lambda word: search[0] not in ' '.join([word['name']] + word['aliases']).lower())
        return found

    def chooseGroup(self, group):
        self.group, self.firstWord = group, 0
        self.setValue('search', '')

    def scrollWords(self, steps):
        self.firstWord = max(self.firstWord + int(steps), 0)

    def chooseWord(self, name):
        self.word = name
        self.values = [argument['choices'][0][0] if argument['choices'] else '' for argument in self.words_[name]['arguments']]
        for place in range(len(self.values)):
            self.setValue('argument %d' % place, '')

    def paintWord(self, word):
        x = 662
        self.text(word['name'], x, 256, 30, BROWN, fit=300)
        self.text(word['group'], 1086, 256, 15, SOFT, anchor='e', fit=130)
        self.text(word['about'], x, 280, 16, SOFT, anchor='nw', wrap=424)
        extra = ["Works in the player's own game. The answer shows up there."] if word['inGame'] else []
        if word['aliases']:
            extra.append('Also: ' + ', '.join(word['aliases']))
        self.text(self.shorten('  '.join(extra), 424, 13.5), x, 332, 13.5, '#a0522d' if word['inGame'] else SOFT)
        arguments = word['arguments']
        columns = 4 if len(arguments) > 4 else 2
        wide = 206 if columns == 2 else 98
        for place, argument in enumerate(arguments):
            left, top = x + place % columns * (wide + 12), 358 + place // columns * 70
            self.text(argument['name'], left, top, 15, BROWN, fit=wide)
            if argument['choices']:
                labels = dict(argument['choices'])
                self.chooser('argument %d' % place, labels[self.values[place]], left, top + 11, wide,
                             lambda argument=argument: argument['choices'],
                             lambda value, place=place: self.values.__setitem__(place, value))
            else:
                hint = 'Usually ' + argument['usual'] if argument['usual'] else 'Type it here' if argument['needed'] else 'Not needed'
                self.entry('argument %d' % place, left, top + 11, wide, hint, self.runWord)
        nobody = word['needsToon'] and not self.target()
        self.button('Run', x, 506, 424, self.runWord, 'btn-go', enabled=not nobody, key='run word')
        self.text('Pick who to run it on first, down below.' if nobody else
                  'Runs on %s.' % self.players[self.target()]['name'] if word['needsToon'] else 'Works for the whole town.',
                  874, 562, 15, SOFT, anchor='center', fit=420)
        top = 586
        for line, answer, bad in self.said_[-2:][::-1]:
            self.text('> ' + line, x, top, 13, BROWN, fit=424, family=TYPEWRITER)
            lines = self.wrap(answer, 410, 14.5, 2)[0]
            for row, part in enumerate(lines):
                self.text(part, x + 14, top + 18 + row * 17, 14.5, RED if bad else SOFT)
            top += 58

    def target(self):
        """Who the commands are run on. With only one player there is nothing to choose."""
        if self.runOn not in self.players:
            self.runOn = next(iter(self.players)) if len(self.players) == 1 else None
        return self.runOn

    def runWord(self):
        word = self.words_[self.word]
        parts = []
        for place, argument in enumerate(word['arguments']):
            value = self.values[place] if argument['choices'] else self.value('argument %d' % place).strip()
            if not value and argument['needed']:
                self.complain('Fill in "%s" first.' % argument['name'])
                return
            parts.append((value, argument))
        while parts and not parts[-1][0]:
            parts.pop()
        # An empty box before a filled one means its usual value.
        self.runLine(' '.join([word['name'].lower()] + [value or argument['usual'] for value, argument in parts]))

    def runLine(self, line):
        word = self.findWord(line)
        key = self.target()
        if word and word['needsToon'] and not key:
            self.complain('Pick who to run it on first.')
        elif word and word['ask']:
            who = self.players[key]['name'] if key else 'everyone'
            self.ask('Are you sure?', 'This runs "%s" on %s. It is hard to undo.' % (self.shorten(line, 200, 17), who), 'Run it',
                     lambda: self.runNow(line, key), 'btn-bad')
        else:
            self.runNow(line, key)

    def runNow(self, line, key):
        player = self.players.get(key)
        word = self.findWord(line)
        target = player['name'] if player and (not word or word['needsToon']) else ''

        def done(result, error):
            self.said_ = self.said_[-20:] + [(line, error or str(result), bool(error))]
            self.report(line, target)(result, error)

        self.link.request('district', 'run', done, text=line, toonId=player['toonId'] if player else None)

    def findWord(self, line):
        name = (line.split() or [''])[0].lower()
        return next((word for word in self.words_.values() if name == word['name'].lower() or name in word['aliases']), None)

    # ---- the command line

    def paintLine(self):
        key = self.target()
        self.text('Run on', 345, 748, 16, GOLD, INKY)
        self.chooser('player', self.players[key]['name'] if key else 'Pick a player' if self.players else 'Nobody is online',
                     406, 728, 206, lambda: [(key, player['name']) for key, player in self.players.items()],
                     lambda key: setattr(self, 'runOn', key), enabled=bool(self.players), up=True)
        self.text('>', 628, 748, 20, '#8dffa0', INKY, family=TYPEWRITER)
        self.entry('line', 648, 728, 354, 'Type a command, like hp 100', self.enterLine)
        self.button('Run', 1012, 728, 80, self.enterLine, 'btn-go', key='run line')
        found = [] if self.covered else self.suggestions()
        for row, word in enumerate(found):
            y = 722 - (len(found) - row) * 31
            self.zone('suggest ' + word['name'], 648, y, 444, 32, lambda word=word: self.takeSuggestion(word),
                      ('suggest', 'suggest-hover', 648, y, 444),
                      [self.words(' '.join([word['name'].lower()] + [
                          ('%s' if argument['needed'] else '[%s]') % argument['name'].lower() for argument in word['arguments']]),
                          658, y + 16, 15, BROWN, fit=230),
                       self.words(word['about'], 1084, y + 16, 12.5, SOFT, anchor='e', fit=190)], press=0)

    def suggestions(self):
        """The commands that could be meant by what is typed so far."""
        typed = self.value('line').lower()
        if not typed.strip() or self.focus_get() is not self.entries['line']:
            return []
        if ' ' in typed.strip() or typed.endswith(' '):
            word = self.findWord(typed)
            return [word] if word else []
        starts, others = [], []
        for word in self.words_.values():
            names = [word['name'].lower()] + word['aliases']
            if any(name.startswith(typed) for name in names):
                starts.append(word)
            elif any(typed in name for name in names):
                others.append(word)
        return (starts + others)[:SUGGESTIONS]

    def takeSuggestion(self, word):
        self.chooseWord(word['name'])
        self.setValue('line', word['name'].lower() + (' ' if word['arguments'] else ''))
        self.entries['line'].focus_set()
        self.entries['line'].icursor('end')

    def typed(self, name, key):
        if name in ('line', 'search'):
            if name == 'search':
                self.firstWord = 0
            self.refresh()

    def arrow(self, name, step):
        """Goes through the lines from before."""
        if name != 'line' or not self.lines:
            return
        now = len(self.lines) if self.line is None else self.line
        self.line = min(max(now + step, 0), len(self.lines))
        text = self.lines[self.line] if self.line < len(self.lines) else ''
        self.setValue('line', text)
        self.entries['line'].icursor('end')
        self.refresh()
        return 'break'

    def enterLine(self):
        line = ' '.join(self.value('line').split()).lstrip('~/ ')
        if not line:
            self.complain('Type a command first, like hp 100.')
            return
        if not self.lines or self.lines[-1] != line:
            self.lines.append(line)
        self.line = None
        self.setValue('line', '')
        self.runLine(line)

    # ---- the World page

    def paintWorld(self, stopped):
        if not self.world or not self.choices:
            self.note('The town is asleep' if stopped else 'Waking up...')
            self.text('This works when\nthe servers are running.', 518, 460, 21, SOFT, anchor='center', justify='center')
            return
        invasion = self.world['invasion']
        self.note('Invasion going on!' if invasion else 'All quiet in Toontown')
        self.paintInvasion(invasion)
        self.paintFireworks()
        self.text('Message everyone', 352, 666, 24, BROWN)
        self.entry('everyone', 352, 684, 332, 'Everyone in the game sees it', self.askAnnounce)
        self.button('Send', 352, 731, 332, self.askAnnounce, 'btn-blue', enabled=bool(self.players), key='send everyone')
        for name, x in (('Holidays', 734), ('Buildings', 854), ('Bots', 974)):
            on = name == self.side
            self.button(name, x, 244, 112, lambda name=name: self.turnTo(name), 'btn-bad' if on else 'btn', key='side ' + name)
        getattr(self, 'paint' + self.side)()

    def turnTo(self, side):
        self.side = side
        self.asked.pop('world', None)

    def paintInvasion(self, invasion):
        self.text('Cog invasion', 352, 258, 24, BROWN)
        if invasion:
            done = 20 - round(20 * invasion['left'] / max(invasion['total'], 1))
            self.text(invasion['cog'] + (' Skelecogs' if invasion['skelecog'] else ''), 352, 296, 21, RED, fit=332)
            self.picture('bar-%d' % (20 - done), 352, 318)
            self.text('{:,} of {:,} Cogs left'.format(invasion['left'], invasion['total']), 352, 360, 17, SOFT)
            self.button('Stop the invasion', 352, 392, 332, lambda: self.onTown('stopInvasion', 'Stop invasion'), 'btn-bad')
            return
        cogs = {code: name for code, name, _ in self.choices['cogs']}
        self.chooser('cog', cogs[self.cog], 352, 282, 212, lambda: [(code, name) for code, name in cogs.items()],
                     lambda cog: setattr(self, 'cog', cog))
        self.entry('cogs', 576, 282, 108, '1000', self.askInvasion)
        self.text('10 to 25,000', 684, 338, 14, SOFT, anchor='e')
        self.tickBox('skelecog', 'Make them Skelecogs', 352, 338, self.skelecog)
        self.button('Start the invasion', 352, 392, 332, self.askInvasion, 'btn-go')

    def tickBox(self, name, label, x, y, on):
        look = 'tick-on' if on else 'tick'
        self.zone('tick ' + name, x, y - 13, 210, 28, lambda: setattr(self, name, not on), (look, look + '-hover', x, y - 13, None),
                  [self.words(label, x + 34, y + 1, 16, BROWN)], press=0)

    def paintFireworks(self):
        self.text('Fireworks', 352, 482, 24, BROWN)
        places = {zone: name for zone, name in self.choices['playgrounds']}
        running = self.world['fireworks']
        self.chooser('playground', places[self.playground], 352, 504, 332, lambda: list(places.items()),
                     lambda zone: setattr(self, 'playground', zone))
        going = self.playground in running
        self.chooser('show', self.show_, 352, 548, 160, lambda: [(show, show) for show in self.choices['shows']],
                     lambda show: setattr(self, 'show_', show), enabled=not going)
        if going:
            self.button('Stop', 524, 548, 160, lambda: self.onTown('stopFireworks', 'Stop fireworks', zoneId=self.playground),
                        'btn-bad', key='fireworks')
        else:
            self.button('Start', 524, 548, 160, lambda: self.onTown('startFireworks', 'Start fireworks', zoneId=self.playground,
                                                                    show=self.show_), 'btn-go', key='fireworks')
        self.text('Going on in ' + ', '.join(places[zone] for zone in running) if running else 'No fireworks right now.', 352, 610,
                  15, SOFT, fit=332)

    def paintHolidays(self):
        for row, holiday in enumerate(self.world['holidays']):
            y = 300 + row * 42
            on = holiday['on']
            look = 'switch-on' if on else 'switch'
            self.zone('holiday %d' % holiday['id'], 734, y, 354, 40, lambda holiday=holiday: self.flipHoliday(holiday),
                      (look, look + '-hover', 1026, y + 6, None),
                      [self.words(holiday['name'], 742, y + 13, 17.5, BROWN, fit=272),
                       self.words(holiday['about'], 742, y + 30, 13, SOFT, fit=272)], press=0, light='#ffe9a8')

    def flipHoliday(self, holiday):
        on = not holiday['on']
        self.onTown('setHoliday', '%s holiday %s' % ('Start' if on else 'End', holiday['name']), holidayId=holiday['id'], on=on)

    def paintBuildings(self):
        streets = {street: '%s, %s' % (name, hood) for street, name, hood in self.choices['streets']}
        self.chooser('street', streets[self.street], 738, 292, 344, lambda: list(streets.items()), self.goToStreet)
        chosen = next((building for building in self.buildings if building['block'] == self.block), None)
        self.firstBuilding = min(self.firstBuilding, max(len(self.buildings) - BUILDING_ROWS, 0))
        for row, building in enumerate(self.buildings[self.firstBuilding:self.firstBuilding + BUILDING_ROWS]):
            x, y = 738, 340 + row * 40
            on = building is chosen
            look = 'row-building-on' if on else 'row-building'
            about = BUILDINGS[building['kind']]
            if building['kind'] in ('cogs', 'office'):
                about = about % (building['corp'], plural(building['floors'], 'floor'))
                if building['busy']:
                    about += ', toons inside'
            self.zone('building %d' % building['block'], x, y, 336, 36, lambda block=building['block']: setattr(self, 'block', block),
                      (look, look if on else look + '-hover', x, y, 336),
                      [self.words(building['name'], x + 18, y + 12, 15.5, BROWN, fit=306),
                       self.words(about, x + 18, y + 27, 12.5, SOFT if building['kind'] == 'toon' else RED, fit=306)], press=0)
        self.scrollbar(1084, 340, 316, self.firstBuilding, BUILDING_ROWS, len(self.buildings))
        self.wheel(718, 336, 386, 326, self.scrollBuildings)
        kind = chosen['kind'] if chosen else None
        if kind in ('cogs', 'office'):
            self.text('Toons are inside, so it has to wait.' if chosen['busy'] else 'Turns it back into a toon building.', 910, 688,
                      15, SOFT, anchor='center')
            self.button('Free this building', 738, 712, 344, lambda: self.onBuilding('freeBuilding', 'Free building'), 'btn-go',
                        enabled=not chosen['busy'])
            return
        self.chooser('corp', dict(CORPS)[self.corp], 738, 670, 344, lambda: CORPS, lambda corp: setattr(self, 'corp', corp),
                     enabled=kind == 'toon', up=True)
        self.button('Send in Cogs', 738, 716, 166, lambda: self.onBuilding('takeBuilding', 'Send Cogs into', corp=self.corp),
                    'btn-bad', enabled=kind == 'toon')
        self.button('Field Office', 916, 716, 166,
                    lambda: self.onBuilding('takeBuilding', 'Field Office in', corp=self.corp, office=True), 'btn-bad',
                    enabled=kind == 'toon' and self.corp in 'sl')

    def paintBots(self):
        if not self.bots:
            self.text('Counting...', 910, 460, 17, SOFT, anchor='center')
            return
        self.text('Bot Toons near a player', 738, 310, 21, BROWN)
        for i, (level, amount) in enumerate(self.bots['levels']):
            on = level == self.bots['level']
            self.button(level, 734 + i * 89, 328, 85, lambda level=level: self.onTown('setBots', 'Bot Toons', level, level=level),
                        'btn-go' if on else 'btn', key='bots ' + level)
            self.text(str(amount) if amount else 'none', 776 + i * 89, 380, 13, SOFT, anchor='center')
        out = self.bots['out']
        self.text('%s out right now' % (plural(len(out), 'bot Toon') if out else 'No bot Toons'), 738, 414, 19, BROWN)
        for row, bot in enumerate(out[:BOT_ROWS]):
            y = 444 + row * 32
            self.text(bot['name'], 742, y, 16, BROWN, fit=196)
            self.text('%d of %d laff' % (bot['hp'], bot['maxHp']), 1084, y - 6, 12.5, SOFT, anchor='e')
            self.text(bot['doing'], 1084, y + 8, 12.5, SOFT, anchor='e')
        if not out:
            self.text('They come out on every street and in\nthe playgrounds while a player is there.', 742, 456, 15, SOFT)

    def goToStreet(self, street):
        self.street, self.block, self.buildings, self.firstBuilding = street, None, [], 0
        self.asked.pop('world', None)

    def scrollBuildings(self, steps):
        self.firstBuilding = max(self.firstBuilding + int(steps), 0)

    def onBuilding(self, action, label, **args):
        name = next(building['name'] for building in self.buildings if building['block'] == self.block)
        self.onTown(action, label, name, streetId=self.street, block=self.block, **args)

    def onTown(self, action, label, target='', **args):
        self.link.request('district', action, self.report(label, target), **args)

    def askInvasion(self):
        try:
            amount = int((self.value('cogs') or '1000').replace(',', ''))
        except ValueError:
            self.complain('Type how many Cogs, like 1000.')
            return
        name = next(name for code, name, _ in self.choices['cogs'] if code == self.cog)
        args = dict(cog=self.cog, amount=amount, skelecog=self.skelecog)
        self.ifOkForEveryone('Start the invasion?', 'Every new Cog in town will be a %s for a while.' % name, 'Start',
                             lambda: self.onTown('startInvasion', 'Start invasion', **args))

    def askAnnounce(self):
        text = self.value('everyone').strip()
        if not text:
            self.complain('Type a message first.')
            return
        self.ifOkForEveryone('Send this to everyone?', text, 'Send', lambda: self.announce(text))

    def announce(self, text):
        self.onTown('announce', 'Message everyone: ' + text, text=text)
        self.setValue('everyone', '')

    def ifOkForEveryone(self, title, text, button, command):
        """Asks first, unless nobody is there to notice."""
        if self.players:
            self.ask(title, self.shorten(text, 1100, 17), button, command)
        else:
            command()
