"""Estimate large-heading foreground / adjacent paper contrast in actual
screencast pixels. Uses explicit timeline layout ROI, not full WCAG audit.
JPEG raster extremes (2nd and 98th percentiles) approximate glyph-core color.
"""
import argparse,json,pathlib
import numpy as np
from PIL import Image
LINEAR=np.array([((i/255+.055)/1.055)**2.4 if i/255>.04045 else i/3294.6 for i in range(256)],dtype=np.float32)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('candidate');args=ap.parse_args();root=pathlib.Path(args.candidate)
    for name in ('desktop','mobile-touch'):
        p=root/name;t=json.loads((p/'trace.json').read_text());g=t['geometry'];r=g['paper']; desktop=g['w']>500
        # The observed report title in chapter IV, relative to measured paper
        # bounding box. Fixed original editorial layout under test.
        region=(r['x']+(44 if desktop else 22),r['y']+(100 if desktop else 55),r['w']-(88 if desktop else 44),72 if desktop else 42)
        values=[]
        for row in t['frames']:
            a=np.asarray(Image.open(p/f"frame-{row['frame']:04}.jpg").convert('RGB'));yy=(LINEAR[a[...,0]]*.2126+LINEAR[a[...,1]]*.7152+LINEAR[a[...,2]]*.0722);h,w=yy.shape;sx=w/g['w'];sy=h/g['h']
            def crop(x,y,ww,hh):return yy[max(0,int(y*sy)):min(h,int((y+hh)*sy)),max(0,int(x*sx)):min(w,int((x+ww)*sx))]
            ink=crop(*region);paper=crop(r['x']+11,region[1],7,region[3]);bg=float(np.median(paper));lo,hi=np.quantile(ink,(.02,.98))
            co=lambda a,b:(max(a,b)+.05)/(min(a,b)+.05)
            ratio=max(co(lo,bg),co(hi,bg));values.append({'frame':row['frame'],'ms':row['ms'],'ratio':float(ratio),'bg':bg,'low':float(lo),'high':float(hi)})
        print(name,'min estimated actual title contrast',min(x['ratio'] for x in values),'frames under3',sum(x['ratio']<3 for x in values))
        (root/(name+'-heading-pixel-contrast.json')).write_text(json.dumps(values,indent=2))
if __name__=='__main__':main()
