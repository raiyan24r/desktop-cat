"""Load the prebuilt sprite sheets: frames[anim][view] -> [cairo surfaces], plus meta."""
import json
import os

import cairo

DIRECTIONS = ('right', 'front_right', 'front', 'front_left', 'left', 'back')
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sprites')


def load_sheets():
    """frames[anim][view] -> [surfaces], plus meta[anim] (frames, fps, loop, anchor)."""
    with open(os.path.join(BASE, 'index.json')) as f:
        index = json.load(f)
    size = index['size']
    frames = {}
    for name, meta in index['anims'].items():
        sheet = cairo.ImageSurface.create_from_png(os.path.join(BASE, name + '.png'))
        frames[name] = {}
        for r, view in enumerate(index['views']):
            seq = []
            for i in range(meta['frames']):
                s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
                cr = cairo.Context(s)
                cr.set_source_surface(sheet, -i * size, -r * size)
                cr.paint()
                seq.append(s)
            frames[name][view] = seq
    return frames, index['anims']
