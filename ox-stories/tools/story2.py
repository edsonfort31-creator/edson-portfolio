"""Vídeo 2 (cinema) — OX WEEK e OX WEEKEND. 13,6 s, 1080x1920, 30 fps.
 A 0.00-1.30 plano geral: personagem entra andando, pan com parallax
 C1 1.30-2.00 cartela "CAPÍTULO 1: OX WEEK"
 B 2.00-3.60 contra-plongée apresentando + condição do WEEK
 X 3.60-4.20 crash zoom 4x->6x->10x nos olhos
 C2 4.20-4.90 cartela "CAPÍTULO 2: OX WEEKEND" (whip)
 D 4.90-6.50 whip pan de entrada + condição do WEEKEND
 I 6.50-7.0x inserts acelerando (mão, olhos, WEEK, WEEKEND)
 S 4 quadros de silêncio  ->  E tela dividida + BOOM, freeze frame
 F THE END  ->  G CTA (últimos 2,5 s)"""
import os, sys
from shots import *
import audio

DUR = 13.6
OUT = os.path.join(ROOT, 'out')
WEEK = ('OX WEEK', '159', '2x por semana, exceto feriados')
WKND = ('OX WEEKEND', '159', 'sábados, domingos e feriados')

SHOTS = [(0.00, 1.30, 'wide'), (1.30, 2.00, 'ch1'), (2.00, 3.60, 'week'), (3.60, 4.20, 'crash'),
         (4.20, 4.90, 'ch2'), (4.90, 6.50, 'wknd')]
t = 6.50
for n, kind in ((4, 'hand'), (4, 'tagweek'), (3, 'eyes'), (3, 'tagwknd'), (2, 'hand'), (2, 'tagweek'), (2, 'tagwknd')):
    SHOTS.append((t, t + n / FPS, 'ins_' + kind)); t += n / FPS
T_SIL = t; T_BOOM = T_SIL + 4 / FPS; T_FREEZE = T_BOOM + 1.25; T_END = T_BOOM + 2.2; T_CTA = T_END + 0.5
SHOTS += [(T_SIL, T_BOOM, 'silence'), (T_BOOM, T_END, 'split'), (T_END, T_CTA, 'end'), (T_CTA, DUR, 'cta')]

def build_audio(path):
    ev = [(float(x), 'tick' if i % 2 == 0 else 'tock', 0.22 + 0.25 * (x / T_SIL)) for i, x in enumerate(np.arange(0, T_SIL, 0.5))]
    for a, b, k in SHOTS:
        if k in ('ch1', 'week', 'crash', 'ch2', 'wknd', 'end', 'cta'): ev.append((a, 'sub', 0.75))
        if k.startswith('ins_'): ev += [(a, 'sub', 0.55), (a, 'tick', 0.6)]
    ev += [(0.0, 'whip', 0.25), (1.30, 'hit', 0.8), (2.00, 'whip', 0.4), (2.35, 'coin', 0.45), (3.60, 'crash', 0.9), (3.67, 'hit', 0.45),
           (4.20, 'hit', 0.8), (4.90, 'whip', 0.9), (5.25, 'coin', 0.45),
           (T_BOOM, 'boom', 1.0), (T_BOOM + 0.02, 'plate', 0.55), (T_BOOM + 0.15, 'ding', 0.5), (T_BOOM + 0.25, 'ding', 0.45),
           (T_FREEZE, 'hit', 0.7), (T_FREEZE, 'sub', 0.8), (T_END, 'plate', 0.5), (T_CTA, 'coin', 0.5), (T_CTA + 0.3, 'powerup', 0.4)]
    sections = [(0.0, 2.0, ('bass', 'drums'), 0.45), (2.0, T_SIL, ('bass', 'arp', 'drums'), 0.42),
                (T_BOOM, DUR, ('bass', 'arp', 'lead', 'drums'), 0.62)]
    return audio.mix_cine(DUR, ev, path, sections, silence=(T_SIL, T_BOOM), risers=[(2.0, T_SIL, 0.55)], bpm=124)

