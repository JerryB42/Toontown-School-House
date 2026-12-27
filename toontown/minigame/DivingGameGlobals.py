from toontown.toonbase import ToontownGlobals
ENDLESS_GAME = config.GetBool('endless-maze-game', 0)
NUM_SPAWNERS = 6
GAME_DURATION = 60.0
CollideMask = ToontownGlobals.CatchGameBitmask
CHEST_Z = -36.0
# Number of crabs, how slow the fish are, seconds, and a number that nothing uses.
PATTERNS = {ToontownGlobals.ToontownCentral: (1, 1.5, 65, 3),
            ToontownGlobals.MoonlightDock: (1, 1.3, 65, 1),
            ToontownGlobals.BlossomGardens: (2, 1.2, 65, 1),
            ToontownGlobals.Melodyland: (2, 1.0, 65, 1),
            ToontownGlobals.TheBrrrgh: (3, 1.0, 65, 1),
            ToontownGlobals.Dreamland: (3, 1.0, 65, 1)}
