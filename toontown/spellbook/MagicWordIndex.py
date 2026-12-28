from otp.otpbase.PythonUtil import roundHalfUp
import collections, types

from direct.distributed.ClockDelta import *
from direct.showbase.InputStateGlobal import inputState
from direct.interval.IntervalGlobal import *

from libotp import NametagGroup, WhisperPopup

from otp.otpbase import OTPLocalizer
from otp.otpbase import OTPGlobals

from toontown.battle import SuitBattleGlobals
from toontown.coghq import CogDisguiseGlobals
from toontown.effects import FireworkShows
from toontown.estate import GardenGlobals
from toontown.fishing import FishGlobals
from toontown.golf import GolfGlobals
from toontown.hood import ZoneUtil
from toontown.quest import Quests
from toontown.racing.KartDNA import *
from toontown.racing import RaceGlobals
from toontown.shtiker import CogPageGlobals
from toontown.toon import NPCToons
from toontown.suit import SuitDNA
from toontown.toon import Experience
from toontown.toon import ToonDNA
from toontown.toonbase import ToontownBattleGlobals
from toontown.toonbase import ToontownGlobals
from toontown.toonbase import TTLocalizer
from toontown.parties import PartyGlobals
from toontown.parties import PartyUtils

from . import MagicWordConfig
import time
import random
import json
import datetime

magicWordIndex = collections.OrderedDict()

def getGarden(toon):
    """The garden of a Toon who is at an estate, or None."""
    estate = toon.air.estateMgr._lookupEstate(toon)
    house = estate and estate.getAvHouse(toon.doId)
    return house.gardenManager.gardens.get(toon.doId) if house and house.gardenManager else None

def getMagicWord(name):
    magicWord = globals().get(name)
    if not magicWord:
        magicWord = MagicWord()
    return magicWord

class MagicWord:
    # Whether this Magic word should be considered "hidden". This impacts if it is shown on the Magic Word page.
    hidden = False

    # Whether this Magic Word is an administrative command or not.
    # Administrative commands will be allowed on "Legit" servers.
    # Only these commands can be used on caged Toons.
    administrative = False

    # List of names that will also invoke this word - a setHP magic word might have "hp", for example.
    # A Magic Word will always be callable with its class name, so you don't have to put that in the aliases.
    aliases = None

    # Description of the Magic Word for use in the Shtikerbook.
    desc = "A simple Magic Word."

    # Default example with for commands with no arguments set.
    example = ""

    # The minimum access level required to use this Magic Word. By default, ADMIN.
    accessLevel = 'ADMIN'

    # A restriction on the Magic Word which sets what kind or set of Distributed Objects it can be used on. By default, AFFECT_EVERYONE.
    affectRange = [MagicWordConfig.AFFECT_SINGLE, MagicWordConfig.AFFECT_OTHER, MagicWordConfig.AFFECT_BOTH]

    # Where the magic word will be executed -- EXEC_LOC_CLIENT or EXEC_LOC_SERVER.
    execLocation = MagicWordConfig.EXEC_LOC_INVALID

    # List of all arguments for this word, with the format [(type, isRequired), (type, isRequired)...]
    # If the parameter is not required, you must provide a default argument: (type, False, default).
    arguments = None

    # Whether the word does something to a Toon. A word that does not can be run without picking one.
    needsToon = True

    def __init__(self, air=None, cr=None, invokerId=None, targets=None, args=None):
        self.air = air
        self.cr = cr
        self.invokerId = invokerId
        self.targets = targets
        self.args = args
        if self.__class__.__name__ != "MagicWord": # If not the base class,
            # The class name works too. This makes a new list, so running a word does not add to its class.
            self.aliases = [x.lower() for x in [self.__class__.__name__] + (self.aliases or [])]
            self.arguments = self.arguments if self.arguments is not None else []

            if len(self.arguments) > 0:
                for arg in self.arguments:
                    argInfo = ""
                    if not arg[MagicWordConfig.ARGUMENT_REQUIRED]:
                        argInfo += "(DF:{0})".format(arg[MagicWordConfig.ARGUMENT_DEFAULT])
                    self.example += "[{0}{1}] ".format(arg[MagicWordConfig.ARGUMENT_NAME], argInfo)

            if not air and not cr:
                self.__register() # and register the magic word, unless it is about to be run.

    def __register(self):

        for wordName in self.aliases:
            magicWordIndex[wordName] = {
                'classname': self.__class__.__name__, # This class
                'hidden': self.hidden,
                'administrative': self.administrative,
                'aliases': self.aliases,
                'desc': self.desc,
                'example': self.example,
                'execLocation': self.execLocation,
                'access': self.accessLevel,
                'affectRange': self.affectRange,
                'needsToon': self.needsToon,
                'args': self.arguments
            }

    def executeWord(self):
        executedWord = None
        if self.execLocation == MagicWordConfig.EXEC_LOC_CLIENT:
            self.args = json.loads(self.args)
        if not self.targets and not self.needsToon:
            return self.handleWord(None, 0, None, *self.args)
        for avId in self.targets:
            invoker = None
            toon = None
            if self.air:
                invoker = self.air.doId2do.get(self.invokerId)
                toon = self.air.doId2do.get(avId)
            elif self.cr:
                invoker = self.cr.doId2do.get(self.invokerId)
                toon = self.cr.doId2do.get(avId)
            if not self.validateTarget(toon):
                if hasattr(toon, "getName"):
                    return "{} is not a valid target!".format(toon.getName())
                else:
                    return "{} is not a valid target!".format(avId)

            executedWord = self.handleWord(invoker, avId, toon, *self.args)
        if executedWord:
            return executedWord

    def validateTarget(self, target):
        if self.air:
            from toontown.toon.DistributedToonAI import DistributedToonAI
            return isinstance(target, DistributedToonAI)
        elif self.cr:
            from toontown.toon.DistributedToon import DistributedToon
            return isinstance(target, DistributedToon)
        return False

    def handleWord(self, invoker, avId, toon, *args):
        NotImplemented

# When creating new Magic Words, please try to use a consistent naming etiquette. Here are some rules we should follow:

# Restock - If a word gives you an item that you can consistently obtain and use (for example, a cog summon), but you cannot specify the amount you recieve, we give this command the prefix of "Restock"
# Unlock - If a word gives you an item that you can only ever obtain once (for example, pet trick phrases or emotes), we give this command the prefix of "Unlock"
# Set - If a word gives you an item that you can consistently obtain and use, or if it is a value on your toon (for example, a pinkslip, unite, or laff point value), and you can specify the amount you recieve, we give this command the prefix of "Set"
# Transform - If a word transforms you into something, we give this command the prefix of "Transform"
# Toggle - If a word toggles something on or off, we give this command the prefix of "Toggle"

class SetHP(MagicWord):
    aliases = ["hp", "setlaff", "laff"]
    desc = "Sets the target's current laff."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("hp", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        hp = args[0]

        if not -1 <= hp <= toon.getMaxHp():
            return "Can't set {0}'s laff to {1}! Specify a value between -1 and {0}'s max laff ({2}).".format(toon.getName(), hp, toon.getMaxHp())

        toon.b_setHp(hp)
        return "{}'s laff has been set to {}.".format(toon.getName(), hp)


class SetMaxHP(MagicWord):
    aliases = ["maxhp", "setmaxlaff", "maxlaff"]
    desc = "Sets the target's max laff."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("maxhp", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        maxhp = args[0]

        if not 15 <= maxhp <= 137:
            return "Can't set {}'s max laff to {}! Specify a value between 15 and 137.".format(toon.getName(), maxhp)

        toon.b_setMaxHp(maxhp)
        toon.toonUp(maxhp)
        return "{}'s max laff has been set to {}.".format(toon.getName(), maxhp)


class ToggleOobe(MagicWord):
    aliases = ["oobe"]
    desc = "Lets the player move the camera freely."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        base.oobe()
        return "Oobe mode has been toggled."


class ToggleRun(MagicWord):
    aliases = ["run"]
    desc = "Turns running faster on or off."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        toon.d_setRun()
        return "Run mode has been toggled."


class SetSpeed(MagicWord):
    aliases = ["speed"]
    desc = "Changes how fast the Toon runs. 20 is normal."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT
    arguments = [("speed", float, False, OTPGlobals.ToonForwardSpeed)]

    def handleWord(self, invoker, avId, toon, *args):
        speed = args[0]

        if not 1.0 <= speed <= 1000.0:
            return "Can't set speed to {}! Specify a value between 1 and 1000.".format(speed)

        if speed == OTPGlobals.ToonForwardSpeed:
            base.localAvatar.currentSpeed = OTPGlobals.ToonForwardSpeed
            base.localAvatar.currentReverseSpeed = OTPGlobals.ToonReverseSpeed
            base.localAvatar.controlManager.setSpeeds(OTPGlobals.ToonForwardSpeed, OTPGlobals.ToonJumpForce,
                                                      OTPGlobals.ToonReverseSpeed, OTPGlobals.ToonRotateSpeed)
            return "Your speed has been set to the default ({}).".format(OTPGlobals.ToonForwardSpeed)
        else:
            reverseSpeed = speed / 3
            base.localAvatar.currentSpeed = speed
            base.localAvatar.currentReverseSpeed = reverseSpeed
            base.localAvatar.controlManager.setSpeeds(speed, OTPGlobals.ToonJumpForce, reverseSpeed,
                                                      OTPGlobals.ToonRotateSpeed)
            return "Your speed has been set to {}.".format(speed)


class MaxToon(MagicWord):
    aliases = ["max", "idkfa"]
    desc = "Maxes out everything the target has. One gag track can be left out."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("missingTrack", str, False, '')]

    def handleWord(self, invoker, avId, toon, *args):
        missingTrack = args[0]

        gagTracks = [1, 1, 1, 1, 1, 1, 1]
        if missingTrack != '':
            try:
                index = ('toonup', 'trap', 'lure', 'sound', 'throw',
                         'squirt', 'drop').index(missingTrack)
            except:
                return 'Missing Gag track is invalid!'
            gagTracks[index] = 0
        toon.b_setTrackAccess(gagTracks)
        toon.b_setMaxCarry(ToontownGlobals.MaxCarryLimit)

        experience = Experience.Experience(toon.getExperience(), toon)
        for i, track in enumerate(toon.getTrackAccess()):
            if track:
                experience.experience[i] = (
                        Experience.MaxSkill - Experience.UberSkill)
        toon.b_setExperience(experience.makeNetString())

        toon.inventory.zeroInv()
        toon.inventory.maxOutInv(filterUberGags=0, filterPaidGags=0)
        toon.b_setInventory(toon.inventory.makeNetString())

        toon.b_setMaxMoney(Quests.RewardDict[707][1])
        toon.b_setMoney(toon.getMaxMoney())
        toon.b_setBankMoney(ToontownGlobals.DefaultMaxBankMoney)

        toon.b_setMaxHp(ToontownGlobals.MaxHpLimit)
        laff = toon.getMaxHp() - toon.getHp()
        if laff < 15:
            laff = 15
        toon.toonUp(laff)

        toon.b_setHoodsVisited(ToontownGlobals.Hoods)
        toon.b_setTeleportAccess(ToontownGlobals.HoodsForTeleportAll)

        toon.b_setCogParts([
            CogDisguiseGlobals.PartsPerSuitBitmasks[0],
            CogDisguiseGlobals.PartsPerSuitBitmasks[1],
            CogDisguiseGlobals.PartsPerSuitBitmasks[2],
            CogDisguiseGlobals.PartsPerSuitBitmasks[3],
        ])
        toon.b_setCogLevels([ToontownGlobals.MaxCogSuitLevel] * 4)
        toon.b_setCogTypes([7] * 4)

        toon.b_setCogCount(list(CogPageGlobals.COG_QUOTAS[1]) * 4)
        cogStatus = [CogPageGlobals.COG_COMPLETE2] * SuitDNA.suitsPerDept
        toon.b_setCogStatus(cogStatus * 4)
        toon.b_setCogRadar([1] * 4)
        toon.b_setBuildingRadar([1] * 4)

        toon.b_setQuests([])
        toon.b_setQuestCarryLimit(ToontownGlobals.MaxQuestCarryLimit)
        toon.b_setRewardHistory(Quests.LOOPING_FINAL_TIER, toon.getRewardHistory()[1])

        allFish = TTLocalizer.FishSpeciesNames
        fishLists = [[], [], []]
        for genus in list(allFish.keys()):
            for species in range(len(allFish[genus])):
                fishLists[0].append(genus)
                fishLists[1].append(species)
                fishLists[2].append(FishGlobals.getRandomWeight(genus, species))
        toon.b_setFishCollection(*fishLists)
        toon.b_setFishingRod(FishGlobals.MaxRodId)
        toon.b_setFishingTrophies(list(FishGlobals.TrophyDict.keys()))

        if not toon.hasKart() and simbase.wantKarts:
            toon.b_setKartBodyType(list(KartDict.keys())[1])
        toon.b_setTickets(RaceGlobals.MaxTickets)
        maxTrophies = RaceGlobals.NumTrophies + RaceGlobals.NumCups
        toon.b_setKartingTrophies(list(range(1, maxTrophies + 1)))
        
        toon.b_setGardenStarted(True)
        allFlowers = TTLocalizer.FlowerFunnyNames
        flowerLists = [[], []]
        for speciesName in list(allFlowers.keys()):
            for funnyName in range(len(allFlowers[speciesName])):
                flowerLists[0].append(speciesName)
                flowerLists[1].append(funnyName)
        toon.b_setFlowerCollection(*flowerLists)
        toon.b_setShovel(3)
        toon.b_setWateringCan(3)
        toon.b_setShovelSkill(639)
        toon.b_setWateringCanSkill(999)
        toon.b_setGardenTrophies(list(GardenGlobals.TrophyDict.keys()))

        toon.b_setGolfHistory([600] * (GolfGlobals.MaxHistoryIndex * 2))

        return "Maxed out {}'s stats.".format(toon.getName())


class StartHoliday(MagicWord):
    aliases = ["startH"]
    desc = "Starts a holiday."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, True)]
    needsToon = False

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.ai.HolidayManagerAI import HOLIDAYS
        id = args[0]
        if id not in HOLIDAYS:
            return "Pick one of these holidays: %s." % ', '.join('%d (%s)' % (key, holiday[0]) for key, holiday in HOLIDAYS.items())
        self.air.holidayManager.choose(id, True)
        return "Started %s." % HOLIDAYS[id][0]

