"""Folha de contato dos quadros alinhados: fundo #0e0d0c, 3x NEAREST, guias de pés (vermelha) e centro (azul)."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
D, out, S = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3
m = json.load(open(os.path.join(D, 'meta.json'))); CW, CH = m['canvas']; AX, BASE = m['anchor']
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
rows = {}
for k in m['frames']: rows.setdefault(k.split('_')[0], []).append(k)
order = ['walk', 'idle', 'present', 'cheer', 'pickup']
cols = max(len(v) for v in rows.values()); cw, ch = CW * S, CH * S
sheet = Image.new('RGB', (cols * (cw + 12) + 12, len(order) * (ch + 44) + 12), (14, 13, 12)); d = ImageDraw.Draw(sheet)
for r, row in enumerate(order):
    y = 12 + r * (ch + 44)
    for c, k in enumerate(sorted(rows[row])):
        x = 12 + c * (cw + 12)
        d.rectangle([x - 1, y - 1, x + cw, y + ch], outline=(50, 46, 44))
        d.line([(x, y + BASE * S), (x + cw, y + BASE * S)], fill=(200, 32, 43))
        d.line([(x + AX * S, y), (x + AX * S, y + ch)], fill=(40, 90, 160))
        im = Image.open(os.path.join(D, k + '.png')).resize((cw, ch), Image.NEAREST)
        sheet.paste(im, (x, y), im)
        d.text((x + 4, y + ch + 6), k, fill=(241, 230, 207), font=F)
sheet.save(out); print(sheet.size)
