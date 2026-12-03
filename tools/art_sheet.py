"""Render Gizmo's views to a PNG sheet for review.  python3 tools/art_sheet.py out.png [scale]"""
import os
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from desktop_cat import gizmo  # noqa: E402
from desktop_cat.pixelart import RGB, W, H  # noqa: E402


def grid_surface(g):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(s)
    for y, row in enumerate(g):
        for x, k in enumerate(row):
            if k:
                r, gg, b = RGB[k]
                cr.set_source_rgb(r / 255, gg / 255, b / 255)
                cr.rectangle(x, y, 1, 1)
                cr.fill()
    return s


def main(out, scale=8):
    rows = [[(v, gizmo.draw(v)) for v in gizmo.VIEWS],
            [('happy', gizmo.draw('front', 'happy')), ('closed', gizmo.draw('front', 'closed')),
             ('3/4 happy', gizmo.draw('front_right', 'happy'))]]
    pad, label = 16, 28
    cw, ch = W * scale + pad, H * scale + pad + label
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cw * 6 + pad, ch * len(rows) + pad)
    cr = cairo.Context(surf)
    cr.set_source_rgb(0.93, 0.94, 0.96)
    cr.paint()
    for r, row in enumerate(rows):
        for c, (name, g) in enumerate(row):
            x0, y0 = pad + c * cw, pad + r * ch
            cr.set_source_rgb(1, 1, 1)
            cr.rectangle(x0, y0 + label, W * scale, H * scale)
            cr.fill()
            cr.set_source_rgba(0, 0, 0, 0.05)
            cr.set_line_width(1)
            for i in range(W + 1):
                cr.move_to(x0 + i * scale + 0.5, y0 + label)
                cr.line_to(x0 + i * scale + 0.5, y0 + label + H * scale)
                cr.move_to(x0, y0 + label + i * scale + 0.5)
                cr.line_to(x0 + W * scale, y0 + label + i * scale + 0.5)
            cr.stroke()
            cr.save()
            cr.translate(x0, y0 + label)
            cr.scale(scale, scale)
            cr.set_source_surface(grid_surface(g), 0, 0)
            cr.get_source().set_filter(cairo.FILTER_NEAREST)
            cr.paint()
            cr.restore()
            cr.set_source_rgb(0.2, 0.15, 0.1)
            cr.select_font_face('Sans', 0, 1)
            cr.set_font_size(16)
            cr.move_to(x0, y0 + 18)
            cr.show_text(name)
    surf.write_to_png(out)


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8)