class EndHoliday(MagicWord):
    aliases = ["endH"]
    desc = "Ends a holiday."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, True)]
    needsToon = False

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.ai.HolidayManagerAI import HOLIDAYS
        id = args[0]
        if id not in HOLIDAYS:
            return "Pick one of these holidays: %s." % ', '.join('%d (%s)' % (key, holiday[0]) for key, holiday in HOLIDAYS.items())
        self.air.holidayManager.choose(id, False)
        return "Ended %s." % HOLIDAYS[id][0]


class UnlockEmotes(MagicWord):
    aliases = ["emotes"]
    desc = "Unlock all of the target's emotes."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        emoteAccess = list(toon.getEmoteAccess())

        # Old version of command made emote access list shorter. Let's fix that.
        if len(emoteAccess) < len(OTPLocalizer.EmoteFuncDict):
            emoteAccess = [0] * len(OTPLocalizer.EmoteFuncDict)

        for emoteId in list(OTPLocalizer.EmoteFuncDict.values()):
            if emoteId > 24 or emoteId in [16, 17, 18, 19]:
                continue
            emoteAccess[emoteId] = 1

        toon.b_setEmoteAccess(emoteAccess)
        return "Unlocked all of {}'s emotes.".format(toon.getName())


class SetBeans(MagicWord):
    aliases = ["beans", "setjellybeans", "jellybeans", "setmoney", "money"]
    desc = "Sets the target's jellybean count."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("beans", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        beans = args[0]

        if not 0 <= beans <= toon.getMaxMoney():
            return "Can't set {0}'s jellybean count to {1}! Specify a value between 0 and {0}'s jellybean jar size ({2}).".format(toon.getName(), beans, toon.getMaxMoney())

        toon.b_setMoney(beans)
        return "{}'s jellybean count has been set to {}.".format(toon.getName(), beans)


class SetMaxBeans(MagicWord):
    aliases = ["maxbeans", "setmaxjellybeans", "maxjellybeans", "setmaxmoney", "maxMoney"]
    desc = "Sets the target's jellybean jar size."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("maxBeans", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        maxBeans = args[0]

        if not 0 <= maxBeans <= ToontownGlobals.MaxJarMoney:
            return "Can't set {}'s jellybean jar size to {}! Specify a value between 0 and 9999.".format(toon.getName(), maxBeans)

        toon.b_setMaxMoney(maxBeans)
        return "{}'s jellybean jar size has been set to {}.".format(toon.getName(), maxBeans)

########################################################################################################################
class SetEmblems(MagicWord):
    aliases = ["emblems"]
    desc = "Sets how many silver and gold emblems the target has."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("silver", int, True), ("gold", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        emblems = (args[0], args[1])
        toon.addEmblems(emblems)
        return "Gave {} {} silver and {} gold emblems!".format(toon.getName(), *emblems)

class ToggleImmortal(MagicWord):
    aliases = ["immortal"]
    desc = "Makes the target immortal."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        toon.b_setImmortalMode(not toon.getImmortalMode())
        return "{} is {} immortal!".format(toon.getName(), "now" if toon.getImmortalMode() else "no longer")


class ToggleUnlimitedGags(MagicWord):
    aliases = ["unlimitedgags"]
    desc = "Toggles unlimited gags for the target."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        inventory = toon.inventory
        inventory.NPCMaxOutInv(targetTrack=-1)
        toon.b_setInventory(inventory.makeNetString())
        toon.b_setUnlimitedGags(not toon.getUnlimitedGags())
        return "{} {} has unlimited gags!".format(toon.getName(), "now" if toon.getUnlimitedGags() else "no longer")

class ToggleInstaKill(MagicWord):
    aliases = ["instakill"]
    desc = "Lets the target instantly kill Cogs with any amount of damage."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        toon.b_setInstaKill(not toon.getInstaKill())
        return "{} can {} insta-kill Cogs!".format(toon.getName(), "now" if toon.getInstaKill() else "no longer")


class SkipMovie(MagicWord):
    desc = "Skips the animations of this round in a Cog battle."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        battleId = toon.getBattleId()
        if not battleId:
            return "{} is not in a battle!".format(toon.getName())
        battle = self.air.doId2do.get(battleId)
        if not battle:
            return "{} is not a valid battle!".format(battleId)
        battle._DistributedBattleBaseAI__movieDone()
        return "Successfully skipped Battle movie!"


class ToggleGod(MagicWord):
    aliases = ["god"]
    desc = "Makes the target fast, immortal, all-powerful, and omnipotent."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        isGod = not toon.getImmortalMode()
        toon.d_setRun()
        toon.b_setImmortalMode(isGod)
        toon.b_setUnlimitedGags(isGod)
        toon.b_setInstaKill(isGod)
        return "God mode {} for {}!".format("enabled" if isGod else "disabled", toon.getName())


class ToggleCollisionsOff(MagicWord):
    aliases = ['collisionsoff', 'noclip']
    desc = "Lets the Toon walk through walls."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        toon.collisionsOff()


class ToggleCollisionsOn(MagicWord):
    aliases = ['collisionson', 'clip', 'yesclip']
    desc = "Makes walls solid again."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        toon.collisionsOn()


class GlobalTP(MagicWord):
    aliases = ["alltp"]
    desc = "Lets the target teleport to every place."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        hoodsVisited = [1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000, 11000, 12000, 13000]
        toon.b_setHoodsVisited(hoodsVisited)
        toon.b_setTeleportAccess(hoodsVisited)
        return "{} can now teleport anywhere!".format(toon.getName())


class Help(MagicWord):
    administrative = True
    desc = "Tells you to come here for more info... but you're already here!"
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT
    accessLevel = 'MODERATOR'

    def handleWord(self, invoker, avId, toon, *args):
        try:
            # make sure this is running on client
            settings = base.settings
        except NameError:
            # someone made this a server MW, so default to '~'
            mw_prefix = MagicWordConfig.PREFIX_ALLOWED[0]
        else:
            # we're actually client; get the actual prefix, or '~' if invalid
            idx = settings.getInt('game', 'magic-word-activator', 0)
            idx = idx if 0 <= idx < len(MagicWordConfig.PREFIX_ALLOWED) else 0
            mw_prefix = MagicWordConfig.PREFIX_ALLOWED[idx]
        return "Refer to your Shticker Book for a list of all commands! Some may require a higher access level. Clicking a Toon's nametag and then using 2 '{}' characters will run a command on them.".format(mw_prefix)


class ToggleSleeping(MagicWord):
    aliases = ["sleep", "sleeping"]
    desc = "Turns falling asleep on or off until the game closes."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        if not base.localAvatar.neverSleep:
            base.localAvatar.disableSleeping()
            return "Sleeping has been deactivated for the current session."
        else:
            base.localAvatar.enableSleeping()
            return "Sleeping has been activated for the current session."


class Teleport(MagicWord):
    aliases = ["tp"]
    desc = "Teleports the target to another place."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("hood", str, False, '')]
    accessLevel = 'MODERATOR'

    def handleWord(self, invoker, avId, toon, *args):
        hood = args[0]

        if not hood:
            toon.d_doTeleport('GUI')
            return "Teleport GUI opened!"

        try:
            request = ToontownGlobals.hood2Id[hood.upper()]
        except:
            return "Invalid location!"

        hoodId = request[0]

        toon.d_doTeleport(hood)
        return "Teleporting {0} to {1}!".format(toon.getName(), ToontownGlobals.hoodNameMap[hoodId][-1])


class SetTrackAccess(MagicWord):
    aliases = ["trackaccess"]
    desc = "Picks which gag tracks the target has."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("wantTrack", int, True)]*7

    def handleWord(self, invoker, avId, toon, *args):
        # args = toonup, trap, lure, sound, throw, squirt, drop
        if len(args) == 7:
            toon.b_setTrackAccess(list(args))
        else:
            return "Invalid amount of arguments! There must be 7..."


class SetTracks(MagicWord):
    aliases = ["tracks"]
    desc = "Gives the target every gag track. One can be left out."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("leftOutTrack", str, False, '')]

    def handleWord(self, invoker, avId, toon, *args):
        leftOutTrack = args[0]

        tracks = [("toonup", 1), ("trap", 1), ("lure", 1), ("sound", 1), ("throw", 1), ("squirt", 1), ("drop", 1)]
        tracks = collections.OrderedDict(tracks)
        if leftOutTrack in list(tracks.keys()):
            tracks[leftOutTrack] = 0

        toon.b_setTrackAccess(list(tracks.values()))
        if leftOutTrack:
            msg = "Set your gag tracks, %sless Toon!" % (leftOutTrack)
        else:
            msg = "Set your gag tracks, Toon!"

        return msg


