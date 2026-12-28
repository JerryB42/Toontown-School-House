"""What a player can tell a bot Toon in a whisper, and what it answers.

These are the numbers of SpeedChat lines. The words are in TTLocalizer.BotOrderWords.
"""
THINGS_TO_DO = FOLLOW, STOP, WAIT, HELP, FIGHT, BUILDING, TROLLEY, DANCE = tuple(range(30500, 30508))

# One for each gag track in the order of the game, then the gags that the player plays, then any gags.
GAG_ORDERS = tuple(range(30508, 30517))
MATCH_ORDER, ANY_ORDER = GAG_ORDERS[-2:]
MATCH = -1  # Instead of a track.
# Which Cog to attack, in the order in which they came into the fight. The first one stands on the right.
COG_ORDERS = tuple(range(30560, 30564))
ORDERS = THINGS_TO_DO + GAG_ORDERS + COG_ORDERS

(BEHIND_YOU, SEE_YOU, WAITING, TO_YOUR_FIGHT, NO_FIGHT, FIGHT_FULL, ALREADY_THERE, GET_COG, NO_COG, KNOW_BUILDING, NO_BUILDING,
 KNOW_TROLLEY, NO_TROLLEY, AFTER_FIGHT, AFTER_THIS, COMING, NO_WAY, NOT_WITH_YOU, TOO_HURT) = range(30520, 30539)

# Its answers, in the order of the GAG_ORDERS.
GAG_ANSWERS = tuple(range(30540, 30549))
NO_SUCH_GAGS, OUT_OF_GAGS = 30549, 30550
