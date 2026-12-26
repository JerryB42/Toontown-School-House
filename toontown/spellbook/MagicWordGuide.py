"""What the admin panel shows about every Magic Word: its group, and the choices for its arguments."""
from otp.otpbase import OTPGlobals

from toontown.ai import AdminActions
from toontown.ai.HolidayManagerAI import HOLIDAYS
from toontown.ai.WorldActions import cogName
from toontown.spellbook.MagicWordConfig import *
from toontown.spellbook.MagicWordIndex import magicWordIndex
from toontown.suit import SuitDNA
from toontown.toon import NPCToons
from toontown.toonbase import TTLocalizer

GROUPS = {
    'Laff and powers': 'SetHP SetMaxHP MaxToon ToggleImmortal ToggleGod ToggleInstaKill ToggleUnlimitedGags '
                       'SetAlwaysHitCogs ToggleGhost ToggleRun SetSpeed SetGravity',
    'Gags': 'SetInventory SetTracks SetTrackAccess SetExp TrackBonus Pouch GivePies',
    'Beans and items': 'SetBeans SetMaxBeans SetEmblems SetTickets SetSos SetUnites SetPinkSlips RestockSummons Catalog '
                       'InstaDelivery',
    'Tasks and phrases': 'QuestTier SetQP SetTaskCarryLimit UnlockEmotes UnlockTricks Phrase SetTrophyScore',
    'Cog disguises': 'SetCogSuit Merits',
    'Looks': 'SetName SetHat SetGlasses SetBackpack SetShoes ClearAccessories SetCEIndex SetMuzzle SetEyes '
             'SetNametagStyle SetNametagType ToggleGM SetGM SetPlayRate',
    'Going places': 'Teleport GlobalTP GetZone GetPos SetPos GetH SetH ToggleCollisionsOff ToggleCollisionsOn',
    'Cogs and holidays': 'SpawnCog SpawnBuilding SpawnFO FreeBldg SpawnInvasion InvasionStatus StartHoliday EndHoliday '
                         'DisableGoons',
    'Battles and bosses': 'SkipMovie SkipVP StunVP SkipCFO HitCFO SkipCJ FillJury SkipCEO FeedDiners EndMaze RevealMap '
                          'EndFlying',
    'Fishing and gardens': 'SetFishingRod SetFishingBucket MaxGarden GrowFlowers PickAllFlowers FlowerAll GrowTrees '
                           'PickTrees RestockFlowerSpecials MaxDoodle',
    'Games and parties': 'AbortGame WinGame GardenGame LeaveRace CreateParty CheckPartyStart CanBuyParties',
    'Players': 'Kick Message SetAccessLevel GetAccess GetAccId GetAvId TrueFriend',
    'Screen and testing': 'ToggleOobe ToggleOobeCull ToggleWire ToggleTextures ToggleFPS Aspect2D ToggleSleeping '
                          'PrintChildren Ping Help',
}
# Hard to undo, so the panel asks first.
ASK = ('MaxToon', 'SetTracks', 'SetTrackAccess', 'SetExp', 'QuestTier', 'SetCogSuit', 'ClearAccessories', 'MaxGarden',
       'SetAccessLevel', 'Kick')

# What the panel writes above the boxes, where the name of an argument alone is not clear.
LABELS = {
    'amt': 'Amount', 'avIdShort': "Friend's number", 'corp': 'Kind of Cog', 'h': 'Degrees', 'hood': 'Place', 'hp': 'Laff',
    'id': 'Number', 'leftOutTrack': 'Leave out', 'missingTrack': 'Leave out', 'maxBeans': 'Most beans',
    'maxhp': 'Most laff', 'override': 'Even while driving', 'playRate': 'Speed', 'rodVal': 'Rod', 'suit': 'Cog',
    'suitName': 'Cog', 'tankVal': 'Fish', 'textureId': 'Color number', 'track': 'Gag track', 'val': 'Amount',
    'zoneId': 'Zone', 'specialSuit': 'Version', 'duration': 'Minutes', 'command': 'Do what',
}
SPECIAL_LABELS = {
    'SetTrackAccess': ['Toon-Up', 'Trap', 'Lure', 'Sound', 'Throw', 'Squirt', 'Drop'],
    'StartHoliday': ['Holiday'], 'EndHoliday': ['Holiday'], 'SetGM': ['Icon', 'Show rank as name'],
    'SetMuzzle': ['Mouth'], 'SetEyes': ['Eyes'], 'SetQP': ['Task number'], 'SetCEIndex': ['Effect'],
    'SetNametagType': ['Color'], 'SetCogSuit': ['Disguise', 'Cog'], 'GivePies': ['Pie'], 'Phrase': ['Phrase number'],
    'SetName': ['New name'],
}


def label(name, place, argument):
    special = SPECIAL_LABELS.get(name, [])
    if place < len(special):
        return special[place]
    spaced = ''.join(' ' + letter if letter.isupper() else letter for letter in argument)
    return LABELS.get(argument) or spaced.capitalize()


def named(names, first=0):
    return [[str(number), name] for number, name in enumerate(names, first)]


def plain(names):
    return [[name, name.capitalize()] for name in names]