class Catalog(MagicWord):
    desc = "Sends the target a new catalog."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        simbase.air.catalogManager.deliverCatalogFor(toon)


class GetAccId(MagicWord):
    administrative = True
    aliases = ["accId", "accountId"]
    desc = "Shows the number of the target's account."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    accessLevel = "MODERATOR"

    def handleWord(self, invoker, avId, toon, *args):
        accountId = toon.DISLid
        return "%s has the accountId of %d" % (toon.getName(), accountId)


class GetAvId(MagicWord):
    administrative = True
    aliases = ["avId", "avatarId"]
    desc = "Shows the target's number."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    accessLevel = "MODERATOR"

    def handleWord(self, invoker, avId, toon, *args):
        return "%s has the avId of %d" % (toon.getName(), toon.getDoId())


class SetGravity(MagicWord):
    aliases = ["gravity"]
    desc = "Changes how strong gravity is."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT
    arguments = [("gravity", float, False, ToontownGlobals.GravityValue * 2.0), ("override", bool, False, False)]

    def handleWord(self, invoker, avId, toon, *args):
        gravityValue = args[0]
        overrideWarning = args[1]

        if not base.localAvatar:
            return "Your Toon does not exist!"

        if gravityValue < 1 and not overrideWarning:
            return "A value lower than 1 may crash your client."

        base.localAvatar.controlManager.currentControls.setGravity(gravityValue)
        if gravityValue == ToontownGlobals.GravityValue * 2.0:
            return "Gravity returned to normal."
        elif gravityValue == ToontownGlobals.GravityValue * 0.75:
            return "April fools gravity enabled!"


class GetPos(MagicWord):
    desc = "Shows where the Toon stands."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT
    accessLevel = 'MODERATOR'

    def handleWord(self, invoker, avId, toon, *args):
        if not base.localAvatar:
            return "Your Toon does not exist!"
        return str(base.localAvatar.getPos())


class SetPos(MagicWord):
    desc = "Puts the Toon somewhere else in the same place."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT
    arguments = [("x", float, True), ("y", float, True), ("z", float, True)]

    def handleWord(self, invoker, avId, toon, *args):
        toonX = args[0]
        toonY = args[1]
        toonZ = args[2]
        if not base.localAvatar:
            return "Your Toon does not exist!"
        for arg in args:
            if not -2500 <= arg <= 2500:
                return "This position is too far out!"
        base.localAvatar.setPos(toonX, toonY, toonZ)


class GetH(MagicWord):
    desc = "Shows which way the Toon faces, in degrees."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT
    accessLevel = 'MODERATOR'

    def handleWord(self, invoker, avId, toon, *args):
        if not base.localAvatar:
            return "No Toon found!"
        return str(base.localAvatar.getH())


class SetH(MagicWord):
    desc = "Turns the Toon to face another way, in degrees."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT
    arguments = [("h", int, True), ("part", str, False, '')]

    def handleWord(self, invoker, avId, toon, *args):
        toonH = args[0]

        if not base.localAvatar:
            return "No Toon found!"

        part = args[1].lower()

        if part in ('head', 'torso', 'legs'):
            for lod in toon.getLODNames():
                base.localAvatar.getPart(part, lod).setH(toonH)
            return

        base.localAvatar.setH(toonH)


class TrueFriend(MagicWord):
    aliases = ["tf"]
    desc = "Makes the target true friends with another Toon who is online. GetAvId shows a Toon's number."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("avIdShort", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        avIdShort = args[0]
        avIdFull = avIdShort if avIdShort >= 100000000 else 100000000 + avIdShort
        av = simbase.air.doId2do.get(avIdFull)
        if not av:
            return "avId not found/online!"
        if not self.validateTarget(av) or not av.isPlayerControlled():
            return "That is not a player's Toon!"
        if toon == av:
            return "A Toon cannot be their own friend!"

        toon.extendFriendsList(av.getDoId(), 1)
        av.extendFriendsList(toon.getDoId(), 1)

        toon.d_setFriendsList(toon.getFriendsList())
        av.d_setFriendsList(av.getFriendsList())
        return "%s and %s are now true friends." % (toon.getName(), av.getName())


class ToggleOobeCull(MagicWord):
    aliases = ["oobecull"]
    desc = "Like ToggleOobe, but also shows what the game leaves out while drawing."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        base.oobeCull()


class ToggleWire(MagicWord):
    aliases = ["wire", "wireframe"]
    desc = "Shows everything as lines."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        base.toggleWireframe()


class ToggleTextures(MagicWord):
    aliases = ["textures"]
    desc = "Shows or hides the pictures on everything."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        base.toggleTexture()


class ToggleFPS(MagicWord):
    aliases = ["fps", "showfps"]
    desc = "Shows or hides the frames per second."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        base.setFrameRateMeter(not base.frameRateMeter)


class GetAccess(MagicWord):
    desc = "Shows the target's rank."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT
    accessLevel = "MODERATOR"

    def handleWord(self, invoker, avId, toon, *args):
        return "Access level: " + str(toon.getAccessLevel())


class Aspect2D(MagicWord):
    aliases = ["a2d"]
    desc = "Hides or shows everything flat on the screen, like the laff meter and the buttons."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        if aspect2d.isHidden():
            aspect2d.show()
        else:
            aspect2d.hide()


class InvasionStatus(MagicWord):
    desc = "Shows how many Cogs are left in the invasion."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    accessLevel = 'MODERATOR'
    needsToon = False

    def handleWord(self, invoker, avId, toon, *args):
        invasionMgr = simbase.air.suitInvasionManager

        if not invasionMgr.getInvading():
            return "There is no invasion in progress!"

        name = SuitBattleGlobals.SuitAttributes[invasionMgr.invadingCog[0]]['name']
        return "{} invasion: {} of {} Cogs left.".format(name, max(invasionMgr.numSuits - invasionMgr.suits, 0), invasionMgr.numSuits)


class RevealMap(MagicWord):
    desc = "Shows the whole map in the maze game of a Sellbot Field Office."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        mazeGame = None
        from toontown.cogdominium.DistCogdoMazeGame import DistCogdoMazeGame
        for do in list(base.cr.doId2do.values()):
            if isinstance(do, DistCogdoMazeGame):
                if invoker.doId in do.getToonIds():
                    mazeGame = do
                    break

        if mazeGame:
            mazeGame.game.guiMgr.mazeMapGui.showExit()
            mazeGame.game.guiMgr.mazeMapGui.revealAll()
            return "Map revealed!"

        return "You are not in a Maze Game!"

class EndMaze(MagicWord):
    desc = "Finishes the maze game in a Sellbot Field Office."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        mazeGame = None
        from toontown.cogdominium.DistCogdoMazeGameAI import DistCogdoMazeGameAI
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistCogdoMazeGameAI):
                if toon.doId in do.getToonIds():
                    mazeGame = do
                    break

        if mazeGame:
            mazeGame.openDoor()
            return "Completed Maze Game"

        return "{} is not in the maze game of a Sellbot Field Office!".format(toon.getName())

class SpawnBuilding(MagicWord):
    aliases = ["building", "spawnbldg", "bldg"]
    desc = "Sends a Cog to take over the building closest to the target."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("suitName", str, True)]

    def handleWord(self, invoker, avId, toon, *args):
        suitName = args[0]

        try:
            suitIndex = SuitDNA.suitHeadTypes.index(suitName)
        except:
            return "Invalid Cog specified."
        returnCode = toon.doBuildingTakeover(suitIndex)
        if returnCode[0] == 'success':
            return "Successfully spawned building with Cog '{0}'!".format(suitName)
        return "There is no free building close enough. Go next to one on a street."

