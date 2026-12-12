"""Vídeo 4 (cinema) — SPINNING. 13 s, 1080x1920, 30 fps. Estúdio de spinning (bikes desenhadas pelo código;
a sprite sheet não tem pose pedalando, então o personagem apresenta ao lado das bikes).
 A wide andando entre as bikes -> cartela CAPÍTULO 1: SPINNING -> contra-plongée com a grade de horários
 -> crash zoom nos olhos -> cartela CAPÍTULO 2: AULA AVULSA -> relógio dos horários / mão / inserts acelerando
 -> 4 quadros de silêncio -> BOOM: "Aula avulsa de spinning: R$ 80" com o personagem inteiro -> freeze -> THE END -> CTA
 Textos do vídeo (exatos): "Spinning: segunda, quarta e sexta, às 9h e às 19h" e "Aula avulsa de spinning: R$ 80".
 Nenhum outro preço de aula aparece neste vídeo."""
import os, sys
from shots import *
import audio

DUR = 13.0
OUT = os.path.join(ROOT, 'out')
SCHED = 'Spinning: segunda, quarta e sexta, às 9h e às 19h'
A_NAME, A_PRICE = 'Aula avulsa de spinning:', '80'

SHOTS = [(0.00, 1.40, 'wide'), (1.40, 2.10, 'ch1'), (2.10, 4.00, 'sched'), (4.00, 4.60, 'crash'),
         (4.60, 5.30, 'ch2'), (5.30, 6.10, 'clock'), (6.10, 6.80, 'hand')]
t = 6.80
for n, kind in ((4, 'eyes'), (3, 'clock'), (3, 'tag'), (2, 'hand'), (2, 'clock'), (2, 'eyes')):
    SHOTS.append((t, t + n / FPS, 'ins_' + kind)); t += n / FPS
T_SIL = t; T_BOOM = T_SIL + 4 / FPS; T_FREEZE = T_BOOM + 1.5; T_END = T_BOOM + 2.45; T_CTA = T_END + 0.5
SHOTS += [(T_SIL, T_BOOM, 'silence'), (T_BOOM, T_END, 'reveal'), (T_END, T_CTA, 'end'), (T_CTA, DUR, 'cta')]

def build_audio(path):
    ev = [(float(x), 'tick' if i % 2 == 0 else 'tock', 0.22 + 0.3 * (x / T_SIL)) for i, x in enumerate(np.arange(0, T_SIL, 0.5))]
    for a, b, k in SHOTS:
        if k in ('ch1', 'sched', 'crash', 'ch2', 'clock', 'hand', 'end', 'cta'): ev.append((a, 'sub', 0.75))
        if k.startswith('ins_'): ev += [(a, 'sub', 0.55), (a, 'tick', 0.6)]
    ev += [(0.0, 'whip', 0.25), (1.40, 'hit', 0.8), (2.10, 'whip', 0.4), (2.5, 'blip', 0.4), (2.8, 'blip', 0.4), (3.1, 'blip', 0.4),
           (4.00, 'crash', 0.9), (4.07, 'hit', 0.45), (4.60, 'hit', 0.8), (5.30, 'whip', 0.9),
           (T_BOOM, 'boom', 1.0), (T_BOOM + 0.02, 'plate', 0.55), (T_BOOM + 0.15, 'ding', 0.5), (T_BOOM + 0.25, 'ding', 0.45),
           (T_FREEZE, 'hit', 0.7), (T_FREEZE, 'sub', 0.8), (T_END, 'plate', 0.5), (T_CTA, 'coin', 0.5), (T_CTA + 0.3, 'powerup', 0.4)]
    sections = [(0.0, 2.1, ('bass', 'drums'), 0.45), (2.1, T_SIL, ('bass', 'arp', 'drums'), 0.42),
                (T_BOOM, DUR, ('bass', 'arp', 'lead', 'drums'), 0.62)]
    return audio.mix_cine(DUR, ev, path, sections, silence=(T_SIL, T_BOOM), risers=[(2.1, T_SIL, 0.55)], bpm=132)

def clock_icon(img, cx, cy, t, u=12, col=CREAM):
    """Relógio em pixel art com ponteiros girando (objeto desenhado pelo código)."""
    d = ImageDraw.Draw(img); r = 14
    for i in range(64):
        a = i / 64 * 2 * math.pi; x, y = cx + math.cos(a) * r * u, cy + math.sin(a) * r * u
        d.rectangle([snap(x, u), snap(y, u), snap(x, u) + u - 1, snap(y, u) + u - 1], fill=col)
    for i in range(12):
        a = i / 12 * 2 * math.pi; x, y = cx + math.cos(a) * (r - 3) * u, cy + math.sin(a) * (r - 3) * u
        d.rectangle([snap(x, u), snap(y, u), snap(x, u) + u - 1, snap(y, u) + u - 1], fill=RED)
    for (ln, sp) in ((9, 2.5), (6, 0.4)):
        a = t * sp * 2 * math.pi - math.pi / 2
        for j in range(ln):
            x, y = cx + math.cos(a) * j * u, cy + math.sin(a) * j * u
            d.rectangle([snap(x, u), snap(y, u), snap(x, u) + u - 1, snap(y, u) + u - 1], fill=GOLD)

