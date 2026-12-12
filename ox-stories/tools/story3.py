"""Vídeo 3 (cinema) — PLANO FÉRIAS. 12 s, 1080x1920, 30 fps. Cena de verão: praia pelos janelões, grade mais quente.
 A 0.00-1.40 plano geral: personagem caminha diante dos janelões (sol, mar, coqueiros), parallax
 C 1.40-2.10 cartela "CAPÍTULO 1: PLANO FÉRIAS"
 X 2.10-2.70 crash zoom 4x->6x->10x nos olhos
 M 2.70-5.10 montagem: contra-plongée com o nome / whip pan com as datas / mão
 I inserts acelerando -> 4 quadros de silêncio
 E BOOM: personagem comemora e CONGELA (freeze frame) com o título e o preço aparecendo nele
 F THE END -> G CTA (últimos 2,5 s)"""
import os, sys
from shots import *
import audio

DUR = 11.1
OUT = os.path.join(ROOT, 'out')
NAME, PRICE, DATES = 'PLANO FÉRIAS', '299', 'de 15/12 a 15/01'
WARM = 2.2

SHOTS = [(0.00, 1.40, 'wide'), (1.40, 2.10, 'ch'), (2.10, 2.70, 'crash'), (2.70, 3.70, 'name'), (3.70, 4.60, 'dates'), (4.60, 5.10, 'hand')]
t = 5.10
for n, kind in ((4, 'eyes'), (3, 'sun'), (3, 'hand'), (2, 'sun'), (2, 'eyes')):
    SHOTS.append((t, t + n / FPS, 'ins_' + kind)); t += n / FPS
T_SIL = t; T_BOOM = T_SIL + 4 / FPS; T_FREEZE = T_BOOM + 0.42; T_END = T_BOOM + 2.30; T_CTA = T_END + 0.5
SHOTS += [(T_SIL, T_BOOM, 'silence'), (T_BOOM, T_END, 'reveal'), (T_END, T_CTA, 'end'), (T_CTA, DUR, 'cta')]

def build_audio(path):
    ev = [(float(x), 'tick' if i % 2 == 0 else 'tock', 0.22 + 0.25 * (x / T_SIL)) for i, x in enumerate(np.arange(0, T_SIL, 0.5))]
    for a, b, k in SHOTS:
        if k in ('ch', 'crash', 'name', 'dates', 'hand', 'end', 'cta'): ev.append((a, 'sub', 0.75))
        if k.startswith('ins_'): ev += [(a, 'sub', 0.55), (a, 'tick', 0.6)]
    ev += [(0.0, 'whip', 0.25), (1.40, 'hit', 0.8), (2.10, 'crash', 0.9), (2.17, 'hit', 0.45), (3.70, 'whip', 0.9), (4.0, 'coin', 0.45),
           (T_BOOM, 'boom', 1.0), (T_BOOM + 0.02, 'plate', 0.5), (T_FREEZE, 'hit', 0.75), (T_FREEZE, 'sub', 0.8),
           (T_FREEZE + 0.35, 'ding', 0.6), (T_FREEZE + 0.7, 'coin', 0.5), (T_END, 'plate', 0.5), (T_CTA, 'coin', 0.5), (T_CTA + 0.3, 'powerup', 0.4)]
    sections = [(0.0, 2.1, ('bass', 'drums'), 0.45), (2.1, T_SIL, ('bass', 'arp', 'drums'), 0.42),
                (T_BOOM, DUR, ('bass', 'arp', 'lead', 'drums'), 0.62)]
    return audio.mix_cine(DUR, ev, path, sections, silence=(T_SIL, T_BOOM), risers=[(2.1, T_SIL, 0.55)], bpm=136)

def sun_icon(img, k):
    """Sol em pixel art (objeto desenhado pelo código)."""
    d = ImageDraw.Draw(img); cx, cy, u = W // 2, 900, 12
    for i in range(8):
        a = i * math.pi / 4 + k
        for j in (11, 13, 15):
            x, y = cx + math.cos(a) * j * u, cy + math.sin(a) * j * u
            d.rectangle([snap(x, u), snap(y, u), snap(x, u) + u - 1, snap(y, u) + u - 1], fill=GOLD)
    d.ellipse([cx - 8 * u, cy - 8 * u, cx + 8 * u, cy + 8 * u], fill=(255, 214, 120), outline=(255, 160, 60), width=u)