class SpawnFO(MagicWord):
    aliases = ["fo", "spawncogdo", "cogdo"]
    desc = "Puts a Field Office in the building closest to the target."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("type", str, True), ("difficulty", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.building import SuitBuildingGlobals
        if not simbase.air.wantCogdominiums:
            return "Field Offices are turned off on this server."
        track = args[0]
        difficulty = args[1]

        tracks = ['s', 'l']
        if track not in tracks:
            return "Invalid Field Office type! Supported types are 's' and 'l'"
        if not 0 <= difficulty < len(SuitBuildingGlobals.SuitBuildingInfo):
            return "Difficulty out of bounds!"

        try:
            building = toon.findClosestDoor()
        except KeyError:
            return "You\'re not on a street!"
        if building is None:
            return "There is no free building close enough. Go next to one on a street."

        building.cogdoTakeOver(track, difficulty, 2)
        return "Successfully spawned a %s Field Office with a difficulty of %d!" % (SuitDNA.suitDeptFullnames[track], difficulty)

class SetCEIndex(MagicWord):
    aliases = ["setce", "ce", "cheesyeffect"]
    desc = "Set Cheesy Effect of the target. The duration is in minutes; 0 lasts until it is changed."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("index", int, True), ("zoneId", int, False, 0), ("duration", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        """Set Cheesy Effect of the target."""
        index = args[0]
        zoneId = args[1]
        duration = args[2]

        if not 0 <= index <= 17:
            return "Invalid value %s specified for Cheesy Effect." % index
        if index == 17 and (not hasattr(self.air, 'holidayManager') or not self.air.holidayManager.isHolidayRunning(ToontownGlobals.APRIL_FOOLS_COSTUMES)):
            return "Invalid value %s specified for Cheesy Effect." % index
        if zoneId != 0 and not 100 < zoneId < ToontownGlobals.DynamicZonesBegin:
            return "Invalid zoneId specified."
        if index == ToontownGlobals.CESnowMan and not (self.air.holidayManager.isHolidayRunning(ToontownGlobals.WINTER_CAROLING) or
                                                       self.air.holidayManager.isHolidayRunning(ToontownGlobals.WACKY_WINTER_CAROLING)):
            return "The snowman only works while Winter Caroling is on."
        # The game keeps the end of a cheesy effect in minutes.
        toon.b_setCheesyEffect(index, zoneId, int(time.time() / 60) + (duration or 10 * 365 * 24 * 60))

class SetFishingRod(MagicWord):
    aliases = ["rod", "setrod"]
    desc = "Changes the target's fishing rod."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("rodVal", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        rodVal = args[0]
        if not 0 <= rodVal <= 4:
            return "Rod value must be between 0 and 4."
        toon.b_setFishingRod(rodVal)
        return "Rod changed to " + str(rodVal)

class SetFishingBucket(MagicWord):
    aliases = ["fishbucket", "bucket", "maxtank"]
    desc = "Sets how many fish the target can carry."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("tankVal", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        tankVal = args[0]
        if not 20 <= tankVal <= 99:
            return "Max fish tank value must be between 20 and 99"
        toon.b_setMaxFishTank(tankVal)
        return "Max size of fish tank changed to " + str(tankVal)


class SetPlayRate(MagicWord):
    aliases = ["playrate"]
    desc = "Changes how fast the target's animations play. 1 is normal."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("playRate", float, False, 1.0)]

    def handleWord(self, invoker, avId, toon, *args):
        rate = args[0]
        if not 0.1 <= rate <= 10:
            return "The play rate must be between 0.1 and 10!"
        toon.d_setAnimPlayRate(rate)
        if rate == 1:
            return "Set playrate to normal!"

class SetName(MagicWord):
    aliases = ["name"]
    desc = "Set target's name."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("name", str, True)]

    def handleWord(self, invoker, avId, toon, *args):
        nameStr = args[0]
        oldName = toon.getName()

        if not nameStr:
            return "Cannot change %s's name to nothing!" % oldName
        elif ":" in nameStr:
            return "Cannot change %s's name to %s. Invalid characters specified." % (oldName, nameStr)

        toon.b_setName(nameStr)
        return "Changed %s's name to %s!" % (oldName, nameStr)


class SetHat(MagicWord):
    aliases = ["hat"]
    desc = "Changes the target's hat."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, True), ("textureId", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        hatId = args[0]
        hatTex = args[1]

        if hatId == 58:
            return "Invalid hat specified."
        if not 0 <= hatId <= 60:
            return "Invalid hat specified."
        if not 0 <= hatTex <= 40:
            return "Invalid hat texture specified."
        toon.b_setHat(hatId, hatTex, 0)

class SetGlasses(MagicWord):
    aliases = ["glasses"]
    desc = "Changes the target's glasses."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, True), ("textureId", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        glassesId = args[0]
        glassesTex = args[1]

        if not 0 <= glassesId <= 24:
            return "Invalid glasses specified."
        if not 0 <= glassesTex <= 25:
            return "Invalid glasses texture specified."
        toon.b_setGlasses(glassesId, glassesTex, 0)

class SetBackpack(MagicWord):
    aliases = ["backpack"]
    desc = "Changes the target's backpack."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, True), ("textureId", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        bpId = args[0]
        bpTex = args[1]

        if not 0 <= bpId <= 26:
            return "Invalid backpack specified."
        if not 0 <= bpTex <= 22:
            return "Invalid backpack texture specified."
        toon.b_setBackpack(bpId, bpTex, 0)


class SetShoes(MagicWord):
    aliases = ["shoes"]
    desc = "Changes the target's shoes."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, True), ("textureId", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        shoesId = args[0]
        shoesTex = args[1]

        if not 0 <= shoesId <= 3:
            return "Invalid shoe type specified."
        if (shoesTex == 54 and not __debug__) or not 0 <= shoesTex <= 54:
            return "Invalid shoe specified."
        toon.b_setShoes(shoesId, shoesTex, 0)


class ClearAccessories(MagicWord):
    aliases = ["removeallaccessories", "removeaccessories"]
    desc = "Takes away the target's hat, glasses, backpack and shoes."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        toon.b_setHat(0, 0, 0)
        toon.b_setGlasses(0, 0, 0)
        toon.b_setBackpack(0, 0, 0)
        toon.b_setShoes(0, 0, 0)
        return "Cleared the target's accessories."


class SetInventory(MagicWord):
    aliases = ["inventory"]
    desc = "Fills up or empties the target's gags."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("command", str, True), ("level", int, False, 5), ("track", int, False, -1)]

    def handleWord(self, invoker, avId, toon, *args):
        type = args[0]
        level = args[1]
        track = args[2]

        inventory = toon.inventory
        if type in ('reset', 'clear'):
            maxLevelIndex = level
            if not 0 <= maxLevelIndex < len(ToontownBattleGlobals.Levels[0]):
                return "Invalid max level index: {0}".format(maxLevelIndex)
            targetTrack = track
            if not -1 <= targetTrack < len(ToontownBattleGlobals.Tracks):
                return "Invalid target track index: {0}".format(targetTrack)
            for track in range(0, len(ToontownBattleGlobals.Tracks)):
                if (targetTrack == -1) or (track == targetTrack):
                    inventory.inventory[track][:maxLevelIndex + 1] = [0] * (maxLevelIndex + 1)
            toon.b_setInventory(inventory.makeNetString())
            if targetTrack == -1:
                return "Inventory cleared."
            else:
                return "Inventory cleared for target track index: {0}".format(targetTrack)
        elif type == "restock":
            maxLevelIndex = level
            if not 0 <= maxLevelIndex < len(ToontownBattleGlobals.Levels[0]):
                return "Invalid max level index: {0}".format(maxLevelIndex)
            targetTrack = track
            if not -1 <= targetTrack < len(ToontownBattleGlobals.Tracks):
                return "Invalid target track index: {0}".format(targetTrack)
            if (targetTrack != -1) and (not toon.hasTrackAccess(targetTrack)):
                return "The target Toon doesn't have target track index: {0}".format(targetTrack)
            inventory.NPCMaxOutInv(targetTrack=targetTrack, maxLevelIndex=maxLevelIndex)
            toon.b_setInventory(inventory.makeNetString())
            if targetTrack == -1:
                return "Inventory restocked."
            else:
                return "Inventory restocked for target track index: {0}".format(targetTrack)
        else:
            try:
                targetTrack = int(type)
            except:
                return "Invalid first argument."
            if not toon.hasTrackAccess(targetTrack):
                return "The target Toon doesn't have target track index: {0}".format(targetTrack)
            maxLevelIndex = level
            if not 0 <= maxLevelIndex < len(ToontownBattleGlobals.Levels[0]):
                return "Invalid max level index: {0}".format(maxLevelIndex)
            for _ in range(track):
                inventory.addItem(targetTrack, maxLevelIndex)
                toon.b_setInventory(inventory.makeNetString())
            return "Restored {0} Gags to: {1}, {2}".format(track, targetTrack, maxLevelIndex)

class ToggleGM(MagicWord):
    desc = "Shows or hides the icon above the target's name."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        access = toon.getAccessLevel()
        if toon.isGM():
            toon.b_setGM(0)
            return "{}'s GM icon is off.".format(toon.getName())
        else:
            if access >= 800:
                toon.b_setGM(4)
            elif access >= 700:
                toon.b_setGM(4)
            elif access >=600:
                toon.b_setGM(4)
            elif access >= 500:
                toon.b_setGM(3)
            elif access >= 400:
                toon.b_setGM(2)
            elif access >= 200:
                toon.b_setGM(1)
            else:
                return "Only a Moderator or higher can have a GM icon."
            return "{}'s GM icon is on.".format(toon.getName())

class ToggleGhost(MagicWord):
    aliases = ["ghost"]
    desc = "Makes the target invisible to others, or visible again."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        if toon.ghostMode == 0:
            toon.b_setGhostMode(2)
            return "{} is now a ghost!".format(toon.getName())
        else:
            toon.b_setGhostMode(0)
            return "{} is no longer a ghost.".format(toon.getName())


class SetGM(MagicWord):
    aliases = ["gmicon", "gm"]
    desc = "Changes the icon above the target's name."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, True), ("name", bool, False, False)]

    def handleWord(self, invoker, avId, toon, *args):
        gmId = args[0]
        name = args[1]

        #if gmId == 1:
        #    return 'This GM is reserved for the Toon Council. Use ~setGM 2 instead.'

        if not 0 <= gmId <= 4:
            return "Invalid GM Icon specified."

        accessLevel = toon.getAccessLevel()
        if gmId > 3 and accessLevel < 600:
            return "Your access level is too low to use this GM icon."
        else:
            if (accessLevel < 400 and gmId > 2) or (accessLevel < 500 and gmId > 3):
                return "Your access level is too low to use this GM icon."

        if toon.isGM() and gmId != 0:
            toon.b_setGM(0)
        elif toon.isGM() and gmId == 0:
            toon.b_setGM(0)

        toon.b_setGM(gmId)

        return "You have set %s to GM type %s" % (toon.getName(), gmId)


class SetTickets(MagicWord):
    aliases = ["tickets"]
    desc = "Sets how many racing tickets the target has."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("val", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        tixVal = args[0]
        if not 0 <= tixVal <= 99999:
            return "Ticket value out of range (0-99999)"
        toon.b_setTickets(tixVal)
        return "%s's tickets were set to %s." % (toon.getName(), tixVal)


class GrowFlowers(MagicWord):
    desc = "Makes the target's flowers fully grown."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        garden = getGarden(toon)
        if not garden:
            return "Garden not found! {} must be at an estate and have a garden.".format(toon.getName())

        now = int(time.time())
        i = 0
        for flower in garden.flowers:
            flower.b_setWaterLevel(5)
            flower.b_setGrowthLevel(2)
            flower.update()
            i += 1

        return "%d flowers grown." % i


class PickAllFlowers(MagicWord):
    aliases = ["pickflowers"]
    desc = "Picks all of the target's flowers."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        garden = getGarden(toon)
        if not garden:
            return "Garden not found! {} must be at an estate and have a garden.".format(toon.getName())

        i = 0
        for flower in garden.flowers.copy():
            if flower.getGrowthLevel() >= flower.growthThresholds[2]:
                flower.removeItem(1)
                i += 1

        return "%d flowers picked." % i


class GrowTrees(MagicWord):
    desc = "Makes one of the target's gag trees fully grown."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("track", str, True), ("index", int, True), ("amount", int, False, 21)]

    def handleWord(self, invoker, avId, toon, *args):
        track = args[0]
        index = args[1]
        grown = args[2]
        garden = getGarden(toon)
        if not garden:
            return "Garden not found! {} must be at an estate and have a garden.".format(toon.getName())

        try:
            trackIndex = ('toonup', 'trap', 'lure', 'sound', 'throw',
                     'squirt', 'drop').index(track)
        except ValueError:
            # Backwards compatibility
            try:
                trackIndex = int(track)
            except ValueError:
                return 'Gag track is invalid.'

        if trackIndex > 6:
            return 'Gag track is invalid.'

        tree = garden.getTree(trackIndex, index)
        if not tree:
            return "Tree not found!"

        result = tree.doGrow(grown)
        return '%d trees grown.' % result


