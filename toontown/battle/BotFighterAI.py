"""How a bot Toon plays its part of a fight: picks gags that go with the others', heals, and runs when it has to."""
import random

from toontown.battle.BattleBase import (NO_ATTACK, PASS, TOON_LVL_COL, TOON_TGT_COL, TOON_TRACK_COL, UN_ATTACK,
                                        attackAffectsGroup)
from toontown.toonbase.ToontownBattleGlobals import (DROP_TRACK, HEAL_TRACK, LAST_REGULAR_GAG_LEVEL, LURE_TRACK,
                                                     SOUND_TRACK, SQUIRT_TRACK, THROW_TRACK, getAvPropDamage)

HITTING_TRACKS = (SOUND_TRACK, THROW_TRACK, SQUIRT_TRACK, DROP_TRACK)
NEED_HEALING = (1414, 410)
NEED_GAGS = (1413,)
GOTTA_GO = (207, 202, 805)
CHEERS = (1401, 1402, 1406, 1416, 1521, 1554)


class BotFighterAI:
    def __init__(self, toon, bots):
        self.toon = toon
        self.bots = bots
        self.state = None
        self.since = 0
        self.patience = 0
        self.playersDone = None
        self.passes = 0
        self.ranAway = False

    def think(self, battle, now):
        state = battle.fsm.getCurrentState().getName()
        if state != self.state:
            self.state, self.since = state, now
            self.patience = random.uniform(3, 7)
            self.playersDone = None
            if state == 'WaitForInput' and random.random() < 0.12:
                self.toon.say(CHEERS, 0.5)
        if state != 'WaitForInput' or self.ranAway:
            return
        if self.toon.doId not in battle.activeToons or battle.ignoreResponses:
            return
        if battle.responses.get(self.toon.doId):
            return
        if not self.__isTime(battle, now):
            return
        with self.toon.air.actingAs(self.toon.doId):
            if self.__shouldRun(battle) and battle.isRunable():
                self.ranAway = True
                battle.toonRequestRun()
            else:
                battle.requestAttack(*self.choose(battle))

    def __isTime(self, battle, now):
        """A moment after the players picked, or after a while when they are still thinking."""
        waiting = [toonId for toonId in battle.activeToons
                   if self.bots.isPlayer(toonId) and not battle.responses.get(toonId)]
        if waiting:
            self.playersDone = None
            return now > self.since + self.patience
        if self.playersDone is None:
            self.playersDone = now + random.uniform(0.4, 1.2)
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
        choice = self.__heal(battle) or self.__attack(battle)
        if choice:
            self.passes = 0
            return choice
        self.passes += 1
        return PASS, -1, -1

    def __heal(self, battle):
        levels = self.gags(HEAL_TRACK)
        friends = [self.toon.air.doId2do.get(toonId) for toonId in battle.activeToons if toonId != self.toon.doId]
        hurt = [toon for toon in friends if toon and toon.getHp() < toon.getMaxHp() * 0.5]
        if not levels or not hurt or random.random() > 0.85:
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
        left = {cog.doId: cog.getHP() for cog in cogs}
        tracks = set()
        for toonId, attack in battle.toonAttacks.items():
            track, level, target = attack[TOON_TRACK_COL], attack[TOON_LVL_COL], attack[TOON_TGT_COL]
            toon = self.toon.air.doId2do.get(toonId)
            if toonId == self.toon.doId or toon is None or track in (NO_ATTACK, PASS, UN_ATTACK):
                continue
            tracks.add(track)
            if track in HITTING_TRACKS:
                for cogId in left if attackAffectsGroup(track, level) else [target]:
                    if cogId in left:
                        left[cogId] -= self.damage(toon, track, level)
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
        enough = [level for level in levels if self.damage(self.toon, track, level) >= need]
        level = enough[0] if enough else levels[-1]
        # Players do not always count it out either.
        if level > levels[0] and random.random() < 0.2:
            level = levels[levels.index(level) - 1]
        return track, level, target
