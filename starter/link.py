"""The panel's side of the link to the servers. See otp/ai/AdminLink.py for the other side."""
import hmac
import itertools
import json
import queue
import secrets
import socket
import threading
import time

ANSWER_SECONDS = 10
LABELS = {'uberdog': 'UberDOG', 'district': 'Toon Valley'}


class PanelLink:
    def __init__(self):
        self.key = secrets.token_hex(16)
        self.listener = socket.create_server(('127.0.0.1', 0))
        self.connections = {}
        self.waiting = {}
        self.answers = queue.Queue()
        self.lock = threading.Lock()
        self.numbers = itertools.count(1)
        threading.Thread(target=self._accept, name='panel link', daemon=True).start()

    def environment(self):
        """What a server needs to find this panel."""
        return {'TOONTOWN_PANEL_PORT': str(self.listener.getsockname()[1]), 'TOONTOWN_PANEL_KEY': self.key}

    def isConnected(self, server):
        return server in self.connections

    def request(self, server, action, callback, **args):
        """Ask a server to do something. deliver() later calls callback(result, error)."""
        with self.lock:
            connection = self.connections.get(server)
            number = next(self.numbers)
            if connection is not None:
                self.waiting[number] = (callback, server, connection, time.monotonic() + ANSWER_SECONDS)
        if connection is None:
            self.answers.put((callback, None, '%s is not running.' % LABELS[server]))
            return
        try:
            connection.sendall(json.dumps({'id': number, 'action': action, 'args': args}).encode('utf-8') + b'\n')
        except OSError:
            self._drop(server, connection)

    def deliver(self):
        """Run the callbacks for the answers that have arrived. Call this from the window's own thread."""
        now = time.monotonic()
        with self.lock:
            late = [number for number, entry in self.waiting.items() if now > entry[3]]
            for number in late:
                callback, server = self.waiting.pop(number)[:2]
                self.answers.put((callback, None, '%s did not answer.' % LABELS[server]))
        for _ in range(self.answers.qsize()):
            callback, result, error = self.answers.get()
            callback(result, error)

    # ---- the listening threads

    def _accept(self):
        while True:
            connection, _ = self.listener.accept()
            threading.Thread(target=self._read, args=(connection,), daemon=True).start()

    def _read(self, connection):
        server = None
        try:
            connection.settimeout(5)
            with connection.makefile('rb') as lines:
                hello = json.loads(lines.readline(4096))
                if not hmac.compare_digest(str(hello.get('key')).encode(), self.key.encode()) \
                        or hello.get('hello') not in LABELS:
                    return
                connection.settimeout(None)
                server = hello['hello']
                with self.lock:
                    self.connections[server] = connection
                for line in lines:
                    self._answered(json.loads(line))
        except (OSError, ValueError, AttributeError):
            pass
        finally:
            self._drop(server, connection)

    def _answered(self, answer):
        with self.lock:
            entry = self.waiting.pop(answer['id'], None)
        if entry:
            self.answers.put((entry[0], answer.get('result'), answer.get('error')))

    def _drop(self, server, connection):
        connection.close()
        with self.lock:
            if self.connections.get(server) is connection:
                del self.connections[server]
            for number in [n for n, entry in self.waiting.items() if entry[2] is connection]:
                self.answers.put((self.waiting.pop(number)[0], None, '%s stopped.' % LABELS[server]))
