"""The SpeedChat menu for whispers to a bot Toon. It has one line for each thing that a bot can be told."""
from otp.speedchat.SpeedChat import SpeedChat
from toontown.chat.TTChatInputSpeedChat import TTChatInputSpeedChat
from toontown.toon import BotOrders
from toontown.toonbase import TTLocalizer


class BotSpeedChat(TTChatInputSpeedChat):

    def createSpeedChat(self):
        # Its own name keeps its messages apart from those of the big menu.
        self.speedChat = SpeedChat(name='botWhisper', structure=list(BotOrders.THINGS_TO_DO) + [[TTLocalizer.BotGagMenu] + list(BotOrders.GAG_ORDERS)],
                                   backgroundModelName='phase_3/models/gui/ChatPanel',
                                   guiModelName='phase_3.5/models/gui/speedChatGui')
        self.speedChat.setScale(TTLocalizer.TTCISCspeedChat)
        self.speedChat.setBin('gui-popup', 0)
        self.speedChat.setTopLevelOverlap(TTLocalizer.TTCISCtopLevelOverlap)
        self.speedChat.setColorScheme(self.DefaultSCColorScheme)
        self.speedChat.finalizeAll()

    def show(self, whisperAvatarId=None, toPlayer=0):
        # The color that the player chose for their SpeedChat.
        self.handleSpeedChatStyleChange()
        TTChatInputSpeedChat.show(self, whisperAvatarId, toPlayer)
