from PIL import Image
import numpy as np
from scipy import ndimage as nd
im=Image.open('sheet1.jpg').convert('RGB'); a=np.asarray(im).astype(int)
def cutpose(box,name):
    x0,y0,x1,y1=box; sub=a[y0:y1,x0:x1]; H=sub.shape[0]
    mx=sub.max(-1); mn=sub.min(-1)
    light=(mn>150)&((mx-mn)<30)
    lab,n=nd.label(light)
    border=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))-{0}
    bg=np.isin(lab,list(border))
    white=np.abs(255-sub).max(-1)<30
    lw,nw=nd.label(white)
    sizes=nd.sum(white,lw,range(1,nw+1)); com=nd.center_of_mass(white,lw,range(1,nw+1))
    for i,(s,c) in enumerate(zip(sizes,com)):
        if (s>150 and c[0]<H-110) or s>1200: bg|=(lw==i+1)
    fg=~bg
    lab2,n2=nd.label(fg); sizes=nd.sum(fg,lab2,range(1,n2+1))
    keep=np.isin(lab2,[i+1 for i,s in enumerate(sizes) if s>1500])
    keep=nd.binary_opening(keep,iterations=1)
    ys,xs=np.where(keep)
    rgba=np.dstack([sub,keep*255]).astype(np.uint8)
    o=Image.fromarray(rgba,'RGBA').crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
    o.save(f'spr/{name}.png'); print(name,o.size)
cutpose((5,70,250,668),'front'); cutpose((248,70,402,668),'side'); cutpose((402,70,648,668),'back')
for nm,x in [('neutro',658),('confiante',809),('sorriso',961),('sabichao',1113)]:
    im.crop((x+2,131,x+142,331)).save(f'spr/face_{nm}.png')
c=Image.new('RGB',(700,620),(60,13,12)); x=0
for f in ['front','side','back']:
    s=Image.open(f'spr/{f}.png'); c.paste(s,(x,10),s); x+=s.width+10
c.save('spr_prev.png')
