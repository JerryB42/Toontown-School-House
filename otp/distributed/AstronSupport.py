"""
AstronSupport makes OpenToontown's build of Panda3D talk to an Astron server.

That build ships the Toontown modules this source needs (panda3d.toontown),
but its networking uses the message numbers and field orders of the original OTP
server. This module switches them to Astron's, as in official Panda3D.

It must run before anything imports direct.distributed, so the otp and
toontown packages both import it from their __init__ files.
"""
import ctypes
import struct

from panda3d.core import Datagram
from panda3d.direct import DCClass, DCField, DCPacker

from direct.showbase.PythonUtil import invertDictLossless
from direct.distributed import MsgTypes

ASTRON_MSG_TYPES = {
    'CLIENT_HELLO': 1,
    'CLIENT_HELLO_RESP': 2,
    'CLIENT_DISCONNECT': 3,
    'CLIENT_EJECT': 4,
    'CLIENT_HEARTBEAT': 5,
    'CLIENT_OBJECT_SET_FIELD': 120,
    'CLIENT_OBJECT_SET_FIELDS': 121,
    'CLIENT_OBJECT_LEAVING': 132,
    'CLIENT_OBJECT_LOCATION': 140,
    'CLIENT_ENTER_OBJECT_REQUIRED': 142,
    'CLIENT_ENTER_OBJECT_REQUIRED_OTHER': 143,
    'CLIENT_OBJECT_LEAVING_OWNER': 161,
    'CLIENT_ENTER_OBJECT_REQUIRED_OWNER': 172,
    'CLIENT_ENTER_OBJECT_REQUIRED_OTHER_OWNER': 173,
    'CLIENT_ADD_INTEREST': 200,
    'CLIENT_ADD_INTEREST_MULTIPLE': 201,
    'CLIENT_REMOVE_INTEREST': 203,
    'CLIENT_DONE_INTEREST_RESP': 204,

    'CONTROL_CHANNEL': 1,
    'CONTROL_ADD_CHANNEL': 9000,
    'CONTROL_REMOVE_CHANNEL': 9001,
    'CONTROL_ADD_RANGE': 9002,
    'CONTROL_REMOVE_RANGE': 9003,
    'CONTROL_ADD_POST_REMOVE': 9010,
    'CONTROL_CLEAR_POST_REMOVES': 9011,
    'CONTROL_SET_CON_NAME': 9012,
    'CONTROL_SET_CON_URL': 9013,
    'CONTROL_LOG_MESSAGE': 9014,

    'STATESERVER_CREATE_OBJECT_WITH_REQUIRED': 2000,
    'STATESERVER_CREATE_OBJECT_WITH_REQUIRED_OTHER': 2001,
    'STATESERVER_DELETE_AI_OBJECTS': 2009,
    'STATESERVER_OBJECT_GET_FIELD': 2010,
    'STATESERVER_OBJECT_GET_FIELD_RESP': 2011,
    'STATESERVER_OBJECT_GET_FIELDS': 2012,
    'STATESERVER_OBJECT_GET_FIELDS_RESP': 2013,
    'STATESERVER_OBJECT_GET_ALL': 2014,
    'STATESERVER_OBJECT_GET_ALL_RESP': 2015,
    'STATESERVER_OBJECT_SET_FIELD': 2020,
    'STATESERVER_OBJECT_SET_FIELDS': 2021,
    'STATESERVER_OBJECT_DELETE_FIELD_RAM': 2030,
    'STATESERVER_OBJECT_DELETE_FIELDS_RAM': 2031,
    'STATESERVER_OBJECT_DELETE_RAM': 2032,
    'STATESERVER_OBJECT_SET_LOCATION': 2040,
    'STATESERVER_OBJECT_CHANGING_LOCATION': 2041,
    'STATESERVER_OBJECT_ENTER_LOCATION_WITH_REQUIRED': 2042,
    'STATESERVER_OBJECT_ENTER_LOCATION_WITH_REQUIRED_OTHER': 2043,
    'STATESERVER_OBJECT_GET_LOCATION': 2044,
    'STATESERVER_OBJECT_GET_LOCATION_RESP': 2045,
    'STATESERVER_OBJECT_SET_AI': 2050,
    'STATESERVER_OBJECT_CHANGING_AI': 2051,
    'STATESERVER_OBJECT_ENTER_AI_WITH_REQUIRED': 2052,
    'STATESERVER_OBJECT_ENTER_AI_WITH_REQUIRED_OTHER': 2053,
    'STATESERVER_OBJECT_GET_AI': 2054,
    'STATESERVER_OBJECT_GET_AI_RESP': 2055,
    'STATESERVER_OBJECT_SET_OWNER': 2060,
    'STATESERVER_OBJECT_CHANGING_OWNER': 2061,
    'STATESERVER_OBJECT_ENTER_OWNER_WITH_REQUIRED': 2062,
    'STATESERVER_OBJECT_ENTER_OWNER_WITH_REQUIRED_OTHER': 2063,
    'STATESERVER_OBJECT_GET_OWNER': 2064,
    'STATESERVER_OBJECT_GET_OWNER_RESP': 2065,
    'STATESERVER_OBJECT_GET_ZONE_OBJECTS': 2100,
    'STATESERVER_OBJECT_GET_ZONES_OBJECTS': 2102,
    'STATESERVER_OBJECT_GET_CHILDREN': 2104,
    'STATESERVER_OBJECT_GET_ZONE_COUNT': 2110,
    'STATESERVER_OBJECT_GET_ZONE_COUNT_RESP': 2111,
    'STATESERVER_OBJECT_GET_ZONES_COUNT': 2112,
    'STATESERVER_OBJECT_GET_ZONES_COUNT_RESP': 2113,
    'STATESERVER_OBJECT_GET_CHILD_COUNT': 2114,
    'STATESERVER_OBJECT_GET_CHILD_COUNT_RESP': 2115,
    'STATESERVER_OBJECT_DELETE_ZONE': 2120,
    'STATESERVER_OBJECT_DELETE_ZONES': 2122,
    'STATESERVER_OBJECT_DELETE_CHILDREN': 2124,

    'DBSS_OBJECT_ACTIVATE_WITH_DEFAULTS': 2200,
    'DBSS_OBJECT_ACTIVATE_WITH_DEFAULTS_OTHER': 2201,
    'DBSS_OBJECT_GET_ACTIVATED': 2207,
    'DBSS_OBJECT_GET_ACTIVATED_RESP': 2208,
    'DBSS_OBJECT_DELETE_FIELD_DISK': 2230,
    'DBSS_OBJECT_DELETE_FIELDS_DISK': 2231,
    'DBSS_OBJECT_DELETE_DISK': 2232,

    'DBSERVER_CREATE_OBJECT': 3000,
    'DBSERVER_CREATE_OBJECT_RESP': 3001,
    'DBSERVER_OBJECT_GET_FIELD': 3010,
    'DBSERVER_OBJECT_GET_FIELD_RESP': 3011,
    'DBSERVER_OBJECT_GET_FIELDS': 3012,
    'DBSERVER_OBJECT_GET_FIELDS_RESP': 3013,
    'DBSERVER_OBJECT_GET_ALL': 3014,
    'DBSERVER_OBJECT_GET_ALL_RESP': 3015,
    'DBSERVER_OBJECT_SET_FIELD': 3020,
    'DBSERVER_OBJECT_SET_FIELDS': 3021,
    'DBSERVER_OBJECT_SET_FIELD_IF_EQUALS': 3022,
    'DBSERVER_OBJECT_SET_FIELD_IF_EQUALS_RESP': 3023,
    'DBSERVER_OBJECT_SET_FIELDS_IF_EQUALS': 3024,
    'DBSERVER_OBJECT_SET_FIELDS_IF_EQUALS_RESP': 3025,
    'DBSERVER_OBJECT_SET_FIELD_IF_EMPTY': 3026,
    'DBSERVER_OBJECT_SET_FIELD_IF_EMPTY_RESP': 3027,
    'DBSERVER_OBJECT_DELETE_FIELD': 3030,
    'DBSERVER_OBJECT_DELETE_FIELDS': 3031,
    'DBSERVER_OBJECT_DELETE': 3032,

    'CLIENTAGENT_SET_STATE': 1000,
    'CLIENTAGENT_SET_CLIENT_ID': 1001,
    'CLIENTAGENT_SEND_DATAGRAM': 1002,
    'CLIENTAGENT_EJECT': 1004,
    'CLIENTAGENT_DROP': 1005,
    'CLIENTAGENT_GET_NETWORK_ADDRESS': 1006,
    'CLIENTAGENT_GET_NETWORK_ADDRESS_RESP': 1007,
    'CLIENTAGENT_DECLARE_OBJECT': 1010,
    'CLIENTAGENT_UNDECLARE_OBJECT': 1011,
    'CLIENTAGENT_ADD_SESSION_OBJECT': 1012,
    'CLIENTAGENT_REMOVE_SESSION_OBJECT': 1013,
    'CLIENTAGENT_SET_FIELDS_SENDABLE': 1014,
    'CLIENTAGENT_OPEN_CHANNEL': 1100,
    'CLIENTAGENT_CLOSE_CHANNEL': 1101,
    'CLIENTAGENT_ADD_POST_REMOVE': 1110,
    'CLIENTAGENT_CLEAR_POST_REMOVES': 1111,
    'CLIENTAGENT_ADD_INTEREST': 1200,
    'CLIENTAGENT_ADD_INTEREST_MULTIPLE': 1201,
    'CLIENTAGENT_REMOVE_INTEREST': 1203,
}

