"""Recorta os sprites dos character sheets (sem redesenhar) e gera a folha de contato."""
import cv2, numpy as np, os, sys
from PIL import Image, ImageDraw, ImageFont
from collections import deque
SRC = sys.argv[1]; OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
A = os.path.join(SRC, 'e93d3b76-image.jpg')   # sheet 1 (EN)
B = os.path.join(SRC, 'b858d34b-image.jpg')   # sheet 2 (PT)

def body(path, box, name, tol=38):
    im = np.array(Image.open(path).convert('RGB')).astype(int)
    x0,y0,x1,y1 = box
    c = im[y0:y1, x0:x1]
    h,w,_ = c.shape
    # "fundo" = claro e pouco saturado (branco + sombra cinza do chão)
    mx, mn = c.max(2), c.min(2)
    bgish = (mn > 255-tol*3) & ((mx-mn) < 18) & (mx > 170)
    # flood fill a partir das bordas só por pixels de fundo
    seen = np.zeros((h,w),bool); q=deque()
    for x in range(w):
        for y in (0,h-1):
            if bgish[y,x] and not seen[y,x]: seen[y,x]=1; q.append((y,x))
    for y in range(h):
        for x in (0,w-1):
            if bgish[y,x] and not seen[y,x]: seen[y,x]=1; q.append((y,x))
    while q:
        y,x=q.popleft()
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            yy,xx=y+dy,x+dx
            if 0<=yy<h and 0<=xx<w and not seen[yy,xx] and bgish[yy,xx]:
                seen[yy,xx]=1; q.append((yy,xx))
    # regiões fechadas grandes e quase brancas (ex.: vão entre as pernas) também são fundo
    enc = (bgish & ~seen).astype(np.uint8)
    n2,lab2,st2,_ = cv2.connectedComponentsWithStats(enc,4)
    for i in range(1,n2):
        if st2[i,4] > 1200 and st2[i,3] > 80: seen |= (lab2==i)
    # sombra do chão (cinza neutro) nas últimas linhas, conectada ao fundo; para no contorno escuro da sola
    shadow = np.zeros((h,w),bool); shadow[-40:] = (mn[-40:] > 95) & ((mx-mn)[-40:] < 16)
    q = deque(zip(*np.nonzero(seen & shadow)))
    while q:
        y,x=q.popleft()
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            yy,xx=y+dy,x+dx
            if 0<=yy<h and 0<=xx<w and not seen[yy,xx] and shadow[yy,xx]:
                seen[yy,xx]=1; q.append((yy,xx))
    alpha = (~seen).astype(np.uint8)
    # manter só o maior componente (+ peças grandes encostadas), descartar sujeira
    n,lab,st,_ = cv2.connectedComponentsWithStats(alpha,8)
    keep = np.zeros_like(alpha)
    big = st[1:,4].max()
    for i in range(1,n):
        if st[i,4] > big*0.02: keep[lab==i]=1
    ys,xs = np.nonzero(keep)
    yA,yB,xA,xB = ys.min(),ys.max()+1,xs.min(),xs.max()+1
    rgba = np.dstack([c, keep*255]).astype(np.uint8)[yA:yB,xA:xB]
    Image.fromarray(rgba,'RGBA').save(os.path.join(OUT,name+'.png'))
    return name

def card(path, box, name, inset=3):
    x,y,w,h = box
    im = Image.open(path).convert('RGBA').crop((x+inset,y+inset,x+w-inset,y+h-inset))
    im.save(os.path.join(OUT,name+'.png')); return name

items=[]
# corpos (bbox grossa; recorte fino é automático)
items += [body(A,(5,8,246,652),'A_body_front'), body(A,(249,8,406,652),'A_body_side'), body(A,(406,8,642,652),'A_body_back')]
items += [body(B,(8,58,248,662),'B_body_front'), body(B,(249,58,404,662),'B_body_side'), body(B,(404,58,642,662),'B_body_back')]
# retratos e detalhes (painéis com fundo próprio)
pa=[(645,115,148,222),(798,115,153,222),(960,116,149,221),(1115,116,149,221)]
pb=[(656,128,147,207),(807,128,148,207),(959,128,148,207),(1111,128,147,207)]
for n,bx in zip(['neutral','smirk','smile','smug'],pa): items.append(card(A,bx,'A_face_'+n))
for n,bx in zip(['neutral','smirk','smile','smug'],pb): items.append(card(B,bx,'B_face_'+n))
da=[(645,390,172,147),(825,390,114,146),(946,390,153,147),(1107,390,157,147)]
db=[(656,408,169,162),(832,408,131,161),(970,408,138,161),(1116,408,142,162)]
for n,bx in zip(['cap','badge','forearm','hand'],da): items.append(card(A,bx,'A_det_'+n))
for n,bx in zip(['cap','badge','forearm','hand'],db): items.append(card(B,bx,'B_det_'+n))
# logo da chama (do sheet A, canto da paleta)
print(items)
