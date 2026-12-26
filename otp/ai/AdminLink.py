"""
Connects a server to the admin panel that started it.

The panel listens on this PC only and passes its port and a random key to the
servers it starts. Each server connects back and answers the panel's requests,
one line of JSON each way. A server started any other way has no port, so it
has no link.
"""
import json
import os
import socket
import traceback

from direct.directnotify import DirectNotifyGlobal
from direct.task.TaskManagerGlobal import taskMgr

PORT = os.environ.pop('TOONTOWN_PANEL_PORT', '')
KEY = os.environ.pop('TOONTOWN_PANEL_KEY', '')

POLL_SECONDS = 0.1
RETRY_SECONDS = 2


class AdminError(Exception):
    """A problem that can be shown to the admin as it is."""


class AdminLink:
    notify = DirectNotifyGlobal.directNotify.newCategory('AdminLink')

    def __init__(self, name, actions):
        """
        actions is a dict of name -> function. Each function is called with a
        reply function and the request's arguments, and calls reply(result) once
        it has the answer, which may be later. A problem found that late is sent
        with reply(AdminError(...)), since there is nobody left to catch it.
        """
        self.name = name
        self.actions = actions
        self.socket = None
        self.received = b''
        self.unsent = b''
        if PORT:
            taskMgr.doMethodLater(POLL_SECONDS, self.poll, 'adminLink')

    def poll(self, task):
        task.delayTime = POLL_SECONDS
        try:
            if self.socket is None:
                self.connect()
            self.receive()
            self.flush()
        except OSError:
            self.close()
            task.delayTime = RETRY_SECONDS
        return task.again

    def connect(self):
        self.socket = socket.create_connection(('127.0.0.1', int(PORT)), timeout=0.5)
        self.socket.setblocking(False)
        self.received = self.unsent = b''
        self.send({'hello': self.name, 'key': KEY})

    def close(self):
        if self.socket is not None:
            self.socket.close()
            self.socket = None

    def send(self, message):
        self.unsent += json.dumps(message).encode('utf-8') + b'\n'

    def flush(self):
        while self.unsent:
            try:
                sent = self.socket.send(self.unsent)
            except BlockingIOError:
                return
            self.unsent = self.unsent[sent:]

    def receive(self):
        while True:
            try:
                data = self.socket.recv(65536)
            except BlockingIOError:
                break
            if not data:
                raise ConnectionResetError('The panel closed the link.')
            self.received += data
        *lines, self.received = self.received.split(b'\n')
        for line in lines:
            self.handle(json.loads(line))

    def handle(self, request):
        connection = self.socket

        def answer(**content):
            if self.socket is connection:
                self.send(dict(content, id=request['id']))

        def reply(result=None):
            if isinstance(result, AdminError):
                answer(error=str(result))
            else:
                answer(result=result)

        try:
            action = self.actions.get(request['action'])
            if action is None:
                raise AdminError('This server does not know how to do that.')
            action(reply, **request['args'])
        except AdminError as error:
            answer(error=str(error))
        except Exception:
            self.notify.warning('The admin request %s failed:' % request['action'])
            traceback.print_exc()
            answer(error='Something went wrong. The server log has the details.')
