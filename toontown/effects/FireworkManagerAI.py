from toontown.effects.DistributedFireworkShowAI import DistributedFireworkShowAI


class FireworkManagerAI:
    """Runs firework shows in playgrounds, one at a time in each."""

    def __init__(self, air):
        self.air = air
        self.shows = {}

    def isShowRunning(self, zoneId):
        return zoneId in self.shows

    def startShow(self, zoneId, eventId):
        if self.isShowRunning(zoneId):
            return False
        show = self.shows[zoneId] = DistributedFireworkShowAI(self.air, self)
        show.generateWithRequired(zoneId)
        show.d_startShow(eventId, 0)
        return True

    def stopShow(self, zoneId):
        show = self.shows.pop(zoneId, None)
        if show:
            show.requestDelete()
        return bool(show)
