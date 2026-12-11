"""Etapa 1b: bonés e meias do PDF. uso: python3 cut_acessorios.py <pasta p-000.png...> <saida> [paginas]"""
import os
import sys

import cv2
import numpy as np
from PIL import Image
from rembg import new_session
from scipy import ndimage as nd

SRC, DST = sys.argv[1], sys.argv[2]
ONLY = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else list(range(21, 29))
os.makedirs(DST, exist_ok=True)

# página: (nome, recorte x0, x1, y_fim (logo acima do tênis), tipo)
SPEC = {
    21: ('bone-dad-hat-ranian', None, None, None, 'cap'),
    22: ('bone-five-panel-skt', None, None, None, 'cap'),
    23: ('meia-ox-codigo-barras', 560, 915, 385, 'sock'),
    24: ('meia-ox-branco', 160, 610, 760, 'sock'),
    25: ('meia-ox-preta', 160, 620, 750, 'sock'),
    26: ('meia-ox-roxo', 160, 620, 750, 'sock'),
    27: ('meia-ox-vermelho', 160, 620, 750, 'sock'),
    28: ('meia-raniandark', 560, 915, 560, 'sock'),
}


def ellipse(k):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))


def largest(m):
    lab, n = nd.label(m)
    if n == 0:
        return m
    return lab == (np.argmax(nd.sum(m, lab, range(1, n + 1))) + 1)


def label_band(a):
    rows = a.astype(float).mean(axis=(1, 2))
    d = np.abs(np.diff(rows[:160]))
    return int(np.argmax(d[20:]) + 21) + 2


def skin_mask(a):
    ycc = cv2.cvtColor(a, cv2.COLOR_RGB2YCrCb)
    Y, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    return (Y > 40) & (Cr > 136) & (Cr < 182) & (Cb > 78) & (Cb < 130) & (hsv[..., 1] > 35)


fgs = new_session('birefnet-general-lite')

for p in ONLY:
    name, x0, x1, yb, kind = SPEC[p]
    a = np.asarray(Image.open(os.path.join(SRC, f'p-{p - 1:03d}.png')).convert('RGB'))
    top = label_band(a)
    if kind == 'cap':
        a = a[top:].copy()
        h, w = a.shape[:2]
        fg = np.asarray(fgs.predict(Image.fromarray(a))[0].convert('L').resize((w, h), Image.BILINEAR)) > 128
        fg[:180, w - 180:] = False   # botão X do site
        m = largest(fg)
        m = nd.binary_fill_holes(m)
    else:
        a = a[top:yb, x0:x1].copy()
        h, w = a.shape[:2]
        fg = np.asarray(fgs.predict(Image.fromarray(a))[0].convert('L').resize((w, h), Image.BILINEAR)) > 128
        sk = skin_mask(a)
        sk = cv2.morphologyEx(sk.astype(np.uint8), cv2.MORPH_OPEN, ellipse(5)) > 0
        m = fg & ~sk
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, ellipse(9)) > 0
        m = largest(m)
        # topo do cano: primeira linha com a meia cobrindo boa parte da largura
        cols = m.sum(1)
        ref = np.percentile(cols[cols > 0], 80)
        ytop = int(np.argmax(cols > 0.75 * ref))
        m[:ytop] = False
        m = nd.binary_fill_holes(m)
        m = largest(m)
        # bordas laterais: ajusta uma reta robusta em cada lado e corrige mordidas/escorridos
        ys_ = np.arange(h)
        L = np.array([np.argmax(r) if r.any() else -1 for r in m])
        R = np.array([w - 1 - np.argmax(r[::-1]) if r.any() else -1 for r in m])
        valid = (L >= 0) & (ys_ >= ytop)
        width = np.where(valid, R - L, 0)
        good = valid & (width > 0.9 * np.percentile(width[valid], 90))
        fixed = np.zeros_like(m)
        if good.sum() > 20:
            def rfit(E):
                yy, ee = ys_[good], E[good].astype(float)
                keep = np.ones_like(yy, bool)
                for _ in range(5):
                    k_, c_ = np.polyfit(yy[keep], ee[keep], 1)
                    r_ = np.abs(ee - (k_ * yy + c_)); keep = r_ < max(3, 2.5 * np.median(r_[keep]))
                return k_ * ys_ + c_
            fl, fr = rfit(L), rfit(R)
            for y in range(ytop, h):
                l = L[y] if (L[y] >= 0 and abs(L[y] - fl[y]) <= 8) else fl[y]
                r = R[y] if (R[y] >= 0 and abs(R[y] - fr[y]) <= 8) else fr[y]
                fixed[y, int(max(0, l)):int(min(w, r + 1))] = True
            m = fixed & ~(sk & (ys_[:, None] < ytop + 40))
            m[:ytop + 22] = False
            m = largest(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, ellipse(5)) > 0)
    ms = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2) > 0.5
    ms = largest(ms)
    alpha = cv2.GaussianBlur(ms.astype(np.float32), (0, 0), 0.8)
    if kind == 'sock':   # corte reto no tornozelo: sem desfoque na última linha
        alpha[-2:] = ms[-2:]
    rgba = np.dstack([a, (alpha * 255).astype(np.uint8)])
    ys, xs = np.where(ms)
    out = Image.fromarray(rgba).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    out.save(os.path.join(DST, name + '.png'))
    print(p, name, out.size, flush=True)
