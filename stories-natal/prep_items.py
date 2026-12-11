"""Limpa os recortes das fotos (rembg/BiRefNet local): borda dura, maior componente, crop."""
from PIL import Image
import numpy as np
from scipy import ndimage as nd
import glob, os
os.makedirs('assets/items', exist_ok=True)
for f in sorted(glob.glob('assets/raw/*.png')):
    im = Image.open(f).convert('RGBA'); a = np.asarray(im).copy()
    m = a[..., 3] > 140
    lab, n = nd.label(m)
    sizes = nd.sum(m, lab, range(1, n + 1))
    m = lab == (np.argmax(sizes) + 1)
    m = nd.binary_closing(m, iterations=3)
    m = nd.binary_fill_holes(m)
    m = nd.binary_opening(m, iterations=4)
    lab, n = nd.label(m); sizes = nd.sum(m, lab, range(1, n + 1)); m = lab == (np.argmax(sizes) + 1)
    a[..., 3] = m * 255
    ys, xs = np.where(m)
    o = Image.fromarray(a).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    o.save('assets/items/' + os.path.basename(f)); print(f, o.size)