COGS = [[name, cogName(name)] for name in SuitDNA.suitHeadTypes]
GAG_NAMES = ['Toon-Up', 'Trap', 'Lure', 'Sound', 'Throw', 'Squirt', 'Drop']
GAGS = [[name.lower().replace('-', ''), name] for name in GAG_NAMES]
CORPS = [[corp, corp.capitalize()] for corp in ('bossbot', 'lawbot', 'cashbot', 'sellbot')]
HAVE = [['1', 'Has it'], ['0', 'Does not have it']]
YES = [['yes', 'Yes'], ['no', 'No']]
RUNNING = [[str(number), name] for number, (name, *_) in HOLIDAYS.items()]


def rounds(*names):
    return [['next', 'The next round']] + [[name, 'Round ' + name] for name in names]


CHOICES = {
    'MaxToon': [[['', 'None, give them all']] + GAGS],
    'SetTracks': [[['', 'None, give them all']] + GAGS],
    'SetTrackAccess': [HAVE] * 7,
    'SetExp': [[['all', 'Every track they have'], ['max', 'Max out every track']] + GAGS],
    'SetInventory': [[['restock', 'Fill up'], ['reset', 'Empty']], [], [['-1', 'Every track']] + named(GAG_NAMES)],
    'TrackBonus': [named(GAG_NAMES) + [['8', 'Every track they have']]],
    'GrowTrees': [GAGS],
    'PickTrees': [GAGS],
    'GivePies': [named(['Cupcake', 'Fruit pie slice', 'Cream pie slice', 'Whole fruit pie', 'Whole cream pie',
                        'Birthday cake', 'Wedding cake', 'Evidence']) + [['-1', 'Take their pies away']]],
    'SetSos': [[], sorted([name, name] for name in {TTLocalizer.NPCToonNames[npcId] for npcId in NPCToons.npcFriends})],
    'Teleport': [[['', 'Let them pick']] + [[code, place] for place, code in AdminActions.PLACES.items()]],
    'SpawnCog': [COGS, [], [['0', 'Normal'], ['1', 'Skelecog'], ['2', 'Version 2.0']]],
    'SpawnBuilding': [COGS],
    'SpawnFO': [[['s', 'Sellbot'], ['l', 'Lawbot']]],
    'SpawnInvasion': [[['start', 'Start'], ['stop', 'Stop']], COGS, [], YES],
    'SetFishingRod': [named(['Twig', 'Bamboo', 'Hardwood', 'Steel', 'Gold'])],
    'StartHoliday': [RUNNING],
    'EndHoliday': [RUNNING],
    'SkipVP': [rounds('three')],
    'SkipCFO': [rounds('two')],
    'SkipCJ': [rounds('two', 'three')],
    'SkipCEO': [rounds('two', 'three', 'four')],
    'SetCogSuit': [CORPS, [['nosuit', 'Take it away']] + COGS],
    'Merits': [CORPS],
    'SetNametagStyle': [[['basic', 'Basic']] + [[name.lower(), name] for name in TTLocalizer.NametagFontNames]],
    'SetMuzzle': [named(['Normal', 'Angry', 'Sad', 'Smiling', 'Laughing', 'Surprised'])],
    'SetEyes': [named(['Normal', 'Sad', 'Angry', 'Closed'])],
    'SetNametagType': [[['0', 'Normal'], ['1', 'Shopkeeper'], ['3', 'Cog']]],
    'SetGM': [[['0', 'No icon']] + named(TTLocalizer.GM_NAMES, 1), YES],
    'SetGravity': [[], YES],
    'SetH': [[], [['', 'The whole toon'], ['head', 'Head'], ['torso', 'Body'], ['legs', 'Legs']]],
    'SetCEIndex': [named(['Normal', 'Big head', 'Small head', 'Big legs', 'Small legs', 'Big toon', 'Small toon',
                          'Flat portrait', 'Flat profile', 'Transparent', 'No color', 'Invisible', 'Pumpkin', 'Big white',
                          'Snowman', 'Green toon', 'Ghost'])],
    'SetAccessLevel': [[[rank.lower(), rank] for rank in OTPGlobals.RANKS if rank != 'Owner']],
}


def describe():
    groups = {name: group for group, names in GROUPS.items() for name in names.split()}
    words = {info['classname']: info for info in magicWordIndex.values()}
    listed = []
    for name, info in words.items():
        choices = CHOICES.get(name, [])
        listed.append({
            'name': name,
            'aliases': [alias for alias in info['aliases'] if alias != name.lower()],
            'about': info['desc'],
            'group': groups[name],
            'rank': OTPGlobals.getRankName(info['access']),
            'inGame': info['execLocation'] == EXEC_LOC_CLIENT,
            'needsToon': info['needsToon'],
            'ask': name in ASK,
            'arguments': [{
                'name': label(name, place, argument[ARGUMENT_NAME]),
                'kind': argument[ARGUMENT_TYPE].__name__,
                'needed': argument[ARGUMENT_REQUIRED],
                'usual': '' if argument[ARGUMENT_REQUIRED] else str(argument[ARGUMENT_DEFAULT]),
                'choices': choices[place] if place < len(choices) else [],
            } for place, argument in enumerate(info['args'])],
        })
    return {'groups': list(GROUPS), 'words': sorted(listed, key=lambda word: word['name'].lower())}
