"""What the admin panel and the launcher windows share: a see-through window put together from pictures.

A window's paint() describes everything on screen with picture(), text(), button() and so on. refresh() calls it
and draws the result again only when something is different from last time.
"""
import ctypes
import json
import math
import sys
import time
import tkinter as tk
import traceback
from ctypes import wintypes
from tkinter import font

from .games import Signal
from .servers import ROOT, openProgram

PYTHONW = ROOT / 'venv' / 'Scripts' / 'pythonw.exe'
ART = ROOT / 'starter' / 'art'
FONTS = ROOT / 'resources' / 'phase_3' / 'models' / 'fonts'
SIZES = (200, 150, 125, 100, 75)
HOLE = '#fd01fe'  # Windows leaves out everything in this color, so the desktop shows through.

GAME, TYPEWRITER = 'Impress BT', 'VTPortableRemington'  # The game's own fonts.
BROWN, SOFT, HINT, FIELD = '#4a2608', '#7a5524', '#8f744a', '#fffaf0'
GOLD, PALE, WHITE, INKY, RED = '#ffe98a', '#cfd4ff', '#ffffff', '#0a0f33', '#b3231a'
LABELS = {'btn': (BROWN, None), 'pick': (BROWN, None), 'btn-go': (WHITE, '#123d10'), 'btn-bad': (WHITE, '#5c0d08'),
          'btn-blue': (WHITE, INKY)}

user, gdi = ctypes.WinDLL('user32'), ctypes.WinDLL('gdi32')
for call in (user.CreateWindowExW, user.GetDC, gdi.CreateCompatibleDC, gdi.SelectObject, user.FindWindowW,
             user.GetWindowLongPtrW, user.GetWindow):
    call.restype = ctypes.c_void_p


def handle(value):
    return ctypes.c_void_p(value)


def openWindow(name):
    """Start the "panel" or "launcher" window as its own program."""
    return openProgram([str(PYTHONW), '-m', 'starter.' + name], ROOT, ROOT / 'logs' / (name + '.log'), None)


class Edge:
    """A second window right under the real one, for the smooth outline and the soft shadow.

    The real window can only be solid or see-through. This one can be half see-through, but not hold any buttons.
    """

    def __init__(self, path, owner):
        self.owner = owner
        plus = ctypes.WinDLL('gdiplus')

        class Startup(ctypes.Structure):
            _fields_ = [('version', ctypes.c_uint32), ('callback', ctypes.c_void_p), ('a', ctypes.c_int),
                        ('b', ctypes.c_int)]

        token, image, bitmap = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
        width, height = ctypes.c_uint(), ctypes.c_uint()
        plus.GdiplusStartup(ctypes.byref(token), ctypes.byref(Startup(1, None, 0, 0)), None)
        plus.GdipCreateBitmapFromFile(ctypes.c_wchar_p(str(path)), ctypes.byref(image))
        plus.GdipGetImageWidth(image, ctypes.byref(width))
        plus.GdipGetImageHeight(image, ctypes.byref(height))
        plus.GdipCreateHBITMAPFromBitmap(image, ctypes.byref(bitmap), 0)
        plus.GdipDisposeImage(image)
        # Layered, clicks go through it, not in the taskbar, never active.
        self.window = user.CreateWindowExW(0x80000 | 0x20 | 0x80 | 0x8000000, 'Static', None, 0x80000000, 0, 0,
                                           width.value, height.value, None, None, None, None)
        screen = user.GetDC(None)
        memory = gdi.CreateCompatibleDC(handle(screen))
        gdi.SelectObject(handle(memory), bitmap)
        size, start = wintypes.SIZE(width.value, height.value), wintypes.POINT(0, 0)
        blend = (ctypes.c_ubyte * 4)(0, 0, 255, 1)
        user.UpdateLayeredWindow(handle(self.window), None, None, ctypes.byref(size), handle(memory),
                                 ctypes.byref(start), 0, ctypes.byref(blend), 2)
        gdi.DeleteDC(handle(memory))
        gdi.DeleteObject(bitmap)
        user.ReleaseDC(None, handle(screen))

    def follow(self):
        """Stay exactly under the real window."""
        owner, edge = handle(self.owner), handle(self.window)
        if user.IsIconic(owner) or not user.IsWindowVisible(owner):
            user.ShowWindow(edge, 0)
            return
        mine, its = wintypes.RECT(), wintypes.RECT()
        user.GetWindowRect(owner, ctypes.byref(its))
        user.GetWindowRect(edge, ctypes.byref(mine))
        if (mine.left, mine.top) != (its.left, its.top) or not user.IsWindowVisible(edge) \
                or user.GetWindow(owner, 2) != self.window:
            user.SetWindowPos(edge, owner, its.left, its.top, 0, 0, 0x1 | 0x10 | 0x40)


