"""Remove o respingo de magenta das bordas (até 6 px para dentro): compara a 'magentice' (min(R,B)-G)
de cada pixel com a do interior próximo e subtrai o excesso de R e B. Não muda o desenho, só a contaminação."""
import sys, glob, os
import numpy as np, cv2
from PIL import Image
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.png'))):
    a = np.array(Image.open(f).convert('RGBA')).astype(np.float32)
    al = (a[..., 3] > 0).astype(np.uint8)
    pad = cv2.copyMakeBorder(al, 1, 1, 1, 1, cv2.BORDER_CONSTANT, 0)
    dist = cv2.distanceTransform(pad, cv2.DIST_L2, 3)[1:-1, 1:-1]
    mag = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]
    inner = (dist >= 6)
    ref = np.where(inner, mag, 0).astype(np.float32); w = inner.astype(np.float32)
    k = np.ones((15, 15), np.float32)
    s1 = cv2.filter2D(ref, -1, k); s2 = cv2.filter2D(w, -1, k)
    allowed = np.where(s2 > 0, s1 / np.maximum(s2, 1e-6), 0)
    allowed = np.clip(allowed, -15, 12)                         # corrige só até neutro (sem virar oliva) e nada magenta na borda
    band = (al > 0) & (dist < 6)
    exc = np.clip(mag - allowed, 0, None) * band
    a[..., 0] -= exc; a[..., 2] -= exc
    fix = exc > 0
    a[..., 1] = np.where(fix, np.minimum(a[..., 1], a[..., 0]), a[..., 1])   # sem tom esverdeado na borda
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA').save(f)
    print(os.path.basename(f), 'pixels corrigidos:', int((exc > 0).sum()))