def frame(t):
    a, b, k = shot_at(SHOTS, t); tl = t - a; ca = 0; fz = None
    if k == 'wide':
        x = 190 + 72 * min(t, 1.25)
        nm = anim_frame('walk', t) if t < 1.25 else 'idle_01'
        img = view(int(x - 140 + 10 * t), 0, 4, [(nm, x, False, 0)], t)
    elif k in ('ch1', 'ch2'):
        img = Image.new('RGB', (W, H), BG)
        chapter_card(img, t, tl, 'CAPÍTULO 1' if k == 'ch1' else 'CAPÍTULO 2', 'SPINNING' if k == 'ch1' else 'AULA AVULSA',
                     col=GOLD if k == 'ch1' else CREAM)
        ca = 8 if tl < 0.1 else 0
    elif k == 'sched':                                          # contra-plongée com tilt; horários entrando
        cy = int(140 - 20 * ease_out(clamp(tl / 0.9)))         # começa com a cabeça abaixo do texto
        img = view(CX_MAIN - 110 + int(8 * tl), cy, 6, [(present_frame(tl), CX_MAIN, False, 0)], t)
        headline(img, tl, 'CAPÍTULO 1', RED, SCHED, size=96)
    elif k == 'crash':
        S = 4 if tl < 2 / FPS else 6 if tl < 4 / FPS else 10
        if S < 10:
            vh = H // S; img = view(CX_MAIN - (W // S) // 2, EYE_Y - vh // 2, S, [('idle_01', CX_MAIN, False, 0)], t); ca = 12
        else: img = eyes_strip(t, tl); ca = 8 if tl < 6 / FPS else 0
    elif k == 'clock':                                          # whip pan para o plano aberto + relógio (horários)
        p = ease_out(clamp(tl / 0.16)); blur = int(14 * (1 - p))
        img = view(int(CX_MAIN - 135 + 220 * (1 - p) - 12 * tl), 0, 4, [(anim_frame('idle', tl), CX_MAIN, False, 0)], t, bg_blur=blur)
        clock_icon(img, W // 2, 640, t)
        ca = 8 if tl < 0.12 else 0
    elif k == 'hand':
        img = hand_close(t, tl); ca = 6 if tl < 0.1 else 0
    elif k.startswith('ins_'):
        kind = k[4:]; ca = 12
        if kind == 'eyes': img = eyes_strip(t, tl)
        elif kind == 'hand': img = hand_close(t, tl)
        elif kind == 'clock': img = Image.new('RGB', (W, H), RED); clock_icon(img, W // 2, 940, t * 3)
        else:
            img = Image.new('RGB', (W, H), CREAM)
            draw_text(img, (W // 2, 900), 'SPINNING', font('anton', 170), fill=BG, anchor='mm')
    elif k == 'silence':
        return Image.new('RGB', (W, H), (0, 0, 0))
    elif k == 'reveal':
        img = reveal(t, tl)
        ca = 12 if tl < 0.15 else (10 if abs(t - T_FREEZE) < 0.1 else 0)
        if t >= T_FREEZE: fz = T_FREEZE
    elif k == 'end':
        img = Image.new('RGB', (W, H), (0, 0, 0)); end_card(img, tl)
    else:
        img = cta(t, tl)
    return finish(img, t, DUR, k, tl, ca=ca, grain_t=fz)

def reveal(t, tl):
    """BOOM (corte seco): personagem inteiro em plano médio 5x, caixa máxima dos quadros centralizada; preço da aula
    avulsa e horários acima dele; freeze frame com legenda."""
    tt = min(t, T_FREEZE); tl2 = tt - T_BOOM
    seq = ('cheer', 'present_hold'); nm = seq_frame(seq, tl2)
    S = 5; box = union_box(CYCLES['cheer'] + CYCLES['present_hold'])
    cam_y = FLOOR - FEET_Y // S + int(6 * (1 - ease_out(clamp(tl2 / 0.4))))
    img = view(centered_cam(box, S, W, W / 2), cam_y, S, [(nm, CX_MAIN, False, 0)], tt)
    q = prog(tl, 0.0, 0.1)
    d = ImageDraw.Draw(img, 'RGBA'); d.rectangle([0, 270, W, 760], fill=(10, 4, 4, int(200 * q))); rec('card', (0, 270, W, 760), what='faixa do preço')
    y = text_block(img, W // 2, 300, A_NAME, 'anton', 84, TEXT_W, s=slam(tl, 0.14), pad=6, fill=CREAM, shadow=(0, 0, 0), sdist=6)
    if tl < 0.12: return img                                                # o preço entra 4 quadros depois do nome
    s = slam(tl - 0.12, 0.14)
    fs = fit_size(['R$ ' + A_PRICE], 'anton', 210 * s, TEXT_W, 10); kk = fs / 210
    fp = font('anton', fs); fr = font('anton', int(76 * kk)); base = y + 205
    wp = text_size(A_PRICE, fp)[0]; wr = text_size('R$', fr)[0]; x0 = W // 2 - (wr + 12 + wp) // 2
    draw_text(img, (x0, base - int(105 * kk)), 'R$', fr, fill=RED, anchor='ls', shadow=(0, 0, 0), sdist=5)
    draw_text(img, (x0 + wr + 12, base), A_PRICE, fp, fill=GOLD, anchor='ls', shadow=RED_D, sdist=10)
    qa = prog(tl, 0.45, 0.6)
    if qa > 0: text_block(img, W // 2, base + 26, SCHED, 'inter8', 36, TEXT_W, lh=1.3, fill=CREAM, alpha=255 * qa)
    if t >= T_FREEZE:
        head = FEET_Y - (BASE - box[1]) * S
        img = freeze_caption(img, t, T_FREEZE, x0=W // 2 - 200, y1=head - 34, w=400)
    return img

def setup():
    set_world(build_world('spin', seed=11))

def main(mode='full'):
    setup()
    if mode == 'stills':
        stills(frame, [float(x) for x in sys.argv[2:]]); return
    wav = build_audio(f'{OUT}/s4.wav')
    name = 'Story-Planos-4-Spinning'
    render_story(frame, DUR, wav, f'{OUT}/{name}.mp4', T_BOOM + 1.0, f'{OUT}/{name}-capa.png', crf=15)
    os.remove(wav)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'full')
