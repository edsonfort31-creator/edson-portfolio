"""Tira de conferência: 12 quadros-chave por vídeo (planos principais, tela dividida/revelação e o quadro final do CTA)."""
import sys, os, importlib
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import FPS, font
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
SKIP = ('silence', 'end', 'cta', 'split', 'reveal')

def pick(m):
    main = [(a, b, k) for a, b, k in m.SHOTS if k not in SKIP and not k.startswith('ins_')]
    step = len(main) / 6
    ts = [((main[int(i * step)][0] + main[int(i * step)][1]) / 2, main[int(i * step)][2]) for i in range(6)]
    kb = 'split' if any(k == 'split' for *_, k in m.SHOTS) else 'reveal'
    ts += [(m.T_BOOM + 1 / FPS, kb), ((m.T_BOOM + m.T_FREEZE) / 2, kb), (m.T_FREEZE - 0.2, kb), (m.T_FREEZE + 0.3, kb), (m.T_END - 1 / FPS, kb)]
    ts.append((m.DUR - 0.35, 'cta (final)'))
    return ts

def strip(name):
    m = importlib.import_module(name); m.setup()
    ts = pick(m); tw, th = 360, 640
    im = Image.new('RGB', (6 * (tw + 10) + 10, 2 * (th + 44) + 10), (235, 235, 235)); d = ImageDraw.Draw(im)
    for i, (t, k) in enumerate(ts):
        x, y = 10 + (i % 6) * (tw + 10), 10 + (i // 6) * (th + 44)
        im.paste(m.frame(round(t * FPS) / FPS).resize((tw, th), Image.LANCZOS), (x, y))
        d.text((x + 4, y + th + 8), f'{t:5.2f}s  {k}', font=font('inter', 22), fill=(20, 20, 20))
    p = f'{OUT}/conferencia-{name}.png'; im.save(p); return p

if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool(4) as p: print(p.map(strip, sys.argv[1:] or ['story1', 'story2', 'story3', 'story4']))
