"""
The player's own keys.

The game listens for fixed names in a lot of places: 'arrow_up' to walk, 'control' to jump or
fire, 'f8' for the Shticker Book. Those names now stand for what the key does. This class sits
where the engine hands out key presses and turns the key that was really pressed into the name
the game is listening for, so every part of the game follows the player's choice.

A key without a job is passed on as it is, and nothing is translated while the player types.
"""
from panda3d.core import ButtonRegistry, PGItem
from direct.directnotify import DirectNotifyGlobal
from direct.gui.DirectGuiBase import DirectGuiWidget
from direct.showbase.EventManagerGlobal import eventMgr
from direct.showbase.InputStateGlobal import inputState
from direct.showbase.MessengerGlobal import messenger

from toontown.toonbase import TTLocalizer

STEP_LEFT = 'step_left'
STEP_RIGHT = 'step_right'

# Action, the name the game listens for, and its usual keys.
ACTIONS = (
    ('forward', 'arrow_up', ('arrow_up', '')),
    ('back', 'arrow_down', ('arrow_down', '')),
    ('turn-left', 'arrow_left', ('arrow_left', '')),
    ('turn-right', 'arrow_right', ('arrow_right', '')),
    ('step-left', STEP_LEFT, ('', '')),
    ('step-right', STEP_RIGHT, ('', '')),
    ('jump', 'control', ('control', '')),
    ('auto-run', 'auto-run', ('', '')),
    ('sprint', 'sprint', ('shift', '')),
    ('camera-view', 'tab', ('tab', '')),
    ('look-up', 'page_up', ('page_up', '')),
    ('look-down', 'page_down', ('page_down', '')),
    ('camera-lock', 'camera-lock', ('mouse2', '')),
    ('book', 'f8', ('f8', '')),
    ('map', 'alt', ('alt', '')),
    ('gags', 'home', ('home', '')),
    ('tasks', 'end', ('end', '')),
    ('friends', 'f7', ('f7', '')),
    ('chat', 'open-chat', ('enter', '')),
    ('pie', 'delete', ('delete', 'insert')),
    ('screenshot', 'f9', ('f9', '')),
    ('page-options', 'book-page-options', ('', '')),
    ('page-district', 'book-page-district', ('', '')),
    ('page-map', 'book-page-map', ('', '')),
    ('page-gags', 'book-page-gags', ('', '')),
    ('page-tasks', 'book-page-tasks', ('', '')),
    ('page-training', 'book-page-training', ('', '')),
    ('page-cogs', 'book-page-cogs', ('', '')),
    ('page-fish', 'book-page-fish', ('', '')),
    ('page-kart', 'book-page-kart', ('', '')),
    ('page-disguise', 'book-page-disguise', ('', '')),
    ('page-sos', 'book-page-sos', ('', '')),
    ('page-garden', 'book-page-garden', ('', '')),
    ('page-golf', 'book-page-golf', ('', '')),
    ('page-events', 'book-page-events', ('', '')),
)
# Keys that open the Shticker Book at a page. They have no usual key.
PAGE_ACTIONS = tuple(action for action, name, keys in ACTIONS if action.startswith('page-'))
GAME_NAME = {action: name for action, name, keys in ACTIONS}
CLASSIC = {action: keys for action, name, keys in ACTIONS}
WASD = dict(CLASSIC)
WASD.update({
    'forward': ('w', 'arrow_up'),
    'back': ('s', 'arrow_down'),
    'turn-left': ('q', 'arrow_left'),
    'turn-right': ('e', 'arrow_right'),
    'step-left': ('a', ''),
    'step-right': ('d', ''),
    'jump': ('space', 'control'),
})
TAKEN_NAMES = frozenset(GAME_NAME.values())

# These keep their job: Escape opens and leaves things, the mouse clicks, steers and zooms.
FIXED_KEYS = frozenset(('escape', 'backspace', 'mouse1', 'mouse3', 'wheel_up', 'wheel_down', 'wheel_left',
                        'wheel_right', 'f10', 'print_screen', 'lmeta', 'rmeta', 'meta'))
# The engine reports the left and right one as well as the plain key.
SIDED_KEYS = frozenset(('lshift', 'rshift', 'lcontrol', 'rcontrol', 'lalt', 'ralt'))
MODIFIERS = ('shift-', 'control-', 'alt-', 'meta-')
MOVES = {'arrow_up': 'forward', 'arrow_down': 'reverse', 'arrow_left': 'turnLeft', 'arrow_right': 'turnRight'}
STEPS = {STEP_LEFT: ('arrow_left', 'slideLeft'), STEP_RIGHT: ('arrow_right', 'slideRight')}


