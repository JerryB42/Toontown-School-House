"""Checks that everything the game needs is installed, and installs what is missing."""
import shutil
import subprocess
import sys
import time

from .servers import PYTHON, ROOT

CHECK = ('import importlib.metadata as m, sys, direct, pytz, pymysql, panda3d.core, panda3d.otp, panda3d.toontown;'
         'sys.exit("+opentoontown" not in m.version("panda3d"))')
GAME_FILES = ('astron/astrond.exe', 'astron/libuv.dll', 'astron/dclass/tto.dc', 'resources/phase_3', 'toontown', 'otp')


def missingGameFiles(root=ROOT):
    return [name for name in GAME_FILES if not (root / name).exists()]


def works(command):
    try:
        return subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=90, creationflags=subprocess.CREATE_NO_WINDOW).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def isInstalled(root=ROOT):
    return works([str(root / PYTHON), '-c', CHECK])


def install(root=ROOT):
    """Create the Python environment if needed, then add the engine to it."""
    folder = root / 'venv'
    python = folder / 'Scripts' / 'python.exe'
    if not works([str(python), '-m', 'pip', '--version']):
        if folder.exists():
            folder.rename(root / time.strftime('venv-broken-%Y%m%d-%H%M%S'))
        print('\n  Creating the Python environment...\n', flush=True)
        subprocess.run([sys._base_executable, '-m', 'venv', str(folder)], check=True)
    print('\n  Downloading and installing the game engine...\n', flush=True)
    subprocess.run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check',
                    '-r', str(root / 'requirements.txt')], check=True)
    if not (root / PYTHON).exists():
        shutil.copy2(python, root / PYTHON)
