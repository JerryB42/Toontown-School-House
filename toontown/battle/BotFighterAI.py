"""How a bot Toon plays its part of a fight: picks gags that go with the others', heals, and runs when it has to."""
import random

from toontown.battle.BattleBase import (CLIENT_INPUT_TIMEOUT, NO_ATTACK, NO_TRAP, PASS, TOON_LVL_COL, TOON_TGT_COL,
                                        TOON_TRACK_COL, UN_ATTACK, attackAffectsGroup)
from toontown.toon import BotOrders
from toontown.toonbase.ToontownBattleGlobals import (DROP_TRACK, HEAL_TRACK, LAST_REGULAR_GAG_LEVEL, LURE_TRACK,
                                                     SOUND_TRACK, SQUIRT_TRACK, THROW_TRACK, TRAP_TRACK, getAvPropDamage)

HITTING_TRACKS = (SOUND_TRACK, THROW_TRACK, SQUIRT_TRACK, DROP_TRACK)
NEED_HEALING = (1414, 410)
NEED_GAGS = (1413,)
GOTTA_GO = (207, 202, 805)
CHEERS = (1401, 1402, 1406, 1416, 1521, 1554)
PLAYS_ALONG = 0.75  # How often it plays the kind of gag that a player in its fight plays.


class BotFighterAI:
    def __init__(self, toon, bots):
        self.toon = toon
        self.bots = bots
        self.state = None
        self.since = 0
        self.playersDone = None
        self.passes = 0
        self.ranAway = False
        self.playersTracks = {}  # What the players played last.
        self.__newRound(0)

    def __newRound(self, now):
        self.pick = None
        self.pickAt = now + random.uniform(0.8, 2.2)
        self.seen = None
        self.playsAlong = random.random() < PLAYS_ALONG

    def think(self, battle, now):
        state = battle.fsm.getCurrentState().getName()
        if state != self.state:
            self.state, self.since = state, now
            self.playersDone = None
            self.__newRound(now)
            if state == 'WaitForInput' and random.random() < 0.12:
                self.toon.say(CHEERS, 0.5)
        if state != 'WaitForInput' or self.ranAway:
            return
        if self.toon.doId not in battle.activeToons or battle.ignoreResponses:
            return
        if battle.responses.get(self.toon.doId):
            return
        players = [toonId for toonId in battle.activeToons if self.bots.isPlayer(toonId)]
        picks = self.__picksOf(battle, players)
        if self.pick and picks != self.seen:
            # A player picked something else, so it thinks again.
            self.seen = picks
            self.pickAt = now + random.uniform(0.5, 1.3)
        with self.toon.air.actingAs(self.toon.doId):
            if self.pickAt is not None and now >= self.pickAt:
                self.pickAt = None
                if self.pick is None and self.__shouldRun(battle) and battle.isRunable():
                    self.ranAway = True
                    battle.toonRequestRun()
                    return
                self.seen = picks
                self.pick = self.choose(battle)
                if players and self.pick[0] != PASS:
                    battle.requestPick(*self.pick)
            elif self.pickAt is None and self.__isTime(battle, players, now):
                if not self.__isStillGood(battle):
                    self.pick = self.choose(battle)
                self.passes = self.passes + 1 if self.pick[0] == PASS else 0
                battle.requestAttack(*self.pick)

    def __picksOf(self, battle, players):
        """What the players picked so far, and what this Toon was asked to play and to attack."""
        picks = [self.toon.gagAsk, self.toon.cogAsk]
        for toonId in players:
            attack = battle.toonAttacks.get(toonId)
            if attack and 0 <= attack[TOON_TRACK_COL] <= DROP_TRACK:
                self.playersTracks[toonId] = attack[TOON_TRACK_COL]
                picks.append((toonId, attack[TOON_TRACK_COL], attack[TOON_LVL_COL], attack[TOON_TGT_COL]))
        return picks

    def __isStillGood(self, battle):
        track, level, target = self.pick
        if track == PASS or target == -1:
            return True
        return target in (battle.activeToons if track == HEAL_TRACK else [cog.doId for cog in battle.activeSuits])

    def __isTime(self, battle, players, now):
        """A moment after all the players locked in their gags. What they see picked until then can still change."""
        if [toonId for toonId in players if not battle.responses.get(toonId)]:
            self.playersDone = None
            return now > self.since + CLIENT_INPUT_TIMEOUT + 2
        if self.playersDone is None:
            self.playersDone = now + random.uniform(0.3, 0.9)
        return now > max(self.playersDone, self.since + 1.2)

    def __shouldRun(self, battle):
        if not battle.streetBattle:
            if self.toon.getHp() < self.toon.getMaxHp() * 0.4:
                self.toon.say(NEED_HEALING)
            return False  # There is no way out of a building.
        # Always keep a place for another player.
        others = [toonId for toonId in battle.toons if self.bots.isBot(toonId)]
        if len(battle.toons) >= 4 and others[-1] == self.toon.doId:
            self.toon.say(GOTTA_GO)
            return True
        if self.passes >= 2:
            self.toon.say(NEED_GAGS)
            return True
        laff = self.toon.getHp() / max(self.toon.getMaxHp(), 1)
        if laff < 0.5:
            self.toon.say(NEED_HEALING)
        return laff < 0.25 and random.random() < 0.6

    # ---- picking a gag

    def gags(self, track):
        inventory = self.toon.inventory
        return [level for level in range(LAST_REGULAR_GAG_LEVEL + 1) if inventory.numItem(track, level) > 0]

    def damage(self, toon, track, level):
        return getAvPropDamage(track, level, toon.experience.getExp(track))

    def choose(self, battle):
        track, asked = self.__trackFor(battle)
        cogId = self.__cogFor(battle)
        choice = self.__play(battle, track, True, cogId) if asked else None
        if choice is None and cogId:
            choice = self.__hit(battle, track, cogId)
        if choice is None:
            choice = self.__heal(battle)
        if choice is None and track is not None and not asked:
            choice = self.__play(battle, track, False)
        return choice or self.__attack(battle) or (PASS, -1, -1)

    def __trackFor(self, battle):
        """The kind of gag that a player asked for, or else the kind that a player in the fight plays."""
        if self.toon.gagAsk and self.toon.gagAsk[0] in battle.activeToons:
            playerId, track = self.toon.gagAsk
            return (self.playersTracks.get(playerId) if track == BotOrders.MATCH else track), True
        tracks = [self.playersTracks[toonId] for toonId in battle.activeToons if toonId in self.playersTracks]
        return (tracks[0] if tracks and self.playsAlong else None), False

    def __cogFor(self, battle):
        """The Cog that a player asked it to attack, as long as both are in the fight."""
        if self.toon.cogAsk:
            playerId, cogId = self.toon.cogAsk
            if playerId in battle.activeToons and cogId in [cog.doId for cog in battle.activeSuits]:
                return cogId
        return None

    def __hit(self, battle, track, cogId):
        """A gag for this one Cog, of the kind that a player plays if that can be."""
        tracks = [THROW_TRACK, SQUIRT_TRACK]
        random.shuffle(tracks)
        tracks.append(DROP_TRACK)
        if track in tracks:
            tracks.sort(key=lambda other: other != track)
        for other in tracks:
            choice = self.__play(battle, other, True, cogId)
            if choice:
                return choice
        return None

    def __others(self, battle):
        """What the other Toons do in this round, as far as it can be seen."""
        attacks = []
        for toonId, attack in battle.toonAttacks.items():
            toon = self.toon.air.doId2do.get(toonId)
            if toonId != self.toon.doId and toon is not None and 0 <= attack[TOON_TRACK_COL] <= DROP_TRACK:
                attacks.append((toon, attack[TOON_TRACK_COL], attack[TOON_LVL_COL], attack[TOON_TGT_COL]))
        return attacks

    def __play(self, battle, track, asked, cogId=None):
        """A gag of this track, for this Cog if there is one. None when it has none, or when it would be wasted."""
        levels = self.gags(track) if track is not None else []
        cogs = [cog.doId for cog in battle.activeSuits]
        if not levels or not cogs:
            return None
        if track == HEAL_TRACK:
            return self.__healWith(battle, levels, 1 if asked else 0.8)
        others, left = self.__others(battle), self.__healthLeft(battle)
        lured = {cog.doId for cog in battle.luredSuits}
        busy = {target for toon, other, level, target in others if other == track}
        if track == LURE_TRACK:
            free = [cogId for cogId in cogs if cogId not in lured and cogId not in busy]
            if not free or cogId and cogId not in free or [1 for toon, other, level, target in others if other == LURE_TRACK and attackAffectsGroup(other, level)]:
                return None
            level = random.choice(levels[-2:])
            return track, level, -1 if attackAffectsGroup(track, level) else cogId or max(free, key=left.get)
        if track == TRAP_TRACK:
            free = [cogId for cogId in cogs if cogId not in lured and cogId not in busy
                    and battle.battleCalc.getSuitTrapType(cogId) == NO_TRAP]
            if not free or cogId and cogId not in free:
                return None
            return track, levels[-1], cogId or max(free, key=left.get)
        if track == SOUND_TRACK:
            return None if lured and not asked else (track, levels[-1], -1)
        if track == DROP_TRACK:
            if [1 for toon, other, level, target in others if other == LURE_TRACK and attackAffectsGroup(other, level)]:
                return None
            luring = {target for toon, other, level, target in others if other == LURE_TRACK}
            cogs = [cogId for cogId in cogs if cogId not in lured and cogId not in luring]
            if not cogs or cogId and cogId not in cogs:
                return None
        # Gags of the same kind on the same Cog do extra damage together.
        together = [target for toon, other, level, target in others
                    if other == track and target in cogs and left[target] > 0 and self.bots.isPlayer(toon.doId)]
        standing = [cogId for cogId in cogs if left[cogId] > 0]
        target = cogId or (together[0] if together else min(standing or cogs, key=left.get))
        return track, self.__levelFor(track, levels, max(left[target], 1)), target

    def __levelFor(self, track, levels, need):
        enough = [level for level in levels if self.damage(self.toon, track, level) >= need]
        level = enough[0] if enough else levels[-1]
        # Players do not always count it out either.
        if level > levels[0] and random.random() < 0.2:
            level = levels[levels.index(level) - 1]
        return level

    def __healthLeft(self, battle):
        """How much health each Cog has after what the others do."""
        left = {cog.doId: cog.getHP() for cog in battle.activeSuits}
        for toon, track, level, target in self.__others(battle):
            if track in HITTING_TRACKS:
                for cogId in left if attackAffectsGroup(track, level) else [target]:
                    if cogId in left:
                        left[cogId] -= self.damage(toon, track, level)
        return left

    def __heal(self, battle):
        levels = self.gags(HEAL_TRACK)
        if not levels or random.random() > 0.85:
            return None
        return self.__healWith(battle, levels, 0.5)

    def __healWith(self, battle, levels, below):
        """Heals the others that have less than this part of their Laff points."""
        friends = [self.toon.air.doId2do.get(toonId) for toonId in battle.activeToons if toonId != self.toon.doId]
        hurt = [toon for toon in friends if toon and toon.getHp() < toon.getMaxHp() * below]
        if not hurt:
            return None
        worst = min(hurt, key=lambda toon: toon.getHp() / max(toon.getMaxHp(), 1))
        groups = [level for level in levels if attackAffectsGroup(HEAL_TRACK, level)]
        singles = [level for level in levels if level not in groups]
        if groups and (len(hurt) > 1 or not singles):
            return HEAL_TRACK, groups[-1], -1
        return HEAL_TRACK, singles[-1], worst.doId

    def __attack(self, battle):
        cogs = battle.activeSuits[:]
        if not cogs:
            return None
        left = self.__healthLeft(battle)
        tracks = {track for toon, track, level, target in self.__others(battle)}
        lured = {cog.doId for cog in battle.luredSuits}

        if (len(cogs) > 1 and len(battle.activeToons) > 1 and not lured and not tracks & {LURE_TRACK, SOUND_TRACK}
                and self.gags(LURE_TRACK) and random.random() < 0.3):
            level = random.choice(self.gags(LURE_TRACK)[-2:])
            return LURE_TRACK, level, -1 if attackAffectsGroup(LURE_TRACK, level) else max(left, key=left.get)
        if (len(cogs) > 1 and not lured and LURE_TRACK not in tracks and self.gags(SOUND_TRACK)
                and random.random() < 0.3 + 0.15 * len(cogs)):
            return SOUND_TRACK, self.gags(SOUND_TRACK)[-1], -1

        standing = {cogId: hp for cogId, hp in left.items() if hp > 0}
        target = min(standing, key=standing.get) if standing else max(cogs, key=lambda cog: cog.getHP()).doId
        need = max(left[target], 1)
        choices = [(track, self.gags(track)) for track in (THROW_TRACK, SQUIRT_TRACK) if self.gags(track)]
        if self.gags(DROP_TRACK) and target not in lured and LURE_TRACK not in tracks and random.random() < 0.25:
            choices = [(DROP_TRACK, self.gags(DROP_TRACK))]
        if not choices:
            return None
        track, levels = random.choice(choices)
        return track, self.__levelFor(track, levels, need), target
