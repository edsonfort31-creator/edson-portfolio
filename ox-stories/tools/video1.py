"""Vídeo 1 — SELECT YOUR PLAN: OX PLUS x OX PREMIUM (12 s, 1080x1920, 30 fps)."""
import sys, os
from engine import *
import audio

DUR = 12.0
OUT = os.path.join(ROOT, 'out')

# ---------------------------------------------------------------- textos (exatamente como no briefing)
PLUS = ('OX PLUS', '289')
PREM = ('OX PREMIUM', '329')
COMMON = ['Musculação + Spinning',
          'Recorrente no cartão, mês a mês, sem comprometer o limite',
          'Contrato de 12 meses, fidelidade de apenas 90 dias']
PERKS = ['+ 4 convites por mês', '10% de desconto na OX Store']
CTA = 'Toque no link e fale com o Edson, consultor OX'
WPP = '(48) 92000-9055'

# ---------------------------------------------------------------- tempos
T_PLUS, T_BOX, T_PREM, T_LVL, T_PK1, T_PK2 = 2.0, 3.25, 5.0, 5.45, 6.15, 6.75
T_P1, T_P2, T_CTA, T_BLINK = 8.05, 8.95, 10.0, 11.05

EVENTS = [(0.15, 'swoosh', 0.7), (0.35, 'blip', 0.5), (0.55, 'blip', 0.5), (0.9, 'hit', 0.9), (0.92, 'plate', 0.6),
          (1.25, 'plate', 0.45), (1.5, 'swoosh', 0.6), (1.85, 'select', 0.8),
          (T_PLUS, 'swoosh', 0.8), (T_PLUS + 0.33, 'plate', 0.9), (T_PLUS + 0.4, 'coin', 0.5),
          (T_BOX, 'select', 0.7),
          (T_PREM, 'swoosh', 0.8), (T_PREM + 0.33, 'plate', 1.0), (T_LVL, 'powerup', 0.75),
          (T_PK1, 'coin', 0.75), (T_PK2, 'coin', 0.75),
          (T_P1, 'ding', 0.8), (T_P2, 'ding', 0.8), (T_CTA, 'fanfare', 0.7), (T_CTA + 0.05, 'swoosh', 0.6),
          (T_BLINK, 'blip', 0.4), (11.3, 'coin', 0.5)]
# blips da digitação do quadro comum
_chars = sum(len(c) for c in COMMON); TYPE0, TYPE1 = T_BOX + 0.2, T_BOX + 1.6
for i in range(0, _chars, 5): EVENTS.append((TYPE0 + (TYPE1 - TYPE0) * i / _chars, 'blip', 0.18))

CARD_Y0, CARD_Y1 = 500, 1000
PLUS_X, PREM_X, CW = 40, 556, 484
BOX = (300, 1036, 1040, 1316)

