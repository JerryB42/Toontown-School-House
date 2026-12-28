"""
Steering the camera with the mouse.

Holding the right mouse button turns the camera around the Toon, and the wheel moves it closer or
further away. Another key keeps steering on without holding the button. The Toon stays as it is
while it stands still, and turns to where the camera looks once it walks.

This only works out where the camera should be. LocalAvatar's own camera code still moves it there,
so it keeps stopping at walls and staying above the ground.
"""
import math

from panda3d.core import Point3, WindowProperties
from direct.showbase.DirectObject import DirectObject


class MouseCamera(DirectObject):
    DegreesPerPixel = 0.05
    LowestEye = 0.7
    Highest = 80.0
    LookLimit = 65.0
    MinZoom = 0.4
    MaxZoom = 2.2
    ZoomStep = 1.12
    Smoothing = 22.0
    TurnRate = 14.0
    NearLook = 4.0

    def __init__(self, avatar):
        self.avatar = avatar
        self.yaw = self.yawGoal = 0.0
        self.pitch = self.pitchGoal = 0.0
        self.zoom = self.zoomGoal = 1.0
        self.enabled = False
        self.holding = False
        self.locked = False
        self.captured = False
        self.anchor = (0, 0)
        self.cursorPos = (0, 0)
        self.wentBack = False
        self.autoRunning = False
        self.accept('auto-run', self.toggleAutoRun)
        self.accept('InputState-forward', self.stopAutoRun)
        self.accept('InputState-reverse', self.stopAutoRun)
        self.accept('mouse3-up', self.setHolding, [False])

    def destroy(self):
        self.disable()
        self.ignoreAll()
        self.avatar = None

    # Turning it on and off.

    def enable(self):
        self.enabled = True
        self.accept('mouse3', self.setHolding, [True])
        self.accept('camera-lock', self.toggleLock)
        self.accept('wheel_up', self.zoomBy, [1.0 / self.ZoomStep])
        self.accept('wheel_down', self.zoomBy, [self.ZoomStep])

    def disable(self):
        self.enabled = False
        self.holding = False
        for name in ('mouse3', 'camera-lock', 'wheel_up', 'wheel_down'):
            self.ignore(name)
        self.checkCapture()

    def isWanted(self):
        return base.controls.mouseCamera

    def setHolding(self, flag, *args):
        self.holding = flag
        self.checkCapture()

    def toggleLock(self, *args):
        self.locked = not self.locked
        self.checkCapture()

    def zoomBy(self, amount, *args):
        if self.isWanted():
            self.zoomGoal = min(self.MaxZoom, max(self.MinZoom, self.zoomGoal * amount))
            self.avatar.wakeUp()

    def reset(self):
        """Back behind the Toon."""
        self.yaw = self.yawGoal = 0.0
        self.pitch = self.pitchGoal = 0.0
        self.wentBack = True

    # The mouse itself.

    def hasWindow(self):
        return base.win.getProperties().getForeground()

    def getPointer(self):
        pointer = base.win.getPointer(0)
        return pointer.getX(), pointer.getY()

    def movePointer(self, x, y):
        base.win.movePointer(0, int(x), int(y))

    def showCursor(self, flag):
        props = WindowProperties()
        props.setCursorHidden(not flag)
        base.win.requestProperties(props)

    def checkCapture(self):
        want = bool(self.enabled and self.isWanted() and (self.holding or self.locked) and self.hasWindow() and not base.controls.isTyping())
        if want == self.captured:
            return
        self.captured = want
        if want:
            self.cursorPos = self.anchor = self.getPointer()
            if self.locked:
                self.anchor = (base.win.getXSize() // 2, base.win.getYSize() // 2)
                self.movePointer(*self.anchor)
            self.avatar.wakeUp()
        else:
            self.movePointer(*self.cursorPos)
        self.showCursor(not want)

    def readMouse(self):
        self.checkCapture()
        if not self.captured:
            return
        x, y = self.getPointer()
        dx, dy = x - self.anchor[0], y - self.anchor[1]
        if dx or dy:
            self.movePointer(*self.anchor)
            self.steer(dx, dy)

    def steer(self, dx, dy):
        amount = self.DegreesPerPixel * base.controls.mouseSpeed
        if base.controls.mouseFlip:
            dy = -dy
        self.yawGoal -= dx * amount
        low, high = self.getPitchLimits()
        self.pitchGoal = min(high, max(low, self.pitchGoal + dy * amount))

    # Where that puts the camera.

    @staticmethod
    def isFirstPerson(pos):
        return math.hypot(pos[0], pos[1]) < 1.5

    def getView(self):
        """
        The camera's usual place, and the point it goes around. That is what it looks at, but some
        views look at something far from the Toon. They go around the spot nearest to the Toon that
        lies straight ahead of the camera.
        """
        pos, look = self.avatar.getBaseCameraView()
        if self.isFirstPerson(pos) or math.hypot(look[0], look[1]) < self.NearLook:
            return pos, look
        x, y, z = look[0] - pos[0], look[1] - pos[1], look[2] - pos[2]
        flat = x * x + y * y
        if flat < 0.001:
            return pos, look
        far = max(0.1, -(pos[0] * x + pos[1] * y) / flat)
        return pos, Point3(pos[0] + x * far, pos[1] + y * far, pos[2] + z * far)

    def getPitchLimits(self):
        pos, look = self.getView()
        if self.isFirstPerson(pos):
            return -self.LookLimit, self.LookLimit
        out = math.hypot(pos[0] - look[0], pos[1] - look[1])
        up = pos[2] - look[2]
        base_ = math.degrees(math.atan2(up, out))
        reach = max(0.1, math.hypot(out, up) * self.zoomGoal)
        lowest = math.degrees(math.asin(max(-1.0, min(1.0, (self.LowestEye - look[2]) / reach))))
        return min(0.0, lowest - base_), max(0.0, self.Highest - base_)

    def update(self, dt, moving):
        """Called every frame before the camera is placed. Returns how far it turned, or None if nothing changed."""
        self.readMouse()
        if not self.isWanted():
            self.yawGoal = self.pitchGoal = 0.0
            self.zoomGoal = 1.0
        pos, look = self.avatar.getBaseCameraView()
        before = (self.yaw, self.pitch, self.zoom)
        low, high = self.getPitchLimits()
        self.pitchGoal = min(high, max(low, self.pitchGoal))
        ratio = 1.0 - math.exp(-self.Smoothing * dt)
        self.yaw += (self.yawGoal - self.yaw) * ratio
        self.pitch += (self.pitchGoal - self.pitch) * ratio
        self.zoom += (self.zoomGoal - self.zoom) * ratio
        if abs(self.yawGoal - self.yaw) < 0.01:
            self.yaw = self.yawGoal
        if abs(self.pitchGoal - self.pitch) < 0.01:
            self.pitch = self.pitchGoal
        if abs(self.zoomGoal - self.zoom) < 0.001:
            self.zoom = self.zoomGoal
        if self.yaw and (moving or self.isFirstPerson(pos)):
            self.turnAvatar(dt, self.isFirstPerson(pos))
        wentBack, self.wentBack = self.wentBack, False
        if before == (self.yaw, self.pitch, self.zoom) and not wentBack:
            return None
        return self.yaw - before[0]

    def turnAvatar(self, dt, atOnce):
        # The short way round, however often the camera went about the Toon.
        spins = round(self.yaw / 360.0) * 360.0
        self.yaw -= spins
        self.yawGoal -= spins
        step = self.yaw if atOnce else self.yaw * (1.0 - math.exp(-self.TurnRate * dt))
        if abs(self.yaw - step) < 0.05:
            step = self.yaw
        self.avatar.setH(self.avatar.getH() + step)
        self.yaw -= step
        self.yawGoal -= step

    def isActive(self):
        return bool(self.captured or self.yaw or self.pitch or self.zoom != 1.0)

    @staticmethod
    def spin(point, degrees):
        angle = math.radians(degrees)
        c, s = math.cos(angle), math.sin(angle)
        return Point3(point[0] * c - point[1] * s, point[0] * s + point[1] * c, point[2])

    def placeEye(self, pos):
        look = self.getView()[1]
        if self.isFirstPerson(pos):
            return self.spin(pos, self.yaw)
        x, y, z = pos[0] - look[0], pos[1] - look[1], pos[2] - look[2]
        out = math.hypot(x, y)
        if out > 0.001:
            reach = math.hypot(out, z) * self.zoom
            angle = math.atan2(z, out) + math.radians(self.pitch)
            flat = math.cos(angle) * reach / out
            x, y, z = x * flat, y * flat, math.sin(angle) * reach
        return self.spin(Point3(look[0] + x, look[1] + y, look[2] + z), self.yaw)

    def placeLook(self, look):
        pos, normal = self.avatar.getBaseCameraView()
        if look == normal:
            look = self.getView()[1]
        if self.isFirstPerson(pos) and self.pitch:
            x, y, z = look[0] - pos[0], look[1] - pos[1], look[2] - pos[2]
            out = math.hypot(x, y)
            if out > 0.001:
                angle = max(-1.5, min(1.5, math.atan2(z, out) - math.radians(self.pitch)))
                look = Point3(look[0], look[1], pos[2] + math.tan(angle) * out)
        return self.spin(look, self.yaw)

    # Walking on without holding a key.

    def toggleAutoRun(self, *args):
        if self.autoRunning:
            self.stopAutoRun(True)
        elif self.avatar.avatarControlsEnabled:
            self.autoRunning = True
            self.avatar.setAutoRun(1)

    def stopAutoRun(self, pressed=True):
        if self.autoRunning and pressed:
            self.autoRunning = False
            self.avatar.setAutoRun(0)
