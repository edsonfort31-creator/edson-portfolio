"""Vídeo 1 (versão cinema) — ESCOLHA SEU PLANO: OX PLUS x OX PREMIUM. 14 s, 1080x1920, 30 fps.
Decupagem:
 A 0.00-1.50  plano geral: personagem caminha pela academia (pan com parallax)
 R 1.50-2.20  cartela "ROUND 1" (letreiro retrô), corte seco + pulso grave
 B 2.20-2.90  crash zoom 4x->5x->6x até a faixa dos olhos (letterbox)
 C 2.90-8.25  montagem paralela PLUS / PREMIUM / comum, cortes cada vez mais curtos, riser subindo, relógio
 I 8.25-8.70  inserts relâmpago (olhos, mão, PLUS, PREMIUM) acelerando
 D 8.70-8.83  silêncio total (4 quadros pretos)
 E 8.83-10.90 tela dividida com os dois preços + BOOM; freeze frame com legenda no personagem
 F 10.90-11.40 cartela "THE END"
 G 11.40-14.00 CTA (último quadro)"""
import os, sys, math
from cine import *
from engine import FPS, W, H, font, draw_text, text_size, wrap, pixel_panel, snap
import audio

DUR = 14.0
OUT = os.path.join(ROOT, 'out')
PLUS_NAME, PLUS_PRICE = 'OX PLUS', '289'
PREM_NAME, PREM_PRICE = 'OX PREMIUM', '329'
COMMON = ['Musculação + Spinning', 'Recorrente no cartão, mês a mês, sem comprometer o limite',
          'Contrato de 12 meses, fidelidade de apenas 90 dias']
COMMON_LINE = ' · '.join(COMMON)
PERKS = ['+ 4 convites por mês', '10% de desconto na OX Store']

# ------------------------------------------------------------------ planos (início, fim, nome)
INSERTS = [(8.25, 4, 'eyes'), (None, 3, 'tagplus'), (None, 3, 'hand'), (None, 2, 'tagprem'), (None, 2, 'eyes'), (None, 2, 'tagplus')]
SHOTS = [(0.00, 1.50, 'wide'), (1.50, 2.20, 'round'), (2.20, 2.90, 'crash'),
         (2.90, 3.60, 'c_plus'), (3.60, 4.30, 'c_prem'), (4.30, 5.10, 'c_both1'), (5.10, 5.75, 'c_prem_inv'),
         (5.75, 6.75, 'c_both2'), (6.75, 7.35, 'c_prem_store'), (7.35, 8.25, 'c_both3')]
t = 8.25
for _, n, kind in INSERTS:
    SHOTS.append((t, t + n / FPS, 'ins_' + kind)); t += n / FPS
T_SIL = t; T_BOOM = T_SIL + 4 / FPS
SHOTS += [(T_SIL, T_BOOM, 'silence'), (T_BOOM, 10.90, 'split'), (10.90, 11.40, 'end'), (11.40, DUR, 'cta')]
T_FREEZE = 9.95

def shot_at(t):
    for a, b, k in SHOTS:
        if a <= t < b: return a, b, k
    return SHOTS[-1]

# ------------------------------------------------------------------ áudio
def build_audio(path):
    ev = []
    for i, x in enumerate(np.arange(0.0, T_SIL, 0.5)):                       # relógio discreto
        ev.append((float(x), 'tick' if i % 2 == 0 else 'tock', 0.22 + 0.25 * (x / T_SIL)))
    for a, b, k in SHOTS:                                                       # pulso grave + swoosh nos cortes
        if k in ('round', 'crash', 'c_plus', 'c_prem', 'c_both1', 'c_prem_inv', 'c_both2', 'c_prem_store', 'c_both3', 'end', 'cta'):
            ev.append((a, 'sub', 0.75))
        if k.startswith('ins_'): ev += [(a, 'sub', 0.55), (a, 'tick', 0.6)]
    ev += [(0.0, 'whip', 0.25), (1.50, 'hit', 0.8), (2.20, 'crash', 0.9), (2.27, 'hit', 0.45),
           (3.60, 'whip', 0.9), (5.10, 'whip', 0.6), (6.75, 'whip', 0.7), (7.35, 'whip', 0.5),
           (5.32, 'coin', 0.55), (6.98, 'ding', 0.6), (4.45, 'blip', 0.3),
           (T_BOOM, 'boom', 1.0), (T_BOOM + 0.02, 'plate', 0.55), (T_BOOM + 0.45, 'ding', 0.55), (T_BOOM + 0.75, 'ding', 0.5),
           (T_FREEZE, 'hit', 0.7), (T_FREEZE, 'sub', 0.8), (10.90, 'plate', 0.5), (11.40, 'coin', 0.5), (11.70, 'powerup', 0.4)]
    sections = [(0.0, 2.2, ('bass', 'drums'), 0.45), (2.2, T_SIL, ('bass', 'arp', 'drums'), 0.42),
                (T_BOOM, DUR, ('bass', 'arp', 'lead', 'drums'), 0.62)]
    return audio.mix_cine(DUR, ev, path, sections, silence=(T_SIL, T_BOOM), risers=[(2.9, T_SIL, 0.55)], bpm=128)

