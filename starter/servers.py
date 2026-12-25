"""Starts, watches and stops the Toontown servers.

Nothing in here knows about the menu, so other tools can use ServerManager too.
"""
import ctypes
import os
import queue
import re
import socket
import subprocess
import threading
import time
import zipfile
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHON = Path('venv', 'Scripts', 'ppython.exe')
LOG_DIR = Path('logs', 'servers')
GAME_LOG_DIR = Path('logs', 'games')
BACKUP_DIR = 'toon-backups'
SAVE_FOLDERS = (Path('astron', 'databases'), Path('backups'))

STOPPED, STARTING, RUNNING, RESTARTING, FAILED = 'stopped', 'starting', 'running', 'restarting', 'failed'
MAX_CRASHES = 3
CRASH_WINDOW = 300
RETRY_DELAY = 2
PORTS = (7199, 7198)
ACCOUNT_NAME = re.compile(r'[a-z0-9_-]{1,20}')

AIR_ARGS = ['--max-channels', '999999', '--stateserver', '4002',
            '--astron-ip', '127.0.0.1:7199', '--eventlogger-ip', '127.0.0.1:7197']

RESTORE_NOTE = """How to put these toons back

1. Stop the servers.
2. In the main Toontown folder, rename "backups" and the "databases" folder inside
   "astron", so you keep what is there now.
3. Copy the "astron" and "backups" folders from this zip into the main Toontown folder.
"""


class ServerError(Exception):
    """A problem that can be shown to the player as it is."""