class PickTrees(MagicWord):
    desc = "Picks the target's trees."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("track", str, True), ("index", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        track = args[0]
        index = args[1]
        garden = getGarden(toon)
        if not garden:
            return "Garden not found! {} must be at an estate and have a garden.".format(toon.getName())

        try:
            trackIndex = ('toonup', 'trap', 'lure', 'sound', 'throw',
                     'squirt', 'drop').index(track)
        except ValueError:
            # Backwards compatibility
            try:
                trackIndex = int(track)
            except ValueError:
                return 'Gag track is invalid.'

        if trackIndex > 6:
            return 'Gag track is invalid.'

        tree = garden.getTree(trackIndex, index)
        if not tree:
            return "Tree not found!"

        tree.calculate(0, tree.lastCheck)
        tree.sendUpdate('setFruiting', [tree.getFruiting()])
        return "Trees picked."


class FlowerAll(MagicWord):
    desc = "Plants flowers in all of the target's flower beds."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("species", int, False, 49), ("variety", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        species = args[0]
        variety = args[1]
        garden = getGarden(toon)
        if not garden:
            return "Garden not found! {} must be at an estate and have a garden.".format(toon.getName())

        from toontown.estate.DistributedGardenPlotAI import DistributedGardenPlotAI
        i = 0
        for obj in garden.objects.copy():
            if isinstance(obj, DistributedGardenPlotAI):
                if obj.plotType != GardenGlobals.FLOWER_TYPE:
                    continue

                if not obj.plantFlower(species, variety, 1):
                    return "Error on plot %d!" % i

                i += 1

        return "%d flowers planted." % i


class RestockFlowerSpecials(MagicWord):
    desc = "Gives the target gardening specials."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        toon.gardenSpecials = []
        for x in (100, 101, 102, 103, 105, 106, 107, 108, 130, 131, 135):
            toon.addGardenItem(x, 99)


class MaxDoodle(MagicWord):
    desc = "Teaches the target's doodle every trick perfectly."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        petId = toon.getPetId()
        pet = simbase.air.doId2do.get(petId)
        if not pet:
            return "{} must be at their estate and own a doodle!".format(toon.getName())

        pet.b_setTrickAptitudes([1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
        return "Maxed {}'s doodle!".format(toon.getName())


class LeaveRace(MagicWord):
    desc = "Leave the current race you are in."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        messenger.send('leaveRace')


class SkipCFO(MagicWord):
    desc = "Skips to a round of the C.F.O. fight."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("round", str, False, "next")]

    def handleWord(self, invoker, avId, toon, *args):
        battle = args[0]

        from toontown.suit.DistributedCashbotBossAI import DistributedCashbotBossAI
        boss = None
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistributedCashbotBossAI):
                if toon.doId in do.involvedToons:
                    boss = do
                    break
        if not boss:
            return "{} is not fighting the C.F.O.!".format(toon.getName())

        battle = battle.lower()

        if battle == 'two':
            if boss.state in ('PrepareBattleThree', 'BattleThree'):
                return "You can not return to previous rounds!"
            else:
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleThree')
                return "Skipping to last round..."

        if battle == 'next':
            if boss.state in ('PrepareBattleOne', 'BattleOne'):
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleThree')
                return "Skipping current round..."
            elif boss.state in ('PrepareBattleThree', 'BattleThree'):
                boss.exitIntroduction()
                boss.b_setState('Victory')
                return "Skipping final round..."
        return "That only works while a round is being played."


class HitCFO(MagicWord):
    desc = "Damages the C.F.O. in the last round."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("damage", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        dmg = args[0]
        from toontown.suit.DistributedCashbotBossAI import DistributedCashbotBossAI
        boss = None
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistributedCashbotBossAI):
                if toon.doId in do.involvedToons:
                    boss = do
                    break
        if not boss:
            return "{} is not fighting the C.F.O.!".format(toon.getName())

        boss.magicWordHit(dmg, toon.doId)
        return "Hit the C.F.O. for {}.".format(dmg)


class DisableGoons(MagicWord):
    desc = "Stuns every goon in the game."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    needsToon = False

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.suit.DistributedGoonAI import DistributedGoonAI
        for goon in simbase.air.doFindAllInstances(DistributedGoonAI):
            goon.requestStunned(0)
        return "Disabled all Goons!"


class SkipCJ(MagicWord):
    desc = "Skips to a round of the Chief Justice fight."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("round", str, False, "next")]

    def handleWord(self, invoker, avId, toon, *args):
        battle = args[0]
        from toontown.suit.DistributedLawbotBossAI import DistributedLawbotBossAI
        boss = None
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistributedLawbotBossAI):
                if toon.doId in do.involvedToons:
                    boss = do
                    break
        if not boss:
            return "{} is not fighting the Chief Justice!".format(toon.getName())

        battle = battle.lower()

        if battle == 'two':
            if boss.state in ('RollToBattleTwo', 'PrepareBattleTwo', 'BattleTwo', 'PrepareBattleThree', 'BattleThree'):
                return "You can not return to previous rounds!"
            else:
                boss.exitIntroduction()
                boss.b_setState('RollToBattleTwo')
                return "Skipping to second round..."

        if battle == 'three':
            if boss.state in ('PrepareBattleThree', 'BattleThree'):
                return "You can not return to previous rounds!"
            else:
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleThree')
                return "Skipping to final round..."

        if battle == 'next':
            if boss.state in ('PrepareBattleOne', 'BattleOne'):
                boss.exitIntroduction()
                boss.b_setState('RollToBattleTwo')
                return "Skipping current round..."
            elif boss.state in ('RollToBattleTwo', 'PrepareBattleTwo', 'BattleTwo'):
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleThree')
                return "Skipping current round..."
            elif boss.state in ('PrepareBattleThree', 'BattleThree'):
                boss.exitIntroduction()
                boss.enterNearVictory()
                boss.b_setState('Victory')
                return "Skipping final round..."
        return "That only works while a round is being played."


class FillJury(MagicWord):
    desc = "Fills every jury chair in the Chief Justice fight."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        boss = None
        from toontown.suit.DistributedLawbotBossAI import DistributedLawbotBossAI
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistributedLawbotBossAI):
                if toon.doId in do.involvedToons:
                    boss = do
                    break
        if not boss:
            return "{} is not fighting the Chief Justice!".format(toon.getName())
        if not boss.state == 'BattleTwo':
            return "{} is not in the cannon round!".format(toon.getName())
        for i in range(len(boss.chairs)):
            boss.chairs[i].b_setToonJurorIndex(0)
            boss.chairs[i].requestToonJuror()
        return "Filled chairs."


class SkipVP(MagicWord):
    desc = "Skips to a round of the V.P. fight."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("round", str, False, "next")]

    def handleWord(self, invoker, avId, toon, *args):
        battle = args[0]
        from toontown.suit.DistributedSellbotBossAI import DistributedSellbotBossAI
        boss = None
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistributedSellbotBossAI):
                if toon.doId in do.involvedToons:
                    boss = do
                    break
        if not boss:
            return "{} is not fighting the V.P.!".format(toon.getName())

        battle = battle.lower()

        if battle == 'three':
            if boss.state in ('PrepareBattleThree', 'BattleThree'):
                return "You can not return to previous rounds!"
            else:
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleThree')
                return "Skipping to final round..."

        if battle == 'next':
            if boss.state in ('PrepareBattleOne', 'BattleOne'):
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleThree')
                return "Skipping current round..."
            elif boss.state in ('PrepareBattleThree', 'BattleThree'):
                boss.exitIntroduction()
                boss.b_setState('Victory')
                return "Skipping final round..."
        return "That only works while a round is being played."


class StunVP(MagicWord):
    desc = "Stuns the V.P. in the last round."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.suit.DistributedSellbotBossAI import DistributedSellbotBossAI
        boss = None
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistributedSellbotBossAI):
                if toon.doId in do.involvedToons:
                    boss = do
                    break
        if not boss:
            return "{} is not fighting the V.P.!".format(toon.getName())
        currState = boss.getCurrentOrNextState()
        if currState != 'BattleThree':
            return "{} is not in the last round of the V.P. fight!".format(toon.getName())
        boss.b_setAttackCode(ToontownGlobals.BossCogDizzyNow)
        boss.b_setBossDamage(boss.getBossDamage(), 0, 0)


class SkipCEO(MagicWord):
    desc = "Skips to a round of the C.E.O. fight."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("round", str, False, "next")]

    def handleWord(self, invoker, avId, toon, *args):
        battle = args[0]
        from toontown.suit.DistributedBossbotBossAI import DistributedBossbotBossAI
        boss = None
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistributedBossbotBossAI):
                if toon.doId in do.involvedToons:
                    boss = do
                    break
        if not boss:
            return "{} is not fighting the C.E.O.!".format(toon.getName())

        battle = battle.lower()

        if battle == 'two':
            if boss.state in ('PrepareBattleFour', 'BattleFour', 'PrepareBattleThree', 'BattleThree', 'PrepareBattleTwo', 'BattleTwo'):
                return "You can not return to previous rounds!"
            else:
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleTwo')
                return "Skipping to second round..."

        if battle == 'three':
            if boss.state in ('PrepareBattleFour', 'BattleFour', 'PrepareBattleThree', 'BattleThree'):
                return "You can not return to previous rounds!"
            else:
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleThree')
                return "Skipping to third round..."

        if battle == 'four':
            if boss.state in ('PrepareBattleFour', 'BattleFour'):
                return "You can not return to previous rounds!"
            else:
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleFour')
                return "Skipping to last round..."

        if battle == 'next':
            if boss.state in ('PrepareBattleOne', 'BattleOne'):
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleTwo')
                return "Skipping current round..."
            elif boss.state in ('PrepareBattleTwo', 'BattleTwo'):
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleThree')
                return "Skipping current round..."
            elif boss.state in ('PrepareBattleThree', 'BattleThree'):
                boss.exitIntroduction()
                boss.b_setState('PrepareBattleFour')
                return "Skipping current round..."
            elif boss.state in ('PrepareBattleFour', 'BattleFour'):
                boss.exitIntroduction()
                boss.b_setState('Victory')
                return "Skipping final round..."
        return "That only works while a round is being played."


class FeedDiners(MagicWord):
    desc = "Feeds every diner in the C.E.O. fight."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        boss = None
        from toontown.suit.DistributedBossbotBossAI import DistributedBossbotBossAI
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistributedBossbotBossAI):
                if toon.doId in do.involvedToons:
                    boss = do
                    break
        if not boss:
            return "{} is not fighting the C.E.O.!".format(toon.getName())

        if boss.state != 'BattleTwo':
            return "{} is not in the waiter round!".format(toon.getName())

        for table in boss.tables:
            for chairIndex in list(table.dinerInfo.keys()):
                dinerStatus = table.getDinerStatus(chairIndex)
                if dinerStatus in (table.HUNGRY, table.ANGRY):
                    table.foodServed(chairIndex)

        return "All diners have been fed!"


class AbortGame(MagicWord):
    aliases = ["abortminigame", "leaveminigame"]
    desc = "Abort any minigame you are currently in."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        messenger.send('minigameAbort')


