"""Remove o fundo branco dos retratos do sheet 1 (flood fill a partir das bordas, sem redesenho)."""
import numpy as np, cv2
from PIL import Image
from collections import deque
for n in ['neutral','smirk','smile','smug']:
    im=np.array(Image.open(f'sprites/A_face_{n}.png').convert('RGBA')).astype(int)
    c=im[:,:,:3]; h,w,_=c.shape
    mx,mn=c.max(2),c.min(2); bg=(mn>200)&((mx-mn)<25)
    seen=np.zeros((h,w),bool); q=deque()
    for x in range(w):
        for y in (0,h-1):
            if bg[y,x]: seen[y,x]=1; q.append((y,x))
    for y in range(h):
        for x in (0,w-1):
            if bg[y,x] and not seen[y,x]: seen[y,x]=1; q.append((y,x))
    while q:
        y,x=q.popleft()
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            yy,xx=y+dy,x+dx
            if 0<=yy<h and 0<=xx<w and not seen[yy,xx] and bg[yy,xx]: seen[yy,xx]=1; q.append((yy,xx))
    a=(~seen).astype(np.uint8)
    nl,lab,st,_=cv2.connectedComponentsWithStats(a,8); k=1+np.argmax(st[1:,4]); a=(lab==k)
    out=im.copy(); out[:,:,3]=a*255
    ys,xs=np.nonzero(a); out=out[ys.min():ys.max()+1, xs.min():xs.max()+1]
    Image.fromarray(out.astype(np.uint8)).save(f'sprites/A_bust_{n}.png')