class KillOnCloseJob:
    """Makes Windows end the servers if this program disappears without stopping them."""

    def __init__(self):
        class Basic(ctypes.Structure):
            _fields_ = [('processTime', ctypes.c_int64), ('jobTime', ctypes.c_int64), ('flags', ctypes.c_uint32),
                        ('minSet', ctypes.c_size_t), ('maxSet', ctypes.c_size_t), ('processes', ctypes.c_uint32),
                        ('affinity', ctypes.c_size_t), ('priority', ctypes.c_uint32), ('schedule', ctypes.c_uint32)]

        class Extended(ctypes.Structure):
            _fields_ = [('basic', Basic), ('io', ctypes.c_uint64 * 6), ('memory', ctypes.c_size_t * 4)]

        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateJobObjectW.restype = ctypes.c_void_p
        self.kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        self.kernel.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p,
                                                        ctypes.c_uint32]
        self.kernel.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.handle = self.kernel.CreateJobObjectW(None, None)
        limits = Extended()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not self.handle or not self.kernel.SetInformationJobObject(
                self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            raise ctypes.WinError(ctypes.get_last_error())

    def add(self, process):
        if not self.kernel.AssignProcessToJobObject(self.handle, int(process._handle)) and process.poll() is None:
            raise ctypes.WinError(ctypes.get_last_error())


class Server:
    def __init__(self, key, label, command, folder, ready, timeout):
        self.key, self.label, self.command, self.folder = key, label, command, folder
        self.ready, self.timeout = re.compile(ready), timeout
        self.process = None
        self.state = STOPPED
        self.error = ''
        self.since = time.monotonic()
        self.retryAt = 0
        self.crashes = deque()

    def setState(self, state):
        self.state = state
        self.since = time.monotonic()


class ServerManager:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        python = str(self.root / PYTHON)
        self.servers = [
            Server('astron', 'Astron',
                   [str(self.root / 'astron' / 'astrond.exe'), '--loglevel', 'info', 'config/astrond.yml'],
                   self.root / 'astron', r'Event Logger: Opened', 30),
            Server('uberdog', 'UberDOG',
                   [python, '-m', 'toontown.uberdog.UDStart', '--base-channel', '1000000'] + AIR_ARGS,
                   self.root, r'ToontownUberRepository.*Done\.', 120),
            Server('district', 'Toon Valley',
                   [python, '-m', 'toontown.ai.AIStart', '--base-channel', '401000000'] + AIR_ARGS
                   + ['--district-name', 'Toon Valley'],
                   self.root, r'District is now ready', 180),
        ]
        self.games = {}
        self._job = KillOnCloseJob()
        self._commands = queue.Queue()
        self._wanted = False
        self._thread = threading.Thread(target=self._loop, name='servers', daemon=True)
        self._thread.start()

    # ---- what other code calls

    def start(self):
        self._commands.put('start')

    def stop(self):
        self._commands.put('stop')

    def restart(self):
        self._commands.put('restart')

    def quit(self, timeout=15):
        """Stop the servers and wait until they are gone."""
        self._commands.put('quit')
        self._thread.join(timeout)

    def isReady(self):
        return self._commands.empty() and all(server.state == RUNNING for server in self.servers)

    def isStopped(self):
        return self._commands.empty() and all(server.state in (STOPPED, FAILED) for server in self.servers)

    def logPath(self, key):
        return self.root / LOG_DIR / (key + '.log')

    def lastLines(self, key, count):
        try:
            with open(self.logPath(key), 'rb') as log:
                log.seek(0, os.SEEK_END)
                log.seek(max(0, log.tell() - 65536))
                return log.read().decode('utf-8', 'replace').splitlines()[-count:]
        except OSError:
            return []

    def openGames(self):
        return sorted(name for name, process in self.games.items() if process.poll() is None)

    def closedBadly(self):
        """Names of games that ended with an error since the last call."""
        ended = {name: process.returncode for name, process in self.games.items() if process.poll() is not None}
        for name in ended:
            del self.games[name]
        return sorted(name for name, code in ended.items() if code)

    def freeAccountName(self, alsoTaken=()):
        taken = set(self.openGames()) | set(alsoTaken)
        name, number = 'dev', 1
        while name in taken:
            number += 1
            name = 'dev%d' % number
        return name

    def checkAccountName(self, name):
        name = name.strip().lower()
        if not ACCOUNT_NAME.fullmatch(name):
            raise ServerError('Use 1 to 20 letters, numbers, dashes or underscores.')
        if name in self.openGames():
            raise ServerError('"%s" is already playing. Pick another account name.' % name)
        return name

    def startGame(self, account):
        account = self.checkAccountName(account)
        environment = dict(os.environ, TTOFF_LOGIN_TOKEN=account, TTOFF_GAME_SERVER='127.0.0.1')
        self.games[account] = self._popen(
            [str(self.root / PYTHON), '-m', 'toontown.launcher.TTOffQuickStartLauncher'],
            self.root, self.root / GAME_LOG_DIR / (account + '.log'), environment)
        return account

    def backUpToons(self):
        """Zip everything the servers save. Safe while they are running."""
        for _ in range(20):
            before = self._saveFiles()
            if not any(path.suffix == '.yaml' for path in before):
                raise ServerError('There are no toons to back up yet.')
            newest = max(stamp for stamp, _ in before.values())
            if time.time() - newest / 1e9 >= 0.5:
                try:
                    contents = {path: path.read_bytes() for path in before}
                    if self._saveFiles() == before:
                        break
                except OSError:
                    pass
            time.sleep(0.5)
        else:
            raise ServerError('The servers are saving too often right now. Try again in a moment.')
        folder = self.root / BACKUP_DIR
        folder.mkdir(exist_ok=True)
        target = folder / time.strftime('toons-%Y-%m-%d-%H%M%S.zip')
        unfinished = target.with_suffix('.partial')
        with zipfile.ZipFile(unfinished, 'w', zipfile.ZIP_DEFLATED) as archive:
            for path, data in contents.items():
                archive.writestr(path.relative_to(self.root).as_posix(), data)
            archive.writestr('How to restore.txt', RESTORE_NOTE)
        unfinished.replace(target)
        return target

    # ---- the watching thread

    def _loop(self):
        while True:
            try:
                command = self._commands.get(timeout=0.25)
            except queue.Empty:
                command = None
            if command in ('stop', 'restart', 'quit'):
                self._wanted = False
                self._stopAll()
            if command == 'quit':
                return
            if command in ('start', 'restart') and not self._wanted:
                self._wanted = True
                for server in self.servers:
                    server.crashes.clear()
                    server.error = ''
                    server.retryAt = 0
                    server.setState(STOPPED)
            if self._wanted:
                self._keepRunning()

    def _keepRunning(self):
        now = time.monotonic()
        for server in self.servers:
            if server.process is None:
                if now >= server.retryAt:
                    self._launch(server)
                return
            if server.process.poll() is not None:
                self._crashed(server, 'stopped unexpectedly')
                return
            if server.state == STARTING:
                if self._logHas(server):
                    server.error = ''
                    server.setState(RUNNING)
                elif now - server.since > server.timeout:
                    self._crashed(server, 'took too long to start')
                    return
                else:
                    return

    def _launch(self, server):
        if server is self.servers[0] and any(portInUse(port) for port in PORTS):
            self._giveUp(server, 'Another Toontown server is already running on this PC.\n'
                                 '  Close its windows first, then start the servers again.')
            return
        log = self.logPath(server.key)
        try:
            if log.exists():
                log.replace(log.with_name(server.key + '.previous.log'))
            server.process = self._popen(server.command, server.folder, log,
                                         dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8'))
            self._job.add(server.process)
        except OSError as error:
            self._giveUp(server, '%s could not start: %s' % (server.label, error))
            return
        server.setState(STARTING)

    def _crashed(self, server, reason):
        self._kill(server)
        if server is self.servers[0]:
            # The other two cannot carry on without it.
            for other in reversed(self.servers[1:]):
                self._kill(other)
                other.setState(STOPPED)
        now = time.monotonic()
        server.crashes.append(now)
        while now - server.crashes[0] > CRASH_WINDOW:
            server.crashes.popleft()
        detail = self._errorLine(server)
        message = '%s %s.' % (server.label, reason) + ('\n  ' + detail if detail else '')
        if len(server.crashes) >= MAX_CRASHES:
            self._giveUp(server, '%s\n  It failed %d times in 5 minutes, so I stopped trying. See logs\\servers\\%s.log'
                         % (message, len(server.crashes), server.key))
            return
        server.error = message
        server.retryAt = now + RETRY_DELAY
        server.setState(RESTARTING)

    def _giveUp(self, server, message):
        self._wanted = False
        self._stopAll()
        server.error = message
        server.setState(FAILED)

    def _stopAll(self):
        for server in reversed(self.servers):
            if server is self.servers[0] and server.process is not None and server.process.poll() is None:
                # Astron holds the saved toons, so let it finish what the others just sent.
                time.sleep(1)
            self._kill(server)
            server.error = ''
            server.setState(STOPPED)

    def _kill(self, server):
        if server.process is not None:
            if server.process.poll() is None:
                server.process.kill()
                server.process.wait(5)
            server.process = None

    def _popen(self, command, folder, log, environment):
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, 'wb') as output:
            return subprocess.Popen(command, cwd=folder, env=environment, stdin=subprocess.DEVNULL, stdout=output,
                                    stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)

    def _logHas(self, server):
        try:
            return bool(server.ready.search(self.logPath(server.key).read_text('utf-8', 'replace')))
        except OSError:
            return False

    def _errorLine(self, server):
        for line in reversed(self.lastLines(server.key, 60)):
            if re.match(r'[\w.]*(Error|Exception)\b', line) or re.search(r'\b(ERROR|FATAL)\b', line):
                return line.strip()[:200]
        return ''

    def _saveFiles(self):
        found = {}
        for folder in SAVE_FOLDERS:
            for path in (self.root / folder).rglob('*'):
                if path.name != '.gitignore' and path.is_file():
                    info = path.stat()
                    found[path] = (info.st_mtime_ns, info.st_size)
        return found


def portInUse(port):
    with socket.socket() as probe:
        probe.settimeout(0.3)
        return probe.connect_ex(('127.0.0.1', port)) == 0