class Controls:
    notify = DirectNotifyGlobal.directNotify.newCategory('Controls')

    MaxMouseSpeed = 10

    def __init__(self, settings):
        self.settings = settings
        self.keys = {}
        self.byKey = {}
        self.held = {}
        self.known = {}
        self.catcher = None
        self.swallow = set()
        self.lastTyped = -1.0
        self.mouseCamera = True
        self.mouseSpeed = 5
        self.mouseFlip = False
        self.hints = None
        self.load()
        self.passOn = eventMgr.processEvent
        eventMgr.processEvent = self.processEvent
        taskMgr.add(self.__watchTyping, 'controls-typing', sort=-60)

    # What the player chose.

    def load(self):
        saved = {}
        if self.settings:
            saved = self.settings.getOption('controls', 'keys', {})
            self.mouseCamera = self.settings.getBool('controls', 'mouse-camera', True)
            self.mouseSpeed = max(1, min(self.MaxMouseSpeed, self.settings.getInt('controls', 'mouse-speed', 5)))
            self.mouseFlip = self.settings.getBool('controls', 'mouse-flip', False)
        if not isinstance(saved, dict):
            saved = {}
        self.keys = {}
        used = set()
        # Saved choices go first, so that they win over the usual key of an action that was never saved.
        for action in sorted(CLASSIC, key=lambda a: a not in saved):
            keys = saved.get(action, CLASSIC[action])
            if not isinstance(keys, (list, tuple)):
                keys = CLASSIC[action]
            mine = []
            for key in (list(keys) + ['', ''])[:2]:
                if not isinstance(key, str) or not self.allowed(key) or key in used:
                    key = ''
                if key:
                    used.add(key)
                mine.append(key)
            self.keys[action] = mine
        self.keysChanged()

    def save(self):
        if self.settings:
            self.settings.updateSetting('controls', 'keys', {action: list(keys) for action, keys in self.keys.items()})

    def saveMouse(self):
        if self.settings:
            self.settings.updateSetting('controls', 'mouse-camera', self.mouseCamera)
            self.settings.updateSetting('controls', 'mouse-speed', self.mouseSpeed)
            self.settings.updateSetting('controls', 'mouse-flip', self.mouseFlip)

    def allowed(self, key):
        return key not in FIXED_KEYS and key not in SIDED_KEYS and (not key or self.isKey(key))

    def setKey(self, action, slot, key):
        """Gives an action a key. Returns the action that lost that key, if there was one."""
        loser = None
        if key:
            for other, keys in self.keys.items():
                for i in range(2):
                    if keys[i] == key:
                        keys[i] = ''
                        if other != action:
                            loser = other
        self.keys[action][slot] = key
        self.keysChanged()
        self.save()
        return loser

    def useSet(self, keys):
        chosen = {action: list(pair) for action, pair in keys.items()}
        used = {key for pair in chosen.values() for key in pair if key}
        for action in PAGE_ACTIONS:
            # The sets are about walking. The player's own keys for the book stay, where they are still free.
            chosen[action] = ['' if key in used else key for key in self.keys[action]]
        self.keys = chosen
        self.keysChanged()
        self.save()

    def isSet(self, keys):
        return all(sorted(self.keys[action]) == sorted(pair) for action, pair in keys.items() if action not in PAGE_ACTIONS)

    def isDown(self, action):
        """Is the player holding a key of this action right now?"""
        return any(GAME_NAME[action] in names for names in self.held.values())

    def keysChanged(self):
        self.releaseAll()
        self.byKey = {key: action for action, keys in self.keys.items() for key in keys if key}
        avatar = getattr(base, 'localAvatar', None)
        if avatar and hasattr(avatar, 'chatMgr') and not self.typeToChat():
            avatar.chatMgr.chatInputNormal.chatEntry['backgroundFocus'] = 0
        self.updateHints()

    def typeToChat(self):
        """Just starting to type opens the chat, unless letters have a job of their own."""
        return not any(self.isText(key) for key in self.byKey)

    @staticmethod
    def isText(key):
        return len(key) == 1 or key == 'space'

    def getKeyName(self, key):
        if not key:
            return TTLocalizer.ControlsNoKey
        if key in TTLocalizer.ControlsKeyNames:
            return TTLocalizer.ControlsKeyNames[key]
        return key.replace('_', ' ').title()

    def getActionKeyName(self, action):
        first, second = self.keys[action]
        return self.getKeyName(first or second)

    # Asking the player for a key.

    def catchKey(self, callback):
        """The next key goes to callback(key) and nowhere else. It gets None if the player backs out."""
        self.releaseAll()
        self.catcher = callback

    def stopCatching(self):
        self.catcher = None

    def __caught(self, key, isUp):
        if isUp:
            return
        if key == 'mouse1':
            # A click somewhere else.
            catcher, self.catcher = self.catcher, None
            catcher(None)
            return
        if key in SIDED_KEYS:
            return
        self.swallow.add(key)
        catcher, self.catcher = self.catcher, None
        catcher(None if key == 'escape' else key)

    # Key presses from the engine.

    def isKey(self, name):
        if name not in self.known:
            self.known[name] = len(name) == 1 or ButtonRegistry.ptr().findButton(name).getIndex() != 0
        return self.known[name]

    def split(self, name):
        """'time-shift-w-up' -> ('time-', 'shift-', 'w', '-up'), or None if this is not a key."""
        before = after = mods = ''
        if name.startswith('time-'):
            before, name = 'time-', name[5:]
        for ending in ('-up', '-repeat'):
            if name.endswith(ending) and len(name) > len(ending):
                name, after = name[:-len(ending)], ending
                break
        peeling = True
        while peeling:
            peeling = False
            for mod in MODIFIERS:
                if name.startswith(mod) and len(name) > len(mod):
                    mods += mod
                    name = name[len(mod):]
                    peeling = True
        if not name or not self.isKey(name):
            return None
        return before, mods, name, after

    def isTyping(self):
        item = PGItem.getFocusItem()
        if not item:
            return False
        widget = DirectGuiWidget.guiDict.get(item.getId())
        # An entry can keep the focus after its page was put away.
        if widget is None or widget.isEmpty() or widget.isHidden() or widget.getTop() == widget:
            return False
        self.lastTyped = globalClock.getRealTime()
        return True

    def processEvent(self, event):
        parts = self.split(event.getName()) if event.getName() else None
        if parts is None:
            self.passOn(event)
            return
        before, mods, key, after = parts
        params = [eventMgr.parseEventParameter(p) for p in event.getParameters()]
        if self.catcher and not before:
            if key == 'mouse1':
                self.__caught(key, after == '-up')
            elif not key.startswith('wheel_'):
                if after != '-repeat':
                    self.__caught(key, after == '-up')
                return
        elif self.catcher:
            return
        if key in self.swallow:
            if after == '-up' and not before:
                self.swallow.discard(key)
            return
        if key in SIDED_KEYS:
            return
        for name in self.translate(before, mods, key, after):
            messenger.send(name, params)

    def __watchTyping(self, task):
        self.isTyping()
        return task.cont

    def translate(self, before, mods, key, after):
        typing = self.isTyping()
        if after == '-up':
            names = self.held.pop((before, key), None)
            if names is None:
                names = [] if key in TAKEN_NAMES else [key]
            if typing and key in ('arrow_up', 'arrow_down') and key not in names:
                # The chat box goes through earlier messages with these.
                names = names + [key]
            # The other key of the same action may still be down.
            still = {name for (when, other), more in self.held.items() if when == before for name in more}
            return [before + name + '-up' for name in names if name not in still]
        action = self.byKey.get(key)
        if typing and (self.isText(key) or key in ('enter', 'shift')):
            action = None
        if action == 'chat' and globalClock.getRealTime() - self.lastTyped < 0.25:
            # This is the Enter that sent the last message.
            action = None
        names = []
        if action:
            name = GAME_NAME[action]
            if name in STEPS and not self.isWalking():
                # Nothing to step aside with: in a cannon, a kart or a crane this is left and right.
                name = STEPS[name][0]
            names.append(name)
        if key not in TAKEN_NAMES and not (action and key.startswith('mouse')):
            names.append(key)
        if after != '-repeat' or (before, key) not in self.held:
            self.held[(before, key)] = names
        sent = []
        for name in names:
            if name == key and key not in TAKEN_NAMES:
                sent.append(before + mods + name + after)
                if mods and (key.startswith('mouse') or key.startswith('wheel_')):
                    sent.append(before + name + after)
            elif name == 'tab' and mods == 'shift-':
                sent.append(before + mods + name + after)
            else:
                sent.append(before + name + after)
        return sent

    @staticmethod
    def isWalking():
        avatar = getattr(base, 'localAvatar', None)
        return bool(avatar and getattr(avatar, 'avatarControlsEnabled', 0))

    def releaseAll(self):
        """Lets go of everything, so that no key can stay stuck when its job changes."""
        held, self.held = self.held, {}
        for (before, key), names in held.items():
            for name in names:
                if name in TAKEN_NAMES:
                    messenger.send(before + name + '-up', [globalClock.getFrameTime()] if before else [])

    def resumeWalking(self):
        """
        The Toon can walk again. Keys that were already down count at once; before, they had to be
        let go and pressed again.
        """
        for (before, key), names in list(self.held.items()):
            if before:
                continue
            action = self.byKey.get(key)
            name = GAME_NAME.get(action)
            if name in STEPS:
                left, slide = STEPS[name]
                self.held[(before, key)] = [name, left] + ([key] if key not in TAKEN_NAMES else [])
                inputState.set(slide, True, inputSource='step')
            elif name in MOVES and name in names:
                inputState.set(MOVES[name], True, inputSource=inputState.ArrowKeys)

    # What the game tells the player to press.

    def updateHints(self):
        """Names the player's own key in the game's tips, where the usual key no longer does the job."""
        from toontown.toonbase import ControlsHints
        changes = []
        for action, usual in (('jump', 'control'), ('pie', 'delete'), ('friends', 'f7'), ('book', 'f8'), ('camera-view', 'tab')):
            if usual not in self.keys[action] and any(self.keys[action]):
                changes.append((usual, self.getActionKeyName(action)))
        moves = [self.keys[a] for a in ('forward', 'turn-left', 'back', 'turn-right')]
        if any(usual not in keys for usual, keys in zip(('arrow_up', 'arrow_left', 'arrow_down', 'arrow_right'), moves)) and all(any(keys) for keys in moves):
            changes.append(('arrows', ', '.join(self.getKeyName(first or second) for first, second in moves)))
        ControlsHints.apply(dict(changes))