# What the engine's compiled code writes, and what Astron expects instead.
OTP_CLIENT_UPDATE = 24
OTP_AI_UPDATE = 2004
OTP_GENERATE = 2001
OTP_GENERATE_OTHER = 2003
AI_HEADER = '<BQQ'
AI_TYPE_OFFSET = struct.calcsize(AI_HEADER)
GENERATE_OFFSET = AI_TYPE_OFFSET + 2


def installMsgTypes():
    for name in MsgTypes.MsgName2Id:
        if hasattr(MsgTypes, name):
            delattr(MsgTypes, name)

    for name, value in ASTRON_MSG_TYPES.items():
        setattr(MsgTypes, name, value)

    MsgTypes.MsgName2Id = dict(ASTRON_MSG_TYPES)
    MsgTypes.MsgId2Names = invertDictLossless(MsgTypes.MsgName2Id)

    # The engine's ClientRepositoryBase looks for the generate message under
    # its OTP name.
    MsgTypes.CLIENT_CREATE_OBJECT_REQUIRED_OTHER = MsgTypes.CLIENT_ENTER_OBJECT_REQUIRED_OTHER


def replaceMsgType(datagram, offset, conversions):
    data = datagram.getMessage()
    if not data:
        return datagram
    msgType, = struct.unpack_from('<H', data, offset)
    if msgType not in conversions:
        raise ValueError('Unexpected message type from the engine: %d' % msgType)
    return Datagram(data[:offset] + struct.pack('<H', conversions[msgType]) + data[offset + 2:])