class SpawnCog(MagicWord):
    aliases = ["cog"]
    desc = "Spawns a Cog on the target's street. Special suits: 1 is a Skelecog, 2 is a Version 2.0 Cog."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("suit", str, True), ("level", int, False, 1), ("specialSuit", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        name = args[0]
        level = args[1]
        specialSuit = args[2]
        zoneId = toon.getLocation()[1]
        if name not in SuitDNA.suitHeadTypes:
            return "Suit %s is not a valid suit!" % name
        if level not in ToontownGlobals.SuitLevels:
            return "Invalid Cog Level."

        sp = simbase.air.suitPlanners.get(zoneId - (zoneId % 100))
        if not sp:
            return "{} is not on a street with Cogs.".format(toon.getName())
        pointmap = sp.streetPointList
        if not 0 <= specialSuit <= 2:
            return "The special suit must be 0, 1 or 2."
        if not sp.createNewSuit([], list(pointmap), suitName=name, suitLevel=level, skelecog=specialSuit == 1, revives=specialSuit == 2):
            return "There is no room for another Cog on this street right now."
        return "Spawned a %s." % SuitBattleGlobals.SuitAttributes[name]['name']


class SpawnInvasion(MagicWord):
    aliases = ["invasion"]
    desc = "Starts or stops a Cog invasion."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    needsToon = False
    arguments = [("command", str, True), ("suit", str, False, "f"), ("amount", int, False, 1000), ("skelecog", bool, False, False)]

    def handleWord(self, invoker, avId, toon, *args):
        cmd = args[0]
        name = args[1]
        num = args[2]
        skeleton = args[3]

        invMgr = simbase.air.suitInvasionManager
        if cmd == 'start':
            if invMgr.getInvading():
                return "There is already an invasion on the current AI!"
            if not 10 <= num <= 25000:
                return "Can't set the invasion amount to {}! Specify a value between 10 and 25,000.".format(num)
            if not name in SuitDNA.suitHeadTypes:
                return "This cog does not exist!"
            invMgr.startInvasion(name, num, skeleton)
            return "Started an invasion of {} {} Cogs.".format(num, SuitBattleGlobals.SuitAttributes[name]['name'])
        elif cmd == 'stop':
            if not invMgr.getInvading():
                return "There is no invasion on the current AI!"
            #elif invMgr.undergoingMegaInvasion:
            #    return "The current invasion is a mega invasion, you must stop the holiday to stop the invasion."
            invMgr.stopInvasion()
            return "Stopped the invasion."
        else:
            return "You didn't enter a valid command! Commands are ~invasion start or stop."


class SetTrophyScore(MagicWord):
    aliases = ["trophyscore"]
    desc = "Sets the target's score for saving buildings, until the servers restart."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("val", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        amt = args[0]

        if not 0 <= amt <= 255:
            return "The amount must be between 0 and 255!"
        trophyMgr = simbase.air.trophyMgr
        avIds, names, scores = trophyMgr.getLeaderInfo()
        score = scores[avIds.index(toon.doId)] if toon.doId in avIds else 0
        if amt < score:
            trophyMgr.removeTrophy(toon.doId, score - amt)
        elif amt > score:
            trophyMgr.addTrophy(toon.doId, toon.getName(), amt - score)
        return "Set {}'s trophy score to {}.".format(toon.getName(), amt)


class GivePies(MagicWord):
    aliases = ["pies"]
    desc = "Gives the target pies to throw."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("type", int, True), ("amount", int, False, -1)]

    def handleWord(self, invoker, avId, toon, *args):
        pieType = args[0]
        numPies = args[1]
        if pieType == -1:
            toon.b_setNumPies(0)
            return "Removed %s's pies." % toon.getName()
        if not 0 <= pieType <= 7:
            return "You can only specify between pie types 0 and 7."
        if numPies == -1:
            toon.b_setPieType(pieType)
            toon.b_setNumPies(ToontownGlobals.FullPies)
            return "Gave %s an infinite amount of pies" % toon.getName()
        if not 0 <= numPies <= 99:
            return "You can only specify between 0 and 99 pies."
        toon.b_setPieType(pieType)
        toon.b_setNumPies(numPies)


class SetQP(MagicWord):
    aliases = ["qp", "questprogress"]
    desc = "Sets the progress of one of the target's ToonTasks."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, False, 0), ("progress", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        questId = args[0]
        progress = args[1]
        questIds = ""
        for index in range(len(toon.quests)):
            questIds += "{0} ".format(toon.quests[index][0])
            if toon.quests[index][0] == questId:
                toon.quests[index][4] = progress
        toon.b_setQuests(toon.quests)
        return questIds


class SetUnites(MagicWord):
    aliases = ["unites", "restockunites"]
    desc = "Sets how many unites the target has."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("amount", int, False, 999)]

    def handleWord(self, invoker, avId, toon, *args):
        amt = args[0]
        if not 1 <= amt <= 999:
            return "Unite amount must be between 0 and 999!"
        toon.restockAllResistanceMessages(amt)
        return "Restocked " + str(amt) + " unites successfully!"


class UnlockTricks(MagicWord):
    aliases = ["tricks"]
    desc = "Unlocks all the pet phrases of the target."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        toon.b_setPetTrickPhrases(list(range(7)))
        return "Unlocked pet tricks!"


class RestockSummons(MagicWord):
    desc = "Gives the target every Cog summon."
    aliases = ["summons"]
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        # Make sure we have every cog in our Cog Page.
        cogCount = []
        for deptIndex in range(4):
            for cogIndex in range(8):
                cogCount.append(CogPageGlobals.COG_QUOTAS[1][cogIndex])
        toon.b_setCogCount(cogCount)
        toon.b_setCogStatus([CogPageGlobals.COG_COMPLETE2] * 8 * 4)
        toon.restockAllCogSummons()
        return "Restocked all cog summons successfully!"


class SetPinkSlips(MagicWord):
    aliases = ["pinkslips", "setfires", "fires"]
    desc = "Sets how many pink slips the target has."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("amount", int, False, 255)]

    def handleWord(self, invoker, avId, toon, *args):
        amt = args[0]
        plural = 's'
        if not 0 <= amt <= 255:
            return "The amount must be between 0 and 255!"
        if amt == 1:
            plural = ''
        toon.b_setPinkSlips(amt)
        return "Restocked {0} pink slip{1} successfully!".format(amt, plural)


