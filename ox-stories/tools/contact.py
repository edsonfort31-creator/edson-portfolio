import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
S=sys.argv[1]; out=sys.argv[2]
def checker(w,h,s=8):
    im=Image.new('RGB',(w,h),(200,200,200)); d=ImageDraw.Draw(im)
    for y in range(0,h,s):
        for x in range(0,w,s):
            if (x//s+y//s)%2: d.rectangle([x,y,x+s-1,y+s-1],fill=(150,150,150))
    return im
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',12)
except: F=ImageFont.load_default()
names=sorted(os.path.basename(p)[:-4] for p in glob.glob(S+'/*.png'))
rows=[[n for n in names if '_body_' in n],[n for n in names if '_face_' in n],[n for n in names if '_det_' in n]]
pad=16; W=0; blocks=[]
for r in rows:
    ims=[Image.open(f'{S}/{n}.png') for n in r]
    rw=sum(max(i.width,120) for i in ims)+pad*(len(ims)+1); rh=max(i.height for i in ims)+pad*2+34
    blocks.append((r,ims,rw,rh)); W=max(W,rw)
H=sum(b[3] for b in blocks)
sheet=Image.new('RGB',(W,H),(30,30,30)); d=ImageDraw.Draw(sheet); y=0
for r,ims,rw,rh in blocks:
    x=pad
    for n,i in zip(r,ims):
        bg=checker(i.width,i.height); bg.paste(i,(0,0),i)
        sheet.paste(bg,(x,y+pad)); d.rectangle([x-1,y+pad-1,x+i.width,y+pad+i.height],outline=(255,60,60))
        d.text((x,y+pad+i.height+3),n,fill=(255,255,255),font=F); d.text((x,y+pad+i.height+17),f'{i.width}x{i.height}px',fill=(170,170,170),font=F)
        x+=max(i.width,120)+pad
    y+=rh
sheet.save(out); print(sheet.size)
