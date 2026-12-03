"""App icons from Gizmo's front-facing sitting frame (nearest-neighbour, no blur)."""
import os
import sys

import cairo

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from desktop_cat import kitten, poses  # noqa: E402
from desktop_cat.pixelart import RGB  # noqa: E402

p = poses.sit()
p['blush'] = True
grid = kitten.render(p, 'front')
rows = [y for y, r in enumerate(grid) if any(r)]
cols = [x for r in grid for x, k in enumerate(r) if k]
y0, y1, x0, x1 = rows[0], rows[-1], min(cols), max(cols)
side = max(y1 - y0, x1 - x0) + 3
ox = x0 - (side - (x1 - x0 + 1)) // 2
oy = y0 - (side - (y1 - y0 + 1)) // 2
for size in (32, 48, 64, 128, 256):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(s)
    k = size / side
    for y in range(side):
        for x in range(side):
            gy, gx = oy + y, ox + x
            if 0 <= gy < 48 and 0 <= gx < 48 and grid[gy][gx]:
                r, g, b = RGB[grid[gy][gx]]
                cr.set_source_rgb(r / 255, g / 255, b / 255)
                cr.rectangle(int(x * k), int(y * k), int((x + 1) * k) - int(x * k), int((y + 1) * k) - int(y * k))
                cr.fill()
    s.write_to_png(os.path.join(ROOT, 'packaging', 'icons', 'desktop-cat-%d.png' % size))
print('icons written')
