"""The small helpers a player can switch on and off, and how loud the game is. The switches are on the Extras tab."""
from direct.showbase.MessengerGlobal import messenger

from libotp import NametagGlobals

# What it is called in the settings, and whether it is on for somebody who never touched it.
SWITCHES = (
    ('task-tracker', True),
    ('task-arrow', True),
    ('task-done', True),
    ('cog-health', True),
    ('gag-preview', True),
    ('name-arrows', True),
)
SPRINT_WAYS = ('hold', 'toggle', 'auto')
MUSIC_LEVEL = 0.65  # The game always played its music a little softer than its sounds.


class Comfort:
    def __init__(self, settings):
        self.settings = settings
        self.switches = {name: settings.getBool('comfort', name, usual) if settings else usual for name, usual in SWITCHES}
        way = settings.getOption('comfort', 'sprint', 'hold') if settings else 'hold'
        self.sprintWay = way if way in SPRINT_WAYS else 'hold'
        self.musicVolume = self.__loadVolume('music-volume')
        self.soundVolume = self.__loadVolume('sfx-volume')
        NametagGlobals.setNames2dOn(self.isOn('name-arrows'))

    def __loadVolume(self, name):
        return max(0.0, min(1.0, self.settings.getFloat('game', name, 1.0))) if self.settings else 1.0

    def isOn(self, name):
        return self.switches[name]

    def turn(self, name, on):
        self.switches[name] = bool(on)
        if self.settings:
            self.settings.updateSetting('comfort', name, bool(on))
        if name == 'name-arrows':
            NametagGlobals.setNames2dOn(bool(on))
        messenger.send('comfort-changed', [name])

    def nextSprintWay(self):
        """Hold the key, press it once to start and once to stop, or always sprint."""
        self.sprintWay = SPRINT_WAYS[(SPRINT_WAYS.index(self.sprintWay) + 1) % len(SPRINT_WAYS)]
        if self.settings:
            self.settings.updateSetting('comfort', 'sprint', self.sprintWay)
        messenger.send('comfort-changed', ['sprint'])

    def setMusicVolume(self, volume, save=True):
        self.musicVolume = max(0.0, min(1.0, volume))
        self.applyVolume()
        if save and self.settings:
            self.settings.updateSetting('game', 'music-volume', round(self.musicVolume, 2))

    def setSoundVolume(self, volume, save=True):
        self.soundVolume = max(0.0, min(1.0, volume))
        self.applyVolume()
        if save and self.settings:
            self.settings.updateSetting('game', 'sfx-volume', round(self.soundVolume, 2))

    def applyVolume(self):
        if base.musicManager:
            base.musicManager.setVolume(MUSIC_LEVEL * self.musicVolume)
        for manager in base.sfxManagerList:
            if manager:
                manager.setVolume(self.soundVolume)
