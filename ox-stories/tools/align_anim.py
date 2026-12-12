"""Alinha os quadros: linha dos pés comum por animação (preserva só o salto que já existe no sheet)
e centro horizontal pelo boné/cabeça (pixels pretos do boné nas linhas de cima)."""
import json, os, sys
import numpy as np
from PIL import Image
RAW, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
meta = json.load(open(os.path.join(RAW, 'meta.json')))
CW, CH, AX, BASE = 160, 144, 80, 140          # canvas de cada quadro (160 px: o braço estendido cabe inteiro); âncora x=80, pés em y=140
rows = {}
for k, v in meta.items(): rows.setdefault(k.split('_')[0], []).append(k)
out = {}
for row, ks in rows.items():
    base_row = max(meta[k]['foot'] for k in ks)
    for k in sorted(ks):
        im = Image.open(os.path.join(RAW, k + '.png')); a = np.array(im)
        top = a[:40]; cap = (top[..., 3] > 0) & (top[..., :3].max(2) < 70)
        ys, xs = np.nonzero(cap)
        cx = xs.mean() if len(xs) else im.width / 2
        lift = base_row - meta[k]['foot']                       # salto do próprio sheet (0 a 4 px)
        x = int(round(AX - cx)); y = BASE - lift - im.height
        c = Image.new('RGBA', (CW, CH), (0, 0, 0, 0)); c.paste(im, (x, y))
        c.save(os.path.join(OUT, k + '.png'))
        out[k] = dict(cap_cx=round(float(cx), 1), lift=int(lift), w=im.width, h=im.height)
json.dump(dict(canvas=[CW, CH], anchor=[AX, BASE], frames=out), open(os.path.join(OUT, 'meta.json'), 'w'), indent=1)
for k, v in out.items(): print(k, v)