def replaceMethod(cls, name, makeWrapper):
    """
    Replaces a method of a compiled engine class. Python caches lookups on
    these classes, so it has to be told that the class changed.
    """
    wrapper = makeWrapper(cls.DtoolClassDict[name])
    wrapper.__name__ = name
    cls.DtoolClassDict[name] = wrapper
    ctypes.pythonapi.PyType_Modified(ctypes.py_object(cls))
    if getattr(cls, name) is not wrapper:
        raise RuntimeError('Could not replace %s.%s with its Astron version' % (cls.__name__, name))


def installFormatters():
    clientTypes = {OTP_CLIENT_UPDATE: MsgTypes.CLIENT_OBJECT_SET_FIELD}
    aiTypes = {OTP_AI_UPDATE: MsgTypes.STATESERVER_OBJECT_SET_FIELD}
    generateTypes = {OTP_GENERATE: MsgTypes.STATESERVER_CREATE_OBJECT_WITH_REQUIRED,
                     OTP_GENERATE_OTHER: MsgTypes.STATESERVER_CREATE_OBJECT_WITH_REQUIRED_OTHER}

    def wrapUpdate(cls, name, offset, conversions):
        def makeWrapper(original):
            def wrapper(self, *args):
                return replaceMsgType(original(self, *args), offset, conversions)
            return wrapper

        replaceMethod(cls, name, makeWrapper)

    for cls in (DCClass, DCField):
        wrapUpdate(cls, 'clientFormatUpdate', 0, clientTypes)
        wrapUpdate(cls, 'aiFormatUpdate', AI_TYPE_OFFSET, aiTypes)

    def makeGenerate(original):
        def aiFormatGenerate(self, distObj, doId, parentId, zoneId, *args):
            datagram = replaceMsgType(original(self, distObj, doId, parentId, zoneId, *args),
                                      AI_TYPE_OFFSET, generateTypes)
            data = datagram.getMessage()
            if not data:
                return datagram
            # OTP order: parent, zone, class, doId, with the parent left out
            # when it is 0. Astron order: doId, parent, zone, class.
            otpStart = struct.pack('<IHI', zoneId, self.getNumber(), doId)
            if parentId:
                otpStart = struct.pack('<I', parentId) + otpStart
            if not data.startswith(otpStart, GENERATE_OFFSET):
                raise ValueError('Unexpected generate format from the engine for %s' % self.getName())
            astronStart = struct.pack('<IIIH', doId, parentId, zoneId, self.getNumber())
            return Datagram(data[:GENERATE_OFFSET] + astronStart + data[GENERATE_OFFSET + len(otpStart):])
        return aiFormatGenerate

    replaceMethod(DCClass, 'aiFormatGenerate', makeGenerate)


