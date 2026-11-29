"""Attach the qualified original Scotty static drawing programs at import time."""
import hashlib
import json
from pathlib import Path

TABLES = Path(__file__).with_name('startrek-scotty-layouts.json')
AUDIO = Path(__file__).with_name('startrek-scotty-audio.json')


def scotty_data(path, manifest):
    data = json.loads(TABLES.read_text())
    audio = json.loads(AUDIO.read_text())
    for name, expected in {**data['sourceHashes'], **audio['sourceHashes']}.items():
        if hashlib.sha256((path.parent / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Scotty layouts are qualified only for supplied1992 ' + name)
    return validate_contract(manifest, data)


def validate_contract(manifest, data=None):
    data = data or json.loads(TABLES.read_text())
    contract = data['contract']
    for key, font in contract['fonts'].items():
        if manifest['fonts'][key] != font:
            raise ValueError('Scotty layout font contract changed: ' + key)
    for key, size in contract['bitmaps'].items():
        image = manifest['bitmaps'].get(key)
        if not image or [image['w'], image['h']] != size:
            raise ValueError('Scotty layout bitmap contract changed: ' + key)
    return {**data, 'audio': json.loads(AUDIO.read_text())}
