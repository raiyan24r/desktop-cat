"""Approved 2D art (top) vs 3D rig render (bottom)."""
import os, sys, time
import cairo
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from desktop_cat import gizmo, kitten
from art_sheet import grid_surface
def main(out, scale=6, pose=None):
    pose = pose or kitten.base_pose()
    t=time.time()
    rows=[[gizmo.draw(v) for v in gizmo.VIEWS],[kitten.render(pose, v) for v in gizmo.VIEWS]]
    print('rig render 6 views: %.2fs' % (time.time()-t))
    s=cairo.ImageSurface(cairo.FORMAT_RGB24, 6*(48*scale+10)+10, 2*(48*scale+10)+10)
    cr=cairo.Context(s); cr.set_source_rgb(.93,.94,.96); cr.paint()
    for r,row in enumerate(rows):
        for c,g in enumerate(row):
            x0,y0=10+c*(48*scale+10),10+r*(48*scale+10)
            cr.set_source_rgb(1,1,1); cr.rectangle(x0,y0,48*scale,48*scale); cr.fill()
            cr.save(); cr.translate(x0,y0); cr.scale(scale,scale)
            cr.set_source_surface(grid_surface(g),0,0); cr.get_source().set_filter(cairo.FILTER_NEAREST); cr.paint(); cr.restore()
    s.write_to_png(out)
if __name__=='__main__': main(sys.argv[1])
