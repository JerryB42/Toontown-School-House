"""The clock that the plans of bot Toons go by."""


def now():
    return globalClock.getFrameTime()


def wait(seconds):
    end = now() + seconds
    while now() < end:
        yield
