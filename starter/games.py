"""The accounts saved on this PC, and the game windows opened for them."""
import ctypes
import json
import os
import re
import subprocess
import time
from pathlib import Path

from .servers import PYTHON, ROOT, ServerError, openProgram

ACCOUNTS_FILE = 'launcher-accounts.json'
GAME_LOG_DIR = Path('logs', 'games')
ACCOUNT_NAME = re.compile(r'[a-z0-9_-]{1,20}')

kernel = ctypes.WinDLL('kernel32', use_last_error=True)
kernel.CreateEventW.restype = kernel.OpenEventW.restype = ctypes.c_void_p
kernel.CreateEventW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_wchar_p]
kernel.OpenEventW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
kernel.CloseHandle.argtypes = [ctypes.c_void_p]


class Signal:
    """A name that every program on this PC can see for as long as some program holds it."""

    def __init__(self, name):
        self.handle = kernel.CreateEventW(None, True, True, 'Local\\' + name)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        self.isNew = ctypes.get_last_error() != 183

    def close(self):
        if self.handle:
            kernel.CloseHandle(self.handle)
            self.handle = None

    @staticmethod
    def exists(name):
        handle = kernel.OpenEventW(0x100000, False, 'Local\\' + name)
        if handle:
            kernel.CloseHandle(handle)
        return bool(handle)


class Games:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.started = {}

    # ---- saved accounts

    def accounts(self):
        """The saved accounts as name -> time last played (0 for never), newest first."""
        try:
            saved = json.loads((self.root / ACCOUNTS_FILE).read_text('utf-8'))
            saved = {str(name): float(played) for name, played in saved.items()}
        except (OSError, ValueError, TypeError, AttributeError):
            return {}
        return dict(sorted(saved.items(), key=lambda entry: (-entry[1], entry[0])))

    def add(self, name):
        name = name.strip().lower()
        if not ACCOUNT_NAME.fullmatch(name):
            raise ServerError('Use 1 to 20 letters, numbers, dashes or underscores.')
        saved = self.accounts()
        if name in saved:
            raise ServerError('"%s" is already in the list.' % name)
        self._save(dict(saved, **{name: 0}))
        return name

    def remove(self, name):
        saved = self.accounts()
        saved.pop(name, None)
        self._save(saved)

    def _save(self, accounts):
        target = self.root / ACCOUNTS_FILE
        unfinished = target.with_suffix('.partial')
        unfinished.write_text(json.dumps(accounts, indent=4), 'utf-8')
        unfinished.replace(target)

    # ---- games

    def isPlaying(self, name):
        return Signal.exists('ToontownGame-' + name)

    def start(self, name):
        if self.isPlaying(name):
            raise ServerError('"%s" is already playing.' % name)
        environment = dict(os.environ, TTOFF_LOGIN_TOKEN=name, TTOFF_GAME_SERVER='127.0.0.1',
                           PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
        # Only the game keeps this handle, so the name disappears when the game closes.
        signal = Signal('ToontownGame-' + name)
        try:
            os.set_handle_inheritable(signal.handle, True)
            self.started[name] = openProgram(
                [str(self.root / PYTHON), '-m', 'toontown.launcher.TTOffQuickStartLauncher'],
                self.root, self.root / GAME_LOG_DIR / (name + '.log'), environment,
                startupinfo=subprocess.STARTUPINFO(lpAttributeList={'handle_list': [signal.handle]}))
        finally:
            signal.close()
        self._save(dict(self.accounts(), **{name: time.time()}))

    def closedBadly(self):
        """Names of games this program opened that ended with an error since the last call."""
        ended = {name: game.returncode for name, game in self.started.items() if game.poll() is not None}
        for name in ended:
            del self.started[name]
        return sorted(name for name, code in ended.items() if code)