class QuestTier(MagicWord):
    desc = "Sets how far the target is in the ToonTasks."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("tier", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        tier = args[0]

        if not 0 <= tier <= 255:
            return "Can't set {}'s quest tier to {}! Specify a value between 0 and 255.".format(toon.getName(), tier)

        toon.b_setQuests([])
        toon.b_setRewardHistory(tier, [])
        return "Set %s's quest tier to %d." % (toon.getName(), tier)


class SetExp(MagicWord):
    aliases = ["exp"]
    desc = "Sets the target's experience for a gag track."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("track", str, True), ("amount", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        track = args[0].lower().replace('-', '')
        amt = args[1]

        tracks = ['toonup', 'trap', 'lure', 'sound', 'throw', 'squirt', 'drop']
        maxed = ['max', 'maxxed']

        if track not in tracks + maxed and track != 'all':
            return "Invalid gag track specified!"

        if not 0 <= amt <= 10500:
            return "Can't set {0}'s experience level to {1}! Specify a value between 0 and 10,500.".format(toon.getName(), amt)

        if track in maxed:
            for trackIndex in range(len(tracks)):
                toon.experience.setExp(trackIndex, 10000)
            toon.b_setExperience(toon.experience.makeNetString())
            return "Maxed all of {}'s gag tracks.".format(toon.getName())
        elif track == 'all':
            for individualTrack in range(len(tracks)):
                if toon.hasTrackAccess(individualTrack):
                    toon.experience.setExp(individualTrack, amt)
            toon.b_setExperience(toon.experience.makeNetString())
            return "Set all gag tracks' exp to {} successfully.".format(amt)
        else:
            trackIndex = tracks.index(track)
            toon.experience.setExp(trackIndex, amt)
            toon.b_setExperience(toon.experience.makeNetString())
            return "Set %s exp to %d successfully." % (track, amt)


class TrackBonus(MagicWord):
    desc = "Gives the target's gags of one track the bonus of a fully grown gag tree."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("track", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        track = args[0]

        trackLength = ToontownBattleGlobals.UBER_GAG_LEVEL_INDEX
        numTracks = ToontownBattleGlobals.NUM_GAG_TRACKS
        gagAccess = toon.getTrackAccess()

        trackBonusLevel = [-1] * numTracks
        if track == 8:
            bonusAccess = lambda x: trackLength if x > 0 else x
            trackBonusLevel = list(map(bonusAccess, gagAccess))
        elif 0 <= track < numTracks:
            if gagAccess[track]:
                trackBonusLevel[track] = trackLength
            else:
                return "You don\'t have that track!"
        else:
            return "Invalid track!"

        toon.b_setTrackBonusLevel(trackBonusLevel)
        return "Track bonus set!"


class SetCogSuit(MagicWord):
    aliases = ["cogsuit"]
    desc = "Sets the Cog disguise and level of the target."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("corp", str, True), ("type", str, True), ("level", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        corp = args[0]
        type = args[1]
        level = args[2]
        corps = ['bossbot', 'lawbot', 'cashbot', 'sellbot']
        corp = corp.lower()
        if corp not in corps:
            return "Invalid cog corp. specified."
        corpIndex = corps.index(corp)

        if type == "nosuit":
            # They want to reset their suit entirely.
            parts = toon.getCogParts()
            parts[corpIndex] = 0
            toon.b_setCogParts(parts)
            types = toon.getCogTypes()
            types[corpIndex] = 0
            toon.b_setCogTypes(types)
            levels = toon.getCogLevels()
            levels[corpIndex] = 0
            toon.b_setCogLevels(levels)
            merits = toon.getCogMerits()
            merits[corpIndex] = 0
            toon.b_setCogMerits(merits)
            return "Reset %s disguise and removed all earned parts." % corp.capitalize()

        # Get the cog type from the specified short-hand value.
        types = SuitDNA.suitHeadTypes[8 * corpIndex:(8 * corpIndex) + 8]
        if type not in types:
            return "Invalid cog type specified.."
        typeIndex = types.index(type)

        # Make sure they gave a level that is in range.
        if typeIndex == 7:
            # The final suit can go up to Level 50.
            levelRange = list(range(8, 51))  # Last digit is exclusive.
        else:
            levelRange = list(range((typeIndex + 1), (typeIndex + 6)))
        if level not in levelRange:
            return "Invalid level specified for %s disguise %s." % (
                corp.capitalize(), SuitBattleGlobals.SuitAttributes[type]['name'])

        # Reset their merits to 0.
        merits = toon.getCogMerits()
        merits[corpIndex] = 0
        toon.b_setCogMerits(merits)

        # Ensure they have all the parts.
        parts = toon.getCogParts()
        parts[corpIndex] = CogDisguiseGlobals.PartsPerSuitBitmasks[corpIndex]
        toon.b_setCogParts(parts)

        # Find out if they need laff boosts or laff points removed.
        for levelBoost in [14, 19, 29, 39, 49]:
            if level <= levelBoost and not levelBoost > toon.getCogLevels()[corpIndex]:
                if toon.getMaxHp() <= 15:
                    continue
                toon.b_setMaxHp(toon.getMaxHp() - 1)
            elif level > levelBoost and not levelBoost <= toon.getCogLevels()[corpIndex]:
                if toon.getMaxHp() >= 137:
                    continue
                toon.b_setMaxHp(toon.getMaxHp() + 1)
        # Lets be nice and give them a toonup or make them suffer.
        if toon.getHp() > toon.getMaxHp():
            toon.takeDamage(toon.getHp() - toon.getMaxHp())
        else:
            toon.toonUp(toon.getMaxHp() - toon.getHp())

        # Set their type and level that they specified.
        types = toon.getCogTypes()
        types[corpIndex] = typeIndex
        toon.b_setCogTypes(types)
        levels = toon.getCogLevels()
        levels[corpIndex] = level - 1  # -1 because it starts at 0
        toon.b_setCogLevels(levels)

        return "Set %s disguise to %s Level %d." % (
            corp.capitalize(), SuitBattleGlobals.SuitAttributes[type]['name'], level)


class Merits(MagicWord):
    desc = "Sets how many merits the target has for one kind of Cog."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("corp", str, True), ("amount", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        corp = args[0]
        amount = args[1]
        corps = ['bossbot', 'lawbot', 'cashbot', 'sellbot']
        if corp not in corps:
            return "Invalid cog corp. specified."
        corpIndex = corps.index(corp)

        merits = toon.getCogMerits()
        merits[corpIndex] = amount
        toon.b_setCogMerits(merits)


class Pouch(MagicWord):
    desc = "Set the target's max gag limit."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("amount", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        amt = args[0]

        if not 1 <= amt <= 255:
            return "Can't set {0}'s pouch size to {1}! Specify a value between 1 and 255.".format(toon.getName(), amt)

        toon.b_setMaxCarry(amt)
        return "Set %s's pouch size to %d" % (toon.getName(), amt)


class SetNametagStyle(MagicWord):
    aliases = ["setnametag", "nametag", "nametagstyle"]
    desc = "Changes the lettering of the target's name."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("style", str, True)]

    def handleWord(self, invoker, avId, toon, *args):
        styleName = args[0]

        nametag_list = list(TTLocalizer.NametagFontNames)
        for index, item in enumerate(nametag_list):
            nametag_list[index] = item.lower()
        styleName = styleName.lower()

        if styleName in nametag_list:
            index = nametag_list.index(styleName)
        elif styleName == "basic":
            index = 100
        else:
            return "Invalid nametag name entered."

        toon.b_setNametagStyle(index)
        return "Set %s's nametag style successfully." % toon.getName()


class SetNametagType(MagicWord):
    aliases = ["nametagtype", "lacker"]
    desc = "Changes the color of the target's name."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("type", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        type = args[0]

        nametagTypeList = [(0, NametagGroup.CCNormal), (1, NametagGroup.CCNonPlayer), (3, NametagGroup.CCSuit)]
        for nametag in nametagTypeList:
            if type == nametag[0]:
                toon.d_setNametagType(nametag[1])
                return "Changed %s's nametag type successfully." % toon.getName()

        return "Invalid nametag type specified!"


class Phrase(MagicWord):
    desc = "Unlocks a new phrase and adds it to target's list of 'My Phrases'."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, True)]

    def handleWord(self, invoker, avId, toon, *args):
        phraseId = args[0]

        strings = OTPLocalizer.CustomSCStrings
        scId = int(phraseId)*10
        id = None
        if scId in iter(list(strings.keys())):
            id = scId

        if id:
            if toon.customMessages.count(id) != 0:
                return "%s already has this custom phrase!" % toon.getName()
            if len(toon.customMessages) >= ToontownGlobals.MaxCustomMessages:
                toon.customMessages = toon.customMessages[1:]
            toon.customMessages.append(id)
            toon.d_setCustomMessages(toon.customMessages)
            return "Added new phrase to %s's custom phrases." % toon.getName()

        return "Invalid phrase id!"


class SetSos(MagicWord):
    aliases = ["sos"]
    desc = "Gives the target SOS cards."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("amount", int, False, 1), ("name", str, False, 'Flippy')]

    def handleWord(self, invoker, avId, toon, *args):
        amt = args[0]
        name = args[1]

        if not 0 <= amt <= 100:
            return "The amount must be between 0 and 100!"

        for npcId in NPCToons.npcFriends:
            npcName = TTLocalizer.NPCToonNames[npcId]
            if name.lower() == npcName.lower():
                break
        else:
            return "The {0} SOS card was not found!".format(name)

        if amt == 0:
            toon.NPCFriendsDict.pop(npcId, None)
        else:
            toon.NPCFriendsDict[npcId] = amt
        toon.d_setNPCFriendsDict(toon.NPCFriendsDict)
        return "Restocked {0} {1} SOS cards successfully!".format(amt, npcName)


class FreeBldg(MagicWord):
    desc = "Frees the Cog building closest to the target."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):

        returnCode = toon.doBuildingFree()
        if returnCode[0] == 'success':
            return "Successfully took back building!"
        elif returnCode[0] == 'busy':
            return "Toons are currently taking back the building!"
        return "There is no Cog building close enough. Go next to one on a street."


class MaxGarden(MagicWord):
    desc = "Maxes the target's garden and gardening tools."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        toon.b_setGardenStarted(True)
        allFlowers = TTLocalizer.FlowerFunnyNames
        flowerLists = [[], []]
        for speciesName in list(allFlowers.keys()):
            for funnyName in range(len(allFlowers[speciesName])):
                flowerLists[0].append(speciesName)
                flowerLists[1].append(funnyName)
        toon.b_setFlowerCollection(*flowerLists)
        toon.b_setShovel(3)
        toon.b_setWateringCan(3)
        toon.b_setShovelSkill(639)
        toon.b_setWateringCanSkill(999)
        toon.b_setGardenTrophies(list(GardenGlobals.TrophyDict.keys()))


class InstaDelivery(MagicWord):
    aliases = ["fastdel"]
    desc = "Turns instant catalog deliveries on or off for the target."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        toon.instantDelivery = not toon.instantDelivery
        if toon.instantDelivery:
            for item in (toon.onOrder + toon.onGiftOrder):
                item.deliveryDate = int(time.time() / 60)  # Deliver all the packages that they already ordered or have been gifted, too.
            toon.b_setDeliverySchedule(toon.onOrder + toon.onGiftOrder)
        return "Instant Delivery has been turned {0}.".format('on' if toon.instantDelivery else 'off')


class SetMuzzle(MagicWord):
    aliases = ["muzzle"]
    desc = "Changes the target's mouth."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        muzzle = args[0]
        if not 0 <= muzzle <= 5:
            return "Invalid muzzle. (0-5)"

        toon.d_setMuzzle(muzzle)
        if muzzle == 0:
            return "Returned muzzle to normal!"


class SetEyes(MagicWord):
    aliases = ["eyes"]
    desc = "Changes the target's eyes."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("id", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        type = args[0]
        if not 0 <= type <= 3:
            return "The type must be between 0 and 3!"

        toon.d_setEyes(type)
        if type == 0:
            return "Returned eyes to normal!"


class SetTaskCarryLimit(MagicWord):
    aliases = ["taskcarrylimit", "settaskcarry", "taskcarry", "setcarry"]
    desc = "Sets how many ToonTasks the target can have at once."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("limit", int, False, 1)]

    def handleWord(self, invoker, avId, toon, *args):
        amt = args[0]
        plural = 's'

        if not 1 <= amt <= 4:
            return "The amount must be between 1 and 4!"
        if amt == 1:
            plural = ''
        toon.b_setQuestCarryLimit(amt)
        return "You can now carry {0} task{1}!".format(amt, plural)


class SetAlwaysHitCogs(MagicWord):
    aliases = ["alwayshitcogs", "hitcogs"]
    desc = "Turns never missing a Cog on or off."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        if not toon:
            return

        if not toon.getAlwaysHitSuits():
            toon.setAlwaysHitSuits(True)
        else:
            toon.setAlwaysHitSuits(False)

        return "Toggled always hitting Cogs %s for %s" % ('ON' if toon.getAlwaysHitSuits() else 'OFF', toon.getName())


class EndFlying(MagicWord):
    desc = "Finishes the flying game in a Lawbot Field Office."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.cogdominium.DistCogdoFlyingGameAI import DistCogdoFlyingGameAI
        flyingGame = None
        for do in list(simbase.air.doId2do.values()):
            if isinstance(do, DistCogdoFlyingGameAI):
                if toon.doId in do.getToonIds():
                    flyingGame = do
                    break

        if flyingGame:
            flyingGame._handleGameFinished()
            return "Completed the flying game."

        return "{} is not in the flying game of a Lawbot Field Office!".format(toon.getName())


class Ping(MagicWord):
    desc = "Pong!"
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    needsToon = False
    accessLevel = 'MODERATOR'

    def handleWord(self, invoker, avId, toon, *args):
        return "Pong!"


class GardenGame(MagicWord):
    aliases = ["gardendrop"]
    desc = "Starts the garden drop game."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.estate import GardenDropGame
        base.localAvatar.game = GardenDropGame.GardenDropGame()


class WinGame(MagicWord):
    aliases = ["winminigame"]
    desc = "Wins the trolley game the target is playing."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.minigame.DistributedMinigameAI import DistributedMinigameAI
        from toontown.minigame.DistributedTravelGameAI import DistributedTravelGameAI
        for game in list(simbase.air.doId2do.values()):
            if isinstance(game, DistributedMinigameAI) and toon.doId in game.avIdList:
                break
        else:
            return "{} is not in a trolley game!".format(toon.getName())

        if isinstance(game, DistributedTravelGameAI):
            return "Trolley Tracks can't be won this way!"

        if game.frameworkFSM.getCurrentState().getName() != 'frameworkGame':
            return "The game has to be running. Try again in a moment!"

        game.gameOver()
        game.scoreDict[toon.doId] = max(game.scoreDict[toon.doId], 25)
        return "{} won the trolley game!".format(toon.getName())


class GetZone(MagicWord):
    aliases = ["getzoneid"]
    desc = "Shows the number of the zone the target is in."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    accessLevel = 'MODERATOR'

    def handleWord(self, invoker, avId, toon, *args):
        return "{}'s zone ID is {}.".format(toon.getName(), str(toon.zoneId))


class SetAccessLevel(MagicWord):
    administrative = True
    aliases = ["accesslevel", "access", "setaccess", "setrank"]
    desc = "Sets the rank of the target's account: player, moderator or admin."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("rank", str, True)]
    affectRange = [MagicWordConfig.AFFECT_OTHER]
    accessLevel = 'SERVER_HOSTER'

    def handleWord(self, invoker, avId, toon, *args):
        rank = args[0].capitalize()

        if rank == 'Owner':
            return "Owners can only be made from the admin panel."
        if rank not in OTPGlobals.RANKS:
            return "Pick one of these ranks: player, moderator or admin."

        self.air.netMessenger.send('setAccountRank', [toon.DISLid, rank])
        return "{0}'s account is now {1}.".format(toon.getName(), rank)


class Kick(MagicWord):
    administrative = True
    desc = "Removes the target from the game. You can add a reason for them to read."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("reason", str, False, '')]
    affectRange = [MagicWordConfig.AFFECT_OTHER]
    accessLevel = 'MODERATOR'

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.ai import AdminActions
        return AdminActions.kick(toon, args[0])


class Message(MagicWord):
    administrative = True
    aliases = ["msg", "tell"]
    desc = "Shows the target a message from the server."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    arguments = [("text", str, True)]
    accessLevel = 'MODERATOR'

    def handleWord(self, invoker, avId, toon, *args):
        from toontown.ai import AdminActions
        try:
            return AdminActions.message(toon, args[0])
        except AdminActions.AdminError as error:
            return str(error)


