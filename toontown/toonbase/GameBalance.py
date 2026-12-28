"""Every number that sets how fast Toontown plays, in one place.

Change a number, then restart the server and the game. Both read this file, so players need the same copy as the server.
"""

# --- Healing ---------------------------------------------------------------------------------------------------------
# In a playground a Toon gets HEAL_SHARE of its full laff back every HEAL_SECONDS (never less than 1 laff).
HEAL_SECONDS = 10.0
HEAL_SHARE = 0.03

# --- Cogs on the streets ---------------------------------------------------------------------------------------------
# The fewest and most Cogs walking a street. Streets that already had more keep what they had.
STREET_FEWEST_COGS = 5
STREET_MOST_COGS = 12

# --- ToonTasks -------------------------------------------------------------------------------------------------------
# Tier: how many times smaller its big numbers get. 14 to 17 are the four Dreamland tiers, 49 is after the last suit.
TASK_CUTS = {14: 2, 15: 3, 16: 4, 17: 5, 49: 3}
# Tasks that ask for this many or fewer stay as they were.
TASK_SMALL = {'cogs': 10, 'buildings': 3, 'places': 2, 'bosses': 1}
# None of these tasks ever asks for more than this.
TASK_MOST = {'cogs': 200, 'buildings': 15, 'places': 8, 'bosses': 3}

# --- Cog suits -------------------------------------------------------------------------------------------------------
# Merits, Cogbucks, jury notices and stock options from every Cog are multiplied by this.
MERIT_BONUS = 2
# What each level of a department's top suit costs, compared with before.
TOP_SUIT_COST = 0.5

# --- Waiting ---------------------------------------------------------------------------------------------------------
# Seconds an elevator waits: Cog buildings and small places, then the four bosses and the D.A. offices.
ELEVATOR_SECONDS = 8.0
BOSS_ELEVATOR_SECONDS = 15.0
# The longest a catalog delivery takes, in minutes.
SLOWEST_DELIVERY = 3

# --- Invasions -------------------------------------------------------------------------------------------------------
RANDOM_INVASIONS = True
# Minutes of peace between two invasions, and how many Cogs come (300 Cogs last about 6 minutes).
INVASION_PEACE = (25, 60)
INVASION_COGS = (300, 900)
# How many invasions out of 100 are Skelecogs.
SKELECOG_INVASIONS = 12

# --- Fish Bingo ------------------------------------------------------------------------------------------------------
# The cards (0 normal, 1 corners, 2 diagonals, 3 three ways, 4 blockout) and how often each one comes.
BINGO_CARDS = ((0, 40), (1, 25), (2, 15), (3, 12), (4, 8))
# Squares that are already marked, by the number of Toons fishing at the pond.
BINGO_FREE_SQUARES = {1: 6, 2: 4, 3: 2}
# A blockout card needs at least this many Toons at the pond.
BINGO_BLOCKOUT_TOONS = 3

# --- Silly Meter -----------------------------------------------------------------------------------------------------
# Cogs that Toons defeat for each of its 12 steps, and how long the double gag experience lasts once it is full.
SILLY_COGS_PER_STEP = 10
SILLY_REWARD_MINUTES = 30

# --- Fights ----------------------------------------------------------------------------------------------------------
# Fight speeds a player can pick. The first one is the default.
FIGHT_SPEEDS = (1.0, 1.5, 2.0)

# --- Small groups ----------------------------------------------------------------------------------------------------
# Cog buildings were made for four Toons and the bosses for eight. Groups that are not listed get the full thing.
# Toons in the building: how much of the usual Cogs are in there, and how many of them fight at once.
BUILDING_GROUPS = {1: (0.6, 2), 2: (0.75, 3), 3: (0.9, 4)}
# Toons at a boss: how much of its Cogs come, how many of those fight each half of the group at once, how many times
# harder the Toons hit the boss, and how hard the boss hits them.
BOSS_GROUPS = {1: (0.3, 2, 3, 0.6), 2: (0.45, 2, 2, 0.75), 3: (0.6, 3, 1.5, 0.9)}