def frame(t):
    a, b, k = shot_at(SHOTS, t); tl = t - a; ca = 0; fz = None
    if k == 'wide':
        x = 170 + 74 * min(t, 1.25)
        nm = anim_frame('walk', t) if t < 1.25 else 'idle_01'
        img = view(int(x - 140 + 10 * t), 0, 4, [(nm, x, False, 0)], t)
    elif k == 'ch':
        img = Image.new('RGB', (W, H), (24, 10, 8)); chapter_card(img, t, tl, 'CAPÍTULO 1', NAME, col=GOLD); ca = 8 if tl < 0.1 else 0
    elif k == 'crash':
        S = 4 if tl < 2 / FPS else 6 if tl < 4 / FPS else 10
        if S < 10:
            vh = H // S; img = view(CX_MAIN - (W // S) // 2, EYE_Y - vh // 2, S, [('idle_01', CX_MAIN, False, 0)], t); ca = 12
        else: img = eyes_strip(t, tl); ca = 8 if tl < 6 / FPS else 0
    elif k == 'name':                                           # contra-plongée com tilt
        cy = int(160 - 30 * ease_out(clamp(tl / 0.8)))
        img = view(CX_MAIN - 110 + int(8 * tl), cy, 6, [(present_frame(tl), CX_MAIN, False, 0)], t)
        headline(img, tl, 'CAPÍTULO 1', RED, NAME, size=150, col=GOLD)
    elif k == 'dates':                                          # whip pan para o plano aberto (praia ao fundo)
        p = ease_out(clamp(tl / 0.16)); blur = int(14 * (1 - p))
        img = view(int(CX_MAIN - 135 - 200 * (1 - p) + 12 * tl), 0, 4, [(anim_frame('idle', tl), CX_MAIN, False, 0)], t, bg_blur=blur)
        headline(img, tl, NAME, RED, DATES, size=120)
        ca = 8 if tl < 0.12 else 0
    elif k == 'hand':
        img = hand_close(t, tl); ca = 6 if tl < 0.1 else 0
    elif k.startswith('ins_'):
        kind = k[4:]; ca = 12
        if kind == 'eyes': img = eyes_strip(t, tl)
        elif kind == 'hand': img = hand_close(t, tl)
        else: img = Image.new('RGB', (W, H), (255, 140, 60)); sun_icon(img, tl * 3)
    elif k == 'silence':
        return Image.new('RGB', (W, H), (0, 0, 0))
    elif k == 'reveal':
        img, fz = reveal(t, tl); ca = 12 if tl < 0.15 else (10 if abs(t - T_FREEZE) < 0.1 else 0)
    elif k == 'end':
        img = Image.new('RGB', (W, H), (0, 0, 0)); end_card(img, tl)
    else:
        img = cta(t, tl)
    return finish(img, t, DUR, k, tl, ca=ca, grain_t=fz, warm=WARM)

def reveal(t, tl):
    """BOOM: comemoração em plano médio (5x); congela no salto (freeze frame) e o título surge acima do personagem.
    Caixa máxima dos quadros da comemoração centralizada; texto, legenda e personagem não se sobrepõem."""
    tt = min(t, T_FREEZE); tl2 = tt - T_BOOM
    nm = anim_frame('cheer', tl2 + 1 / CHAR_FPS) if t < T_FREEZE else 'cheer_03'      # congela no salto (cheer_03)
    S = 5; box = union_box(CYCLES['cheer'])
    cam_y = FLOOR - FEET_Y // S + int(6 * (1 - ease_out(clamp(tl2 / 0.4))))            # tilt curto até os pés em 1580
    img = view(centered_cam(box, S, W, W / 2), cam_y, S, [(nm, CX_MAIN, False, 0)], tt)
    if t < T_FREEZE: return img, None
    head = FEET_Y - (BASE - box[1]) * S
    img = freeze_caption(img, t, T_FREEZE, x0=W // 2 - 200, y1=head - 34, w=400, title=NAME, sub='CONSULTOR OX')
    # preço e datas aparecendo acima do personagem congelado
    k = prog(t, T_FREEZE + 0.3, T_FREEZE + 0.45)
    if k > 0:
        d = ImageDraw.Draw(img, 'RGBA'); d.rectangle([0, 270, W, 740], fill=(10, 4, 4, int(200 * k))); rec('card', (0, 270, W, 740), what='faixa do preço')
        s = slam(t - T_FREEZE - 0.3, 0.14)
        fs = fit_size(['R$ ' + PRICE], 'anton', 230 * s, TEXT_W, 10); kk = fs / 230
        fp = font('anton', fs); fr = font('anton', int(80 * kk))
        wp = text_size(PRICE, fp)[0]; wr = text_size('R$', fr)[0]; x0 = W // 2 - (wr + 12 + wp) // 2
        draw_text(img, (x0, 560 - int(130 * kk)), 'R$', fr, fill=RED, anchor='ls', shadow=(0, 0, 0), sdist=5)
        draw_text(img, (x0 + wr + 12, 560), PRICE, fp, fill=GOLD, anchor='ls', shadow=RED_D, sdist=10)
    k2 = prog(t, T_FREEZE + 0.7, T_FREEZE + 0.85)
    if k2 > 0:
        text_block(img, W // 2, 600, DATES, 'anton', 84, TEXT_W, pad=6, fill=CREAM, shadow=(0, 0, 0), sdist=6, alpha=255 * k2)
    return img, T_FREEZE

def setup():
    set_world(build_world('beach', seed=9))

def main(mode='full'):
    setup()
    if mode == 'stills':
        stills(frame, [float(x) for x in sys.argv[2:]]); return
    wav = build_audio(f'{OUT}/s3.wav')
    name = 'Story-Planos-3-Ferias'
    render_story(frame, DUR, wav, f'{OUT}/{name}.mp4', T_FREEZE + 1.2, f'{OUT}/{name}-capa.png', crf=15)
    os.remove(wav)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'full')
