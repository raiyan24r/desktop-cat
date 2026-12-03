"""Zoom on right/front_right views of a few sprite sheets."""
import os, sys, json
import cairo
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
def main(out, names, rows=(0,1,4), scale=6):
    sheets=[(n,cairo.ImageSurface.create_from_png(os.path.join(ROOT,'desktop_cat/sprites',n+'.png'))) for n in names]
    maxf=max(s.get_width()//48 for _,s in sheets)
    S=cairo.ImageSurface(cairo.FORMAT_RGB24, 48*scale*min(maxf,4)+10, len(sheets)*len(rows)*(48*scale)+10)
    cr=cairo.Context(S); cr.set_source_rgb(1,1,1); cr.paint()
    y=0
    for n,s in sheets:
        for r in rows:
            for f in range(min(s.get_width()//48,4)):
                cr.save(); cr.translate(f*48*scale, y); cr.scale(scale,scale)
                cr.set_source_surface(s,-f*48,-r*48); cr.get_source().set_filter(cairo.FILTER_NEAREST)
                cr.rectangle(0,0,48,48); cr.fill(); cr.restore()
            y+=48*scale
    S.write_to_png(out)
if __name__=='__main__': main(sys.argv[1], sys.argv[2].split(','), tuple(int(x) for x in sys.argv[3].split(',')) if len(sys.argv)>3 else (0,))
