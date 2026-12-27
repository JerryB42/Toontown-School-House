"""Lets NPC Toons say their lines, one after another."""
from toontown.toonbase import TTLocalizer

LINE_SECONDS = 6
CF_SPEECH, CF_TIMEOUT = 1, 4


class DialogueManagerAI:

    def __init__(self, air):
        self.air = air

    def __taskName(self, npc, topic):
        return 'dialogue-%s-%s' % (npc.doId, topic)

    def requestDialogue(self, npc, topic, endPause=30):
        lines = [(partPos, partId, index)
                 for (partPos, partId), texts in sorted(TTLocalizer.toontownDialogues[topic].items())
                 if partId == npc.npcId for index in range(len(texts))]
        if lines:
            taskMgr.doMethodLater(2, self.__say, self.__taskName(npc, topic), extraArgs=[npc, topic, lines, 0, endPause])

    def __say(self, npc, topic, lines, index, endPause):
        partPos, partId, progress = lines[index]
        npc.sendUpdate('setChat', [topic, partPos, partId, progress, CF_SPEECH | CF_TIMEOUT])
        last = index == len(lines) - 1
        taskMgr.doMethodLater(endPause if last else LINE_SECONDS, self.__say, self.__taskName(npc, topic),
                              extraArgs=[npc, topic, lines, 0 if last else index + 1, endPause])

    def leaveDialogue(self, npc, topic):
        taskMgr.remove(self.__taskName(npc, topic))
