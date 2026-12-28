"""The saved gags at the Gag Shop: SAVE GAGS keeps the gags that the player carries, REFILL buys what is missing of them."""
from direct.gui.DirectGui import DGG, DirectButton, DirectFrame
from panda3d.core import CardMaker, TransparencyAttrib

from toontown.toonbase import TTLocalizer
from toontown.toonbase.ToontownBattleGlobals import LAST_REGULAR_GAG_LEVEL, Levels, Tracks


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
    """Two buttons under the shop window. Pointing at REFILL shows the gags in the window as they are after it."""

    LookSeconds = 0.2
    SureSeconds = 3

    def __init__(self, parent, purchase):
        DirectFrame.__init__(self, parent=parent, relief=None)
        self.purchase = purchase
        self.toon = purchase.toon
        self.inventory = self.toon.inventory
        self.saved = self.__load()
        self.onRefill = False
        self.showing = False  # Whether the window shows the gags after a refill.
        self.sure = False  # Whether SAVE GAGS replaces the save when it is pressed once more.
        self.seen = None
        self.open = False
        maker = CardMaker('panel')
        maker.setFrame(-0.14, 1.21, -0.55, -0.25)
        panel = self.attachNewNode(maker.generate())
        panel.setTexture(loader.loadTexture('phase_4/maps/gag_refill_panel.png'))
        panel.setTransparency(TransparencyAttrib.MAlpha)
        shop = loader.loadModel('phase_4/models/gui/gag_shop_purchase_gui')
        gags = loader.loadModel('phase_3.5/models/gui/inventory_gui')
        self.jar = shop.find('**/Jar')

        def button(model, names, x, wide, scale, command, pointedAt, **kw):
            image = tuple(self.inventory.widen(model.find('**/' + name), wide) for name in names)
            made = DirectButton(parent=self, relief=None, image=image, scale=scale, pos=(x, 0, -0.328), text='', textMayChange=1, pressEffect=0, command=command, **kw)
            made.bind(DGG.WITHIN, pointedAt, [True])
            made.bind(DGG.WITHOUT, pointedAt, [False])
            return made

        self.refillButton = button(shop, ('PurchScrn_BTN_UP', 'PurchScrn_BTN_DN', 'PurchScrn_BTN_RLVR', 'PurchScrn_BTN_UP'), 0.6, 2.45, 0.5, self.refill, self.__pointAtRefill,
                                   text_fg=(0, 0.1, 0.7, 1), text3_fg=(0, 0.1, 0.7, 0.5), image3_color=(1, 1, 1, 0.45))
        self.saveButton = button(gags, ('InventoryButtonUp', 'InventoryButtonDown', 'InventoryButtonRollover', 'InventoryButtonFlat'), 1.0, 2.0, 0.74, self.save, self.__pointAtSave,
                                 text_scale=0.05, text_pos=(0, -0.015), text_fg=(1, 1, 1, 1), text3_fg=(1, 1, 1, 0.6), image_color=(0, 0.6, 1, 1), image3_color=(0, 0.6, 1, 0.45))
        shop.removeNode()
        gags.removeNode()

    # ---- with the shop window

    def enter(self):
        self.open = True
        self.refresh()
        taskMgr.doMethodLater(self.LookSeconds, self.__look, 'gag-sets-look')

    def exit(self):
        if self.open:
            self.open = self.onRefill = False
            taskMgr.remove('gag-sets-look')
            taskMgr.remove('gag-sets-sure')
            self.__showNow()

    def destroy(self):
        self.exit()
        DirectFrame.destroy(self)

    def __look(self, task):
        """The gags can also change in the window above: bought one by one, or thrown away."""
        if self.seen != self.__state():
            self.refresh()
        return task.again

    def __state(self):
        return self.carried(), self.toon.getMoney(), self.toon.getMaxCarry()

    # ---- what is remembered, for each Toon

    def __load(self):
        saved = base.settings.getOption('gag-sets', str(self.toon.doId), {})
        if not isinstance(saved, dict):
            return None
        # From when there were three sets and the gags of the last visit: the first one that has gags.
        sets = saved['sets'] if isinstance(saved.get('sets'), list) else []
        for entry in [saved.get('save')] + sets + [saved.get('usual')]:
            gags = self.__read(entry)
            if gags:
                return gags
        return None

    @staticmethod
    def __read(entry):
        """The settings file is text that anybody can change, so only what makes sense is taken from it."""
        if not isinstance(entry, list):
            return None
        known = set(regular())
        gags = {(row[0], row[1]): row[2] for row in entry
                if isinstance(row, list) and len(row) == 3 and all(isinstance(n, int) for n in row) and (row[0], row[1]) in known and 0 < row[2] < 100}
        return gags or None

    def carried(self):
        return {gag: self.inventory.numItem(*gag) for gag in regular() if self.inventory.numItem(*gag) > 0}

    # ---- what the player sees

    def refresh(self):
        self.seen = self.__state()
        buy, back, short = self.whatToDo()
        broke = short and self.toon.getMoney() <= 0
        button = self.refillButton
        button['state'] = DGG.NORMAL if buy else DGG.DISABLED
        button['text'] = TTLocalizer.GagSetsRefillFor % len(buy) if buy else TTLocalizer.GagSetsRefill if not self.saved else \
            TTLocalizer.GagSetsBroke if broke else TTLocalizer.GagSetsPacked
        button['text_scale'] = 0.1 if buy or not self.saved else 0.08
        button['text_pos'] = (-0.05, -0.03) if buy else (0, -0.027)
        # A little jar of jellybeans behind the price.
        button['geom'] = self.jar if buy else None
        if buy:
            button['geom_scale'] = 0.29
            button['geom_pos'] = (0.33, 0, 0.003)
        carried = self.carried()
        self.saveButton['state'] = DGG.NORMAL if carried and carried != self.saved else DGG.DISABLED
        self.saveButton['text'] = TTLocalizer.GagSetsIsSaved if carried and carried == self.saved else TTLocalizer.GagSetsReplace if self.sure else TTLocalizer.GagSetsSave
        if self.onRefill and buy:
            self.__showAfter(buy, back)
        else:
            self.__showNow()

    def __showAfter(self, buy, back):
        """The window as it is after a refill: blue with the number for the gags that the player has then, grey for the others."""
        self.showing = True
        inventory = self.inventory
        for track, level in regular():
            button = inventory.buttons[track][level]
            if button.isHidden():
                continue
            count = inventory.numItem(track, level) + buy.count((track, level)) - back.count((track, level))
            inventory.makePressable(button, track, level) if count else inventory.makeUnpressable(button, track, level)
            button['text'] = str(count)
        inventory.totalLabel['text'] = TTLocalizer.InventoryTotalGags % (inventory.totalProps + len(buy) - len(back), self.toon.getMaxCarry())
        self.__say(TTLocalizer.GagSetsPayThrow % (len(buy), len(back)) if back else TTLocalizer.GagSetsPay % (len(buy), self.toon.getMoney() - len(buy)))

    def __showNow(self):
        if self.showing:
            self.showing = False
            self.inventory.updateGUI()
            self.__say(TTLocalizer.GagShopYouHaveOne if self.toon.getMoney() == 1 else TTLocalizer.GagShopYouHave % self.toon.getMoney())

    def __say(self, text):
        """Stays there, unlike showStatusText."""
        taskMgr.remove('resetStatusText')
        self.purchase.statusLabel['text'] = text

    def __pointAtRefill(self, on, event=None):
        self.onRefill = on
        self.refresh()

    def __pointAtSave(self, on, event=None):
        if on and self.saveButton['state'] == DGG.NORMAL and not self.sure:
            self.purchase.showStatusText(TTLocalizer.GagSetsHelpSave)

    # ---- the buttons

    def save(self):
        carried = self.carried()
        taskMgr.remove('gag-sets-sure')
        if not carried:
            return
        if self.saved and self.saved != carried and not self.sure:
            self.sure = True
            taskMgr.doMethodLater(self.SureSeconds, self.__notSure, 'gag-sets-sure')
            self.refresh()
            self.purchase.showStatusText(TTLocalizer.GagSetsHelpReplace)
            return
        self.sure = False
        self.saved = carried
        base.settings.updateSetting('gag-sets', str(self.toon.doId), {'save': [[track, level, count] for (track, level), count in sorted(carried.items())]})
        self.refresh()
        self.purchase.showStatusText(TTLocalizer.GagSetsSaved)

    def __notSure(self, task=None):
        self.sure = False
        self.refresh()

    def whatToDo(self):
        """(to buy, to throw away, whether some gags of the save are still missing after that)"""
        toon, inventory = self.toon, self.inventory
        wanted = {gag: count for gag, count in (self.saved or {}).items()
                  if toon.hasTrackAccess(gag[0]) and toon.experience.getExpLevel(gag[0]) >= gag[1]}
        limits = {gag: inventory.getMax(*gag) for gag in regular()}
        have = {gag: inventory.numItem(*gag) for gag in regular()}
        # The gags that the shop does not sell take up room as well.
        others = inventory.totalProps - sum(have.values())
        buy, back = plan(have, wanted, limits, toon.getMaxCarry() - others, toon.getMoney())
        return buy, back, sum(max(0, min(count, limits[gag]) - have[gag]) for gag, count in wanted.items()) > len(buy)

    def refill(self):
        toon, inventory = self.toon, self.inventory
        buy, back, short = self.whatToDo()
        if not buy:
            return
        for track, level in back:
            inventory.inventory[track][level] -= 1
        for track, level in buy:
            inventory.inventory[track][level] += 1
        inventory.calcTotalProps()
        inventory.updateGUI()
        toon.setMoney(toon.getMoney() - len(buy))
        messenger.send('boughtGag')
        self.sure = self.showing = False
        self.refresh()
        self.purchase.showStatusText(TTLocalizer.GagSetsBought % len(buy) if len(buy) > 1 else TTLocalizer.GagSetsBoughtOne)
