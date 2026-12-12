"""Teste automático de enquadramento: percorre TODOS os quadros dos 4 stories e confere

 1. sprite do personagem: nenhum pixel opaco a menos de 30 px das bordas do vídeo, nem a menos de 70 px das
    bordas da sua metade na tela dividida; o personagem inteiro dentro da vista renderizada (nada cortado);
 2. texto: dentro da margem lateral de 70 px (na tela dividida: 70 px das bordas da metade e da divisória)
    e fora das margens do Instagram (250 px em cima, 340 px embaixo = y <= 1580);
 3. nenhum pixel opaco do personagem coberto por barra de cinema, cartela/faixa ou texto.
Closes intencionais (olhos 10x e mão 6x) ficam marcados e dispensados das regras 1 e 3.

Uso: python3 layout_test.py [story1 story2 ...] [--json saida.json]"""
import sys, os, json, importlib, math
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import LAYOUT, layout_reset, W, H, FPS, SAFE_TOP, SAFE_BOT
from cine import frame_img

SIDE, VMARGIN = 70, 30
STORIES = ['story1', 'story2', 'story3', 'story4']

def _alpha(name, flip):
    return np.asarray(frame_img(name, flip).getchannel('A')) > 0

def covered(c, r):
    """Algum pixel opaco do personagem c fica dentro do retângulo r?"""
    x0, y0 = max(c['box'][0], r[0]), max(c['box'][1], r[1]); x1, y1 = min(c['box'][2], r[2]), min(c['box'][3], r[3])
    if x0 >= x1 or y0 >= y1: return False
    S = c['S']; a = _alpha(c['name'], c['flip'])
    fx0, fy0 = (x0 - c['sx']) // S, (y0 - c['sy']) // S
    fx1, fy1 = -(-(x1 - c['sx']) // S), -(-(y1 - c['sy']) // S)
    return bool(a[max(fy0, 0):fy1, max(fx0, 0):fx1].any())

def check(items, close, split):
    fails = []
    for it in items:
        if it['kind'] != 'text': continue
        x0, y0, x1, y1 = it['box']; tx = it.get('txt', '')[:40]
        if split:
            lo, hi = (SIDE, W // 2 - SIDE) if (x0 + x1) / 2 < W // 2 else (W // 2 + SIDE, W - SIDE)
        else:
            lo, hi = SIDE, W - SIDE
        if x0 < lo or x1 > hi: fails.append(f'texto fora da margem lateral ({x0}..{x1}, limite {lo}..{hi}): "{tx}"')
        if y0 < SAFE_TOP or y1 > SAFE_BOT: fails.append(f'texto na margem do Instagram (y {y0}..{y1}): "{tx}"')
    if close: return fails
    covers = [it for it in items if it['kind'] in ('bar', 'card', 'text')]
    for c in (it for it in items if it['kind'] == 'char'):
        x0, y0, x1, y1 = c['box']; rx0, ry0, rx1, ry1 = c['region']; m = c['margin']
        if x0 < rx0 + m or x1 > rx1 - m:
            fails.append(f'personagem {c["name"]} a menos de {m} px da borda lateral ({x0}..{x1}, área {rx0}..{rx1})')
        if y0 < VMARGIN or y1 > H - VMARGIN:
            fails.append(f'personagem {c["name"]} a menos de {VMARGIN} px da borda de cima/baixo (y {y0}..{y1})')
        vx0, vy0, vx1, vy1 = c['view']
        if x0 < vx0 or y0 < vy0 or x1 > vx1 or y1 > vy1:
            fails.append(f'personagem {c["name"]} cortado pela borda da vista')
        for r in covers:
            if covered(c, r['box']):
                what = r.get('what') or (('texto "' + r.get('txt', '')[:30] + '"') if r['kind'] == 'text' else 'barra de cinema')
                fails.append(f'personagem {c["name"]} coberto por {what}')
    return fails

def run_story(mod_name):
    m = importlib.import_module(mod_name); m.setup()
    LAYOUT['fast'] = True
    n = int(m.DUR * FPS); bad = {}; closes = {}; per_shot = {}
    for i in range(n):
        t = i / FPS; layout_reset(True)
        m.frame(t)
        shot = next((k for a, b, k in m.SHOTS if a <= t < b), m.SHOTS[-1][2])
        f = check(LAYOUT['items'], LAYOUT['close'], LAYOUT['split'])
        if LAYOUT['close']: closes[LAYOUT['close']] = closes.get(LAYOUT['close'], 0) + 1
        if f:
            bad[i] = dict(t=round(t, 3), shot=shot, fails=f)
            for x in f: per_shot.setdefault(shot, {}).setdefault(x.split(' (')[0].split(': ')[0], 0); per_shot[shot][x.split(' (')[0].split(': ')[0]] += 1
    layout_reset(False)
    return dict(story=mod_name, frames=n, closes=closes, bad_frames=len(bad), detail=bad, per_shot=per_shot)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
    if out in args: args.remove(out)
    names = args or STORIES
    with Pool(len(names)) as p: res = p.map(run_story, names)
    tot_f = tot_b = 0
    for r in res:
        tot_f += r['frames']; tot_b += r['bad_frames']
        print(f"{r['story']}: {r['frames']} quadros testados, {r['bad_frames']} com falha, closes marcados: {r['closes'] or 'nenhum'}")
        for shot, d in r['per_shot'].items():
            for k, v in d.items(): print(f'    [{shot}] {k}: {v} quadro(s)')
    print(f'TOTAL: {tot_f} quadros testados, {tot_b} quadros com falha')
    if out: json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