class Window(tk.Tk):
    """A window that can only be open once. Check isFirst before using it."""

    def __init__(self, name, title, width, height, middle):
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Toontown.Afterhours.' + name)
        self.signal = Signal(name)
        self.isFirst = self.signal.isNew
        if not self.isFirst:
            other = user.FindWindowW(None, title)
            if other:
                user.ShowWindow(handle(other), 9)
                user.SetForegroundWindow(handle(other))
            return
        for file in ('ImpressBT.ttf', 'vtRemingtonPortable.ttf'):
            ctypes.windll.gdi32.AddFontResourceExW(str(FONTS / file), 0x10, None)  # Only for this program.
        super().__init__()
        self.withdraw()
        self.overrideredirect(True)
        self.title(title)
        self.size = width, height
        self.middle = middle  # Where questions and messages show up.
        self.percent = self.bestSize(width, height)
        self.unit = self.percent / 100
        self.config(bg=HOLE)
        self.attributes('-transparentcolor', HOLE)
        self.canvas = tk.Canvas(self, width=self.px(width), height=self.px(height), highlightthickness=0, bd=0,
                                bg=HOLE, takefocus=True)
        self.canvas.pack()
        self.art = json.loads((ART / 'parts.json').read_text('utf-8'))
        self.loaded, self.fonts = {}, {}
        self.iconbitmap(str(ART / (name.removeprefix('Toontown').lower() + '.ico')))
        self.edge = self.edgeName = None

        self.drawing, self.plan, self.commands = [], None, {}
        self.zones, self.wheels = {}, []
        self.entries = {}
        self.under = self.pressed = self.focused = None
        self.dragging = None
        self.keyboard = False
        self.ctrl = False
        self.dialog = None
        self.covered = False
        self.toast = None
        self.said = ''
        self.gone = False

        self.canvas.bind('<Motion>', self.onMove)
        self.canvas.bind('<Leave>', self.onMove)
        self.canvas.bind('<ButtonPress-1>', self.onPress)
        self.canvas.bind('<B1-Motion>', self.onDrag)
        self.canvas.bind('<ButtonRelease-1>', self.onRelease)
        self.bind('<MouseWheel>', self.onWheel)
        self.bind('<Tab>', lambda event: self.onTab(1))
        self.bind('<Shift-Tab>', lambda event: self.onTab(-1))
        self.canvas.bind('<Return>', self.onEnter)
        self.canvas.bind('<space>', self.onEnter)
        self.bind('<Escape>', lambda event: self.escape())
        self.bind('<Alt-F4>', lambda event: self.leave())

    def show(self, name):
        """Put the finished window in the middle of the screen. name is the picture of its outline."""
        self.refresh()
        left, top, right, bottom = self.workArea()
        self.geometry('+%d+%d' % (max(left, (left + right - self.px(self.size[0])) // 2),
                                  max(top, (top + bottom - self.px(self.size[1])) // 2)))
        self.appear()
        self.frame = int(self.wm_frame(), 16)
        frame = handle(self.frame)
        # Windows leaves windows without a title bar out of the taskbar unless asked.
        style, extra = user.GetWindowLongPtrW(frame, -16) or 0, user.GetWindowLongPtrW(frame, -20) or 0
        self.withdraw()
        self.update()
        user.SetWindowLongPtrW(frame, -16, ctypes.c_ssize_t(style | 0x80000 | 0x20000))
        user.SetWindowLongPtrW(frame, -20, ctypes.c_ssize_t(extra & ~0x80 | 0x40000))
        self.appear()
        self.edge = Edge(ART / str(self.percent) / (name + '-edge.png'), self.frame)
        for event in ('<Configure>', '<Map>', '<Unmap>', '<FocusIn>'):
            self.bind(event, lambda event: self.edge.follow(), '+')
        self.keepEdge()
        self.lift()
        self.canvas.focus_force()

    def appear(self):
        """Hiding or showing again before Windows is done with the last time leaves an empty window that takes no clicks."""
        for _ in range(20):
            self.deiconify()
            self.update()
            if self.state() == 'normal' and self.canvas.winfo_ismapped():
                break
            self.withdraw()
            self.update()

    def keepEdge(self):
        self.edge.follow()
        self.after(200, self.keepEdge)

    def minimise(self):
        # Asked for, not done right here: Windows would call back into Tk while it is still handling the click.
        user.PostMessageW(handle(self.frame), 0x112, 0xF020, 0)

    def leave(self):
        """What the close button does."""
        self.destroy()

    def destroy(self):
        self.gone = True
        super().destroy()

    @staticmethod
    def workArea():
        area = wintypes.RECT()
        user.SystemParametersInfoW(48, 0, ctypes.byref(area), 0)
        return area.left, area.top, area.right, area.bottom

    def bestSize(self, width, height):
        left, top, right, bottom = self.workArea()
        display = self.winfo_fpixels('1i') / 96 * 100
        for size in SIZES:
            if size <= display + 1 and width * size / 100 <= right - left and height * size / 100 <= bottom - top:
                return size
        return SIZES[-1]

    def px(self, length):
        return round(length * self.unit)

    # ---- messages

    def say(self, text, bad=False):
        self.said = text
        self.toast = text, bad, time.monotonic() + (9 if bad else 5)
        self.refresh()

    def complain(self, text):
        self.say(text, True)

    def report_callback_exception(self, *error):
        traceback.print_exception(*error)
        sys.stderr.flush()
        self.complain('Something went wrong. The details are in the logs folder.')

    def ask(self, title, text, button, command, style='btn-go', hint=None):
        """Open a small question on top of the window. With a hint it also has a box to type in."""
        self.dialog = {'title': title, 'text': text, 'button': button, 'command': command, 'style': style,
                       'hint': hint}
        if hint is not None:
            self.setValue('dialog', '')
        self.focused = self.toast = None
        self.refresh()
        if hint is not None:
            self.entries['dialog'].focus_set()
        else:
            self.canvas.focus_set()

    def answer(self, yes):
        asked, self.dialog = self.dialog, None
        self.canvas.focus_set()
        self.refresh()
        if yes and asked:
            if asked['hint'] is None:
                asked['command']()
            else:
                asked['command'](self.value('dialog'))

    def escape(self):
        if self.dialog:
            self.answer(False)

    # ---- describing the window: every place and size is in the design's own pixels

    def paint(self):
        """Each window draws itself here."""

    def picture(self, name, x=None, y=None, width=None):
        """Without a place it goes where it belongs in the window."""
        self.drawing.append(('picture', name, x, y, width))

    def text(self, text, x, y, size=15, color=BROWN, edge=None, anchor='w', wrap=None, fit=None, family=GAME,
             justify='left'):
        """fit makes the text smaller, and then shorter, until it is no wider than that."""
        self.drawing.append(self.words(text, x, y, size, color, edge, anchor, wrap, fit, family, justify))

    def words(self, text, x, y, size=15, color=BROWN, edge=None, anchor='w', wrap=None, fit=None, family=GAME,
              justify='left'):
        if fit:
            least = max(size * 0.72, 12)
            while size > least and self.measure(text, size, family) > fit:
                size -= 0.5
            text = self.shorten(text, fit, size, family)
        return 'text', text, x, y, size, color, edge, anchor, wrap, family, justify

    def box(self, x, y, width, height, color):
        self.drawing.append(('box', x, y, width, height, color))

    def zone(self, key, x, y, width, height, command, images=(), content=(), press=2, light=None):
        """Something to click. images is (name, hover name, x, y, width) and content is drawn on top of it.

        light is a color that shows behind the content while the mouse is over it.
        """
        self.commands[key] = command
        self.drawing.append(('zone', key, x, y, width, height, tuple(images), tuple(content), press, light))

    def spot(self, key, name, command, content=(), press=0, trim=4, enabled=True, hover=None):
        """A picture that belongs in one place in the window, and can be clicked."""
        x, y, width, height, _ = self.art[name]
        if enabled:
            self.zone(key, x + trim, y + trim, width - 2 * trim, height - 2 * trim, command,
                      (name, hover or name + '-hover', None, None, None), content, press)
        else:
            self.picture(name + '-off')
            self.drawing += content

    def knob(self, name, x, y, command, label=None, enabled=True, key=None, color=GOLD, edge=INKY, size=17):
        """A round button with its middle at x, y, and its name under it."""
        wide = self.art['knob-' + name][2]
        left, top, radius = x - wide / 2, y - wide / 2, 34 if wide > 80 else 20
        if enabled:
            self.zone(key or name, x - radius, y - radius, 2 * radius, 2 * radius, command,
                      ('knob-' + name, 'knob-' + name + '-hover', left, top, None))
        else:
            self.picture('knob-' + name + '-off', left, top)
        if label:
            self.text(label, x, y + radius + 19, size, color, edge, 'center')

    def button(self, label, x, y, width, command, style='btn', enabled=True, key=None, size=18):
        color, edge = LABELS[style]
        if not enabled:
            color, edge = ('#5d584c', None) if style == 'btn' else ('#c9c6bd', None)
        content = [self.words(label, x + width / 2, y + 19, size, color, edge, 'center', fit=width - 16)]
        if enabled:
            self.zone(key or label, x, y, width, 40, command, (style, style + '-hover', x, y, width), content)
        else:
            self.picture(style + '-off', x, y, width)
            self.drawing += content

    def entry(self, name, x, y, width, hint, enter=None, inDialog=False):
        self.commands['entry ' + name] = enter
        if name not in self.entries:
            self.makeEntry(name)
        entry = self.entries[name]
        if entry.hint != hint:
            entry.hint = hint
            if entry.empty:
                self.setValue(name, '')
        if inDialog or not self.covered:
            self.drawing.append(('entry', name, x, y, width))
        else:
            self.picture('field', x, y, width)
            value = self.value(name)
            self.text(value or hint, x + 12, y + 20, 16, BROWN if value else HINT, fit=width - 24)

    def wheel(self, x, y, width, height, command):
        """command(steps) runs when the mouse wheel turns over this area."""
        self.drawing.append(('wheel', x, y, width, height))
        self.commands['wheel %s %s' % (x, y)] = command

    def scrollbar(self, x, y, height, first, shown, total):
        if total > shown:
            size = max(height * shown / total, 24)
            self.box(x, y, 6, height, '#2a1208')
            self.box(x, y + (height - size) * first / (total - shown), 6, size, '#ffb52e')

    def measure(self, text, size, family=GAME):
        return self.font(size, family).measure(text) / self.unit

    def shorten(self, text, width, size, family=GAME):
        if self.measure(text, size, family) <= width:
            return text
        while text and self.measure(text + '...', size, family) > width:
            text = text[:-1]
        return text.rstrip(' ,') + '...'

    def wrap(self, text, width, size, most):
        """Splits text into at most that many lines, and says what size makes them all fit."""
        lines = []
        for word in text.split():
            if lines and (len(lines) == most or self.measure(lines[-1] + ' ' + word, size) <= width):
                lines[-1] += ' ' + word
            else:
                lines.append(word)
        size = max(min([size] + [size * width / self.measure(line, size) for line in lines]) - 0.2, 11)
        return [self.shorten(line, width + 2, size) for line in lines], size

    # ---- boxes to type in

    def makeEntry(self, name):
        entry = tk.Entry(self.canvas, relief='flat', bd=0, highlightthickness=0, bg=FIELD, fg=BROWN,
                         insertbackground=BROWN, insertwidth=2, font=self.font(16, GAME))
        entry.hint, entry.empty, entry.shown = '', True, False

        def focus(event):
            self.focused = None
            if entry.empty:
                entry.empty = False
                entry.delete(0, 'end')
                entry.config(fg=BROWN)
            self.refresh()

        def leave(event):
            if not entry.get():
                entry.empty = True
                entry.config(fg=HINT)
                entry.insert(0, entry.hint)
            self.refresh()

        entry.bind('<FocusIn>', focus)
        entry.bind('<FocusOut>', leave)
        entry.bind('<Return>', lambda event: self.commands.get('entry ' + name) and self.commands['entry ' + name]())
        entry.bind('<KeyRelease>', lambda event: self.typed(name, event.keysym))
        for key, step in (('<Up>', -1), ('<Down>', 1)):
            entry.bind(key, lambda event, step=step: self.arrow(name, step))
        self.entries[name] = entry

    def typed(self, name, key):
        """Runs after every key in a box, for windows that show something while typing."""

    def arrow(self, name, step):
        """The up (-1) or down (1) arrow was pressed in a box."""

    def value(self, name):
        entry = self.entries.get(name)
        return '' if entry is None or entry.empty else entry.get()

    def setValue(self, name, value):
        if name not in self.entries:
            self.makeEntry(name)
        entry = self.entries[name]
        entry.delete(0, 'end')
        entry.empty = not value and self.focus_get() is not entry
        entry.config(fg=HINT if entry.empty else BROWN)
        entry.insert(0, entry.hint if entry.empty else value)

    # ---- pictures and fonts

    def load(self, name):
        if name not in self.loaded:
            path = name if name.endswith('.png') else str(ART / str(self.percent) / (name + '.png'))
            self.loaded[name] = tk.PhotoImage(master=self, file=path)
        return self.loaded[name]

    def image(self, name, width=None):
        """The picture, with its middle repeated until it is as wide as asked."""
        source = self.load(name)
        wide = self.px(width + 2 * self.art[name][4]) if width else source.width()
        if wide == source.width():
            return source
        if (name, wide) not in self.loaded:
            high, side = source.height(), source.width() * 3 // 8
            made = tk.PhotoImage(master=self, width=wide, height=high)
            for start, end, left, right in ((0, side, 0, side),
                                            (side, source.width() - side, side, wide - side),
                                            (source.width() - side, source.width(), wide - side, wide)):
                self.tk.call(made, 'copy', source, '-from', start, 0, end, high, '-to', left, 0, right, high)
            self.loaded[name, wide] = made
        return self.loaded[name, wide]

    def font(self, size, family=GAME):
        key = max(self.px(size), 1), family
        if key not in self.fonts:
            self.fonts[key] = font.Font(self, family=family, size=-key[0])
        return self.fonts[key]

    # ---- drawing

    def refresh(self):
        if self.gone:  # The button that was just pressed closed the window.
            return
        if self.toast and time.monotonic() > self.toast[2]:
            self.toast = None
        self.drawing, self.commands = [], {}
        self.paint()
        if self.dialog:
            self.paintDialog()
        if self.toast:
            self.paintToast()
        plan = self.drawing, self.focused if self.keyboard else None
        if plan != self.plan:
            self.plan = plan
            self.redraw()

    def paintDialog(self):
        self.commands = {}
        self.drawing.append(('cover',))
        asked = self.dialog
        x, y = self.middle[0] - 230, self.middle[1] - 130
        self.picture('dialog', x, y)
        self.text(asked['title'], x + 28, y + 27, 25, WHITE, INKY, fit=404)
        self.text(asked['text'], x + 28, y + 68, 17, SOFT, anchor='nw', wrap=404)
        if asked['hint'] is not None:
            self.entry('dialog', x + 28, y + 136, 404, asked['hint'], lambda: self.answer(True), inDialog=True)
        self.button('Cancel', x + 28, y + 194, 196, lambda: self.answer(False))
        self.button(asked['button'], x + 236, y + 194, 196, lambda: self.answer(True), asked['style'], key='yes')

    def paintToast(self):
        text, bad, _ = self.toast
        size, most, wrap = 18, 640, None
        wide = self.measure(text, size)
        if wide > most:
            size, wide, wrap = 14.5, most, most
        x, y = self.middle[0], self.middle[1] + 158
        self.picture('toast-bad' if bad else 'toast', x - wide / 2 - 22, y, wide + 44)
        self.text(text, x, y + 22, size, WHITE if bad else BROWN, '#5c0d08' if bad else None, 'center', wrap=wrap,
                  justify='center')

    def redraw(self):
        canvas = self.canvas
        for entry in self.entries.values():
            entry.shown = False
        canvas.delete('live')
        self.zones, self.wheels = {}, []
        for kind, *item in self.drawing:
            getattr(self, 'draw' + kind.capitalize())(*item)
        for name, entry in self.entries.items():
            if not entry.shown and self.focus_get() is entry:
                canvas.focus_set()
        if self.pressed not in self.zones:
            self.pressed = None
        self.hover(canvas.winfo_pointerx() - canvas.winfo_rootx(), canvas.winfo_pointery() - canvas.winfo_rooty())
        if self.keyboard and self.focused in self.zones:
            left, top, right, bottom = self.zones[self.focused]['area']
            canvas.create_rectangle(left - 3, top - 3, right + 2, bottom + 2, outline='white', width=self.px(3),
                                    dash=(6, 4), tags='live')

    def drawPicture(self, name, x, y, width, tag='live'):
        left, top, _, _, pad = self.art.get(name, (0, 0, 0, 0, 0))
        if x is None:
            x, y = left, top
        return self.canvas.create_image(self.px(x - pad), self.px(y - pad), image=self.image(name, width),
                                        anchor='nw', tags=tag)

    def drawText(self, text, x, y, size, color, edge, anchor, wrap, family, justify, tag='live'):
        look = dict(text=text, font=self.font(size, family), anchor=anchor, justify=justify, tags=tag,
                    width=self.px(wrap) if wrap else 0)
        x, y = self.px(x), self.px(y)
        if edge:
            thin, deep = max(self.px(1.2), 1), max(self.px(2.4), 2)
            for across, down in ((-thin, 0), (thin, 0), (0, -thin), (-thin, thin), (thin, thin), (thin, deep), (0, deep)):
                self.canvas.create_text(x + across, y + down, fill=edge, **look)
        self.canvas.create_text(x, y, fill=color, **look)

    def drawBox(self, x, y, width, height, color, tag='live'):
        self.canvas.create_rectangle(self.px(x), self.px(y), self.px(x + width), self.px(y + height), fill=color,
                                     width=0, tags=tag)

    def drawZone(self, key, x, y, width, height, images, content, press, light):
        tags = 'live', 'zone %s' % key
        zone = {'area': tuple(map(self.px, (x, y, x + width, y + height))), 'tag': tags[1], 'press': self.px(press)}
        if light:
            zone['light'] = self.canvas.create_rectangle(*zone['area'], fill='', width=0, tags=tags), light
        if images:
            normal, over, left, top, wide = images
            zone['item'] = self.drawPicture(normal, left, top, wide, tags)
            zone['images'] = self.image(normal, wide), self.image(over, wide)
        for kind, *item in content:
            getattr(self, 'draw' + kind.capitalize())(*item, tag=tags)
        self.zones[key] = zone

    def drawEntry(self, name, x, y, width):
        entry = self.entries[name]
        entry.shown = True
        self.drawPicture('field', x, y, width)
        self.canvas.create_window(self.px(x + 11), self.px(y + 8), window=entry, anchor='nw',
                                  width=self.px(width - 22), height=self.px(25), tags='live')

    def drawWheel(self, x, y, width, height):
        self.wheels.append((tuple(map(self.px, (x, y, x + width, y + height))), 'wheel %s %s' % (x, y)))

    def drawCover(self):
        """Darkens everything so far, and nothing under it can be clicked any more."""
        self.canvas.create_image(0, 0, image=self.load(self.cover), anchor='nw', tags='live')
        self.zones, self.wheels = {}, []

    # ---- mouse and keyboard

    def at(self, x, y):
        for key in reversed(self.zones):
            left, top, right, bottom = self.zones[key]['area']
            if left <= x < right and top <= y < bottom:
                return key

    def hover(self, x, y):
        self.under = self.at(x, y)
        for key, zone in self.zones.items():
            on = key in (self.under, self.pressed)
            if 'item' in zone:
                self.canvas.itemconfig(zone['item'], image=zone['images'][on])
            if 'light' in zone:
                self.canvas.itemconfig(zone['light'][0], fill=zone['light'][1] if on else '')
        self.canvas.config(cursor='hand2' if self.under else '')

    def onMove(self, event):
        if self.at(event.x, event.y) != self.under:
            self.hover(event.x, event.y)

    def onPress(self, event):
        self.canvas.focus_force()
        self.keyboard, self.focused = False, None
        self.refresh()
        self.pressed = self.at(event.x, event.y)
        if self.pressed:
            zone = self.zones[self.pressed]
            self.canvas.move(zone['tag'], 0, zone['press'])
        else:
            self.dragging = event.x, event.y

    def onDrag(self, event):
        """Any part of the window that is not a button moves it."""
        if self.dragging:
            self.geometry('+%d+%d' % (event.x_root - self.dragging[0], event.y_root - self.dragging[1]))
            self.update_idletasks()
            self.edge.follow()

    def onRelease(self, event):
        self.dragging = None
        key, self.pressed = self.pressed, None
        if key is None or key not in self.zones:
            return
        self.canvas.move(self.zones[key]['tag'], 0, -self.zones[key]['press'])
        if self.at(event.x, event.y) == key:
            self.run(key, bool(event.state & 4))

    def run(self, key, ctrl=False):
        self.ctrl = ctrl
        command = self.commands.get(key)
        if command:
            command()
        self.refresh()

    def onWheel(self, event):
        x, y = event.x_root - self.canvas.winfo_rootx(), event.y_root - self.canvas.winfo_rooty()
        for (left, top, right, bottom), key in reversed(self.wheels):
            if left <= x < right and top <= y < bottom:
                self.commands[key](-math.copysign(max(abs(event.delta) // 120, 1), event.delta))
                self.refresh()
                return

    def onTab(self, step):
        """Tab goes through everything that can be clicked or typed in, in the order it was drawn."""
        stops = []
        for kind, *item in self.drawing:
            if kind == 'cover':
                stops = []
            elif kind in ('zone', 'entry'):
                stops.append((kind, item[0]))
        if not stops:
            return 'break'
        typing = [name for name, entry in self.entries.items() if entry is self.focus_get()]
        now = ('entry', typing[0]) if typing else ('zone', self.focused)
        kind, name = stops[(stops.index(now) + step) % len(stops) if now in stops else 0 if step > 0 else -1]
        self.keyboard = True
        if kind == 'entry':
            self.focused = None
            self.entries[name].focus_set()
        else:
            self.canvas.focus_set()
            self.focused = name
        self.refresh()
        return 'break'

    def onEnter(self, event):
        if self.focused in self.zones:
            self.run(self.focused, bool(event.state & 4))
        elif self.dialog and event.keysym == 'Return':
            self.answer(True)