def installReceivers():
    """
    The engine's reader for the player's own object expects every required
    field. Astron only sends the ones the owner is allowed to see.
    """
    def makeReceiver(original):
        def receiveUpdateBroadcastRequiredOwner(self, distObj, di):
            packer = DCPacker()
            packer.setUnpackData(di.getRemainingBytes())
            for i in range(self.getNumInheritedFields()):
                field = self.getInheritedField(i)
                if field.asMolecularField() or not field.isRequired():
                    continue
                if not (field.isBroadcast() or field.isClrecv() or field.isOwnrecv()):
                    continue
                packer.beginUnpack(field)
                field.receiveUpdate(packer, distObj)
                if not packer.endUnpack():
                    raise ValueError('Could not read %s.%s from the server' % (self.getName(), field.getName()))
            di.skipBytes(packer.getNumUnpackedBytes())
        return receiveUpdateBroadcastRequiredOwner

    replaceMethod(DCClass, 'receiveUpdateBroadcastRequiredOwner', makeReceiver)


def installPyDatagram():
    from direct.distributed.PyDatagram import PyDatagram

    def addServerControlHeader(self, code):
        self.addInt8(1)
        self.addChannel(MsgTypes.CONTROL_CHANNEL)
        self.addUint16(code)

    PyDatagram.addServerControlHeader = addServerControlHeader


def installInterest():
    from direct.distributed.DoInterestManager import DoInterestManager
    from direct.distributed.PyDatagram import PyDatagram
    from direct.distributed.PyDatagramIterator import PyDatagramIterator

    def _sendAddInterest(self, handle, contextId, parentId, zoneIdList, description, action=None):
        if parentId == 0:
            DoInterestManager.notify.error('trying to set interest to invalid parent: %s' % parentId)
        if __debug__:
            if isinstance(zoneIdList, list):
                zoneIdList.sort()
            self._addDebugInterestHistory(action or 'add', description, handle, contextId, parentId, zoneIdList)
        datagram = PyDatagram()
        if isinstance(zoneIdList, list):
            zones = sorted(set(zoneIdList))
            datagram.addUint16(MsgTypes.CLIENT_ADD_INTEREST_MULTIPLE)
            datagram.addUint32(contextId)
            datagram.addUint16(handle)
            datagram.addUint32(parentId)
            datagram.addUint16(len(zones))
            for zone in zones:
                datagram.addUint32(zone)
        else:
            datagram.addUint16(MsgTypes.CLIENT_ADD_INTEREST)
            datagram.addUint32(contextId)
            datagram.addUint16(handle)
            datagram.addUint32(parentId)
            datagram.addUint32(zoneIdList)
        self.send(datagram)

    def _sendRemoveInterest(self, handle, contextId):
        assert handle in DoInterestManager._interests
        datagram = PyDatagram()
        datagram.addUint16(MsgTypes.CLIENT_REMOVE_INTEREST)
        datagram.addUint32(contextId)
        datagram.addUint16(handle)
        self.send(datagram)
        if __debug__:
            state = DoInterestManager._interests[handle]
            self._addDebugInterestHistory('remove', state.desc, handle, contextId, state.parentId, state.zoneIdList)

    originalDone = DoInterestManager.handleInterestDoneMessage

    def handleInterestDoneMessage(self, di):
        # Astron sends the context before the handle; the engine reads the handle first.
        contextId = di.getUint32()
        handle = di.getUint16()
        datagram = PyDatagram()
        datagram.addUint16(handle)
        datagram.addUint32(contextId)
        originalDone(self, PyDatagramIterator(datagram))

    DoInterestManager._sendAddInterest = _sendAddInterest
    DoInterestManager._sendRemoveInterest = _sendRemoveInterest
    DoInterestManager.handleInterestDoneMessage = handleInterestDoneMessage


def installServerObjects():
    from direct.distributed.DistributedObjectAI import DistributedObjectAI
    from direct.distributed.DistributedObjectUD import DistributedObjectUD

    def GetPuppetConnectionChannel(self, doId):
        return doId + (1001 << 32)

    def GetAccountConnectionChannel(self, doId):
        return doId + (1003 << 32)

    def setAI(self, aiChannel):
        self.air.setAI(self.doId, aiChannel)

    for cls in (DistributedObjectAI, DistributedObjectUD):
        cls.GetPuppetConnectionChannel = GetPuppetConnectionChannel
        cls.GetAccountConnectionChannel = GetAccountConnectionChannel
    DistributedObjectAI.setAI = setAI


