"""Runs from "Start Toontown.bat" and "Play Toontown.bat": checks the install, then opens the right window."""
import subprocess
import sys

from . import installer
from .servers import ROOT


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


def main():
    sys.stdout.reconfigure(errors='replace')
    if not checkSetup():
        return 1
    try:
        from .window import openWindow
    except ImportError as error:
        print('\n  This copy of Python cannot open windows (%s).' % error)
        print('  Install Python 3.14 (64-bit) from https://www.python.org/downloads/, delete the "venv" folder')
        print('  here, and then try again.')
        return 1
    name = 'launcher' if 'play' in sys.argv[1:] else 'panel'
    print('  Opening the %s...' % ('launcher' if name == 'launcher' else 'admin panel'), flush=True)
    window = openWindow(name)
    try:
        failed = window.wait(3)
    except subprocess.TimeoutExpired:
        return 0
    if failed:
        print('\n  The window could not open:\n')
        print((ROOT / 'logs' / (name + '.log')).read_text('utf-8', 'replace')[-2000:])
    return failed


if __name__ == '__main__':
    sys.exit(main())
