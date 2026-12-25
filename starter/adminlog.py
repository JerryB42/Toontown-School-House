"""Writes every admin action, from the panel or from in-game commands, to logs/admin.log."""
import threading
import time
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / 'logs' / 'admin.log'
_lock = threading.Lock()


def _oneLine(text):
    return ' '.join(str(text).split())


def write(who, action, target='', result=''):
    parts = [time.strftime('%Y-%m-%d %H:%M:%S'), who, action, target, result]
    line = ' | '.join(_oneLine(part) for part in parts)
    try:
        with _lock:
            PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(PATH, 'a', encoding='utf-8') as log:
                log.write(line + '\n')
    except OSError as error:
        print('Could not write to %s: %s' % (PATH, error))
