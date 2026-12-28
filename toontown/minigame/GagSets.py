"""One click at the Gag Shop: your usual gags again, or one of the sets that you saved."""
from direct.gui.DirectGui import DGG, DirectButton, DirectFrame, DirectLabel

from toontown.toonbase import TTLocalizer
from toontown.toonbase.ToontownBattleGlobals import LAST_REGULAR_GAG_LEVEL, Levels, Tracks

SETS = 3


def regular():
    """Every gag that the shop sells."""
    return [(track, level) for track in range(len(Tracks)) for level in range(min(len(Levels[track]), LAST_REGULAR_GAG_LEVEL + 1))]


def plan(have, wanted, limits, room, money):
    """What to buy and what to put back to come as close to the wanted gags as the bag and the beans allow.

    All of them are {(track, level): how many}. Returns (to buy, to put back). Better gags are bought first, and other gags
    are only put back, the smallest ones first, when there is no room.
    """
    missing, extra = [], []
    for gag in regular():
        want, mine = min(wanted.get(gag, 0), limits[gag]), have.get(gag, 0)
        missing += [gag] * max(0, want - mine)
        extra += [gag] * max(0, mine - want)
    missing.sort(key=lambda gag: -gag[1])
    extra.sort(key=lambda gag: gag[1])
    free = max(0, room - sum(have.get(gag, 0) for gag in regular()))
    buy = missing[:max(0, min(len(missing), money, free + len(extra)))]
    return buy, extra[:max(0, len(buy) - free)]


class GagSets(DirectFrame):
    def __init__(self, parent, purchase, pos):
        DirectFrame.__init__(self, parent=parent, relief=None, pos=pos)
        self.purchase = purchase
        self.toon = purchase.toon
        self.inventory = self.toon.inventory
        self.bought = False
        self.saved = self.__load()
        gui = loader.loadModel('phase_3/models/gui/quit_button')
        image = (gui.find('**/QuitBtn_UP'), gui.find('**/QuitBtn_DN'), gui.find('**/QuitBtn_RLVR'), gui.find('**/QuitBtn_UP'))

        def button(x, z, width, text, command, args=()):
            return DirectButton(parent=self, relief=None, image=image, image_scale=(width, 1, 0.9), image3_color=(0.6, 0.6, 0.6, 0.6), text=text, text_scale=0.045,
                                text_pos=(0, -0.015), text3_fg=(0.4, 0.4, 0.4, 1), pos=(x, 0, z), command=command, extraArgs=list(args))

        self.refill = button(-0.66, 0, 1.15, TTLocalizer.GagSetsRefill, self.useUsual)
        self.uses = []
        for i in range(SETS):
            x = -0.2 + i * 0.43
            self.uses.append(button(x, 0, 0.72, TTLocalizer.GagSetsNames[i], self.useSet, [i]))
            button(x, -0.085, 0.5, TTLocalizer.GagSetsSave, self.saveSet, [i]).setScale(0.8)
        gui.removeNode()
        self.refresh()

    # ---- what is remembered, for each Toon

    def __load(self):
        saved = base.settings.getOption('gag-sets', str(self.toon.doId), {})
        saved = saved if isinstance(saved, dict) else {}
        sets = saved.get('sets')
        sets = [self.__read(entry) for entry in sets][:SETS] if isinstance(sets, list) else []
        return {'usual': self.__read(saved.get('usual')), 'sets': sets + [None] * (SETS - len(sets))}

    @staticmethod
    def __read(entry):
        """The settings file is text that anybody can change, so only what makes sense is taken from it."""
        if not isinstance(entry, list):
            return None
        known = set(regular())
        gags = {(row[0], row[1]): row[2] for row in entry
                if isinstance(row, list) and len(row) == 3 and all(isinstance(n, int) for n in row) and (row[0], row[1]) in known and 0 < row[2] < 100}
        return gags or None

    def __write(self):
        rows = lambda gags: [[track, level, count] for (track, level), count in sorted(gags.items())] if gags else None
        base.settings.updateSetting('gag-sets', str(self.toon.doId), {'usual': rows(self.saved['usual']), 'sets': [rows(gags) for gags in self.saved['sets']]})

    def carried(self):
        return {gag: self.inventory.numItem(*gag) for gag in regular() if self.inventory.numItem(*gag) > 0}

    def rememberUsual(self):
        """Called when the player leaves the shop. A bag that is half empty for lack of beans is not what they like to carry."""
        carried, usual = self.carried(), self.saved['usual']
        if self.bought and carried and (not usual or sum(carried.values()) >= min(sum(usual.values()), self.toon.getMaxCarry())):
            self.saved['usual'] = carried
            self.__write()

    def noteBought(self):
        self.bought = True

    # ---- the buttons

    def refresh(self):
        self.refill['state'] = DGG.NORMAL if self.saved['usual'] else DGG.DISABLED
        for button, gags in zip(self.uses, self.saved['sets']):
            button['state'] = DGG.NORMAL if gags else DGG.DISABLED

    def saveSet(self, i):
        carried = self.carried()
        if not carried:
            self.purchase.showStatusText(TTLocalizer.GagSetsNothing)
            return
        self.saved['sets'][i] = carried
        self.__write()
        self.refresh()
        self.purchase.showStatusText(TTLocalizer.GagSetsSaved % TTLocalizer.GagSetsNames[i])

    def useUsual(self):
        self.use(self.saved['usual'])

    def useSet(self, i):
        self.use(self.saved['sets'][i])

    def use(self, wanted):
        if not wanted:
            return
        toon, inventory = self.toon, self.inventory
        wanted = {gag: count for gag, count in wanted.items()
                  if toon.hasTrackAccess(gag[0]) and toon.experience.getExpLevel(gag[0]) >= gag[1]}
        limits = {gag: inventory.getMax(*gag) for gag in regular()}
        have = {gag: inventory.numItem(*gag) for gag in regular()}
        buy, back = plan(have, wanted, limits, toon.getMaxCarry(), toon.getMoney())
        short = sum(max(0, min(count, limits[gag]) - have[gag]) for gag, count in wanted.items()) > len(buy)
        if not buy:
            self.purchase.showStatusText(TTLocalizer.GagSetsNoBeans if short and toon.getMoney() <= 0 else TTLocalizer.GagSetsHaveAll)
            return
        for track, level in back:
            inventory.inventory[track][level] -= 1
        for track, level in buy:
            inventory.inventory[track][level] += 1
        inventory.calcTotalProps()
        inventory.updateGUI()
        toon.setMoney(toon.getMoney() - len(buy))
        messenger.send('boughtGag')
        text = TTLocalizer.GagSetsBought % len(buy) if len(buy) > 1 else TTLocalizer.GagSetsBoughtOne
        if back:
            text += ' ' + TTLocalizer.GagSetsPutBack % len(back)
        elif short:
            text += ' ' + TTLocalizer.GagSetsNotAll
        self.purchase.showStatusText(text)
