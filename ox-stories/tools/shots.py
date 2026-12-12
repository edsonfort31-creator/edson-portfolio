"""Peças de montagem comuns aos 4 stories (versão cinema)."""
import math
import numpy as np
from PIL import Image, ImageDraw
from cine import *
from engine import FPS, W, H, font, draw_text, text_size, wrap, pixel_panel, snap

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
WORLD = {}
CX_MAIN = 360                        # x do personagem no mundo (centro)

def set_world(w):
    WORLD.clear(); WORLD.update(w)

def present_frame(tl):
    if tl < 5 / CHAR_FPS: return anim_frame('present', tl, loop=False)
    return anim_frame('present_hold', tl - 5 / CHAR_FPS)

def view(cam_x, cam_y, S, chars, t, **kw):
    return render_view(WORLD, cam_x, cam_y, S, chars, t, **kw)

EYE_Y = FLOOR - 108                  # altura dos olhos no quadro idle (pés em 140 no quadro)

def eyes_strip(t, tl, S=10, flip=False):
    """Close extremo nos olhos: 10x NEAREST, faixa entre barras pretas."""
    vh = H // S
    img = view(CX_MAIN - (W // S) // 2, EYE_Y - vh // 2, S, [(anim_frame('idle', tl), CX_MAIN, flip, 0)], t)
    letterbox(img, 380)
    return img

def hand_close(t, tl, flip=False):
    S = 6; nm = 'present_04'
    hx = CX_MAIN - 52; hy = FLOOR - 72
    img = view(hx - (W // S) // 2 + int(6 * math.sin(tl * 3)), hy - (H // S) // 2, S, [(nm, CX_MAIN, flip, 0)], t)
    letterbox(img, 520)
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
    ImageDraw.Draw(img).rectangle([0, 1425, W, 1575], fill=(14, 13, 12))   # faixa limpa atrás da caixinha
    return img


def chapter_card(img, t, tl, line1, line2, col=GOLD):
    """Cartela de capítulo em tela cheia, letreiro retrô (Tarantino)."""
    marquee(img, t, color=col)
    draw_text(img, (W // 2, 700), line1, font('anton', int(120 * slam(tl, 0.1))), fill=col, anchor='mm', shadow=RED_D, sdist=8)
    ImageDraw.Draw(img).rectangle([280, 790, 800, 797], fill=RED)
    y = 880
    for ln in wrap(line2, font('anton', 150), 860):
        draw_text(img, (W // 2, y), ln, font('anton', int(150 * slam(tl, 0.12))), fill=CREAM, anchor='mt', shadow=RED, sdist=10, stroke=3, stroke_fill=RED_D)
        y += 165

def end_card(img, tl):
    draw_text(img, (W // 2, 860), 'THE END', font('anton', int(230 * slam(tl, 0.15))), fill=CREAM, anchor='mm', shadow=RED_D, sdist=10)
    ImageDraw.Draw(img).rectangle([300, 1010, 780, 1018], fill=RED)

def finish(img, t, dur, k, tl, ca=0, grain_t=None, warm=1.0):
    """Pós de filme + caixinha do adesivo (por último, sem grão) + fade in/out de 0,3 s."""
    out = film(img, t if grain_t is None else grain_t, ca=ca, warm=warm)
    if k == 'cta': sticker_box(out, tl)
    fade = min(prog(t, 0, 0.3), 1 - prog(t, dur - 0.3, dur))
    if fade < 1: out = Image.fromarray((np.asarray(out).astype(np.float32) * fade).astype(np.uint8))
    return out

def shot_at(shots, t):
    for a, b, k in shots:
        if a <= t < b: return a, b, k
    return shots[-1]

def render_story(frame, dur, wav, out_mp4, cover_t, cover_png, crf=15):
    from engine import encode
    encode((frame(i / FPS) for i in range(int(dur * FPS))), wav, out_mp4, crf=crf)
    frame(cover_t).save(cover_png)

def stills(frame, ts, path='/tmp/claude-0/s/672846126639/scratchpad/strip.png'):
    ims = [frame(x) for x in ts]
    strip = Image.new('RGB', (len(ims) * 370, 640), (255, 255, 255))
    for i, im in enumerate(ims): strip.paste(im.resize((360, 640), Image.LANCZOS), (i * 370, 0))
    strip.save(path)

def split_generic(t, tl, t_boom, t_freeze, panels, common=None, name_size=86):
    """Tela dividida: as duas linhas da montagem se encontram. panels = 2 dicts:
    tag, tagcol, name, price ('159'), suffix ('' ou '/mês'), col, lines (lista), flip.
    Freeze frame com legenda no personagem a partir de t_freeze."""
    tt = min(t, t_freeze); tl2 = tt - t_boom
    img = Image.new('RGB', (W, H), BG); S = 4; half = W // 2
    for side in (0, 1):
        nm = anim_frame('cheer', tl2) if tl2 < 6 / CHAR_FPS else anim_frame('present_hold', tl2)
        cam = CX_MAIN - (half // S) // 2 + (12 if side == 0 else -12) + (0 if side == 0 else 40)
        v = render_view(WORLD, cam, 0, S, [(nm, CX_MAIN, False, 0)], tt, out_w=half, out_h=H)
        p = ease_out(clamp(tl2 / 0.18)); dy = snap((1 - p) * (H if side == 0 else -H))
        img.paste(v, (side * half, dy))
    d = ImageDraw.Draw(img, 'RGBA'); d.rectangle([half - 6, 0, half + 5, H], fill=RED)
    nlines = max(len(wrap(pn['name'], font('anton', name_size), half - 70)) for pn in panels)
    base_all = max(650, 362 + nlines * int(name_size * 1.1) + 190)        # preços na mesma linha de base
    for side, pn in enumerate(panels):
        cx = half // 2 + side * half; q = prog(tl, 0.05 + side * 0.08, 0.2 + side * 0.08)
        if q <= 0: continue
        s = slam(tl - 0.05 - side * 0.08, 0.14)
        tag(img, cx, 300, pn['tag'], pn['tagcol'], anchor='m')
        y = 362
        for ln in wrap(pn['name'], font('anton', name_size), half - 70):
            draw_text(img, (cx, y), ln, font('anton', int(name_size * s)), fill=pn['col'], anchor='mt', shadow=(0, 0, 0), sdist=6)
            y += int(name_size * 1.1)
        fp = font('anton', int(170 * s)); fr = font('anton', int(60 * s)); fm = font('inter8', int(34 * s))
        wp = text_size(pn['price'], fp)[0]; wr = text_size('R$', fr)[0]; tot = wr + 10 + wp
        x0 = cx - tot // 2; base = base_all
        draw_text(img, (x0, base - int(100 * s)), 'R$', fr, fill=RED, anchor='ls', shadow=(0, 0, 0), sdist=4)
        draw_text(img, (x0 + wr + 10, base), pn['price'], fp, fill=pn['col'], anchor='ls', shadow=RED_D, sdist=8)
        yy = base + 16
        if pn.get('suffix'): draw_text(img, (cx, yy), pn['suffix'], fm, fill=pn['col'], anchor='mt'); yy += 50
        for i, ln in enumerate(pn.get('lines', [])):
            qa = prog(tl, 0.45 + 0.3 * i, 0.6 + 0.3 * i)
            if qa <= 0: continue
            for wl in wrap(ln, font('inter', 30), half - 60):
                draw_text(img, (cx, yy), wl, font('inter', 30), fill=CREAM, anchor='mt', alpha=255 * qa); yy += 40
            yy += 6
    if common:
        q = prog(tl, 0.9, 1.1)
        if q > 0:
            d.rectangle([40, 880, W - 40, 1010], fill=(8, 6, 6, int(225 * q))); d.rectangle([40, 880, W - 40, 885], fill=RED + (int(255 * q),))
            y = 900
            for ln in wrap(common, font('inter', 30), W - 140):
                draw_text(img, (W // 2, y), ln, font('inter', 30), fill=CREAM, anchor='mt', alpha=255 * q); y += 42
    if t >= t_freeze:
        img = freeze_caption(img, t, t_freeze)
    return img

def freeze_caption(img, t, t_freeze, x0=70, y0=1420, title='EDSON', sub='CONSULTOR OX'):
    """Freeze frame (Tarantino): dessatura, puxa para o vermelho e escreve a legenda no personagem."""
    k = ease_out(prog(t, t_freeze, t_freeze + 0.12))
    a = np.asarray(img).astype(np.float32); g = a.mean(2, keepdims=True)
    a = a * (1 - 0.45 * k) + g * 0.45 * k; a[..., 0] *= 1 + 0.12 * k
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    f = font('anton', 64); w = max(text_size(title, f)[0] + 50, 380)
    d.rectangle([x0, y0, x0 + int(w * k), y0 + 128], fill=RED)
    if k > 0.6:
        draw_text(img, (x0 + 22, y0 + 14), title, f, fill=CREAM)
        draw_text(img, (x0 + 24, y0 + 90), sub, font('px', 20), fill=CREAM, pixel=True)
        d.polygon([(x0 + 180, y0), (x0 + 220, y0), (x0 + 200, y0 - 34)], fill=RED)
    return img
