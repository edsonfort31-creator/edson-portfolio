"""Peças de montagem comuns aos 4 stories (versão cinema)."""
import math
import numpy as np
from PIL import Image, ImageDraw
from cine import *
from engine import LAYOUT, rec, FPS, W, H, font, draw_text, text_size, wrap, pixel_panel, snap

MARGIN = 70                          # margem lateral de texto (px)
TEXT_W = W - 2 * MARGIN              # 940

def fit_size(lines, fname, size, maxw, pad=0):
    """Maior tamanho <= size em que todas as linhas (mais contorno/sombra 'pad' dos dois lados) cabem em maxw."""
    size = int(size)
    while size > 8 and max(text_size(ln, font(fname, size))[0] for ln in lines) + 2 * pad > maxw: size -= 2
    return size

def text_block(img, cx, y, txt, fname, size, maxw, s=1.0, lh=1.12, pad=0, **kw):
    """Texto centrado em cx, quebrado no tamanho-base e com a 'batida' (s) limitada para não passar de maxw."""
    lines = wrap(txt, font(fname, size), maxw - 2 * pad)
    fs = fit_size(lines, fname, size * s, maxw, pad)
    for ln in lines:
        draw_text(img, (cx, y), ln, font(fname, fs), anchor='mt', **kw); y += int(size * lh)
    return y

