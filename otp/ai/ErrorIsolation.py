"""
Keeps one failing task or network message from taking down a whole server.

By default an exception in any task ends the process, which disconnects every
player. Once enable() has been called, the error is logged in full and only
the piece of work that failed is dropped. Errors before that point, during
startup, still stop the server.
"""
import functools
import inspect
import sys
import traceback

from direct.directnotify import DirectNotifyGlobal
from direct.task.Task import Task, TaskManager

notify = DirectNotifyGlobal.directNotify.newCategory('ErrorIsolation')

# A repeating task that fails this many times in a row is stopped.
MAX_CONSECUTIVE_FAILURES = 20

_enabled = False
_errorCount = 0


def enable():
    global _enabled
    _enabled = True


def isEnabled():
    return _enabled


def getErrorCount():
    return _errorCount


def report(what):
    global _errorCount
    _errorCount += 1
    notify.warning('%s failed; the server is still running. Error #%d:' % (what, _errorCount))
    traceback.print_exc()
    sys.stderr.flush()
    try:
        air = simbase.air
        air.writeServerEvent('server-exception', air.getAvatarIdFromSender(), '%s: %r' % (what, sys.exc_info()[1]))
    except Exception:
        notify.warning('Could not write the error to the event log.')


def _isolate(func):
    lastResult = Task.done
    failures = 0

    @functools.wraps(func)
    def run(*args, **kwargs):
        nonlocal lastResult, failures
        try:
            lastResult = func(*args, **kwargs)
            failures = 0
            return lastResult
        except Exception:
            if not _enabled:
                raise
            failures += 1
            report('Task %s' % getattr(func, '__qualname__', func))
            if failures >= MAX_CONSECUTIVE_FAILURES:
                notify.warning('Stopping a task that failed %d times in a row.' % failures)
                return Task.done
            # A repeating task carries on; a one-off task is finished.
            return lastResult

    return run


def _install():
    original = TaskManager._TaskManager__setupTask

    def setupTask(self, funcOrTask, *args, **kwargs):
        if (inspect.isfunction(funcOrTask) or inspect.ismethod(funcOrTask)) and not inspect.iscoroutinefunction(funcOrTask):
            funcOrTask = _isolate(funcOrTask)
        return original(self, funcOrTask, *args, **kwargs)

    TaskManager._TaskManager__setupTask = setupTask


_install()
