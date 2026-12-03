"""Close-up of the head in every view for a set of poses."""
import os, sys
import cairo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from desktop_cat import kitten, poses, anims
from art_sheet import grid_surface
VIEWS=('right','front_right','front','front_left','left','back')
def main(out, sc=9):
    items=[poses.stand(), poses.sit(), poses.loaf()]
    cw,ch=26,22
    s=cairo.ImageSurface(cairo.FORMAT_RGB24, 6*(cw*sc+6), len(items)*(ch*sc+6))
    cr=cairo.Context(s); cr.set_source_rgb(.93,.94,.96); cr.paint()
    for r,p in enumerate(items):
        for c,v in enumerate(VIEWS):
            g=kitten.render(p,v)
            ys=[y for y,row in enumerate(g) if any(row)]; top=ys[0]
            xs=[x for row in g[top:top+ch] for x,k in enumerate(row) if k]
            cx=(min(xs)+max(xs))//2
            x0,y0=c*(cw*sc+6), r*(ch*sc+6)
            cr.save(); cr.rectangle(x0,y0,cw*sc,ch*sc); cr.clip(); cr.set_source_rgb(1,1,1); cr.paint()
            cr.translate(x0-(cx-cw//2)*sc, y0-(top-1)*sc); cr.scale(sc,sc)
            cr.set_source_surface(grid_surface(g),0,0); cr.get_source().set_filter(cairo.FILTER_NEAREST); cr.paint(); cr.restore()
    s.write_to_png(out)
if __name__=='__main__': main(sys.argv[1])
