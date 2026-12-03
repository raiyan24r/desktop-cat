"""Contact sheet: each animation's chosen frame in right / front_right / front views."""
import os, sys, json
import cairo
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
def main(out, names, scale=3, cols=4, views=(0, 1, 2), frame='mid'):
    S = 48 * scale
    cw = len(views) * S + 10
    rows = (len(names) + cols - 1) // cols
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * cw, rows * (S + 20))
    cr = cairo.Context(surf); cr.set_source_rgb(.93, .94, .96); cr.paint()
    idx = json.load(open(os.path.join(ROOT, 'desktop_cat/sprites/index.json')))['anims']
    for k, n in enumerate(names):
        sh = cairo.ImageSurface.create_from_png(os.path.join(ROOT, 'desktop_cat/sprites', n + '.png'))
        f = idx[n]['frames'] // 2 if frame == 'mid' else int(frame)
        x0, y0 = (k % cols) * cw, (k // cols) * (S + 20)
        cr.set_source_rgb(.2, .15, .1); cr.select_font_face('Sans', 0, 1); cr.set_font_size(12)
        cr.move_to(x0 + 4, y0 + 14); cr.show_text(n)
        for j, r in enumerate(views):
            cr.save(); cr.translate(x0 + j * S, y0 + 18)
            cr.set_source_rgb(1, 1, 1); cr.rectangle(1, 0, S - 2, S); cr.fill()
            cr.scale(scale, scale)
            cr.set_source_surface(sh, -f * 48, -r * 48); cr.get_source().set_filter(cairo.FILTER_NEAREST)
            cr.rectangle(0, 0, 48, 48); cr.fill(); cr.restore()
    surf.write_to_png(out)
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2].split(','), frame=sys.argv[3] if len(sys.argv) > 3 else 'mid')