class PrintChildren(MagicWord):
    aliases = ["children"]
    desc = "Writes what is in the scene to the game log."
    execLocation = MagicWordConfig.EXEC_LOC_CLIENT
    arguments = [("type", int, False, 0), ("mode", int, False, 0)]

    def handleWord(self, invoker, avId, toon, *args):
        type = args[0]
        mode = args[1]

        if not type:
            node = render
        else:
            node = render2d

        if not mode:
            print(node.getChildren())
        elif mode == 2:
            for child in node.getChildren():
                for secondaryChild in child.getChildren():
                    print(secondaryChild.getChildren())
        elif mode == 3:
            for child in node.getChildren():
                for secondaryChild in child.getChildren():
                    for thirdChild in secondaryChild.getChildren():
                        print(thirdChild.getChildren())
        elif mode == 4:
            for child in node.getChildren():
                for secondaryChild in child.getChildren():
                    for thirdChild in secondaryChild.getChildren():
                        for fourthChild in thirdChild.getChildren():
                            print(fourthChild.getChildren())
        elif mode == 5:
            for child in node.getChildren():
                for secondaryChild in child.getChildren():
                    for thirdChild in secondaryChild.getChildren():
                        for fourthChild in thirdChild.getChildren():
                            for fifthChild in fourthChild.getChildren():
                                print(fifthChild.getChildren())
        else:
            for child in node.getChildren():
                print(child.getChildren())

# Parties
class CreateParty(MagicWord):
    administrative = True
    aliases = ["createaparty"]
    desc = "Plans a party for the target that they can start right away."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER

    def handleWord(self, invoker, avId, toon, *args):
        invitees = []
        # start the party 1 minute from now
        startTime = datetime.datetime.now(self.air.toontownTimeManager.serverTimeZone) + datetime.timedelta(minutes=-1)
        endTime = startTime + datetime.timedelta(hours=PartyGlobals.DefaultPartyDuration)

        from toontown.parties.PartyEditorGrid import PartyEditorGrid

        # Make sure the avatar can pay for it.
        toon.b_setMoney(toon.maxMoney)
        toon.b_setBankMoney(toon.maxBankMoney)

        gridEditor = PartyEditorGrid(None)

        # Flip on the Y so it matches the grid in-game.
        gridEditor.grid.reverse()

        # Given a center coord (x or y) and a size (w or h), returns a list of indices in
        # in the grid on that axis. (WARNING: Can return invalid indices.)
        def gridComputeRange(centerGrid, size):
            result = []
            if size == 1:
                result = [centerGrid]
            else:
                # Need to round with negative values otherwise for center=0, size=3, the 
                # result will be [1, 0] when we expect [1, 0, -1].
                #   The range without rounding: range(int(1.5), int(-1.5), -1)
                #   The range with rounding:    range(int(1.5), int(-2), -1)
                # Not a problem with center>=2 in this example:
                #   The range without rounding: range(int(3.5), int(0.5), -1)
                #   The range with rounding:    range(int(3.5), int(0), -1)
                result =  list(range(int(centerGrid + size/2.0), int(centerGrid - roundHalfUp(size/2.0)), -1))
                    
                # The result list should be the same size as given.
                assert len(result) == size, "Bad result range: c=%s s=%s result=%s" % (centerGrid, size, result)
                    
            return result

        # Returns true if the given space is available centered at x,y with dims w,h.
        def gridIsAvailable(x, y, w, h):
            for j in gridComputeRange(y, h):
                if 0 > j or j >= len(gridEditor.grid):
                    return False
                for i in gridComputeRange(x, w):
                    if 0 > i or i >= len(gridEditor.grid[0]):
                        return False
                    if gridEditor.grid[j][i] == None:
                        return False
                
            #print "grid available: xy(%s %s) wh(%s %s)" % (x, y, w, h)
            return True

        # Returns the first x,y (centered) that has space for w,h.
        def gridGetAvailable(w, h):
            for y in range(len(gridEditor.grid)):
                for x in range(len(gridEditor.grid[0])):
                    if gridIsAvailable(x, y, w, h):
                        return x, y
            return None, None
            
        # Returns True and an x,y (centered) coord for the given space. Marks that space used.
        def gridTryPlace(w, h):
            x, y = gridGetAvailable(w, h)
            if not x == None:
                for j in gridComputeRange(y, h):
                    for i in gridComputeRange(x, w):
                        gridEditor.grid[j][i] = None
                return True, x, y
            else:
                return False, None, None
            
        actualActIdsToAdd = [
            #PartyGlobals.ActivityIds.PartyJukebox,             # mut.ex: PartyJukebox40
            PartyGlobals.ActivityIds.PartyCannon,
            PartyGlobals.ActivityIds.PartyTrampoline,
            PartyGlobals.ActivityIds.PartyCatch,
            #PartyGlobals.ActivityIds.PartyDance,               # mut.ex: PartyDance20
            PartyGlobals.ActivityIds.PartyTugOfWar,
            PartyGlobals.ActivityIds.PartyFireworks,
            PartyGlobals.ActivityIds.PartyClock,
            PartyGlobals.ActivityIds.PartyJukebox40,
            PartyGlobals.ActivityIds.PartyDance20,
            PartyGlobals.ActivityIds.PartyCog,
        ]

        actualDecorIdsToAdd = [
            PartyGlobals.DecorationIds.BalloonAnvil,
            PartyGlobals.DecorationIds.BalloonStage,
            PartyGlobals.DecorationIds.Bow,
            PartyGlobals.DecorationIds.Cake,
            PartyGlobals.DecorationIds.Castle,
            PartyGlobals.DecorationIds.GiftPile,
            PartyGlobals.DecorationIds.Horn,
            PartyGlobals.DecorationIds.MardiGras,
            PartyGlobals.DecorationIds.NoiseMakers,
            PartyGlobals.DecorationIds.Pinwheel,
            PartyGlobals.DecorationIds.GagGlobe,
            PartyGlobals.DecorationIds.BannerJellyBean,
            PartyGlobals.DecorationIds.CakeTower,
        ]

        inviteTheme = PartyGlobals.InviteTheme.Birthday

        if (self.air.holidayManager.isHolidayRunning(ToontownGlobals.VICTORY_PARTY_HOLIDAY)):
            actualActIdsToAdd.remove(PartyGlobals.ActivityIds.PartyTrampoline)
            actualDecorIdsToAdd.remove(PartyGlobals.DecorationIds.BannerJellyBean)

            actualActIdsToAdd.extend([
                PartyGlobals.ActivityIds.PartyVictoryTrampoline,    # victory party
            ])

            actualDecorIdsToAdd.extend([
                PartyGlobals.DecorationIds.Hydra,                # 16: victory party
                PartyGlobals.DecorationIds.BannerVictory,        # 17: victory party
                PartyGlobals.DecorationIds.CannonVictory,        # 18: victory party
                PartyGlobals.DecorationIds.CogStatueVictory,     # 19: victory party
                PartyGlobals.DecorationIds.TubeCogVictory,       # 20: victory party
                PartyGlobals.DecorationIds.cogIceCreamVictory,   # 21: victory party
            ])

            inviteTheme = PartyGlobals.InviteTheme.VictoryParty

        if (self.air.holidayManager.isHolidayRunning(ToontownGlobals.VALENTINES_DAY)):
            actualActIdsToAdd.remove(PartyGlobals.ActivityIds.PartyTrampoline)
            actualActIdsToAdd.remove(PartyGlobals.ActivityIds.PartyJukebox40)
            actualActIdsToAdd.remove(PartyGlobals.ActivityIds.PartyDance20)
            actualActIdsToAdd.extend([
                PartyGlobals.ActivityIds.PartyValentineDance20,    # Valentoons
                PartyGlobals.ActivityIds.PartyValentineJukebox40,  # Valentoons
                PartyGlobals.ActivityIds.PartyValentineTrampoline, # Valentoons
            ])

            actualDecorIdsToAdd.remove(PartyGlobals.DecorationIds.BalloonAnvil)
            actualDecorIdsToAdd.remove(PartyGlobals.DecorationIds.BannerJellyBean)
            actualDecorIdsToAdd.extend([
                PartyGlobals.DecorationIds.BalloonAnvilValentine, # Valentoons
                PartyGlobals.DecorationIds.HeartBanner,           # Valentoons
                PartyGlobals.DecorationIds.HeartTarget,           # Valentoons
                PartyGlobals.DecorationIds.FlyingHeart,           # Valentoons
            ])

            inviteTheme = PartyGlobals.InviteTheme.Valentoons
        
        if (self.air.holidayManager.isHolidayRunning(ToontownGlobals.WINTER_DECORATIONS) or self.air.holidayManager.isHolidayRunning(ToontownGlobals.WACKY_WINTER_DECORATIONS)):
            actualActIdsToAdd.remove(PartyGlobals.ActivityIds.PartyCatch)
            actualActIdsToAdd.remove(PartyGlobals.ActivityIds.PartyTrampoline)
            actualActIdsToAdd.remove(PartyGlobals.ActivityIds.PartyCog)
            actualActIdsToAdd.extend([
                PartyGlobals.ActivityIds.PartyWinterCatch,      # Winter Parties
                PartyGlobals.ActivityIds.PartyWinterTrampoline, # Winter Parties
                PartyGlobals.ActivityIds.PartyWinterCog,        # Winter Parties
            ])

            actualDecorIdsToAdd.extend([
                PartyGlobals.DecorationIds.cogIceCreamWinter, # Winter Parties
                PartyGlobals.DecorationIds.StageWinter,       # Winter Parties
                PartyGlobals.DecorationIds.CogStatueWinter,   # Winter Parties
                PartyGlobals.DecorationIds.snowman,           # Winter Parties
                PartyGlobals.DecorationIds.snowDoodle         # Winter Parties
            ])

            inviteTheme = PartyGlobals.InviteTheme.Winter

        activities = []

        for itemId in actualActIdsToAdd:
            item = PartyGlobals.ActivityInformationDict[itemId]
            success, x, y = gridTryPlace(*item['gridsize'])
            
            if success:
                # item index, grid x, grid y, heading
                partyItem = (itemId, x, y, 0)
                activities.append(partyItem)

        decorations = []

        for itemId in actualDecorIdsToAdd:
            item = PartyGlobals.DecorationInformationDict[itemId]
            success, x, y = gridTryPlace(*item['gridsize'])
            if success:
                # item index, grid x, grid y, heading
                partyItem = (itemId, x, y, 0)
                decorations.append(partyItem)

        isPrivate = False
        
        self.air.partyManager.addPartyRequest(
            toon.doId,
            startTime.strftime("%Y-%m-%d %H:%M:%S"),
            endTime.strftime("%Y-%m-%d %H:%M:%S"),
            isPrivate,
            inviteTheme,
            activities,
            decorations,
            invitees,
            senderId=toon.doId,
        )
        # force an immediate check of which parties can start
        self.air.partyManager.forceCheckStart()
        return "Planning a party for {}. It starts when a party hat is free.".format(toon.getName())

class CheckPartyStart(MagicWord):
    administrative = True
    desc = "Checks right away which planned parties can start."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    needsToon = False

    def handleWord(self, invoker, avId, toon, *args):
        # force an immediate check of which parties can start
        self.air.partyManager.forceCheckStart()

class CanBuyParties(MagicWord):
    administrative = True
    desc = "Turns buying parties on or off for everyone."
    execLocation = MagicWordConfig.EXEC_LOC_SERVER
    needsToon = False

    def handleWord(self, invoker, avId, toon, *args):
        newValue = self.air.partyManager.toggleCanBuyParties()
        return "Set Can Buy Parties to {0}.".format(newValue)

# Instantiate all classes defined here to register them.
# A bit hacky, but better than the old system
for item in list(globals().values()):
    if isinstance(item, type) and issubclass(item, MagicWord):
        i = item()
