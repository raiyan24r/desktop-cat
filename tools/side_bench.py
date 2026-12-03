"""Large side-view (right + left) renders of key poses for silhouette work."""
import os, sys
import cairo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from desktop_cat import kitten, poses, anims
from art_sheet import grid_surface
def main(out, scale=8):
    items = [('stand', poses.stand()), ('sit', poses.sit()), ('walk', anims.walk(2, 8)),
             ('loaf', poses.loaf()), ('eat', poses.eat()), ('run', anims.run(1, 6))]
    views = ('right', 'front_right', 'left')
    sz = 48*scale+8
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, len(items)*sz//2*1+0 if False else 3*sz, 2*sz*len(items)//2)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, len(views)*sz*2, sz*((len(items)+1)//2))
    cr = cairo.Context(s); cr.set_source_rgb(.93,.94,.96); cr.paint()
    for k,(name,p) in enumerate(items):
        for j,v in enumerate(views):
            x0 = (k%2)*len(views)*sz + j*sz; y0 = (k//2)*sz
            cr.set_source_rgb(1,1,1); cr.rectangle(x0,y0,48*scale,48*scale); cr.fill()
            cr.save(); cr.translate(x0,y0); cr.scale(scale,scale)
            cr.set_source_surface(grid_surface(kitten.render(p, v)),0,0); cr.get_source().set_filter(cairo.FILTER_NEAREST); cr.paint(); cr.restore()
    s.write_to_png(out)
if __name__=='__main__': main(sys.argv[1], int(sys.argv[2]) if len(sys.argv)>2 else 5)
