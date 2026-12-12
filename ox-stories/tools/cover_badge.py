"""Cobre o crachá COACH com a cor da camiseta: copia pixels da própria camiseta ao lado/abaixo (sem desenho novo)."""
import numpy as np
from PIL import Image
S='sprites/'
# FRENTE: crachá x88-121, y245-282 -> camiseta da mesma linha, 34 px à esquerda
a=np.array(Image.open(S+'A_body_front.png').convert('RGBA'))
o=a.copy().astype(float)
L=np.zeros((40,38,4)); R=np.zeros((40,38,4))
for i,x in enumerate(range(86,124)):
    L[:,i]=o[244:284,2*86-1-x]                     # camiseta espelhada da esquerda
    R[:,i]=o[244:284,min(2*124-x,150)]             # camiseta espelhada da direita
R[:5]=L[:5]                                        # topo da direita ainda é braço: usa a esquerda
w=np.clip((np.arange(38)-16)/8,0,1)[None,:,None]   # transição suave entre as duas metades
a[244:284,86:124]=(L*(1-w)+R*w).round().astype(np.uint8)
# prendedor metálico sobre o contorno do braço -> cor do contorno
c=a[234:245,94:116,:3].astype(int); clip=(c.min(2)>75)&((c.max(2)-c.min(2))<60)
a[234:245,94:116][clip]=[35,14,12,255]
Image.fromarray(a).save(S+'A_body_front_consultor.png')
# LADO: crachá x106-128, y181-230 -> camiseta logo abaixo (mesma borda do corpo)
s=np.array(Image.open(S+'A_body_side.png').convert('RGBA'))
s[181:231,106:]=s[232:282,106:]
Image.fromarray(s).save(S+'A_body_side_consultor.png')