def card(img, x, name, price, t_in, lines, t_lines, t, pulse_t=None, active=False):
    p = ease_out(prog(t, t_in, t_in + 0.33))
    if p <= 0: return
    off = (1 - p) * (-640 if x < 300 else 640)
    x0 = snap(x + off); y0 = CARD_Y0
    pixel_panel(img, (x0, y0, x0 + CW, CARD_Y1), fill=DARK, border=RED)
    d = ImageDraw.Draw(img); d.fontmode = '1'
    # aba "P1/P2"
    tag = 'P1' if name == PLUS[0] else 'P2'
    d.rectangle([x0 + 24, y0 + 26, x0 + 92, y0 + 62], fill=RED)
    draw_text(img, (x0 + 58, y0 + 45), tag, font('px', 24), fill=CREAM, anchor='mm', pixel=True)
    draw_text(img, (x0 + CW - 28, y0 + 45), 'PLAN', font('px', 16), fill=(150, 130, 120), anchor='rm', pixel=True)
    # nome
    draw_text(img, (x0 + CW // 2, y0 + 80), name, font('anton', 80), anchor='mt', shadow=RED_D, sdist=6)
    # preço
    s = 1.0
    if pulse_t is not None: s = 1 + 0.18 * max(0, 1 - abs(t - pulse_t - 0.08) / 0.3)
    fp = font('anton', int(132 * s)); fr = font('anton', int(56 * s)); fm = font('inter8', int(34 * s))
    wp, _ = text_size(price, fp); wr, _ = text_size('R$', fr); wm, _ = text_size('/mês', fm)
    tot = wr + 12 + wp + 8 + wm; px0 = x0 + CW // 2 - tot // 2; base = y0 + 318
    col = GOLD if active else CREAM
    draw_text(img, (px0, base - int(78 * s)), 'R$', fr, fill=RED, anchor='ls', shadow=(0, 0, 0), sdist=4)
    draw_text(img, (px0 + wr + 12, base), price, fp, fill=col, anchor='ls', shadow=RED_D, sdist=7)
    draw_text(img, (px0 + wr + 12 + wp + 8, base), '/mês', fm, fill=col, anchor='ls')
    # divisória em pixels
    for i in range(x0 + 32, x0 + CW - 32, 16): d.rectangle([i, y0 + 342, i + 7, y0 + 345], fill=RED)
    # linhas
    for i, (ln, tl) in enumerate(zip(lines, t_lines)):
        q = prog(t, tl, tl + 0.18)
        if q <= 0: continue
        yy = y0 + 364 + i * 42
        sx = snap(x0 + 34 - (1 - ease_out(q)) * 40)
        d.rectangle([sx, yy + 10, sx + 11, yy + 21], fill=GOLD if i else RED)
        draw_text(img, (sx + 24, yy), ln, font('inter', 28), fill=CREAM, alpha=255 * q)

def selector(img, x, t):
    if int(t * 10) % 2: return
    d = ImageDraw.Draw(img); x0, y0, x1, y1 = x - 14, CARD_Y0 - 14, x + CW + 14, CARD_Y1 + 14
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.rectangle([min(cx, cx + sx * 64), min(cy, cy + sy * 12), max(cx, cx + sx * 64), max(cy, cy + sy * 12)], fill=GOLD)
        d.rectangle([min(cx, cx + sx * 12), min(cy, cy + sy * 64), max(cx, cx + sx * 12), max(cy, cy + sy * 64)], fill=GOLD)

def common_box(img, t):
    a = prog(t, T_BOX, T_BOX + 0.2)
    if t >= T_P1 - 0.25: a = 0
    if a <= 0: return
    x0, y0, x1, y1 = BOX; sy = snap((1 - back_out(a)) * 40)
    pixel_panel(img, (x0, y0 + sy, x1, y1 + sy), fill=(12, 10, 10), border=CREAM, inner=RED, b=6)
    d = ImageDraw.Draw(img, 'RGBA')
    d.polygon([(x0 + 2, y0 + 54 + sy), (x0 - 36, y0 + 30 + sy), (x0 + 2, y0 + 86 + sy)], fill=CREAM)   # rabicho do balão
    draw_text(img, (x0 + 30, y0 + 30 + sy), 'PLUS + PREMIUM', font('px', 20), fill=RED, pixel=True)
    # digitação
    nshow = int(_chars * prog(t, TYPE0, TYPE1)); y = y0 + 70 + sy; f = font('inter', 28)
    for ln in COMMON:
        vis = ln[:max(0, nshow)]; nshow -= len(ln)
        for k, wl in enumerate(wrap(ln, f, x1 - x0 - 96)):
            if not vis: break
            part = vis[:len(wl)]; vis = vis[len(wl) + 1:]
            if k == 0: d.rectangle([x0 + 32, y + 11, x0 + 43, y + 22], fill=GOLD)
            draw_text(img, (x0 + 58, y), part, f, fill=CREAM)
            y += 37
        y += 8 if vis == '' else 0

def price_box(img, t):
    a = prog(t, T_P1 - 0.2, T_P1)
    if t >= T_CTA: return
    if a <= 0: return
    x0, y0, x1, y1 = BOX
    pixel_panel(img, BOX, fill=(12, 10, 10), border=GOLD, inner=RED, b=6)
    draw_text(img, ((x0 + x1) // 2, y0 + 34), 'SELECT YOUR PLAN', font('px', 20), fill=GOLD, anchor='mt', pixel=True)
    for i, (nm, pr, tt) in enumerate(((PLUS[0], PLUS[1], T_P1), (PREM[0], PREM[1], T_P2))):
        q = prog(t, tt, tt + 0.2)
        if q <= 0: continue
        y = y0 + 76 + i * 104; s = 1 + 0.25 * (1 - ease_out(q))
        draw_text(img, (x0 + 40, y + 52), nm, font('anton', int(50 * s)), anchor='lm', shadow=RED_D, sdist=5, alpha=255 * q)
        draw_text(img, (x1 - 40, y + 52), f'R$ {pr}/mês', font('anton', int(62 * s)), fill=GOLD, anchor='rm', shadow=RED_D, sdist=6, alpha=255 * q)

def character(img, t):
    """Entrada lateral andando (deslocamento + passo) e virada para frente. Saltinho a cada impacto."""
    floor = 1648
    hop = 0
    for ti in (T_PLUS + 0.33, T_PREM + 0.33, T_LVL, T_PK1, T_PK2, T_P1, T_P2):
        q = prog(t, ti, ti + 0.3)
        if 0 < q < 1: hop = max(hop, math.sin(q * math.pi) * 24)
    if t < 1.2:
        sp = sprite('A_body_side_consultor')
        x = -170 + (40 + 40 + 170) * ease_out(prog(t, 0.15, 1.2))
        step = 8 if (int(t * 30) // 4) % 2 and t < 1.15 else 0
        put(img, sp, snap(x), floor - sp.height - step)
    else:
        sp = sprite('A_body_front_consultor')
        breath = 4 if (int(t * 30) // 18) % 2 else 0
        land = 1 - prog(t, 1.2, 1.32)
        if land > 0: sp = flash_white(sp, land * 0.7)
        put(img, sp, 40, floor - sp.height - snap(hop) + breath)

def intro_text(img, t):
    if t < 0.15 or t > 1.75: return
    cy = 820
    if t < 0.9:
        q = ease_out(prog(t, 0.15, 0.45)); size = int(230 - 70 * q)
        draw_text(img, (W // 2, cy), 'ROUND 1', font('anton', size), fill=CREAM, anchor='mm', shadow=RED, sdist=10, alpha=255 * q)
    else:
        q = prog(t, 0.9, 1.05); out = prog(t, 1.45, 1.75)
        size = int(320 - 100 * ease_out(q))
        draw_text(img, (W // 2, cy - 20), 'ROUND 1', font('anton', 110), fill=CREAM, anchor='mm', shadow=RED_D, sdist=6, alpha=255 * (1 - out))
        draw_text(img, (W // 2, cy + 130), 'FIGHT!', font('anton', size), fill=RED, anchor='mm', stroke=6, stroke_fill=CREAM,
                  shadow=(0, 0, 0), sdist=12, alpha=255 * (1 - out))

def title(img, t, txt='SELECT YOUR PLAN'):
    q = prog(t, 1.5, 1.85)
    if q <= 0: return
    y = snap(400 - (1 - back_out(q)) * 260)
    draw_text(img, (W // 2, y), txt, font('anton', 104), fill=CREAM, anchor='mt', shadow=RED, sdist=8)
    if int(t * 4) % 2 == 0 and t > 1.9:
        d = ImageDraw.Draw(img)
        for sx in (1, -1):                         # setas ◀ ▶ em pixel
            cx = W // 2 + sx * 470; cy = y + 62
            for i in range(5): d.rectangle([cx - sx * i * 8 - 4, cy - (4 - i) * 8 - 4, cx - sx * i * 8 + 3, cy + (4 - i) * 8 + 3], fill=GOLD)

def level_up(img, t):
    q = prog(t, T_LVL, T_LVL + 0.15); out = prog(t, T_PK1 - 0.2, T_PK1)
    if q <= 0 or out >= 1: return
    y = snap(CARD_Y0 + 488 - 6 * ease_out(prog(t, T_LVL, T_LVL + 0.4)))
    col = GOLD if int(t * 15) % 2 else CREAM
    cx = PREM_X + CW // 2
    ImageDraw.Draw(img, 'RGBA').rectangle([cx - 200, y - 62, cx + 200, y + 10], fill=(8, 6, 6, int(220 * (1 - out))))
    draw_text(img, (cx, y), 'LEVEL UP!', font('px', 44), fill=col, anchor='mb', shadow=RED_D, sdist=6, pixel=True, alpha=255 * (1 - out))

def cta(img, t):
    q = prog(t, T_CTA, T_CTA + 0.3)
    if q <= 0: return
    dim(img, 0.72 * q)
    off = snap((1 - back_out(q)) * 700)
    x0, y0, x1, y1 = 60, 520 + off, 1020, 1520 + off
    pixel_panel(img, (x0, y0, x1, y1), fill=(16, 12, 12), border=RED, b=10, alpha=250)
    draw_text(img, (W // 2, y0 + 40), 'YOU WIN', font('px', 44), fill=GOLD if int(t * 6) % 2 else CREAM, anchor='mt', shadow=RED_D, sdist=6, pixel=True)
    face = 'A_bust_smug' if T_BLINK <= t < T_BLINK + 0.15 else 'A_bust_smile'
    b = sprite(face, 2); put(img, b, W // 2 - b.width // 2, y0 + 110)
    d = ImageDraw.Draw(img); d.rectangle([x0 + 40, y0 + 110 + b.height, x1 - 40, y0 + 110 + b.height + 7], fill=RED)
    f = font('anton', 62); y = y0 + 110 + b.height + 28
    for ln in wrap(CTA, f, x1 - x0 - 120):
        draw_text(img, (W // 2, y), ln, f, anchor='mt', shadow=RED_D, sdist=5); y += 78
    # pílula do WhatsApp
    by = y1 - 190
    pixel_panel(img, (x0 + 70, by, x1 - 70, by + 150), fill=RED, border=CREAM, inner=CREAM, b=6, alpha=255, shadow=False)
    draw_text(img, (W // 2, by + 24), 'WHATSAPP', font('px', 24), fill=CREAM, anchor='mt', pixel=True)
    pq = 1 + 0.06 * max(0, math.sin((t - T_CTA) * 9))
    draw_text(img, (W // 2, by + 98), WPP, font('anton', int(78 * pq)), fill=CREAM, anchor='mm', shadow=RED_D, sdist=5)

DUST = [(random.Random(i).uniform(0, W), random.Random(i + 50).uniform(300, 1600), random.Random(i + 9).uniform(20, 60)) for i in range(26)]

def frame(t, base, neon):
    img = bg_frame(base, neon, t)
    d = ImageDraw.Draw(img, 'RGBA')
    for (x, y, v) in DUST:                                   # poeira flutuando em pixels
        yy = (y - t * v) % 1400 + 300
        d.rectangle([snap(x), snap(yy), snap(x) + 3, snap(yy) + 3], fill=(241, 230, 207, 50))
    hud(img, t, ease_out(prog(t, 0.2, 1.4)), max(0, int(DUR - t)))
    title(img, t)
    nh = (1 if t >= T_PLUS + 0.33 else 0) + (1 if t >= T_PREM + 0.33 else 0) + (t >= T_PK1) + (t >= T_PK2)
    last = max([x for x in (T_PLUS + 0.33, T_PREM + 0.33, T_PK1, T_PK2) if x <= t] or [0])
    if t < T_CTA: combo(img, last, t, nh, x=1036, y=1336)
    card(img, PLUS_X, PLUS[0], PLUS[1], T_PLUS, [COMMON[0]], [T_PLUS + 0.45], t, pulse_t=T_P1, active=T_P1 <= t < T_P2)
    card(img, PREM_X, PREM[0], PREM[1], T_PREM, [COMMON[0]] + PERKS, [T_PREM + 0.45, T_PK1, T_PK2], t, pulse_t=T_P2, active=t >= T_P2)
    if T_P1 <= t < T_P2: selector(img, PLUS_X, t)
    if T_P2 <= t < T_CTA: selector(img, PREM_X, t)
    level_up(img, t)
    for ti, cx in ((T_PLUS + 0.33, PLUS_X + CW // 2), (T_PREM + 0.33, PREM_X + CW // 2)):
        sparks(img, t, ti, cx, CARD_Y0 + 200, seed=int(ti * 10))
    sparks(img, t, T_PK1, PREM_X + 120, CARD_Y0 + 420, n=10, seed=3, spread=140)
    sparks(img, t, T_PK2, PREM_X + 120, CARD_Y0 + 462, n=10, seed=4, spread=140)
    common_box(img, t); price_box(img, t)
    character(img, t)
    intro_text(img, t)
    cta(img, t)
    # impactos: tremor + flash
    dx, dy = 0, 0
    for ti, amp in ((0.9, 24), (T_PLUS + 0.33, 14), (T_PREM + 0.33, 18)):
        sx, sy = shake(t, ti, 0.3, amp, seed=int(ti * 7)); dx += sx; dy += sy
    if dx or dy:
        img = img.transform(img.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.NEAREST, fillcolor=BG)
    flash(img, 0.75 * (1 - prog(t, 0.9, 1.05)) if t >= 0.9 else 0)
    flash(img, 0.35 * (1 - prog(t, T_PREM + 0.33, T_PREM + 0.45)) if t >= T_PREM + 0.33 else 0)
    flash(img, 0.5 * (1 - prog(t, T_CTA, T_CTA + 0.12)) if t >= T_CTA else 0, col=(255, 240, 220))
    # fade in / out 0,3 s
    flash(img, 1 - prog(t, 0, 0.3), (0, 0, 0)); flash(img, prog(t, DUR - 0.3, DUR), (0, 0, 0))
    return scanlines(img)

def main(mode='full'):
    base, neon = build_gym()
    os.makedirs(OUT, exist_ok=True)
    if mode == 'stills':
        ts = [float(x) for x in sys.argv[2:]] or [1.0, 3.9, 7.2, 9.4, 11.4]
        ims = [frame(t, base, neon) for t in ts]
        for t, im in zip(ts, ims): im.save(f'{OUT}/v1_t{t:05.2f}.png')
        return ims
    wav = audio.mix(DUR, EVENTS, f'{OUT}/v1.wav', bpm=132)
    n = int(DUR * FPS)
    name = 'Story-Planos-1-Plus-Premium.mp4' if mode == 'full' else 'preview-v1.mp4'
    encode((frame(i / FPS, base, neon) for i in range(n)), wav, f'{OUT}/{name}', crf=15 if mode == 'full' else 20)
    frame(T_P2 + 0.5, base, neon).save(f'{OUT}/' + name.replace('.mp4', '-capa.png'))

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'full')
