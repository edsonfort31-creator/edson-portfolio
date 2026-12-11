"""Recorta os potes da OX Nutrition (foto do balcão) -> PNG transparente.

uso: python3 cut_potes.py <foto.jpg> <saida.png>
BiRefNet (local, rembg) + maior componente; a foto não é alterada, só ganha alpha.
"""
import sys

import numpy as np
from PIL import Image, ImageOps
from rembg import new_session
from scipy import ndimage as nd

src, dst = sys.argv[1], sys.argv[2]
im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
w, h = im.size
p = np.asarray(new_session('birefnet-general-lite').predict(im)[0].convert('L').resize((w, h), Image.BILINEAR))
m = p > 128
lab, n = nd.label(m)
if n:
    sizes = nd.sum(m, lab, range(1, n + 1))
    m = lab == (1 + int(np.argmax(sizes)))
m = nd.binary_fill_holes(m)
alpha = np.where(nd.binary_dilation(m, iterations=2), p, 0).astype(np.uint8)
alpha[m & (p < 128)] = 255   # interior sólido
ys, xs = np.where(alpha > 20)
out = np.dstack([np.asarray(im), alpha])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
Image.fromarray(out, 'RGBA').save(dst)
print(dst, out.shape)
