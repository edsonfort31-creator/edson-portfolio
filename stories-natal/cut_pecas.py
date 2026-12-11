"""Etapa 1: recorte das peças do PDF (fotos com modelo) — só a peça, sem corpo/fundo/UI do site.

uso: python3 cut_pecas.py <pasta p-000.png...> <saida> [paginas ex: 1,5,9]
- remove a faixa de rótulo do topo
- desfaz as setas semitransparentes do site (estima o escurecimento e inverte) e apaga o chevron
- segmenta a roupa (u2net_cloth_seg, local) + fundo (BiRefNet, local)
- tira pele (braços/pescoço) nas peças escuras, fecha buracos, suaviza a borda
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image
from rembg import new_session
from scipy import ndimage as nd

SRC, DST = sys.argv[1], sys.argv[2]
os.makedirs(DST, exist_ok=True)

NAMES = {1: 'regata-transformer-costas', 2: 'regata-transformer-frente', 3: 'regata-aesthetic-costas',
         4: 'regata-aesthetic-frente', 5: 'camiseta-vegeta-costas', 6: 'camiseta-vegeta-frente',
         7: 'camiseta-raglan-costas', 8: 'camiseta-raglan-frente', 9: 'camiseta-street-offwhite-costas',
         10: 'camiseta-street-offwhite-frente', 11: 'camiseta-maxpump-dragao-costas',
         12: 'camiseta-maxpump-dragao-frente', 13: 'camiseta-majin-boo-costas', 14: 'camiseta-majin-boo-frente',
         15: 'camiseta-goku-dourado-costas', 16: 'camiseta-goku-dourado-frente',
         17: 'camiseta-goku-brasil-costas', 18: 'camiseta-goku-brasil-frente',
         19: 'camiseta-anjo-costas', 20: 'camiseta-anjo-frente'}
ONLY = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else list(NAMES)


def label_band(a):
    rows = a.astype(float).mean(axis=(1, 2))
    # faixa escura de rótulo: primeira linha (após 20 px) onde a média muda bruscamente
    d = np.abs(np.diff(rows[:160]))
    y = int(np.argmax(d[20:]) + 21)
    return y + 2


def ellipse(k):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))


def find_box(lg, x0, x1, y0, y1):
    """refina as bordas do retângulo (seta do site) em torno da geometria conhecida."""
    def best(vals_fn, c, rng=8):
        sc = [(abs(vals_fn(c + d)), c + d) for d in range(-rng, rng + 1)]
        return max(sc)[1]
    ym0, ym1 = y0 + 20, y1 - 20
    xm0, xm1 = x0 + 10, x1 - 10
    x0 = best(lambda x: (lg[ym0:ym1, x] - lg[ym0:ym1, x - 2]).mean(), x0)
    x1 = best(lambda x: (lg[ym0:ym1, x] - lg[ym0:ym1, x - 2]).mean(), x1)
    y0 = best(lambda y: (lg[y, xm0:xm1] - lg[y - 2, xm0:xm1]).mean(), y0)
    y1 = best(lambda y: (lg[y, xm0:xm1] - lg[y - 2, xm0:xm1]).mean(), y1)
    return (x0, y0, x1, y1)


def _pairs(a, box, kin=(4, 9), kout=(3, 8)):
    bx0, by0, bx1, by1 = box
    H, W = a.shape[:2]
    ins, outs = [], []
    for ki, ko in zip(range(*kin), range(*kout)):
        ys, xs = slice(by0 + 10, by1 - 10), slice(bx0 + 10, bx1 - 10)
        if bx0 - ko >= 0:
            ins.append(a[ys, bx0 + ki]); outs.append(a[ys, bx0 - ko])
        if bx1 + ko < W:
            ins.append(a[ys, bx1 - ki]); outs.append(a[ys, bx1 + ko])
        if by0 - ko >= 0:
            ins.append(a[by0 + ki, xs]); outs.append(a[by0 - ko, xs])
        if by1 + ko < H:
            ins.append(a[by1 - ki, xs]); outs.append(a[by1 + ko, xs])
    return np.concatenate(ins).reshape(-1, 3).astype(float), np.concatenate(outs).reshape(-1, 3).astype(float)


def _robust(x, y):
    keep = np.ones_like(x, bool)
    k, c = 1.0, 0.0
    for _ in range(6):
        k, c = np.polyfit(x[keep], y[keep], 1)
        r = np.abs(y - (k * x + c))
        keep = r < max(4.0, 2.5 * np.median(r[keep]))
    return min(max(k, 0.15), 1.2), c


def _seam(r, box):
    I, O = _pairs(r, box, (1, 4), (1, 4))
    return float(np.median(np.abs(I - O)))


def _clean_marks(out, box):
    """apaga chevron/texto brancos do box e suaviza o ruído amplificado."""
    bx0, by0, bx1, by1 = box
    sub = out[by0:by1, bx0:bx1]
    hsv = cv2.cvtColor(sub, cv2.COLOR_RGB2HSV).astype(float)
    V, Sat = hsv[..., 2], hsv[..., 1]
    med = cv2.medianBlur(V.astype(np.uint8), 31).astype(float)
    chev = cv2.dilate(((V > np.maximum(140, med + 15)) & (Sat < 90)).astype(np.uint8), ellipse(11))
    m = np.zeros(out.shape[:2], np.uint8)
    m[by0:by1, bx0:bx1] = chev
    cv2.rectangle(m, (bx0, by0), (bx1, by1), 1, 5)
    out = cv2.inpaint(out, m, 7, cv2.INPAINT_TELEA)
    out[by0:by1, bx0:bx1] = cv2.bilateralFilter(out[by0:by1, bx0:bx1], 7, 30, 5)
    return out


# parâmetros da sobreposição do site, medidos nas páginas onde o ajuste é limpo (págs. 5, 6, 9, 10, 12, 14):
# seta  = preto a ~42% de opacidade -> I = 0.58*O + 4 ; contador = preto a ~62% -> I = 0.38*O + 5
OVERLAY = {'arrow': (0.58, 4.0), 'counter': (0.38, 5.0)}


def undo_box(a, box, counter=False):
    """desfaz a sobreposição escura do site (parâmetros fixos) e apaga chevron/texto."""
    bx0, by0, bx1, by1 = box
    sub = a[by0:by1, bx0:bx1].astype(float)
    red = ((sub[..., 0] > 150) & (sub[..., 1] < 70) & (sub[..., 2] < 70)).mean()
    if red > 0.4:   # seta vermelha "ativa" (opaca): só some com ela (fica fora da peça)
        return a, 'red'
    k, c = OVERLAY['counter' if counter else 'arrow']
    out = a.astype(float)
    out[by0:by1, bx0:bx1] = (sub - c) / k
    out = _clean_marks(np.clip(out, 0, 255).astype(np.uint8), box)
    return out, 'undo'


def fill_counter(a, box):
    """troca a caixa opaca do contador pela textura vizinha (esq./dir.), com transição linear."""
    x0, y0, x1, y1 = box
    bw = x1 - x0
    a = a.copy()
    left = a[y0:y1, x0 - bw:x0].astype(float)
    right = a[y0:y1, x1:x1 + bw].astype(float)
    t = np.linspace(0, 1, bw)[None, :, None]
    a[y0:y1, x0:x1] = (left * (1 - t) + right * t).astype(np.uint8)
    # costura das bordas
    m = np.zeros(a.shape[:2], np.uint8)
    cv2.rectangle(m, (x0, y0), (x1, y1), 1, 4)
    return cv2.inpaint(a, m, 5, cv2.INPAINT_TELEA)


def skin_mask(a):
    ycc = cv2.cvtColor(a, cv2.COLOR_RGB2YCrCb)
    Y, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    s = (Y > 45) & (Cr > 138) & (Cr < 180) & (Cb > 80) & (Cb < 128) & (hsv[..., 1] > 40)
    return cv2.morphologyEx(s.astype(np.uint8), cv2.MORPH_OPEN, ellipse(5)) > 0


def largest(m):
    lab, n = nd.label(m)
    if n == 0:
        return m
    return lab == (np.argmax(nd.sum(m, lab, range(1, n + 1))) + 1)


cloth = new_session('u2net_cloth_seg')
fgs = new_session('birefnet-general-lite')

for p in ONLY:
    name = NAMES[p]
    a = np.asarray(Image.open(os.path.join(SRC, f'p-{p - 1:03d}.png')).convert('RGB'))
    a = a[label_band(a):].copy()
    h, w = a.shape[:2]
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    boxes = []
    red_boxes = []
    lg = np.log(g.astype(float) + 1)
    for (x0, x1) in ((58, 132), (w - 132, w - 53)):
        b = find_box(lg, x0, x1, h // 2 + 29 - 96, h // 2 + 29 + 96)
        a, how = undo_box(a, b)
        boxes.append((b, how))
        if how == 'red':
            red_boxes.append(b)
    # contador "2 / 7" (caixa escura sobre a barra da peça)
    a, _ = undo_box(a, (w // 2 - 76, h - 101, w // 2 + 77, h - 30), counter=True)
    if os.environ.get('DBG'):
        Image.fromarray(a).save(os.path.join(os.environ['DBG'], f'restored-{p}.png'))
    # botão X do site (caixa escura com moldura vermelha ou cinza): detecta e apaga por inpaint
    reg = a[:220, w - 220:].astype(int)
    redm = (reg[..., 0] > 140) & (reg[..., 1] < 90) & (reg[..., 2] < 90)
    if redm.sum() > 80:
        ys_, xs_ = np.where(redm)
        xm = np.zeros((h, w), np.uint8)
        xm[ys_.min() - 4:ys_.max() + 5, w - 220 + xs_.min() - 4:w - 220 + xs_.max() + 5] = 1
        a = cv2.inpaint(a, xm, 7, cv2.INPAINT_TELEA)
    # versão clareada só para segmentar
    lut = (np.linspace(0, 1, 256) ** 0.55 * 255).astype(np.uint8)
    bright = Image.fromarray(lut[a])
    cm_soft = np.asarray(cloth.predict(bright)[0].convert('L').resize((w, h), Image.BILINEAR)).astype(float)
    fg = np.asarray(fgs.predict(Image.fromarray(a))[0].convert('L').resize((w, h), Image.BILINEAR)) > 90
    cm = cm_soft > 100
    ui = np.zeros((h, w), bool)
    ui[:120, w - 120:] = True                          # botão X
    for (x0, y0, x1, y1) in red_boxes:
        ui[y0 - 4:y1 + 4, max(0, x0 - 4):x1 + 4] = True
    cm &= ~ui
    cm = largest(cm)
    m = cv2.morphologyEx(cm.astype(np.uint8), cv2.MORPH_CLOSE, ellipse(41)) > 0
    m = nd.binary_fill_holes(m)
    m &= cv2.dilate(fg.astype(np.uint8), ellipse(9)) > 0      # corta fundo pela borda nítida
    # pele (braços, pescoço): só se a peça não for cor de pele
    core = cv2.erode(cm.astype(np.uint8), ellipse(61)) > 0   # núcleo da máscara crua (antes do fechamento)
    garment_med = np.median(a[core], axis=0) if core.any() else np.array([0, 0, 0])
    sk = skin_mask(a)
    skin_like = skin_mask(garment_med.reshape(1, 1, 3).astype(np.uint8).repeat(9, 0).repeat(9, 1)).mean() > 0.5
    if not skin_like:
        ycc = cv2.cvtColor(a, cv2.COLOR_RGB2YCrCb)
        loose = (ycc[..., 0] > 50) & (ycc[..., 1] > 132) & (ycc[..., 2] < 132)
        loose = cv2.morphologyEx(loose.astype(np.uint8), cv2.MORPH_OPEN, ellipse(7)) > 0
        dark = float(np.median(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)[core])) < 90 if core.any() else False
        m &= ~((sk | (loose if dark else False)) & ~core)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, ellipse(21)) > 0
    m = largest(m)
    m = nd.binary_fill_holes(m)
    # contorno suave
    ms = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3) > 0.5
    ms = largest(ms)
    alpha = cv2.GaussianBlur(ms.astype(np.float32), (0, 0), 1.0)
    rgba = np.dstack([a, (alpha * 255).astype(np.uint8)])
    ys, xs = np.where(ms)
    out = Image.fromarray(rgba).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    out.save(os.path.join(DST, name + '.png'))
    print(p, name, out.size, 'boxes', boxes, 'skinlike', bool(skin_like), flush=True)
