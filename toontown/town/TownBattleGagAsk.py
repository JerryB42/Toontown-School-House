"""The ASK button on a bot Toon's box in a fight, and its list: which Cog to attack, and the gags that the bot can play.

The list looks like the SpeedChat, and what the player picks is sent as the same whisper as outside of a fight.
"""
from direct.gui.DirectGui import DGG, DirectButton
from direct.showbase.DirectObject import DirectObject
from otp.speedchat import SpeedChatGlobals
from otp.speedchat.SCColorScheme import SCColorScheme
from otp.speedchat.SpeedChat import SpeedChat
from toontown.shtiker.OptionsPage import speedChatStyles
from toontown.toon import BotOrders
from toontown.toon.InventoryNew import InventoryNew
from toontown.toonbase import GameBalance
from toontown.toonbase import TTLocalizer
from toontown.toonbase import ToontownGlobals


class TownBattleGagAsk(DirectObject):
    openOne = None  # Only one list is open at a time.

    def __init__(self, panel):
        self.panel = panel
        self.menu = None
        self.toon = None
        self.getCogs = list
        self.cogs = []  # The lines for the Cogs in the open list, from the left to the right.
        # The blue button of the gag panel.
        gui = loader.loadModel('phase_3.5/models/gui/inventory_gui')
        self.button = DirectButton(parent=panel, relief=None, image=tuple(InventoryNew.widen(gui.find('**/InventoryButton' + name), 1.45) for name in ('Up', 'Down', 'Rollover')), image_scale=0.8, image_color=(0, 0.6, 1, 1), text=TTLocalizer.BotGagAsk, text_scale=0.05, text_pos=(0, -0.017), text_font=ToontownGlobals.getInterfaceFont(), text_fg=(1, 1, 1, 1), text_shadow=(0, 0.1, 0.3, 1), pos=(0, 0, 0.145), command=self.toggle)
        self.button.hide()
        gui.removeNode()

    def setToon(self, toon):
        """Only bot Toons have the button."""
        if toon is not self.toon:
            self.close()
        self.toon = toon
        self.update()

    def update(self, lockedIn = False):
        if self.toon and GameBalance.isBotId(self.toon.doId) and not lockedIn:
            self.button.show()
        else:
            self.button.hide()
            self.close()

    def orders(self):
        """One line for each kind of gag that this Toon has, then the gags that the player plays, then any gags."""
        tracks = self.toon.getTrackAccess() or []
        return [order for track, order in enumerate(BotOrders.GAG_ORDERS) if track >= len(tracks) or tracks[track]]

    def __cogLines(self):
        """The order for each Cog, and its name, level and health. The Cog that stands on the left comes first."""
        lines = []
        for order, cog in zip(BotOrders.COG_ORDERS, self.getCogs()):
            words = cog.plainName.split('\n')
            lines.append((order, TTLocalizer.BotCogLine % {'name': words[0], 'level': words[-1], 'hp': max(0, cog.getHP()), 'maxHp': cog.maxHP}))
        return lines[::-1]

    def toggle(self):
        if self.menu:
            self.close()
        else:
            self.open()

    def open(self):
        if TownBattleGagAsk.openOne:
            TownBattleGagAsk.openOne.close()
        if not self.toon or self.toon.isEmpty():
            return
        TownBattleGagAsk.openOne = self
        orders = self.orders()
        self.cogs = self.__cogLines()
        if self.cogs:
            orders.insert(0, [TTLocalizer.BotCogMenu] + [order for order, words in self.cogs])
        self.menu = SpeedChat(name='battleGagAsk', structure=orders, backgroundModelName='phase_3/models/gui/ChatPanel', guiModelName='phase_3.5/models/gui/speedChatGui')
        if self.cogs:
            for line, (order, words) in zip(self.menu[0].getMenu(), self.cogs):
                line.text = words
        self.menu.setScale(TTLocalizer.TTCISCspeedChat)
        self.menu.setBin('gui-popup', 0)
        self.menu.setTopLevelOverlap(TTLocalizer.TTCISCtopLevelOverlap)
        arrowColor, rolloverColor, frameColor = speedChatStyles[base.localAvatar.getSpeedChatStyleIndex()][1:]
        self.menu.setColorScheme(SCColorScheme(arrowColor=arrowColor, rolloverColor=rolloverColor, frameColor=frameColor))
        self.menu.reparentTo(base.aspect2dp, DGG.FOREGROUND_SORT_INDEX)
        self.menu.finalizeAll()
        self.__place()
        self.menu.enter()
        self.accept(self.menu.getEventName(SpeedChatGlobals.SCStaticTextMsgEvent), self.__ask)
        self.accept('mouse1', self.close)

    def __place(self):
        """It stands on the button, and stays on the screen."""
        self.menu.setPos(0, 0, 0)
        low, high = self.menu.getTightBounds(base.aspect2dp)
        at = self.button.getPos(aspect2d)
        width = high[0] - low[0]
        if self.cogs:
            # The Cogs open at the right side.
            holder = self.menu[0]
            width = max(width, (holder.getMenuOffset()[0] + holder.getMenu().getWidth()) * self.menu.getScale()[0])
        left = max(base.a2dLeft + 0.03, min(at[0] - width / 2, base.a2dRight - 0.03 - width))
        self.menu.setPos(left - low[0], 0, at[2] + 0.05 - low[2])

    def boxMoved(self):
        """The boxes go away for a moment when somebody joins the fight, and the list stays open then."""
        if self.menu:
            taskMgr.remove('gag-ask-moved')
            taskMgr.doMethodLater(0, self.__follow, 'gag-ask-moved')

    def __follow(self, task):
        if self.menu:
            if self.panel.isHidden() or self.button.isHidden():
                self.close()
            elif self.cogs != self.__cogLines():
                self.open()
            else:
                self.__place()
        return task.done

    def close(self):
        self.ignoreAll()
        if self.menu:
            self.menu.exit()
            self.menu.destroy()
            self.menu = None
        if TownBattleGagAsk.openOne is self:
            TownBattleGagAsk.openOne = None

    def __ask(self, order, displayType = 0):
        if self.toon and not self.toon.isEmpty():
            base.localAvatar.chatMgr.sendSCWhisperMessage(order, self.toon.doId, 0)
        # The list is still busy with the click.
        taskMgr.doMethodLater(0, lambda task: self.close(), 'close-gag-ask')

    def destroy(self):
        self.close()
        self.button.destroy()
        self.toon = None