# --- Bot Toons -------------------------------------------------------------------------------------------------------
# Toons that the server plays. They come out on these streets while a player is there.
BOT_STREETS = (2100, 2200, 2300, 1100, 1200, 1300, 5100, 5200, 5300, 4100, 4200, 4300, 3100, 3200, 3300, 9100, 9200)
# They are in these playgrounds too, and this many times as many as on a street.
BOT_PLAYGROUNDS = (2000, 1000, 5000, 4000, 3000, 9000)
BOT_HEADQUARTERS = (11000, 11100, 11200, 12000, 12100, 13000, 13100, 13200, 10000, 10100)
BOT_CROWD = 1.6
# How many are near a player for each choice in the admin panel, the choice for a new server, and the most on a street.
BOT_TOONS = {'Off': 0, 'Few': 2, 'Normal': 4, 'Many': 7}
BOT_LEVEL = 'Normal'
BOT_MOST = 10
# How many different ones each neighborhood has. A player does not meet the same one again until they have met most of
# the others.
BOT_FRIEND_GROWS = 50  # So many Laff points a bot friend can gain, one for every two fights won together.
BOT_FIRST_ID = 90000000  # Every bot Toon always has the same number: this plus its place in the cast.
BOT_CAST = 300
# Their laff in each neighborhood: the lowest, the highest and the most common. Their gags grow with it.
# In this order: Toontown Central, Moonlight Dock, Blossom Gardens, Melodyland, The Brrrgh, Dreamland, and
# the Sellbot, Cashbot, Lawbot and Bossbot Headquarters.
BOT_LAFF = {2000: (15, 34, 20), 1000: (25, 52, 34), 5000: (34, 64, 45), 4000: (45, 78, 58), 3000: (60, 95, 75),
            9000: (80, 125, 98), 11000: (52, 84, 66), 12000: (72, 106, 87), 13000: (87, 120, 102), 10000: (104, 137, 118)}
# Minutes one stays before it goes home.
BOT_STAY = (4, 9)
# How many fights with Cogs they have without a player at the same time on one street.
BOT_FIGHTS = 3
# They never take a Cog that is so close to a player, in feet, unless that player is already in a fight.
BOT_COG_DISTANCE = 32
# How often they run to a place near a player, and not anywhere on the street. 0 is never and 1 is always.
BOT_NEAR_PLAYERS = 0.6
# During an invasion this many times as many come, and they have this many times as many fights.
BOT_INVASION = 1.8


def cutTask(kind, amount, tier):
    """How many Cogs, buildings, places or bosses a ToonTask asks for."""
    if tier not in TASK_CUTS or amount <= TASK_SMALL[kind]:
        return amount
    amount = max(TASK_SMALL[kind], min(TASK_MOST[kind], amount / TASK_CUTS[tier]))
    return int(5 * round(amount / 5)) if amount >= 20 else int(round(amount))


HOME_FIRST_ID = 90500000  # The other Toons of a player, who run around their estate.
HOME_NUMBERS = 100000


def isHomeToonId(toonId):
    return HOME_FIRST_ID <= toonId < HOME_FIRST_ID + HOME_NUMBERS


def isBotId(toonId):
    return BOT_FIRST_ID <= toonId < BOT_FIRST_ID + 1000 * len(BOT_LAFF)


def buildingGroup(numToons):
    return BUILDING_GROUPS.get(max(1, numToons), (1, 4))


def bossGroup(numToons):
    return BOSS_GROUPS.get(max(1, numToons), (1, 4, 1, 1))


def healAmount(maxHp):
    return max(1, int(round(maxHp * HEAL_SHARE)))


def deliveryMinutes(minutes):
    return min(minutes, SLOWEST_DELIVERY if minutes > 60 else 1)
