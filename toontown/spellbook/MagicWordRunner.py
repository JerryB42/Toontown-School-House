"""Reads and runs Magic Words, for both the in-game chat and the admin panel."""
import traceback

from direct.directnotify import DirectNotifyGlobal

from otp.ai.AdminLink import AdminError

from toontown.spellbook.MagicWordConfig import *
from toontown.spellbook.MagicWordIndex import getMagicWord, magicWordIndex

notify = DirectNotifyGlobal.directNotify.newCategory('MagicWordRunner')

NO = ('0', 'no', 'false', 'off')


class WordError(Exception):
    """Something is wrong with what was typed. response is a key of MAGIC_WORD_RESPONSES."""

    def __init__(self, response, detail=''):
        Exception.__init__(self, MAGIC_WORD_RESPONSES[response].format(detail))
        self.response = response
        self.detail = detail


def readWord(text):
    """Splits "hp 100" into the word's entry in the index and its arguments, ready to use."""
    name, typed = (text.split(None, 1) + ['', ''])[:2]
    info = magicWordIndex.get(name.lower())
    if not info:
        raise WordError('BadWord')
    return info, readArguments(info['args'], typed)


def count(number):
    return '%d argument%s' % (number, '' if number == 1 else 's')


def readArguments(wanted, typed):
    needed = sum(1 for argument in wanted if argument[ARGUMENT_REQUIRED])
    # The last argument gets everything that is left, so it can have spaces in it.
    given = typed.split(None, len(wanted) - 1) if wanted else typed.split()
    if len(given) < needed:
        raise WordError('NotEnoughArgs', count(needed))
    if len(given) > len(wanted):
        raise WordError('TooManyArgs', count(len(wanted)))
    values = []
    for place, argument in enumerate(wanted):
        if place >= len(given):
            values.append(argument[ARGUMENT_DEFAULT])
            continue
        text = given[place].strip()
        try:
            values.append(text.lower() not in NO if argument[ARGUMENT_TYPE] is bool else argument[ARGUMENT_TYPE](text))
        except ValueError:
            raise WordError('BadArgs')
    return values


def runWord(air, info, values, invokerId, targetIds):
    """Runs a word on the server. Returns what it says, or None. Raises AdminError if it does not work."""
    try:
        return getMagicWord(info['classname'])(air, None, invokerId, targetIds, values).executeWord()
    except AdminError:
        raise
    except Exception:
        notify.warning('The Magic Word %s failed:' % info['classname'])
        traceback.print_exc()
        raise AdminError('%s did not work. The server log has the details.' % info['classname'])