"""Rows = pose families, cols = 6 views."""
import os, sys
import cairo
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from desktop_cat import kitten, poses, rig
from art_sheet import grid_surface
VIEWS = ('right', 'front_right', 'front', 'front_left', 'left', 'back')
def main(out, names=None, scale=4):
    names = names or list(poses.FAMILIES)
    sz = 48*scale + 6
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 110 + 6*sz, len(names)*sz + 6)
    cr = cairo.Context(s); cr.set_source_rgb(.93,.94,.96); cr.paint()
    for r, n in enumerate(names):
        p = poses.FAMILIES[n]()
        cr.set_source_rgb(.2,.15,.1); cr.select_font_face('Sans',0,1); cr.set_font_size(14)
        cr.move_to(6, r*sz + sz/2); cr.show_text(n)
        for c, v in enumerate(VIEWS):
            x0, y0 = 110 + c*sz, 6 + r*sz
            cr.set_source_rgb(1,1,1); cr.rectangle(x0,y0,48*scale,48*scale); cr.fill()
            cr.save(); cr.translate(x0,y0); cr.scale(scale,scale)
            cr.set_source_surface(grid_surface(kitten.render(p, v)),0,0); cr.get_source().set_filter(cairo.FILTER_NEAREST); cr.paint(); cr.restore()
    s.write_to_png(out)
if __name__ == '__main__': main(sys.argv[1], sys.argv[2].split(',') if len(sys.argv)>2 else None)