def frame(t):
    a, b, k = shot_at(SHOTS, t); tl = t - a; ca = 0; fz = None
    if k == 'wide':                                             # entra pela direita andando (espelhado)
        x = 250 + 72 * min(t, 1.15)
        nm = anim_frame('walk', t) if t < 1.15 else 'idle_01'
        img = view(int(x - 135 + 6 * t), 0, 4, [(nm, x, False, 0)], t)
    elif k in ('ch1', 'ch2'):
        img = Image.new('RGB', (W, H), BG)
        chapter_card(img, t, tl, 'CAPÍTULO 1' if k == 'ch1' else 'CAPÍTULO 2', WEEK[0] if k == 'ch1' else WKND[0],
                     col=GOLD if k == 'ch1' else CREAM)
        ca = 8 if tl < 0.1 else 0
    elif k == 'week':                                           # contra-plongée com tilt
        cy = int(160 - 30 * ease_out(clamp(tl / 0.8)))
        img = view(CX_MAIN - 110 + int(8 * tl), cy, 6, [(present_frame(tl), CX_MAIN, False, 0)], t)
        y = headline(img, tl, 'CAPÍTULO 1', RED, WEEK[0], size=140)
        price_line(img, tl - 0.3, y + 10, WEEK[1])
        sub_line(img, tl - 0.55, y + 190, WEEK[2])
    elif k == 'crash':
        S = 4 if tl < 2 / FPS else 6 if tl < 4 / FPS else 10
        if S < 10:
            vh = H // S; img = view(CX_MAIN - (W // S) // 2, EYE_Y - vh // 2, S, [('idle_01', CX_MAIN, False, 0)], t); ca = 12
        else: img = eyes_strip(t, tl); ca = 8 if tl < 6 / FPS else 0
    elif k == 'wknd':                                           # whip pan de entrada
        p = ease_out(clamp(tl / 0.16)); blur = int(14 * (1 - p))
        img = view(int(CX_MAIN - 70 + 260 * (1 - p) - 8 * tl), 130, 6, [(present_frame(tl), CX_MAIN, False, 0)], t, bg_blur=blur)
        y = headline(img, tl, 'CAPÍTULO 2', CREAM, WKND[0], size=140, col=GOLD)
        price_line(img, tl - 0.3, y + 10, WKND[1], col=GOLD)
        sub_line(img, tl - 0.55, y + 190, WKND[2])
        ca = 8 if tl < 0.12 else 0
    elif k.startswith('ins_'):
        kind = k[4:]; ca = 12
        if kind == 'eyes': img = eyes_strip(t, tl)
        elif kind == 'hand': img = hand_close(t, tl)
        else:
            wk = kind == 'tagweek'
            img = Image.new('RGB', (W, H), RED if wk else CREAM)
            draw_text(img, (W // 2, 900), WEEK[0] if wk else WKND[0], font('anton', 170), fill=CREAM if wk else BG, anchor='mm')
    elif k == 'silence':
        return Image.new('RGB', (W, H), (0, 0, 0))
    elif k == 'split':
        panels = [dict(tag='P1', tagcol=RED, name=WEEK[0], price=WEEK[1], suffix='', col=CREAM, lines=[WEEK[2]]),
                  dict(tag='P2', tagcol=CREAM, name=WKND[0], price=WKND[1], suffix='', col=GOLD, lines=[WKND[2]])]
        img = split_generic(t, tl, T_BOOM, T_FREEZE, panels, name_size=80)
        ca = 12 if tl < 0.15 else (10 if abs(t - T_FREEZE) < 0.1 else 0)
        if t >= T_FREEZE: fz = T_FREEZE
    elif k == 'end':
        img = Image.new('RGB', (W, H), (0, 0, 0)); end_card(img, tl)
    else:
        img = cta(t, tl)
    return finish(img, t, DUR, k, tl, ca=ca, grain_t=fz)

def price_line(img, tl, y, price, col=CREAM):
    if tl < 0: return
    s = slam(tl, 0.12)
    fp = font('anton', int(150 * s)); fr = font('anton', int(56 * s))
    wp = text_size(price, fp)[0]; wr = text_size('R$', fr)[0]; x0 = W // 2 - (wr + 10 + wp) // 2
    draw_text(img, (x0, y + 160 - int(90 * s)), 'R$', fr, fill=RED, anchor='ls', shadow=(0, 0, 0), sdist=4)
    draw_text(img, (x0 + wr + 10, y + 160), price, fp, fill=col, anchor='ls', shadow=RED_D, sdist=8)

def sub_line(img, tl, y, txt):
    if tl < 0: return
    q = clamp(tl / 0.15); f = font('inter8', 40)
    w = text_size(txt, f)[0]
    ImageDraw.Draw(img, 'RGBA').rectangle([W // 2 - w // 2 - 24, y - 10, W // 2 + w // 2 + 24, y + 56], fill=(8, 6, 6, int(210 * q)))
    draw_text(img, (W // 2, y), txt, f, fill=CREAM, anchor='mt', alpha=255 * q)

def setup():
    set_world(build_world('gym', seed=5))

def main(mode='preview'):
    setup()
    if mode == 'stills':
        stills(frame, [float(x) for x in sys.argv[2:]]); return
    wav = build_audio(f'{OUT}/s2.wav')
    name = 'Story-Planos-2-Week-Weekend'
    render_story(frame, DUR, wav, f'{OUT}/{name}.mp4', T_BOOM + 1.0, f'{OUT}/{name}-capa.png', crf=15)
    os.remove(wav)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'full')
