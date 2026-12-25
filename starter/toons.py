"""Remembers what each account's toons look like, and has their pictures taken by photo.py."""
import hashlib
import json

from .servers import PYTHON, ROOT, openProgram

FOLDER = ROOT / 'toon-pictures'
KNOWN = FOLDER / 'toons.json'
JOBS = FOLDER / 'jobs-%d.json'
STYLE = 2  # Raise this when photo.py changes, so every picture is taken again.

KINDS = 'card', 'stage', 'face'
NOTHING = None, None, None


class Toons:
    def __init__(self, percent):
        self.percent = percent
        self.wanted = {}
        self.failed = set()
        self.taking = {}
        self.camera = None
        self.saved = None

    def pictures(self, look):
        """The files for a toon: on a time card, in the photo booth, and its face. They may not be taken yet."""
        name = hashlib.sha1(json.dumps([STYLE, look]).encode()).hexdigest()[:16]
        return tuple(FOLDER / ('%s-%s-%d.png' % (name, kind, self.percent)) for kind in KINDS)

    def find(self, look):
        """Like pictures(), but only None until they are ready. Asks for them if they are missing."""
        if not look:
            return NOTHING
        files = self.pictures(look)
        if all(file.exists() for file in files):
            return tuple(map(str, files))
        name = files[-1].name  # The last one taken.
        if name not in self.failed and name not in self.taking:
            self.wanted[name] = {'look': look, **{kind: str(file) for kind, file in zip(KINDS, files)}}
        return NOTHING

    def tick(self):
        """Call this now and then. Takes the pictures that were asked for, one batch at a time."""
        if self.camera is not None:
            if self.camera.poll() is None:
                return
            self.failed.update(name for name in self.taking if not (FOLDER / name).exists())
            self.camera, self.taking = None, {}
        if not self.wanted:
            return
        self.taking, self.wanted = self.wanted, {}
        FOLDER.mkdir(exist_ok=True)
        jobs = str(JOBS) % self.percent
        with open(jobs, 'w', encoding='utf-8') as file:
            json.dump({'percent': self.percent, 'pictures': list(self.taking.values())}, file)
        self.camera = openProgram([str(ROOT / PYTHON), '-W', 'ignore', '-m', 'starter.photo', jobs],
                                  ROOT, ROOT / 'logs' / 'photo.log', None)

    # ---- the launcher has no link to the servers, so the panel leaves this for it

    def save(self, accounts):
        """accounts is a dict of account name -> {'name', 'look', 'laff', 'where'}."""
        if accounts == self.saved:
            return
        FOLDER.mkdir(exist_ok=True)
        unfinished = KNOWN.with_suffix('.partial')
        unfinished.write_text(json.dumps(accounts, indent=1), 'utf-8')
        unfinished.replace(KNOWN)
        self.saved = accounts

    @staticmethod
    def load():
        try:
            known = json.loads(KNOWN.read_text('utf-8'))
        except (OSError, ValueError):
            return {}
        return known if isinstance(known, dict) else {}
