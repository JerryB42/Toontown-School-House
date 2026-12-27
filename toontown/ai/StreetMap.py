"""Where Toons can walk on a street: every open spot, how high it is, and the shop doors and tunnels around it.

The maps in streetmaps/ were made once by walking over the street's real floors and walls. The server itself never
loads the street, so a street without a map cannot have bot Toons.
"""
import base64
import heapq
import json
import math
import os
import random
import struct
import zlib

from panda3d.core import Point3

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'streetmaps')
NOTHING = -32768
STEP = 130  # The highest step up or down on streets, in hundredths of a foot. Playgrounds name their own.
ROOMY = 4
SIDES = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
         (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142))


def hasMap(streetId):
    return os.path.exists(os.path.join(FOLDER, '%d.json' % streetId))


class Door:
    def __init__(self, block, pos, heading, index=0):
        self.block = block
        self.index = index  # Toon HQ has two doors.
        self.pos = pos
        self.heading = heading

    def out(self, feet, side=0):
        """A spot that many feet in front of the door."""
        angle = math.radians(self.heading)
        return Point3(self.pos[0] + math.sin(angle) * feet + math.cos(angle) * side,
                      self.pos[1] - math.cos(angle) * feet + math.sin(angle) * side, self.pos[2])


class Stairs:
    """The ground of a place with an upper floor, for one Toon. The map only knows the lower one."""

    def __init__(self, ground):
        self.ground, self.corners = ground, ground.stairs
        self.isOn = self.goesUp = False
        self.nearest, self.pos = ground.nearest, ground.pos

    def route(self, start, end, taste=None):
        self.goesUp = self.ground.isUpstairs(end)
        if not self.isOn:
            if not self.goesUp:
                return self.ground.route(start, end, taste)
            return self.ground.route(start, self.corners[0], taste) + self.corners[1:] + [Point3(*end)]
        at = self.__where(start)[0]
        if self.goesUp:
            return self.corners[at + 1:-1] + [Point3(*end)]
        return self.corners[at::-1] + self.ground.route(self.corners[0], end, taste)

    def __where(self, pos):
        """The part of the stairs that is closest, and how high it is there."""
        found = []
        for i, (a, b) in enumerate(zip(self.corners, self.corners[1:])):
            x, y = b[0] - a[0], b[1] - a[1]
            share = max(0, min(1, ((pos[0] - a[0]) * x + (pos[1] - a[1]) * y) / (x * x + y * y)))
            far = math.hypot(a[0] + x * share - pos[0], a[1] + y * share - pos[1])
            found.append((round(far, 1), -i, a[2] + (b[2] - a[2]) * share))
        _, i, height = min(found)
        return -i, height

    def __pass(self, pos):
        if self.isOn != self.goesUp and math.hypot(pos[0] - self.corners[0][0], pos[1] - self.corners[0][1]) < 3:
            self.isOn = self.goesUp

    def isOpen(self, pos):
        self.__pass(pos)
        return self.isOn or self.ground.isOpen(pos)

    def heightAt(self, pos):
        return self.__where(pos)[1] if self.isOn else self.ground.heightAt(pos)


