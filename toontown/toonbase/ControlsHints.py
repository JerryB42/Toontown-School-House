"""Keeps the tips in the game ("press the Ctrl key to jump") right after the player changes keys."""
import re

from toontown.toonbase import TTLocalizer

PATTERNS = (
    ('control', re.compile(r"\bCtrl\b|\bControl(?= key\b)|(?<=\")Control(?=\")|\bcontrol(?= key\b)|(?<=Use )Control(?= to throw)")),
    ('delete', re.compile(r'\bDelete(?= key\b)')),
    ('f7', re.compile(r'\bF7\b')),
    ('f8', re.compile(r'\bF8\b')),
    ('tab', re.compile(r'\bTab(?= key\b)')),
    ('arrows', re.compile(r'\b(?:arrow keys|ARROW KEYS|ARROW KEY)\b')),
)

# Names of the settings page itself, which must keep saying what they say.
SKIP = 'Controls'
original = None
changed = False


def find(value):
    if isinstance(value, str):
        return any(pattern.search(value) for name, pattern in PATTERNS)
    if isinstance(value, dict):
        return any(find(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return any(find(v) for v in value)
    return False


def rewrite(value, keys):
    if isinstance(value, str):
        for name, pattern in PATTERNS:
            if name in keys:
                value = pattern.sub(lambda match: keys[name], value)
        return value
    if isinstance(value, dict):
        return {k: rewrite(v, keys) for k, v in value.items()}
    if isinstance(value, tuple):
        return tuple(rewrite(v, keys) for v in value)
    if isinstance(value, list):
        return [rewrite(v, keys) for v in value]
    return value


def apply(keys):
    """keys: usual key -> the name to show in its place."""
    global original, changed
    if not keys and not changed:
        return
    if original is None:
        original = {name: value for name, value in vars(TTLocalizer).items()
                    if not name.startswith('_') and not name.startswith(SKIP) and isinstance(value, (str, dict, list, tuple)) and find(value)}
    for name, value in original.items():
        new = rewrite(value, keys)
        old = getattr(TTLocalizer, name)
        if isinstance(old, dict):
            # Others may hold on to the same dictionary.
            old.update(new)
        elif isinstance(old, list):
            old[:] = new
        else:
            setattr(TTLocalizer, name, new)
    changed = bool(keys)
