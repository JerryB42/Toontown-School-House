"""The window that opens from "Start Toontown.bat"."""
import ctypes
import msvcrt
import os
import subprocess
import sys
import time

from . import installer
from .servers import FAILED, LOG_DIR, RESTARTING, ROOT, RUNNING, STARTING, STOPPED, ServerError, ServerManager

COLORS = {RUNNING: '92', STARTING: '93', RESTARTING: '93', FAILED: '91', STOPPED: '90'}


def paint(text, color):
    return '\x1b[%sm%s\x1b[0m' % (color, text)


def heading(text):
    os.system('cls')
    print('\n  ' + paint(text, '96'))
    print('  ' + '-' * 44)


def readKey():
    key = msvcrt.getwch()
    if key in ('\x00', '\xe0'):
        msvcrt.getwch()
        return ''
    if key == '\x03':
        raise KeyboardInterrupt
    return key.lower()


def waitForKey(text='Press any key to go back.'):
    print('\n  ' + text, flush=True)
    readKey()


def checkSetup():
    missing = installer.missingGameFiles()
    if missing:
        print('\n  These game files are missing, so Toontown cannot start:')
        for name in missing:
            print('    ' + name)
        print('\n  Download the project again to get them back.')
        return False
    print('\n  Checking that everything is installed...', flush=True)
    if installer.isInstalled():
        return True
    print('\n  The game engine is not installed yet, or part of it is missing.')
    print('  Installing it downloads files from pypi.org and')
    print('  opentoontown.littletooncat.com into the "venv" folder here.')
    if input('\n  Install it now? (Y/N) ').strip().lower() not in ('y', 'yes'):
        return False
    try:
        installer.install()
    except (OSError, subprocess.CalledProcessError) as error:
        print('\n  The install did not finish: %s' % error)
        print('  Check your internet connection, then try again.')
        return False
    if installer.isInstalled():
        return True
    print('\n  The install finished, but the engine still does not load.')
    return False


class Menu:
    def __init__(self):
        self.manager = ServerManager()
        self.message = ''
        self.waiting = []
        self.handler = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)(self.consoleClosed)
        ctypes.windll.kernel32.SetConsoleCtrlHandler(self.handler, True)

    def consoleClosed(self, event):
        # 2 and up: the window is closing, or Windows is logging off or shutting down.
        if event >= 2:
            self.manager.quit(4)
            return 1
        return 0

    def run(self):
        self.manager.start()
        shown = None
        while True:
            for name in self.manager.closedBadly():
                self.message = 'The game for "%s" closed with an error. See logs\\games\\%s.log' % (name, name)
            if self.waiting and self.manager.isReady():
                for name in self.waiting:
                    self.openGame(name)
                self.waiting = []
            elif self.waiting and self.manager.isStopped() and self.failed():
                self.waiting = []
            screen = self.screen()
            if screen != shown:
                os.system('cls')
                print(screen, flush=True)
                shown = screen
            if not msvcrt.kbhit():
                time.sleep(0.1)
                continue
            key = readKey()
            if key == '6':
                if self.confirm('Stop everything and close'):
                    return
                shown = None
                continue
            action = {'1': self.play, '2': self.restart, '3': self.startOrStop,
                      '4': self.logs, '5': self.backUp}.get(key)
            if action:
                self.message = ''
                action()
                shown = None

    def failed(self):
        return any(server.state == FAILED for server in self.manager.servers)

    def screen(self):
        lines = ['', '  ' + paint('TOONTOWN', '96'), '  ' + '-' * 44]
        for server in self.manager.servers:
            state = server.state
            if state == STARTING:
                state = 'starting... %ds' % (time.monotonic() - server.since)
            lines.append('  %-14s%s' % (server.label, paint(state, COLORS[server.state])))
        lines.append('')
        for server in self.manager.servers:
            if server.error:
                lines += ['  ' + paint(server.error, '91'), '']
        if self.manager.isReady():
            lines.append('  Ready to play!')
        games = self.manager.openGames()
        if games:
            lines.append('  Playing now: ' + ', '.join(games))
        if self.waiting:
            lines.append('  Opening when the servers are ready: ' + ', '.join(self.waiting))
        if self.message:
            lines.append('  ' + self.message)
        lines += ['', '  1  Play', '  2  Restart servers',
                  '  3  ' + ('Start servers' if self.manager.isStopped() else 'Stop servers'),
                  '  4  View logs', '  5  Back up toons', '  6  Stop everything and close', '',
                  '  Press a number. Closing this window also stops the servers.']
        return '\n'.join(lines)

    def confirm(self, question):
        games = self.manager.openGames()
        if not games:
            return True
        heading(question)
        print('\n  This disconnects: ' + ', '.join(games))
        print('\n  Go ahead? (Y/N) ', end='', flush=True)
        return readKey() == 'y'

    def play(self):
        heading('Play')
        suggestion = self.manager.freeAccountName(self.waiting)
        print('\n  Each account name has its own toons. A new name makes a new account.')
        name = input('\n  Account name (Enter for "%s"): ' % suggestion).strip() or suggestion
        try:
            name = self.manager.checkAccountName(name)
        except ServerError as error:
            self.message = str(error)
            return
        if self.manager.isReady():
            self.openGame(name)
        elif name not in self.waiting:
            self.waiting.append(name)
            if self.manager.isStopped():
                self.manager.start()

    def openGame(self, name):
        try:
            self.message = 'Opened the game for "%s". Its window takes a few seconds.' % self.manager.startGame(name)
        except (ServerError, OSError) as error:
            self.message = str(error)

    def restart(self):
        if self.confirm('Restart servers'):
            self.manager.restart()

    def startOrStop(self):
        if self.manager.isStopped():
            self.manager.start()
        elif self.confirm('Stop servers'):
            self.waiting = []
            self.manager.stop()

    def logs(self):
        while True:
            heading('View logs')
            print()
            for number, server in enumerate(self.manager.servers, 1):
                print('  %d  %s' % (number, server.label))
            print('  4  Open the logs folder\n\n  Any other key goes back.', flush=True)
            key = readKey()
            if key == '4':
                (ROOT / LOG_DIR).mkdir(parents=True, exist_ok=True)
                os.startfile(ROOT / 'logs')
            elif key in ('1', '2', '3'):
                server = self.manager.servers[int(key) - 1]
                heading('Newest lines from ' + server.label)
                print('\n'.join(self.manager.lastLines(server.key, 30)) or '  Nothing here yet.')
                waitForKey()
            else:
                return

    def backUp(self):
        heading('Back up toons')
        print('\n  Saving a copy...', flush=True)
        try:
            self.message = 'Saved %s' % self.manager.backUpToons().relative_to(ROOT)
        except (ServerError, OSError) as error:
            self.message = 'No backup made. %s' % error


def main():
    os.system('')  # Turns on colors in older Windows consoles.
    sys.stdout.reconfigure(errors='replace')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW(None, False, 'ToontownStarter')
    if ctypes.get_last_error() == 183:
        print('\n  The Toontown starter is already open in another window.')
        waitForKey('Press any key to close.')
        return
    heading('TOONTOWN')
    if not checkSetup():
        waitForKey('Press any key to close.')
        return
    menu = Menu()
    try:
        menu.run()
    except KeyboardInterrupt:
        pass
    finally:
        print('\n  Stopping the servers...', flush=True)
        menu.manager.quit()


if __name__ == '__main__':
    main()