class StreetMap:
    def __init__(self, streetId):
        with open(os.path.join(FOLDER, '%d.json' % streetId), encoding='utf-8') as saved:
            saved = json.load(saved)
        self.cell, self.x, self.y = saved['cell'], saved['x'], saved['y']
        self.wide, self.high = saved['wide'], saved['high']
        self.zones = saved['zones']
        self.climb = saved.get('climb', STEP)
        unpack = lambda name: zlib.decompress(base64.b64decode(saved[name]))
        self.heights = struct.unpack('<%dh' % (self.wide * self.high), unpack('heights'))
        self.floors = unpack('floors')
        self.room = self.__findRoom()
        self.open = [index for index, height in enumerate(self.heights) if height != NOTHING]
        self.doors = [door for door in (Door(block, Point3(x, y, z), h, *index)
                                   for block, x, y, z, h, *index in saved['doors'] if x or y)
                      if self.isOpen(door.out(6)) and self.isOpen(door.out(9))]
        self.trolley = [Point3(*spot) for spot in saved.get('trolley', ())]  # Where Toons get off the trolley.
        self.elevators = {key: Door(key, Point3(x, y, z), h) for key, x, y, z, h in saved.get('elevators', ())}
        self.stairs = [Point3(*spot) for spot in saved.get('stairs', ())]
        self.landing = saved.get('landing')
        # A tunnel's heading points out onto the street.
        self.tunnels = [(name, Point3(x, y, z), h) for name, x, y, z, h in saved['tunnels']]

    def __findRoom(self):
        """How many cells each spot is away from the nearest wall, up to ROOMY."""
        room = [0 if height == NOTHING else ROOMY for height in self.heights]
        for far in range(1, ROOMY):
            for index, height in enumerate(self.heights):
                if height != NOTHING and room[index] == ROOMY and any(
                        room[other] == far - 1 for other in self.__around(index)):
                    room[index] = far
        return room

    def __around(self, index):
        i = index % self.wide
        if i:
            yield index - 1
        if i < self.wide - 1:
            yield index + 1
        if index >= self.wide:
            yield index - self.wide
        if index < len(self.heights) - self.wide:
            yield index + self.wide

    # ---- places

    def index(self, x, y):
        i, j = int(round((x - self.x) / self.cell)), int(round((y - self.y) / self.cell))
        return j * self.wide + i if 0 <= i < self.wide and 0 <= j < self.high else None

    def isOpen(self, pos):
        index = self.index(pos[0], pos[1])
        return index is not None and self.heights[index] != NOTHING

    def pos(self, index):
        return Point3(self.x + index % self.wide * self.cell, self.y + index // self.wide * self.cell,
                      self.heights[index] / 100.0)

    def heightAt(self, pos):
        index = self.index(pos[0], pos[1])
        return None if index is None or self.heights[index] == NOTHING else self.heights[index] / 100.0

    def zoneAt(self, pos):
        index = self.index(pos[0], pos[1])
        return None if index is None or self.floors[index] == 255 else self.zones[self.floors[index]]

    def isUpstairs(self, pos):
        return bool(self.stairs) and pos[2] > self.stairs[-1][2] - 6

    def besideUpstairs(self, pos, feet):
        left, right, low, high = self.landing
        angle, far = random.uniform(0, math.tau), feet * random.uniform(0.7, 1.1)
        return Point3(max(left, min(right, pos[0] + math.cos(angle) * far)),
                      max(low, min(high, pos[1] + math.sin(angle) * far)), self.stairs[-1][2])

    def nearest(self, pos):
        """The open cell closest to pos."""
        index = self.index(pos[0], pos[1])
        if index is not None and self.heights[index] != NOTHING:
            return index
        return min(self.open, key=lambda other: (self.pos(other) - Point3(*pos)).lengthSquared())

    def randomSpot(self, wanted, tries=60, room=2):
        """Somewhere with a bit of room around it for which wanted(pos) is true, or None."""
        for _ in range(tries):
            index = random.choice(self.open)
            if self.room[index] >= room:
                pos = self.pos(index)
                if wanted(pos):
                    return pos
        return None

    # ---- ways

    def isStraight(self, start, end, room=1, misses=0):
        """Whether a Toon can run straight from start to end."""
        x, y = start[0], start[1]
        far = math.hypot(end[0] - x, end[1] - y)
        steps = max(1, int(far / (self.cell * 0.6)))
        dx, dy = (end[0] - x) / steps, (end[1] - y) / steps
        last = None
        for _ in range(steps + 1):
            index = self.index(x, y)
            height = NOTHING if index is None else self.heights[index]
            if height == NOTHING or self.room[index] < room or last is not None and abs(height - last) > self.climb:
                misses -= 1
                if misses < 0:
                    return False
            else:
                last = height
            x, y = x + dx, y + dy
        return True

    def canSee(self, start, end):
        """Like isStraight, but lampposts and such do not hide anything."""
        return self.isStraight(start, end, room=0, misses=4)

    def route(self, start, end, taste=None):
        """The corners of a way from start to end. taste is any number: other numbers like other sides of the street."""
        first, last = self.nearest(start), self.nearest(end)
        if first == last:
            return [Point3(*end)]
        if taste is not None and self.isStraight(start, end, room=2) and math.hypot(end[0] - start[0], end[1] - start[1]) < 40:
            return [Point3(*end)]
        wide, heights, room = self.wide, self.heights, self.room
        liking = random.Random(taste)
        likes = [liking.uniform(0, 1.5) for _ in range(997)]
        endX, endY = last % wide, last // wide
        best, came, done = {first: 0.0}, {}, set()
        todo = [(0.0, first)]
        while todo:
            _, index = heapq.heappop(todo)
            if index == last:
                break
            if index in done:
                continue
            done.add(index)
            i, j, height, cost = index % wide, index // wide, heights[index], best[index]
            for dx, dy, length in SIDES:
                x, y = i + dx, j + dy
                if not (0 <= x < wide and 0 <= y < self.high):
                    continue
                other = y * wide + x
                there = heights[other]
                if there == NOTHING or abs(there - height) > self.climb or other in done:
                    continue
                if dx and dy and (heights[j * wide + x] == NOTHING or heights[y * wide + i] == NOTHING):
                    continue
                # Walls are no fun to run along, and every Toon has its own favorite parts of the street.
                space = room[other]
                price = 1.0 + (1.6 if space == 1 else 0.4 if space == 2 else 0) + likes[(x // 7 * 31 + y // 7 * 17) % 997]
                total = cost + length * price
                if total < best.get(other, 1e9):
                    best[other], came[other] = total, index
                    apartX, apartY = abs(endX - x), abs(endY - y)
                    guess = max(apartX, apartY) + 0.4142 * min(apartX, apartY)
                    heapq.heappush(todo, (total + guess * 1.6, other))
        if last not in best:
            return []
        way = [last]
        while way[-1] != first:
            way.append(came[way[-1]])
        way = [self.pos(index) for index in reversed(way)]
        return self.__straighten(way)

    def __straighten(self, way):
        """Keeps only the corners, a little off so that no two Toons turn in the same place."""
        corners, at = [], 0
        while at < len(way) - 1:
            to = min(len(way) - 1, at + random.randint(14, 30))
            while to > at + 1 and not self.isStraight(way[at], way[to]):
                to -= 1
            corners.append(way[to])
            at = to
        for n in range(len(corners) - 1):
            nudged = corners[n] + Point3(random.uniform(-2.5, 2.5), random.uniform(-2.5, 2.5), 0)
            index = self.index(nudged[0], nudged[1])
            before = corners[n - 1] if n else way[0]
            if index is not None and self.room[index] >= 2 and self.isStraight(before, nudged) \
                    and self.isStraight(nudged, corners[n + 1]):
                corners[n] = nudged
        return corners