# ------------------------------------------------------------------ elementos gráficos
def tag(img, x, y, txt, col=RED, anchor='l'):
    px = txt.isascii()                                         # Press Start 2P não tem bons acentos: usa Anton
    f = font('px', 24) if px else font('anton', 34); w, h = text_size(txt, f)
    x0 = x if anchor == 'l' else (x - w // 2 - 14 if anchor == 'm' else x - w - 28)
    ImageDraw.Draw(img).rectangle([x0, y, x0 + w + 28, y + 44], fill=col)
    draw_text(img, (x0 + 14, y + 10 if px else y + 2), txt, f, fill=CREAM if col != CREAM else BG, pixel=px)

def slam(tl, d=0.12):
    """Escala de 'batida' do texto no corte (1.35 -> 1.0 em ~4 quadros)."""
    return 1 + 0.35 * (1 - ease_out(clamp(tl / d)))

def headline(img, tl, tagtxt, tagcol, txt, size=96, y=320, maxw=960, col=CREAM, sub=None):
    tag(img, W // 2, y, tagtxt, tagcol, anchor='m')
    s = slam(tl); f = font('anton', int(size * s)); yy = y + 70
    for ln in wrap(txt, font('anton', size), maxw):
        draw_text(img, (W // 2, yy), ln, f, fill=col, anchor='mt', shadow=(0, 0, 0), sdist=7, stroke=3, stroke_fill=(20, 10, 10))
        yy += int(size * 1.12)
    return yy

def marquee(img, t, color=(255, 196, 64)):
    """Moldura de lâmpadas (letreiro retrô) piscando em perseguição."""
    d = ImageDraw.Draw(img); m, step = 70, 44; pts = []
    for x in range(m, W - m + 1, step): pts += [(x, 290), (x, H - 360)]
    for y in range(290 + step, H - 360, step): pts += [(m, y), (W - m, y)]
    ph = int(t * 12)
    for i, (x, y) in enumerate(pts):
        on = (i + ph) % 3 != 0
        d.rectangle([x - 8, y - 8, x + 7, y + 7], fill=color if on else (70, 50, 20))

def item_icon(img, cx, cy, kind, k):
    """Ícone de item em pixel art (desenhado pelo código, não é o personagem): convite ou sacola."""
    if k <= 0: return
    d = ImageDraw.Draw(img); u = 8; y = snap(cy - 40 * ease_out(clamp(k * 2)))
    if kind == 'ticket':
        d.rectangle([cx - 9 * u, y - 5 * u, cx + 9 * u, y + 5 * u], fill=GOLD, outline=(90, 50, 10), width=u // 2)
        d.rectangle([cx - 5 * u, y - 2 * u, cx + 5 * u, y + 2 * u], fill=RED)
        for i in (-1, 1): d.rectangle([cx + i * 9 * u - u, y - u, cx + i * 9 * u + u, y + u], fill=BG)
    else:
        d.rectangle([cx - 7 * u, y - 4 * u, cx + 7 * u, y + 7 * u], fill=RED, outline=(80, 10, 14), width=u // 2)
        d.rectangle([cx - 4 * u, y - 8 * u, cx - 3 * u, y - 4 * u], fill=CREAM); d.rectangle([cx + 3 * u, y - 8 * u, cx + 4 * u, y - 4 * u], fill=CREAM)
        d.rectangle([cx - 4 * u, y - 8 * u, cx + 4 * u, y - 7 * u], fill=CREAM)
        draw_text(img, (cx, y + 2 * u), '%', font('px', 40), fill=CREAM, anchor='mm', pixel=True)

# ------------------------------------------------------------------ cena
WORLD = None
CX_MAIN = 360                        # x do personagem no mundo (centro)

def present_frame(tl):
    if tl < 5 / CHAR_FPS: return anim_frame('present', tl, loop=False)
    return anim_frame('present_hold', tl - 5 / CHAR_FPS)

def view(cam_x, cam_y, S, chars, t, **kw):
    return render_view(WORLD, cam_x, cam_y, S, chars, t, **kw)

def eyes_strip(t, tl, S=6):
    # olhos do quadro idle: ~y 40 no quadro (pés em 140) -> mundo FLOOR-100
    ey = FLOOR - 100; vh = H // S
    img = view(CX_MAIN - (W // S) // 2, ey - vh // 2, S, [(anim_frame('idle', tl), CX_MAIN, False, 0)], t)
    letterbox(img, 420)
    return img

def hand_close(t, tl, flip=False):
    S = 6; nm = 'present_04'
    hx = CX_MAIN - 52; hy = FLOOR - 72
    img = view(hx - (W // S) // 2 + int(6 * math.sin(tl * 3)), hy - (H // S) // 2, S, [(nm, CX_MAIN, flip, 0)], t)
    letterbox(img, 520)
    return img

def frame(t):
    a, b, k = shot_at(t); tl = t - a; ca = 0
    if k == 'wide':
        x = 200 + 72 * min(t, 1.35)
        nm = anim_frame('walk', t) if t < 1.35 else 'idle_01'
        cam = int(x - 150 + 8 * t)                          # pan acompanhando (parallax)
        img = view(cam, 0, 4, [(nm, x, False, 0)], t)
    elif k == 'round':
        img = Image.new('RGB', (W, H), BG); marquee(img, t)
        s = slam(tl, 0.1)
        draw_text(img, (W // 2, 820), 'ROUND 1', font('anton', int(250 * s)), fill=CREAM, anchor='mm', shadow=RED, sdist=12, stroke=4, stroke_fill=RED_D)
        draw_text(img, (W // 2, 1030), 'SELECT YOUR PLAN', font('px', 36), fill=GOLD, anchor='mm', pixel=True)
        ca = 8 if tl < 0.1 else 0
    elif k == 'crash':
        steps = [(4, 0), (5, 2), (6, 4)]                    # 4x -> 5x -> 6x em quadros (crash zoom)
        S = 4 if tl < 2 / FPS else 5 if tl < 4 / FPS else 6
        if S < 6:
            ey = FLOOR - 100; vh = H // S
            img = view(CX_MAIN - (W // S) // 2, ey - vh // 2, S, [('idle_01', CX_MAIN, False, 0)], t)
            ca = 12
        else:
            img = eyes_strip(t, tl); ca = 8 if tl < 6 / FPS else 0
    elif k == 'c_plus':                                        # contra-plongée: câmera baixa subindo (tilt)
        S = 6; cy = int(160 - 30 * ease_out(clamp(tl / 0.7)))
        img = view(CX_MAIN - 110, cy, S, [(present_frame(tl), CX_MAIN, False, 0)], t)
        headline(img, tl, 'CAPÍTULO 1', RED, PLUS_NAME, size=150)
    elif k == 'c_prem':                                        # whip pan de entrada
        S = 6; p = ease_out(clamp(tl / 0.16)); blur = int(14 * (1 - p))
        cam = int(CX_MAIN - 70 + 260 * (1 - p))
        img = view(cam, 130, S, [(present_frame(tl), CX_MAIN, True, 0)], t, bg_blur=blur)
        headline(img, tl, 'CAPÍTULO 2', CREAM, PREM_NAME, size=140, col=GOLD)
        ca = 8 if tl < 0.12 else 0
    elif k == 'c_both1':                                       # plano aberto com push lateral
        S = 4; cam = int(CX_MAIN - 135 - 30 + 40 * tl)
        img = view(cam, 0, S, [(anim_frame('idle', tl), CX_MAIN, False, 0)], t)
        headline(img, tl, 'PLUS + PREMIUM', RED_D, COMMON[0], size=96)
    elif k == 'c_prem_inv':                                    # pega o item (convite) — item-get
        S = 5; nm = 'pickup_02' if tl < 0.2 else 'pickup_04'
        img = view(CX_MAIN - 108 + int(10 * tl), 72, S, [(nm, CX_MAIN, True, 0)], t, bg_blur=int(10 * max(0, 1 - tl / 0.12)))
        item_icon(img, W // 2, 1000, 'ticket', prog(tl, 0.2, 0.45))
        headline(img, tl, 'PREMIUM', CREAM, PERKS[0], size=100, col=GOLD)
    elif k == 'c_both2':                                       # close da mão
        img = hand_close(t, tl)
        headline(img, tl, 'PLUS + PREMIUM', RED_D, COMMON[1], size=84)
    elif k == 'c_prem_store':
        S = 5; nm = anim_frame('cheer', tl)
        img = view(CX_MAIN - 108 - int(14 * tl), 72, S, [(nm, CX_MAIN, True, 0)], t, bg_blur=int(10 * max(0, 1 - tl / 0.12)))
        item_icon(img, W // 2 + 170, 1010, 'bag', prog(tl, 0.15, 0.4))
        headline(img, tl, 'PREMIUM', CREAM, PERKS[1], size=100, col=GOLD)
    elif k == 'c_both3':                                       # contra-plongée com push
        S = 6; cy = int(150 - 20 * tl)
        img = view(CX_MAIN - 90 + int(12 * tl), cy, S, [(anim_frame('idle', tl), CX_MAIN, False, 0)], t)
        headline(img, tl, 'PLUS + PREMIUM', RED_D, COMMON[2], size=84)
    elif k.startswith('ins_'):
        kind = k[4:]; ca = 12
        if kind == 'eyes': img = eyes_strip(t, tl)
        elif kind == 'hand': img = hand_close(t, tl)
        else:
            img = Image.new('RGB', (W, H), RED if kind == 'tagplus' else CREAM)
            draw_text(img, (W // 2, 900), PLUS_NAME if kind == 'tagplus' else PREM_NAME, font('anton', 170),
                      fill=CREAM if kind == 'tagplus' else BG, anchor='mm')
    elif k == 'silence':
        img = Image.new('RGB', (W, H), (0, 0, 0)); return img
    elif k == 'split':
        img = split_screen(t, tl); ca = 12 if tl < 0.15 else (10 if abs(t - T_FREEZE) < 0.1 else 0)
    elif k == 'end':
        img = Image.new('RGB', (W, H), (0, 0, 0))
        draw_text(img, (W // 2, 860), 'THE END', font('anton', int(230 * slam(tl, 0.15))), fill=CREAM, anchor='mm', shadow=RED_D, sdist=10)
        ImageDraw.Draw(img).rectangle([300, 1010, 780, 1018], fill=RED)
    else:
        img = cta(t, tl)
    fz = k == 'split' and t >= T_FREEZE
    out = film(img, T_FREEZE if fz else t, ca=ca)
    # fade in / out 0,3 s
    fade = min(prog(t, 0, 0.3), 1 - prog(t, DUR - 0.3, DUR))
    if k == 'cta': sticker_box(out, tl)
    if fade < 1: out = Image.fromarray((np.asarray(out).astype(np.float32) * fade).astype(np.uint8))
    return out

def split_screen(t, tl):
    """Tela dividida: as duas linhas da montagem se encontram. Freeze frame com legenda no personagem."""
    tt = min(t, T_FREEZE); tl2 = tt - T_BOOM
    img = Image.new('RGB', (W, H), BG)
    S = 4; half = W // 2
    for side in (0, 1):
        flip = side == 1
        nm = anim_frame('cheer', tl2) if tl2 < 6 / CHAR_FPS else anim_frame('present_hold', tl2)
        cam = CX_MAIN - (half // S) // 2 + (12 if side == 0 else -12)
        v = render_view(WORLD, cam + (0 if side == 0 else 40), 0, S, [(nm, CX_MAIN, flip, 0)], tt, out_w=half, out_h=H)
        # cada metade entra deslizando de cima/baixo
        p = ease_out(clamp(tl2 / 0.18)); dy = snap((1 - p) * (H if side == 0 else -H))
        img.paste(v, (side * half, dy))
    d = ImageDraw.Draw(img, 'RGBA')
    d.rectangle([half - 6, 0, half + 5, H], fill=RED)
    for side, (nm, pr, col) in enumerate(((PLUS_NAME, PLUS_PRICE, CREAM), (PREM_NAME, PREM_PRICE, GOLD))):
        cx = half // 2 + side * half; q = prog(tl, 0.05 + side * 0.08, 0.2 + side * 0.08)
        if q <= 0: continue
        s = slam(tl - 0.05 - side * 0.08, 0.14)
        tag(img, cx, 300, 'P1' if side == 0 else 'P2', RED if side == 0 else CREAM, anchor='m')
        draw_text(img, (cx, 362), nm, font('anton', int(86 * s)), fill=col, anchor='mt', shadow=(0, 0, 0), sdist=6)
        fp = font('anton', int(170 * s)); fr = font('anton', int(60 * s)); fm = font('inter8', int(34 * s))
        wp = text_size(pr, fp)[0]; wr = text_size('R$', fr)[0]; tot = wr + 10 + wp
        x0 = cx - tot // 2; base = 650
        draw_text(img, (x0, base - int(100 * s)), 'R$', fr, fill=RED, anchor='ls', shadow=(0, 0, 0), sdist=4)
        draw_text(img, (x0 + wr + 10, base), pr, fp, fill=col, anchor='ls', shadow=RED_D, sdist=8)
        draw_text(img, (cx, base + 16), '/mês', fm, fill=col, anchor='mt')
        if side == 1:
            for i, pk in enumerate(PERKS):
                qa = prog(tl, 0.45 + 0.3 * i, 0.6 + 0.3 * i)
                if qa > 0: draw_text(img, (cx, 730 + i * 44), pk, font('inter', 28), fill=CREAM, anchor='mt', alpha=255 * qa)
    # linha comum, atravessando as duas metades (as linhas se encontram)
    q = prog(tl, 0.9, 1.1)
    if q > 0:
        d.rectangle([40, 850, W - 40, 1010], fill=(8, 6, 6, int(225 * q)))
        d.rectangle([40, 850, W - 40, 855], fill=RED + (int(255 * q),))
        y = 872
        for ln in wrap(COMMON_LINE, font('inter', 30), W - 140):
            draw_text(img, (W // 2, y), ln, font('inter', 30), fill=CREAM, anchor='mt', alpha=255 * q); y += 42
    if t >= T_FREEZE:                                         # freeze frame com legenda (Tarantino)
        k = ease_out(prog(t, T_FREEZE, T_FREEZE + 0.12))
        a = np.asarray(img).astype(np.float32); g = a.mean(2, keepdims=True)
        a = a * (1 - 0.45 * k) + g * 0.45 * k; a[..., 0] *= 1 + 0.12 * k
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        x0 = 70; y0 = 1420
        d.rectangle([x0, y0, x0 + int(380 * k), y0 + 128], fill=RED)
        if k > 0.6:
            draw_text(img, (x0 + 22, y0 + 14), 'EDSON', font('anton', 64), fill=CREAM)
            draw_text(img, (x0 + 24, y0 + 90), 'CONSULTOR OX', font('px', 20), fill=CREAM, pixel=True)
            d.polygon([(x0 + 180, y0), (x0 + 220, y0), (x0 + 200, y0 - 34)], fill=RED)
    return img

def cta(t, tl):
    """Tela final: só o texto do CTA + caixinha vazia para o adesivo (desenhada depois da pós, em frame())."""
    S = 6; cx = int(CX_MAIN - 120 + 10 * ease_out(clamp(tl / 2.6)))   # deslize lateral lento
    img = view(cx, 160, S, [(present_frame(tl), CX_MAIN, False, 0)], t)   # pés em ~1416 px: área da caixinha livre
    d = ImageDraw.Draw(img, 'RGBA'); d.rectangle([0, 270, W, 640], fill=(8, 6, 6, 200))
    d.rectangle([0, 270, W, 277], fill=RED)
    y = 310
    for ln in wrap(CTA_TEXT, font('anton', 84), W - 120):
        draw_text(img, (W // 2, y), ln, font('anton', int(84 * slam(tl, 0.15))), anchor='mt', shadow=RED_D, sdist=6); y += 98
    ImageDraw.Draw(img).rectangle([0, 1440, W, 1610], fill=(14, 13, 12))   # faixa limpa atrás da caixinha
    return img

def main(mode='preview'):
    global WORLD
    WORLD = build_world()
    os.makedirs(OUT, exist_ok=True)
    from engine import encode
    if mode == 'stills':
        ts = [float(x) for x in sys.argv[2:]]
        ims = [frame(x) for x in ts]
        strip = Image.new('RGB', (len(ims) * 370, 640), (255, 255, 255))
        for i, im in enumerate(ims): strip.paste(im.resize((360, 640), Image.LANCZOS), (i * 370, 0))
        strip.save('/tmp/claude-0/s/672846126639/scratchpad/s1strip.png'); return
    wav = build_audio(f'{OUT}/s1.wav')
    name = 'Story-Planos-1-Plus-Premium.mp4' if mode == 'full' else 'preview-cine-v1.mp4'
    encode((frame(i / FPS) for i in range(int(DUR * FPS))), wav, f'{OUT}/{name}', crf=15 if mode == 'full' else 18)
    frame(T_BOOM + 0.9).save(f'{OUT}/' + name.replace('.mp4', '-capa.png'))

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'preview')
