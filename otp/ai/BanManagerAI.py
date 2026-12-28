from direct.directnotify import DirectNotifyGlobal

class BanManagerAI:
    """Writes possible cheating to the event log. Nobody is banned by this: that is for the admins to decide."""
    notify = DirectNotifyGlobal.directNotify.newCategory('BanManagerAI')

    def ban(self, avatarId, dislid, comment):
        self.notify.warning('avId=%s dislId=%s: %s' % (avatarId, dislid, comment))
        simbase.air.writeServerEvent('ban_request', avatarId, '%s|%s' % (dislid, comment))
