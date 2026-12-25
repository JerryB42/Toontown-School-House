from pickle import dumps

from direct.distributed.AstronNetMessenger import AstronNetMessenger
from direct.distributed.PyDatagram import PyDatagram


class ToontownNetMessenger(AstronNetMessenger):
    """
    The engine's AstronNetMessenger packs its arguments with str(dumps(...)),
    which Python 3 turns into text that the receiver cannot unpickle. This
    packs the raw bytes instead.
    """

    def __init__(self, air, baseChannel=20000, baseMsgType=20000):
        AstronNetMessenger.__init__(self, air, baseChannel, baseMsgType)
        self._codes = {}

    def register(self, code, message):
        AstronNetMessenger.register(self, code, message)
        self._codes[message] = code

    def prepare(self, message, sentArgs=[]):
        if message not in self._codes:
            self.notify.error('Tried to send unregistered message %s!' % message)
            return

        code = self._codes[message]
        datagram = PyDatagram()
        datagram.addServerHeader(self.baseChannel + code, self.air.ourChannel, self.baseMsgType + code)
        datagram.addBlob(dumps(sentArgs))
        return datagram
