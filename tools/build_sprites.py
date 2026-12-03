"""Render every animation into sprite sheets.

    python3 tools/build_sprites.py            # all animations
    python3 tools/build_sprites.py walk eat   # just some

Output: desktop_cat/sprites/<anim>.png (rows = 6 views in VIEWS order,
columns = frames, 48x48 each) and desktop_cat/sprites/index.json.
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import cairo

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from desktop_cat import anims, kitten  # noqa: E402
from desktop_cat.pixelart import RGB, W, H  # noqa: E402

VIEWS = ('right', 'front_right', 'front', 'front_left', 'left', 'back')
OUT = os.path.join(ROOT, 'desktop_cat', 'sprites')


def render_anim(name):
    a = anims.ANIMS[name]
    n = a['frames']
    sw, sh = W * n, H * len(VIEWS)
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, sw)
    buf = bytearray(stride * sh)
    for r, view in enumerate(VIEWS):
        for i in range(n):
            grid = kitten.render(a['fn'](i, n), view)
            for y, row in enumerate(grid):
                off = (r * H + y) * stride + i * W * 4
                for x, k in enumerate(row):
                    if k:
                        rr, g, b = RGB[k]
                        buf[off + x * 4: off + x * 4 + 4] = bytes((b, g, rr, 255))
    surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, sw, sh, stride)
    surf.write_to_png(os.path.join(OUT, name + '.png'))
    return name, {k: a[k] for k in ('frames', 'fps', 'loop', 'anchor')}


def main(names):
    os.makedirs(OUT, exist_ok=True)
    idx_path = os.path.join(OUT, 'index.json')
    index = {}
    if os.path.exists(idx_path) and names:
        with open(idx_path) as f:
            index = json.load(f).get('anims', {})
    names = names or list(anims.ANIMS)
    t = time.time()
    with Pool() as pool:
        for name, meta in pool.imap_unordered(render_anim, names):
            index[name] = meta
    index = {k: index[k] for k in anims.ANIMS if k in index}
    with open(idx_path, 'w') as f:
        json.dump({'size': W, 'views': VIEWS, 'anims': index}, f, indent=1)
    frames = sum(m['frames'] for m in index.values()) * len(VIEWS)
    print('built %d animations, %d frames in %.1fs -> %s' % (len(index), frames, time.time() - t, OUT))


if __name__ == '__main__':
    main(sys.argv[1:])