# ------------------------------------------------------------------ elementos gráficos
def tag(img, x, y, txt, col=RED, anchor='l'):
    px = txt.isascii()                                         # Press Start 2P não tem bons acentos: usa Anton
    f = font('px', 24) if px else font('anton', 34); w, h = text_size(txt, f)
    x0 = x if anchor == 'l' else (x - w // 2 - 14 if anchor == 'm' else x - w - 28)
    ImageDraw.Draw(img).rectangle([x0, y, x0 + w + 28, y + 44], fill=col); rec('text', (x0, y, x0 + w + 28, y + 44), txt='[tag] ' + txt)
    draw_text(img, (x0 + 14, y + 10 if px else y + 2), txt, f, fill=CREAM if col != CREAM else BG, pixel=px)

def slam(tl, d=0.12):
    """Escala de 'batida' do texto no corte (1.35 -> 1.0 em ~4 quadros)."""
    return 1 + 0.35 * (1 - ease_out(clamp(tl / d)))

def headline(img, tl, tagtxt, tagcol, txt, size=96, y=320, maxw=TEXT_W, col=CREAM, sub=None):
    tag(img, W // 2, y, tagtxt, tagcol, anchor='m')
    return text_block(img, W // 2, y + 70, txt, 'anton', size, maxw, s=slam(tl), pad=10,
                      fill=col, shadow=(0, 0, 0), sdist=7, stroke=3, stroke_fill=(20, 10, 10))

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
    """Close extremo nos olhos: 10x NEAREST, faixa entre barras pretas. Close intencional (marcado no teste)."""
    LAYOUT['close'] = 'olhos 10x'
    vh = H // S
    img = view(CX_MAIN - (W // S) // 2, EYE_Y - vh // 2, S, [(anim_frame('idle', tl), CX_MAIN, flip, 0)], t)
    letterbox(img, 380)
    return img

def hand_close(t, tl, flip=False):
    LAYOUT['close'] = 'mão 6x'
    S = 6; nm = 'present_04'
    hx = CX_MAIN - 52; hy = FLOOR - 72
    img = view(hx - (W // S) // 2 + int(6 * math.sin(tl * 3)), hy - (H // S) // 2, S, [(nm, CX_MAIN, flip, 0)], t)
    letterbox(img, 520)
    return img

def cta(t, tl):
    """Tela final: só o texto do CTA + caixinha vazia para o adesivo (desenhada depois da pós, em frame())."""
    S = 5; cx = int(CX_MAIN - 125 + 10 * ease_out(clamp(tl / 2.6)))   # deslize lateral lento
    img = Image.new('RGB', (W, H), BG)                                   # vista só até a faixa da caixinha (1425 px)
    img.paste(view(cx, 114, S, [(present_frame(tl), CX_MAIN, False, 0)], t, out_h=1425), (0, 0))   # 5x: cabeça em ~750, pés em 1410
    d = ImageDraw.Draw(img, 'RGBA'); d.rectangle([0, 270, W, 640], fill=(8, 6, 6, 200)); rec('card', (0, 270, W, 640), what='faixa CTA')
    d.rectangle([0, 270, W, 277], fill=RED)
    text_block(img, W // 2, 310, CTA_TEXT, 'anton', 84, TEXT_W, s=slam(tl, 0.15), lh=1.17, pad=6, shadow=RED_D, sdist=6)
    ImageDraw.Draw(img).rectangle([0, 1425, W, 1575], fill=(14, 13, 12)); rec('card', (0, 1425, W, 1575), what='faixa da caixinha')
    return img


def chapter_card(img, t, tl, line1, line2, col=GOLD):
    """Cartela de capítulo em tela cheia, letreiro retrô (Tarantino)."""
    marquee(img, t, color=col)
    fs = fit_size([line1], 'anton', 120 * slam(tl, 0.1), TEXT_W - 40, pad=8)
    draw_text(img, (W // 2, 700), line1, font('anton', fs), fill=col, anchor='mm', shadow=RED_D, sdist=8)
    ImageDraw.Draw(img).rectangle([280, 790, 800, 797], fill=RED)
    text_block(img, W // 2, 880, line2, 'anton', 150, TEXT_W - 40, s=slam(tl, 0.12), lh=1.1, pad=13,
               fill=CREAM, shadow=RED, sdist=10, stroke=3, stroke_fill=RED_D)

def end_card(img, tl):
    draw_text(img, (W // 2, 860), 'THE END', font('anton', fit_size(['THE END'], 'anton', 230 * slam(tl, 0.15), TEXT_W, 10)),
              fill=CREAM, anchor='mm', shadow=RED_D, sdist=10)
    ImageDraw.Draw(img).rectangle([300, 1010, 780, 1018], fill=RED)

def finish(img, t, dur, k, tl, ca=0, grain_t=None, warm=1.0):
    """Pós de filme + caixinha do adesivo (por último, sem grão) + fade in/out de 0,3 s."""
    out = img if LAYOUT['fast'] else film(img, t if grain_t is None else grain_t, ca=ca, warm=warm)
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

# ------------------------------------------------------------------ tela dividida
HALF = W // 2                        # 540 px por metade
HALF_IN = HALF - 2 * MARGIN          # 400 px úteis (70 px livres de cada lado e na divisória)
FEET_Y = 1580                        # linha dos pés do personagem na tela dividida / revelação
# Quadros usados em cada metade. Sem espelhar (o "F" do peito e o boné inverteriam):
#  esquerda = comemora e fica no quadro neutro; direita = comemora e aponta com o braço para o centro.
SPLIT_SEQ = (('cheer', 'idle'), ('cheer', 'present_hold'))

def seq_frame(seq, tl):
    a, b = seq
    return anim_frame(a, tl, loop=False) if tl < len(CYCLES[a]) / CHAR_FPS else anim_frame(b, tl - len(CYCLES[a]) / CHAR_FPS)

def split_scale(avail_h):
    """Maior escala inteira em que a caixa máxima (união de todos os quadros usados) cabe na metade (400 px) e na altura."""
    boxes = [union_box(CYCLES[a] + CYCLES[b]) for a, b in SPLIT_SEQ]
    S = min(min(HALF_IN // (b[2] - b[0]), avail_h // (b[3] - b[1])) for b in boxes)
    return S, boxes

def centered_cam(box, S, out_w, cx_screen):
    """cam_x (px de arte, inteiro) que põe o centro da caixa máxima em cx_screen dentro da vista."""
    return int(round(CX_MAIN - AX + (box[0] + box[2]) / 2 - cx_screen / S))

def panel_texts(img, tl, side, pn, name_size, base_all, q_off):
    """Textos de um plano centrados na sua metade, sempre a >= 70 px das bordas e da divisória."""
    cx = side * HALF + HALF // 2
    s = slam(tl - q_off, 0.14)
    tag(img, cx, 300, pn['tag'], pn['tagcol'], anchor='m')
    text_block(img, cx, 362, pn['name'], 'anton', name_size, HALF_IN, s=s, lh=1.1, pad=6, fill=pn['col'], shadow=(0, 0, 0), sdist=6)
    fsp = fit_size(['R$ ' + pn['price']], 'anton', 170 * s, HALF_IN, 8)      # preço inteiro cabe na metade
    k = fsp / 170; fp = font('anton', fsp); fr = font('anton', int(60 * k))
    wp = text_size(pn['price'], fp)[0]; wr = text_size('R$', fr)[0]; x0 = cx - (wr + 10 + wp) // 2
    draw_text(img, (x0, base_all - int(100 * k)), 'R$', fr, fill=RED, anchor='ls', shadow=(0, 0, 0), sdist=4)
    draw_text(img, (x0 + wr + 10, base_all), pn['price'], fp, fill=pn['col'], anchor='ls', shadow=RED_D, sdist=8)
    yy = base_all + 18
    if pn.get('suffix'): draw_text(img, (cx, yy), pn['suffix'], font('inter8', 34), fill=pn['col'], anchor='mt'); yy += 50
    for i, ln in enumerate(pn.get('lines', [])):
        qa = prog(tl, 0.45 + 0.3 * i, 0.6 + 0.3 * i)
        if qa > 0: text_block(img, cx, yy, ln, 'inter', 28, HALF_IN, lh=1.36, fill=CREAM, alpha=255 * qa)
        yy += len(wrap(ln, font('inter', 28), HALF_IN)) * 38 + 6
    return yy

def split_generic(t, tl, t_boom, t_freeze, panels, common=None, name_size=86):
    """Tela dividida: as duas linhas da montagem se encontram. Corte seco no BOOM (a divisória cresce do centro),
    personagem inteiro em cada metade, textos centrados em cada metade. Freeze frame com legenda a partir de t_freeze."""
    LAYOUT['split'] = True
    tt = min(t, t_freeze); tl2 = tt - t_boom
    img = Image.new('RGB', (W, H), BG)
    # ---- altura dos textos (para saber quanto sobra para o personagem)
    nlines = max(len(wrap(pn['name'], font('anton', name_size), HALF_IN - 12)) for pn in panels)
    base_all = 362 + nlines * int(name_size * 1.1) + 150
    def lines_h(pn):
        h = 68 if pn.get('suffix') else 18
        return h + sum(len(wrap(ln, font('inter', 28), HALF_IN)) * 38 + 6 for ln in pn.get('lines', []))
    y_text = base_all + max(lines_h(pn) for pn in panels)
    cl = wrap(common, font('inter', 26), HALF_IN) if common else []
    y_common = y_text + 20
    y_end = y_common + (len(cl) * 36 + 36 if cl else 0)
    cap_h = 130                                                   # legenda do freeze + seta, entre texto e personagem
    S, boxes = split_scale(FEET_Y - (y_end + cap_h + 10))
    # ---- personagem em cada metade (vista do cenário colada inteira, pés em FEET_Y)
    for side in (0, 1):
        nm = seq_frame(SPLIT_SEQ[side], tl2)
        vy = FEET_Y - FLOOR * S
        cam = centered_cam(boxes[side], S, HALF, HALF / 2)
        v = render_view(WORLD, cam, 0, S, [(nm, CX_MAIN, False, 0)], tt, out_w=HALF, out_h=WH * S,
                        dst=(side * HALF, vy), region=(side * HALF, 0, side * HALF + HALF, H), margin=MARGIN)
        top = y_end + 20                                            # cenário só abaixo do bloco de texto (fundo liso atrás dos preços)
        img.paste(v.crop((0, top - vy, HALF, v.height)), (side * HALF, top))
        ImageDraw.Draw(img).rectangle([side * HALF, top, side * HALF + HALF, top + 3], fill=RED_D)
        rec('card', (side * HALF, 0, side * HALF + HALF, top + 4), what='topo escuro dos textos')
        if vy + v.height < H:                                       # completa o piso até o fim do quadro
            img.paste(v.crop((0, v.height - 1, HALF, v.height)).resize((HALF, H - vy - v.height)), (side * HALF, vy + v.height))
    d = ImageDraw.Draw(img, 'RGBA')
    g = ease_out(clamp(tl / 0.13)); hh = int(H / 2 * g)            # divisória cresce do centro (4 quadros)
    d.rectangle([HALF - 6, H // 2 - hh, HALF + 5, H // 2 + hh], fill=RED); rec('card', (HALF - 6, H // 2 - hh, HALF + 6, H // 2 + hh), what='divisória')
    # ---- textos
    for side, pn in enumerate(panels):
        q_off = 0.05 + side * 0.08
        if prog(tl, q_off, q_off + 0.15) > 0: panel_texts(img, tl, side, pn, name_size, base_all, q_off)
    if cl:
        q = prog(tl, 0.9, 1.1)
        if q > 0:
            for side in (0, 1):
                x0, x1 = side * HALF + 40, side * HALF + HALF - 40
                d.rectangle([x0, y_common - 16, x1, y_end - 14], fill=(8, 6, 6, int(225 * q))); d.rectangle([x0, y_common - 16, x1, y_common - 11], fill=RED + (int(255 * q),))
                rec('card', (x0, y_common - 16, x1, y_end - 14), what='faixa comum')
                y = y_common
                for ln in cl:
                    draw_text(img, (side * HALF + HALF // 2, y), ln, font('inter', 26), fill=CREAM, anchor='mt', alpha=255 * q); y += 36
    if t >= t_freeze:
        head = FEET_Y - (BASE - boxes[0][1]) * S                    # topo da caixa máxima do personagem da esquerda
        img = freeze_caption(img, t, t_freeze, x0=MARGIN, y1=head - 34, w=HALF_IN, arrow_x=HALF // 2)
    return img

def freeze_caption(img, t, t_freeze, x0=70, y1=1400, w=400, arrow_x=None, title='EDSON', sub='CONSULTOR OX'):
    """Freeze frame (Tarantino): dessatura, puxa para o vermelho e escreve a legenda acima do personagem,
    com a seta apontando para a cabeça. y1 = base da legenda (a seta desce 26 px a partir dela)."""
    k = ease_out(prog(t, t_freeze, t_freeze + 0.12))
    a = np.asarray(img).astype(np.float32); g = a.mean(2, keepdims=True)
    a = a * (1 - 0.45 * k) + g * 0.45 * k; a[..., 0] *= 1 + 0.12 * k
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    hb = 112; y0 = y1 - hb; ax = arrow_x if arrow_x is not None else x0 + w // 2
    d.rectangle([x0, y0, x0 + int(w * k), y1], fill=RED); rec('card', (x0, y0, x0 + int(w * k), y1 + 26), what='legenda freeze')
    if k > 0.6:
        ft = font('anton', fit_size([title], 'anton', 50, w - 40))
        draw_text(img, (x0 + w // 2, y0 + 6), title, ft, fill=CREAM, anchor='mt')
        draw_text(img, (x0 + w // 2, y1 - 12), sub, font('px', 18), fill=CREAM, anchor='mb', pixel=True)
        d.polygon([(ax - 20, y1), (ax + 20, y1), (ax, y1 + 26)], fill=RED)
    return img
