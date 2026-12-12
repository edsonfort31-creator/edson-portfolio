"""Recorta a sprite sheet de animação (fundo magenta) com alfa binário e limpeza de borda,
alinha os quadros pela linha dos pés e pelo centro do tronco. Não redesenha nada."""
import sys, os, json
import numpy as np, cv2
from PIL import Image

src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
a = np.array(Image.open(src).convert('RGB')).astype(int)
R, G, B = a[..., 0], a[..., 1], a[..., 2]
mag = np.minimum(R, B) - G                       # "magentice": 250 no fundo, <= ~15 no personagem
keep = mag < 110                                  # alfa binário
dirty = keep & (mag > 28)                         # pixels de borda contaminados de magenta

# limpa ilhas soltas (< 12 px) e furos pequenos
n, lab, st, _ = cv2.connectedComponentsWithStats(keep.astype(np.uint8), 8)
for i in range(1, n):
    if st[i, 4] < 12: keep[lab == i] = False
# agrupa em quadros: faixas horizontais vazias separam as linhas, faixas verticais vazias separam os quadros
def runs(v, mingap=3):
    out, st, gap = [], None, 0
    for i, on in enumerate(v):
        if on:
            if st is None: st = i
            gap = 0; end = i
        elif st is not None:
            gap += 1
            if gap >= mingap: out.append((st, end)); st = None
    if st is not None: out.append((st, end))
    return out
row_bands = runs(keep.sum(1) > 0)
grid = []
for (ry0, ry1) in row_bands:
    cols = runs(keep[ry0:ry1 + 1].sum(0) > 0, mingap=6)
    grid.append([(cx0, ry0, cx1 - cx0 + 1, ry1 - ry0 + 1) for cx0, cx1 in cols if cx1 - cx0 > 20])

# pixels contaminados: recebem a cor do vizinho limpo mais próximo (sem fio rosa)
clean = keep & ~dirty
col = a.copy().astype(np.float32)
need = dirty.copy()
for _ in range(6):
    if not need.any(): break
    acc = np.zeros_like(col); cnt = np.zeros(need.shape, np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        sh_c = np.roll(np.roll(clean, dy, 0), dx, 1); sh_v = np.roll(np.roll(col, dy, 0), dx, 1)
        acc += sh_v * sh_c[..., None]; cnt += sh_c
    fill = need & (cnt > 0)
    col[fill] = acc[fill] / cnt[fill][:, None]
    clean = clean | fill; need = need & ~fill
col[need] = [20, 12, 12]                          # sobra: vira contorno escuro

names = ['walk', 'idle', 'present', 'cheer', 'pickup']
meta = {}
for ri, bs in enumerate(grid):
    for fi, (x, y, w, h) in enumerate(bs):
        m = keep[y:y + h, x:x + w]
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        m = m[y0:y1, x0:x1]; c = col[y + y0:y + y1, x + x0:x + x1]
        rgba = np.dstack([np.clip(c, 0, 255), m * 255]).astype(np.uint8)
        # centro do tronco = centro de massa dos pixels vermelhos da camisa
        cc = c.astype(int); red = m & (cc[..., 0] > 140) & (cc[..., 1] < 70) & (cc[..., 2] < 80)
        ry, rx = np.nonzero(red)
        cx = float(rx.mean()) if len(rx) else (x1 - x0) / 2
        nm = f'{names[ri] if ri < len(names) else "row"+str(ri)}_{fi + 1:02d}'
        Image.fromarray(rgba, 'RGBA').save(os.path.join(outdir, nm + '.png'))
        meta[nm] = dict(w=int(x1 - x0), h=int(y1 - y0), sheet_x=int(x + x0), sheet_y=int(y + y0),
                        foot=int(y + y1), torso_cx=round(cx, 1), red_px=int(red.sum()))
json.dump(meta, open(os.path.join(outdir, 'meta.json'), 'w'), indent=1)
for k, v in meta.items(): print(k, v)
