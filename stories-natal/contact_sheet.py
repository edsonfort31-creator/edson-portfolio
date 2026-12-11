"""Folha de contato: recortes em fundo xadrez, com rótulos."""
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
fs = sorted(glob.glob(os.path.join(src, '*.png')))
CW, CH = int(os.environ.get("CW", 300)), int(os.environ.get("CH", 380))
rows = (len(fs) + cols - 1) // cols
sheet = Image.new('RGB', (CW * cols, CH * rows), 'white')
chk = Image.new('RGB', (CW, CH - 30), (200, 200, 200))
d = ImageDraw.Draw(chk)
for y in range(0, CH, 16):
    for x in range(0, CW, 16):
        if (x // 16 + y // 16) % 2:
            d.rectangle((x, y, x + 15, y + 15), fill=(150, 150, 150))
try:
    font = ImageFont.truetype(os.path.join(os.path.dirname(__file__), 'assets/fonts/inter600.ttf'), 14)
except Exception:
    font = None
D = ImageDraw.Draw(sheet)
for i, f in enumerate(fs):
    x, y = (i % cols) * CW, (i // cols) * CH
    sheet.paste(chk, (x, y + 30))
    im = Image.open(f).convert('RGBA'); im.thumbnail((CW - 12, CH - 42))
    sheet.paste(im, (x + (CW - im.width) // 2, y + 30 + (CH - 30 - im.height) // 2), im)
    D.text((x + 6, y + 8), os.path.basename(f)[:-4], fill='black', font=font)
    D.rectangle((x, y, x + CW - 1, y + CH - 1), outline=(120, 120, 120))
sheet.save(out)
print(out, sheet.size)