class AstronSmoothNode:
    """
    A Python version of the engine's CDistributedSmoothNodeBase. The compiled
    one sends movement straight to the socket in OTP format, so Astron would
    reject it. This one sends the same updates through the object itself.
    """
    EPSILON = 0.01

    def __init__(self):
        self.distObj = None
        self.clockDelta = None
        self.pos = [0.0, 0.0, 0.0]
        self.hpr = [0.0, 0.0, 0.0]
        self.stopSent = False
        self.currL = 0
        self.sentL = 0

    def setRepository(self, repository, isAI, aiId):
        pass

    def setClockDelta(self, clockDelta):
        self.clockDelta = clockDelta

    def initialize(self, nodePath, dclass, doId):
        self.distObj = nodePath
        self.pos = list(nodePath.getPos())
        self.hpr = list(nodePath.getHpr())
        self.stopSent = False

    def setCurrL(self, l):
        self.currL = l

    def printCurrL(self):
        print('printCurrL: sent l: %s, current l: %s' % (self.sentL, self.currL))

    def _send(self, name, *args):
        self.distObj.sendUpdate(name, list(args) + [self.clockDelta.getFrameNetworkTime()])

    def sendEverything(self):
        self.sentL = self.currL
        self._send('setSmPosHprL', self.currL, *(self.pos + self.hpr))

    def _collectChanges(self, pos='xyz', hpr='hpr'):
        changed = set()
        newPos = self.distObj.getPos()
        newHpr = self.distObj.getHpr()
        for i, axis in enumerate('xyz'):
            if axis in pos and abs(self.pos[i] - newPos[i]) >= self.EPSILON:
                self.pos[i] = newPos[i]
                changed.add(axis)
        for i, axis in enumerate('hpr'):
            if axis in hpr and abs(self.hpr[i] - newHpr[i]) >= self.EPSILON:
                self.hpr[i] = newHpr[i]
                changed.add(axis)
        return changed

    def _sendStop(self):
        # Nothing moved: say so once, then stay quiet.
        if not self.stopSent:
            self.stopSent = True
            self._send('setSmStop')

    def broadcastPosHprFull(self):
        changed = self._collectChanges()
        x, y, z = self.pos
        h, p, r = self.hpr
        if self.currL != self.sentL:
            self.stopSent = False
            self.sendEverything()
            return
        if not changed:
            self._sendStop()
            return
        self.stopSent = False
        if changed <= {'h'}:
            self._send('setSmH', h)
        elif changed <= {'x', 'y'}:
            self._send('setSmXY', x, y)
        elif changed <= {'x', 'z'}:
            self._send('setSmXZ', x, z)
        elif changed <= {'x', 'y', 'z'}:
            self._send('setSmPos', x, y, z)
        elif changed <= {'h', 'p', 'r'}:
            self._send('setSmHpr', h, p, r)
        elif changed <= {'x', 'y', 'h'}:
            self._send('setSmXYH', x, y, h)
        elif changed <= {'x', 'y', 'z', 'h'}:
            self._send('setSmXYZH', x, y, z, h)
        else:
            self._send('setSmPosHpr', x, y, z, h, p, r)

    def broadcastPosHprXyh(self):
        changed = self._collectChanges('xy', 'h')
        x, y = self.pos[:2]
        h = self.hpr[0]
        if not changed:
            self._sendStop()
            return
        self.stopSent = False
        if changed <= {'h'}:
            self._send('setSmH', h)
        elif changed <= {'x', 'y'}:
            self._send('setSmXY', x, y)
        else:
            self._send('setSmXYH', x, y, h)

    def broadcastPosHprXy(self):
        if not self._collectChanges('xy', ''):
            self._sendStop()
            return
        self.stopSent = False
        self._send('setSmXY', *self.pos[:2])


def installSmoothNodes():
    from direct.distributed import DistributedSmoothNodeBase
    DistributedSmoothNodeBase.CDistributedSmoothNodeBase = AstronSmoothNode


installed = False


def install():
    global installed
    if installed:
        return
    installed = True
    installMsgTypes()
    installFormatters()
    installReceivers()
    installPyDatagram()
    installInterest()
    installServerObjects()
    installSmoothNodes()


install()
