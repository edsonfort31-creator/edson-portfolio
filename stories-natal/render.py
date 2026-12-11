"""Stories 9:16 — Combos de Natal Raniandark (OXSTORE) · OX Training Center.

Tudo gerado localmente: Pillow/numpy (frames), audio.py (chiptune), ffmpeg (encode).
Cenário/props/efeitos são desenhados em baixa resolução (270x480) e ampliados 4x
com NEAREST. Personagem = sprites recortados do character sheet, 1:1, sem suavização.
Peças = fotos reais recortadas (só moldura/contorno em pixel por cima).

uso:  python3 render.py 1            -> renderiza o vídeo 1
      python3 render.py all          -> todos
      python3 render.py 1 --frames 0.5,3,7,9   -> só PNGs de teste
"""
import math
import os
import random
import subprocess
import sys
from functools import lru_cache
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import audio

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda *p: os.path.join(HERE, 'assets', *p)
OUT = os.path.join(HERE, 'out')

W, H, S = 1080, 1920, 4
LW, LH = W // S, H // S
FPS, DUR = 30, 10.0
NF = int(FPS * DUR)

BG = (14, 13, 12)
GLOW = (58, 13, 16)
RED = (200, 32, 43)
RED_D = (120, 16, 22)
RED_L = (255, 70, 70)
CREAM = (241, 230, 207)
GOLD = (246, 196, 72)
DARK = (6, 5, 5)
ORANGE = (255, 128, 48)

FEET_Y = 1572          # pés do personagem (full res)
CHAR_X = 172           # centro do personagem
HORIZON = 352          # início do chão (low res)
ITEM_C = (660, 1030)   # centro da vitrine da peça
ITEM_H = 600

# Camada "personagem": pronta no código, DESLIGADA até chegar o character sheet oficial.
# Ligar com PERSONAGEM=1 (usa assets/sprites/*). Desligada = nenhuma figura é desenhada.
PERSONAGEM = os.environ.get('PERSONAGEM', '0') == '1'
ABSORB = (454, 395)    # peças "entram" na barra de POWER do HUD
if not PERSONAGEM:
    ITEM_C = (540, 1040)

# ------------------------------------------------------------------ dados
# main = foto principal (costas, onde está a estampa grande); alt = frente (secundária)
ITEMS = {
    # meias: ilustração genérica em pixel art (a pedido do cliente, sem foto)
    'meia_roxo':     dict(gen=((128, 64, 204), DARK), label='MEIA OX · ROXO', pair=True, h=400),
    'meia_vermelho': dict(gen=((206, 40, 46), DARK), label='MEIA OX · VERMELHO', pair=True, h=400),
    'meia_preta':    dict(gen=((44, 44, 48), CREAM), label='MEIA OX · PRETA', pair=True, h=400),
    'meia_branco':   dict(gen=((236, 232, 224), RED), label='MEIA OX · BRANCO', pair=True, h=400),
    'meia_rania':    dict(gen=((60, 58, 62), RED), label='MEIA RANIANDARK', pair=True, h=400),
    'meia_barras':   dict(gen=((236, 232, 224), DARK), label='MEIA OX · CÓDIGO DE BARRAS', pair=True, h=400),
    'bone_dad':      dict(main='bone-dad-hat-ranian', label='BONÉ DAD HAT RANIAN', h=400),
    'bone_skt':      dict(main='bone-five-panel-skt', label='BONÉ FIVE PANEL SKT', h=400),
    'pote_chaos':    dict(main='pote-chaos', label='OX CHAOS PRÉ-TREINO 300G', h=560),
    'pote_creatinox': dict(main='pote-creatinox', label='CREATINOX TITANIUM 300G', h=540),
}
for _k, _f, _l in (('vegeta', 'camiseta-vegeta', 'CAMISETA VEGETA'),
                   ('majin', 'camiseta-majin-boo', 'CAMISETA MAJIN BOO'),
                   ('goku_dourado', 'camiseta-goku-dourado', 'CAMISETA GOKU DOURADO'),
                   ('goku_brasil', 'camiseta-goku-brasil', 'CAMISETA GOKU BRASIL'),
                   ('anjo', 'camiseta-anjo', 'CAMISETA ANJO DA GUARDA'),
                   ('street', 'camiseta-street-offwhite', 'CAMISETA OXFITNESS STREET'),
                   ('maxpump', 'camiseta-maxpump-dragao', 'CAMISETA MAXPUMP DRAGÃO'),
                   ('raglan', 'camiseta-raglan', 'CAMISETA POLIAMIDA RAGLAN'),
                   ('transformer', 'regata-transformer', 'REGATA TRANSFORMER'),
                   ('asthetic', 'regata-aesthetic', 'REGATA ASTHETIC RANIANDARK')):
    ITEMS[_k] = dict(main=_f + '-costas', alt=_f + '-frente', label=_l, h=600)

COMBOS = {
    1: dict(name='PERFORMANCE', file='Story-Combo-1-Performance', price='69,90',
            items=[('meia_roxo', 'loot'), ('meia_vermelho', 'chest')], mood='fight', bg='gym'),
    2: dict(name='ESSENTIAL', file='Story-Combo-2-Essential', price='219',
            items=[('street', 'power'), ('meia_preta', 'loot')], mood='fight', bg='gym'),
    3: dict(name='LIFESTYLE', file='Story-Combo-3-Lifestyle', price='269,90',
            items=[('anjo', 'halo'), ('asthetic', 'roll')], mood='fight', bg='gym'),
    4: dict(name='SIGNATURE', file='Story-Combo-4-Signature', price='299',
            items=[('goku_brasil', 'power'), ('bone_skt', 'chest'), ('meia_branco', 'loot')], mood='fight', bg='gym'),
    5: dict(name='DOUBLE', file='Story-Combo-5-Double', price='369,90',
            items=[('vegeta', 'power'), ('majin', 'power')], mood='fight', bg='gym'),
    6: dict(name='EXCLUSIVE', file='Story-Combo-6-Exclusive', price='499,90',
            items=[('goku_dourado', 'power'), ('maxpump', 'roll'), ('bone_dad', 'chest'), ('meia_rania', 'loot')],
            mood='boss', bg='boss'),
    7: dict(name='SUMMER', file='Story-Combo-7-Summer', price='299',
            items=[('transformer', 'transform'), ('asthetic', 'roll')], mood='summer', bg='summer'),
    # combo de suplementos: sem tema de Natal e sem validade definida
    8: dict(name='TREINO COMPLETO', file='Story-Combo-8-Treino-Completo', price='139,00',
            items=[('pote_chaos', 'power'), ('pote_creatinox', 'drop')], mood='fight', bg='nutri',
            sub='COMBO OX NUTRITION', pill='Combo OX Nutrition', brand='OX NUTRITION'),
}
for _c in COMBOS.values():
    _c.setdefault('sub', 'COMBO DE NATAL')
    _c.setdefault('pill', 'Combo de Natal Raniandark · até 31/12')
    _c.setdefault('brand', 'RANIANDARK')


# ------------------------------------------------------------------ utilidades
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(u):
    u = clamp(u)
    return 1 - (1 - u) ** 3


def ease_back(u, s=1.7):
    u = clamp(u) - 1
    return u * u * ((s + 1) * u + s) + 1


def q(v, step=S):
    return int(round(v / step) * step)


@lru_cache(None)
def F(name, size):
    return ImageFont.truetype(A('fonts', name + '.ttf'), size)


@lru_cache(None)
def txt(text, font='anton', size=100, fill=CREAM, stroke=0, sfill=DARK, shadow=0, shcol=RED):
    f = F(font, size)
    bb = f.getbbox(text, stroke_width=stroke)
    pad = 4
    w = bb[2] - bb[0] + shadow + pad * 2
    h = bb[3] - bb[1] + shadow + pad * 2
    im = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(im)
    ox, oy = -bb[0] + pad, -bb[1] + pad
    if shadow:
        d.text((ox + shadow, oy + shadow), text, font=f, fill=shcol, stroke_width=stroke, stroke_fill=shcol)
    d.text((ox, oy), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    return im


def with_alpha(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    al = im.getchannel('A').point(lambda v: int(v * a))
    im.putalpha(al)
    return im


def paste(dst, im, x, y, anchor='mm', alpha=1.0, scale=1.0, resample=Image.LANCZOS):
    if im is None or alpha <= 0.01 or scale <= 0.01:
        return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), resample)
    im = with_alpha(im, alpha)
    w, h = im.size
    if anchor[0] == 'm':
        x -= w // 2
    elif anchor[0] == 'r':
        x -= w
    if anchor[1] == 'm':
        y -= h // 2
    elif anchor[1] == 'b':
        y -= h
    x, y = int(x), int(y)
    # recorte seguro
    sx, sy = max(0, -x), max(0, -y)
    ex, ey = min(w, dst.width - x), min(h, dst.height - y)
    if ex <= sx or ey <= sy:
        return
    if sx or sy or ex < w or ey < h:
        im = im.crop((sx, sy, ex, ey))
    dst.alpha_composite(im, (x + sx, y + sy))


def rng_for(*k):
    return random.Random(hash(k) & 0xffffffff)


# ------------------------------------------------------------------ sprites do personagem
@lru_cache(None)
def sprite(name):
    return Image.open(A('sprites', name + '.png')).convert('RGBA')


@lru_cache(None)
def sprite_white(name):
    s = sprite(name)
    w = Image.new('RGBA', s.size, (255, 255, 255, 0))
    w.putalpha(s.getchannel('A'))
    return w


@lru_cache(None)
def face(name):
    return Image.open(A('sprites', 'face_' + name + '.png')).convert('RGBA')


# ------------------------------------------------------------------ peças (fotos reais)
def pixel_outline(alpha, grow_lo, color):
    """contorno em 'degraus' de pixel: trabalha a máscara em 1/4 e amplia NEAREST."""
    w, h = alpha.size
    small = alpha.resize((w // S + 1, h // S + 1), Image.BOX).point(lambda v: 255 if v > 40 else 0)
    small = small.filter(ImageFilter.MaxFilter(grow_lo * 2 + 1))
    big = small.resize(((w // S + 1) * S, (h // S + 1) * S), Image.NEAREST).crop((0, 0, w, h))
    im = Image.new('RGBA', (w, h), color + (0,))
    im.putalpha(big)
    return im


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


@lru_cache(None)
def sock_sprite(col, stripe):
    """meia genérica (vista lateral) em pixel art, sem logo."""
    w, h = 36, 50
    im = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(im)
    C, D, L = col, shade(col, 0.72), shade(col, 1.18) if sum(col) < 600 else shade(col, 1.0)
    d.rounded_rectangle((22, 31, 34, 47), 7, fill=D)            # biqueira
    d.rectangle((7, 31, 26, 47), fill=C)                          # pé
    d.rounded_rectangle((7, 31, 30, 47), 7, fill=None)
    d.rectangle((7, 1, 21, 40), fill=C)                           # cano
    d.pieslice((5, 34, 21, 50), 90, 180, fill=D)                  # calcanhar
    d.rectangle((7, 1, 21, 6), fill=L)                            # punho canelado
    for x in range(8, 21, 2):
        d.line((x, 1, x, 6), fill=D)
    for y0 in (10, 15):                                           # listras
        d.rectangle((7, y0, 21, y0 + 2), fill=stripe)
    d.line((8, 7, 8, 38), fill=L)                                 # luz
    d.line((20, 7, 20, 30), fill=D)                               # sombra
    d.line((10, 44, 26, 44), fill=D)                              # sola
    a = im.getchannel('A').point(lambda v: 255 if v else 0)
    ol = a.filter(ImageFilter.MaxFilter(3))
    out = Image.new('RGBA', (w, h), DARK + (0,))
    out.putalpha(ol)
    out.alpha_composite(im)
    return out


@lru_cache(None)
def item_base(key, height, view='main'):
    it = ITEMS[key]
    if 'gen' in it:
        sp = sock_sprite(*it['gen'])
        k = max(1, round(height / sp.height))
        return sp.resize((sp.width * k, sp.height * k), Image.NEAREST)
    name = it.get(view) or it['main']
    src = Image.open(os.path.join(HERE, 'pecas', name + '.png')).convert('RGBA')
    sc = height / src.height
    im = src.resize((max(1, int(src.width * sc)), height), Image.LANCZOS)
    a = im.getchannel('A').point(lambda v: 255 if v > 128 else 0)
    im.putalpha(a)
    return im


@lru_cache(None)
def item_img(key, height, view='main'):
    """foto real da peça + contorno creme + contorno vermelho em degraus + sombra dura."""
    core = item_base(key, height, view)
    pad = 40
    w, h = core.width + pad * 2, core.height + pad * 2
    a = Image.new('L', (w, h))
    a.paste(core.getchannel('A'), (pad, pad))
    sh = with_alpha(pixel_outline(a, 3, (0, 0, 0)), 0.55)
    o2 = pixel_outline(a, 3, RED)
    o1 = pixel_outline(a, 1, CREAM)
    out = Image.new('RGBA', (w + 16, h + 16))
    out.alpha_composite(sh, (16, 16))
    out.alpha_composite(o2, (0, 0))
    out.alpha_composite(o1, (0, 0))
    out.alpha_composite(core, (pad, pad))
    return out


PAIR_GAP = 24


@lru_cache(None)
def piece_img(key, height, view='main'):
    """imagem estática da peça; meias = par (mesma foto duplicada, sem espelhar)."""
    im = item_img(key, height, view)
    if not ITEMS[key].get('pair'):
        return im
    out = Image.new('RGBA', (im.width * 2 + PAIR_GAP, im.height))
    out.alpha_composite(im, (0, 0))
    out.alpha_composite(im, (im.width + PAIR_GAP, 0))
    return out


def item_h(key):
    return ITEMS[key].get('h', ITEM_H)


def shine(im, u):
    """faixa de brilho diagonal passando pela estampa (só luz por cima, a foto não muda)."""
    if u <= 0 or u >= 1:
        return im
    w, h = im.size
    band = Image.new('L', (w, h))
    d = ImageDraw.Draw(band)
    x = -0.4 * w + 1.8 * w * u
    for k, a in ((60, 70), (28, 120)):
        d.polygon([(x - k, 0), (x + k, 0), (x + k - h * 0.5, h), (x - k - h * 0.5, h)], fill=a)
    al = np.minimum(np.asarray(band), (np.asarray(im.getchannel('A')) > 200) * 255).astype(np.uint8)
    lay = Image.new('RGBA', (w, h), (255, 250, 235, 0))
    lay.putalpha(Image.fromarray(al))
    out = im.copy()
    out.alpha_composite(lay)
    return out


def put(dst, im, x, y, scale=1.0, xs=1.0, alpha=1.0, anchor='mm'):
    """cola com escala horizontal separada (giro / flip 3D falso)."""
    if xs < 0.999:
        im = im.resize((max(2, int(im.width * xs)), im.height), Image.LANCZOS)
    paste(dst, im, x, y, anchor, alpha=alpha, scale=scale)


# ------------------------------------------------------------------ pixel art (baixa resolução)
TINY = {
    '0': ["###", "#.#", "#.#", "#.#", "###"], '1': [".#.", "##.", ".#.", ".#.", "###"],
    '2': ["###", "..#", "###", "#..", "###"], '3': ["###", "..#", ".##", "..#", "###"],
    '5': ["###", "#..", "###", "..#", "###"], '/': ["..#", "..#", ".#.", "#..", "#.."],
    'K': ["#.#", "##.", "#..", "##.", "#.#"], 'G': ["###", "#..", "#.#", "#.#", "###"],
    '4': ["#.#", "#.#", "###", "..#", "..#"], '9': ["###", "#.#", "###", "..#", "###"],
    '8': ["###", "#.#", "###", "#.#", "###"], '6': ["###", "#..", "###", "#.#", "###"], 'W': ["#.#", "#.#", "#.#", "###", "#.#"],
    'H': ["#.#", "#.#", "###", "#.#", "#.#"], 'E': ["###", "#..", "##.", "#..", "###"],
    'Y': ["#.#", "#.#", ".#.", ".#.", ".#."], 'O': ["###", "#.#", "#.#", "#.#", "###"],
    'X': ["#.#", "#.#", ".#.", "#.#", "#.#"], ' ': ["...", "...", "...", "...", "..."],
}


def tiny(d, s, x, y, col):
    for i, ch in enumerate(s):
        g = TINY.get(ch, TINY[' '])
        for yy, row in enumerate(g):
            for xx, c in enumerate(row):
                if c == '#':
                    d.point((x + i * 4 + xx, y + yy), fill=col)


@lru_cache(None)
def plate_img(r, rim, label):
    s = 2 * r + 1
    im = Image.new('RGBA', (s, s))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, s - 1, s - 1), fill=(22, 22, 24), outline=DARK)
    d.ellipse((1, 1, s - 2, s - 2), outline=rim)
    d.ellipse((2, 2, s - 3, s - 3), outline=rim)
    d.ellipse((4, 4, s - 5, s - 5), outline=(44, 44, 48))
    hub = max(2, r // 4)
    d.ellipse((r - hub, r - hub, r + hub, r + hub), fill=(160, 160, 168), outline=(70, 70, 76))
    d.point((r, r), fill=DARK)
    d.arc((3, 3, s - 4, s - 4), 200, 250, fill=(100, 100, 108))
    tw = len(label) * 4 - 1
    tiny(d, label, r - tw // 2, r - hub - 7, CREAM)
    return im


def draw_plate(layer, cx, cy, r, rim=RED, label='20', ang=0):
    im = plate_img(r, rim, label)
    if ang:
        im = im.rotate(ang, Image.NEAREST)
    paste(layer, im, cx, cy, 'mm', resample=Image.NEAREST)


def draw_dumbbell(d, x, y, col=RED):
    d.rectangle((x, y + 2, x + 12, y + 3), fill=(150, 150, 158))
    for xx in (x - 1, x + 11):
        d.rectangle((xx, y, xx + 3, y + 5), fill=(26, 26, 28), outline=DARK)
        d.point((xx + 1, y + 1), fill=col)


def draw_kettlebell(d, x, y):
    d.ellipse((x, y + 5, x + 14, y + 18), fill=(26, 26, 28), outline=DARK)
    d.arc((x + 3, y, x + 11, y + 10), 180, 360, fill=(40, 40, 44), width=2)
    d.arc((x + 2, y + 7, x + 12, y + 17), 200, 240, fill=(80, 80, 86))
    tiny(d, '16', x + 3, y + 10, RED)


def draw_bench(d, x, y):
    d.rectangle((x, y, x + 46, y + 5), fill=(36, 12, 14), outline=DARK)
    d.line((x + 1, y + 1, x + 45, y + 1), fill=(90, 24, 30))
    d.rectangle((x + 6, y + 6, x + 8, y + 16), fill=(70, 70, 76))
    d.rectangle((x + 38, y + 6, x + 40, y + 16), fill=(70, 70, 76))
    d.rectangle((x + 3, y + 16, x + 12, y + 17), fill=(50, 50, 56))
    d.rectangle((x + 35, y + 16, x + 44, y + 17), fill=(50, 50, 56))


def draw_bottle(d, x, y):
    d.rectangle((x + 1, y, x + 4, y + 1), fill=RED)
    d.rectangle((x, y + 2, x + 5, y + 14), fill=(120, 150, 170), outline=DARK)
    d.line((x + 1, y + 3, x + 1, y + 12), fill=(200, 220, 230))
    d.rectangle((x, y + 6, x + 5, y + 9), fill=CREAM)


def draw_towel(d, x, y):
    d.rectangle((x, y, x + 16, y + 4), fill=CREAM, outline=DARK)
    d.line((x + 1, y + 2, x + 15, y + 2), fill=(210, 196, 170))
    d.rectangle((x + 2, y + 1, x + 3, y + 3), fill=RED)


def draw_whey(d, x, y):
    d.rectangle((x, y, x + 18, y + 22), fill=(30, 30, 34), outline=DARK)
    d.rectangle((x + 1, y, x + 17, y + 3), fill=RED)
    tiny(d, 'WHEY', x + 2, y + 8, CREAM)
    d.rectangle((x + 2, y + 15, x + 16, y + 17), fill=GOLD)


def draw_rope(d, x, y):
    for i in range(4):
        d.ellipse((x + i * 2, y + i, x + 30 - i * 2, y + 12 - i), outline=(60, 54, 46))
    d.ellipse((x + 10, y + 4, x + 20, y + 8), fill=(40, 36, 30))
    d.line((x + 28, y + 8, x + 52, y + 10), fill=(60, 54, 46), width=2)
    d.rectangle((x + 50, y + 8, x + 56, y + 11), fill=DARK)


def draw_crate(d, x, y, w=30, h=24):
    d.rectangle((x, y, x + w, y + h), fill=(110, 70, 36), outline=DARK)
    for yy in range(y + 6, y + h, 6):
        d.line((x + 1, yy, x + w - 1, yy), fill=(80, 48, 24))
    d.line((x + 1, y + 1, x + w - 1, y + h - 1), fill=(140, 96, 52), width=2)
    d.rectangle((x, y, x + w, y + h), outline=DARK)


def draw_chest(layer, cx, by, open_u):
    d = ImageDraw.Draw(layer)
    x, y, w = cx - 20, by - 22, 40
    d.rectangle((x, y + 8, x + w, by), fill=(120, 60, 24), outline=DARK)
    d.rectangle((x, y + 8, x + w, y + 11), fill=GOLD, outline=DARK)
    d.rectangle((x + 17, y + 12, x + 23, y + 18), fill=GOLD, outline=DARK)
    d.line((x + 2, by - 2, x + w - 2, by - 2), fill=(80, 40, 16))
    if open_u <= 0:
        d.rectangle((x, y, x + w, y + 8), fill=(140, 72, 30), outline=DARK)
        d.line((x + 1, y + 2, x + w - 1, y + 2), fill=(176, 100, 50))
        d.rectangle((x, y + 6, x + w, y + 8), fill=GOLD, outline=DARK)
    else:
        lh = int(10 * (1 - open_u))
        d.rectangle((x, y + 8 - 10 - (10 - lh), x + w, y + 8 - (10 - lh)), fill=(140, 72, 30), outline=DARK)
        d.rectangle((x + 2, y + 8, x + w - 2, y + 11), fill=(255, 236, 160))


def draw_lightning(layer, x0, y0, x1, y1, seed, col=CREAM):
    d = ImageDraw.Draw(layer)
    r = random.Random(seed)
    n = 9
    pts = [(x0, y0)]
    for i in range(1, n):
        u = i / n
        pts.append((x0 + (x1 - x0) * u + r.randint(-9, 9), y0 + (y1 - y0) * u))
    pts.append((x1, y1))
    d.line([(p[0] + 1, p[1]) for p in pts], fill=RED, width=3)
    d.line(pts, fill=col, width=1)
    # galhos
    for i in range(2, n - 1, 3):
        bx, by = pts[i]
        d.line((bx, by, bx + r.randint(-14, 14), by + r.randint(6, 16)), fill=CREAM)


def draw_rays(layer, cx, cy, rad, ang, col=(90, 22, 26), n=14):
    ray = Image.new('RGBA', (rad * 2 + 1, rad * 2 + 1))
    d = ImageDraw.Draw(ray)
    for i in range(n):
        a0 = math.radians(ang + i * 360 / n)
        a1 = math.radians(ang + i * 360 / n + 360 / n / 2)
        d.polygon([(rad, rad), (rad + rad * 1.5 * math.cos(a0), rad + rad * 1.5 * math.sin(a0)),
                   (rad + rad * 1.5 * math.cos(a1), rad + rad * 1.5 * math.sin(a1))], fill=col + (255,))
    m = Image.new('L', ray.size)
    ImageDraw.Draw(m).ellipse((0, 0, rad * 2, rad * 2), fill=255)
    ray.putalpha(Image.fromarray(np.minimum(np.asarray(ray.getchannel('A')), np.asarray(m))))
    paste(layer, ray, cx, cy, 'mm', resample=Image.NEAREST)


def particles(layer, tt, seed, x, y, n=24, spd=60, g=120, life=0.6, cols=(CREAM, GOLD, RED), size=1, up=False):
    if tt < 0 or tt > life:
        return
    d = ImageDraw.Draw(layer)
    r = random.Random(seed)
    for i in range(n):
        a = r.uniform(math.pi, 2 * math.pi) if up else r.uniform(0, 2 * math.pi)
        v = r.uniform(0.35, 1.0) * spd
        px = x + math.cos(a) * v * tt
        py = y + math.sin(a) * v * tt + 0.5 * g * tt * tt
        rem = 1 - tt / life
        if r.random() > rem + 0.25:
            continue
        c = cols[i % len(cols)]
        sz = size + (1 if r.random() < 0.3 and rem > 0.5 else 0)
        d.rectangle((int(px), int(py), int(px) + sz - 1, int(py) + sz - 1), fill=c)


def dust(layer, tt, x, y, seed=0, n=6, life=0.5):
    if tt < 0 or tt > life:
        return
    d = ImageDraw.Draw(layer)
    r = random.Random(seed)
    for i in range(n):
        side = -1 if i % 2 else 1
        v = r.uniform(15, 40)
        px = x + side * v * tt
        py = y - r.uniform(2, 10) * tt
        rad = int(2 + 5 * (1 - tt / life))
        c = (70, 64, 60) if i % 3 else (110, 100, 92)
        d.ellipse((px - rad, py - rad, px + rad, py + rad), fill=c)


@lru_cache(None)
def aura_masks():
    al = sprite('front').getchannel('A')
    small = al.resize((al.width // S, al.height // S), Image.BOX).point(lambda v: 255 if v > 60 else 0)
    pad = 16
    base = Image.new('L', (small.width + pad * 2, small.height + pad * 2))
    base.paste(small, (pad, pad))
    out = []
    for g in (9, 6, 3, 1):
        out.append(np.asarray(base.filter(ImageFilter.MaxFilter(g * 2 + 1))) > 0)
    return out, pad


def aura(layer, t, intensity=1.0, cx=CHAR_X // S, bot=FEET_Y // S):
    if intensity <= 0:
        return
    masks, pad = aura_masks()
    h, w = masks[0].shape
    fr = int(t * FPS) // 2
    rgba = np.zeros((h, w, 4), np.uint8)
    cols = [RED_D, RED, ORANGE, (255, 210, 120)]
    xs = np.arange(w)
    for li, (m, c) in enumerate(zip(masks, cols)):
        amp = (4 + 3 * li) * intensity if li < 3 else 1
        shift = (amp * (0.5 + 0.5 * np.abs(np.sin(xs * 0.8 + fr * 1.9 + li)))).astype(int)
        mm = np.zeros_like(m)
        for x in range(w):
            k = shift[x]
            mm[:h - k, x] = m[k:, x] if k else m[:, x]
            mm[:, x] |= m[:, x]
        rgba[mm] = c + (255,)
    im = Image.fromarray(rgba, 'RGBA')
    paste(layer, im, cx, bot + pad, 'mb', resample=Image.NEAREST)
    d = ImageDraw.Draw(layer)
    for i in range(18):
        rr = random.Random(i * 7 + 3)
        px = cx + rr.randint(-34, 34)
        py = bot - ((t * 140 + rr.randint(0, 200)) % 170)
        d.point((px, py), fill=GOLD if i % 2 else CREAM)


# ------------------------------------------------------------------ cenário estático
@lru_cache(None)
def background(kind):
    im = Image.new('RGBA', (LW, LH), BG + (255,))
    d = ImageDraw.Draw(im)
    # parede
    for x in range(0, LW, 18):
        d.line((x, 0, x, HORIZON), fill=(20, 18, 16))
    for y in range(0, HORIZON, 30):
        d.line((0, y, LW, y), fill=(18, 16, 14))
    # brilho radial vermelho posterizado (16 bits = bandas)
    arr = np.asarray(im).astype(float)
    yy, xx = np.mgrid[0:LH, 0:LW]
    cy = 230 if kind != 'summer' else 200
    dist = np.sqrt(((xx - LW / 2) / 1.0) ** 2 + ((yy - cy) / 1.25) ** 2)
    g = np.clip(1 - dist / 220, 0, 1)
    g = np.floor(g * 5) / 5  # bandas
    gcol = np.array(GLOW if kind != 'boss' else (90, 12, 16), float)
    arr[..., :3] = arr[..., :3] * (1 - g[..., None] * 0.85) + gcol * g[..., None] * 0.85 + arr[..., :3] * 0.0
    im = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    d = ImageDraw.Draw(im)

    # espelho / janela
    mx0, my0, mx1, my1 = 8, 122, LW - 9, 300
    if kind == 'summer':
        bands = [(52, 20, 60), (92, 28, 72), (150, 40, 70), (200, 64, 60), (236, 110, 56), (250, 160, 70)]
        bh = (my1 - my0 - 50) // len(bands)
        for i, c in enumerate(bands):
            d.rectangle((mx0, my0 + i * bh, mx1, my0 + (i + 1) * bh), fill=c)
        sy = my0 + bh * len(bands)
        # sol listrado
        d.pieslice((LW // 2 - 40, sy - 40, LW // 2 + 40, sy + 40), 180, 360, fill=(255, 210, 90))
        for k in range(4):
            d.line((LW // 2 - 40, sy - 6 - k * 8, LW // 2 + 40, sy - 6 - k * 8), fill=(236, 110, 56) if k < 2 else (250, 160, 70))
        # mar
        for i in range(10):
            c = [(40, 30, 70), (60, 40, 90), (240, 150, 80)][i % 3 if i % 3 != 2 else 2]
            y = sy + i * 5
            d.rectangle((mx0, y, mx1, y + 4), fill=(30 + i * 2, 24, 60 + i * 3))
            for x in range(mx0 + (i * 13) % 20, mx1, 22):
                d.line((x, y + 2, x + 6, y + 2), fill=(255, 190, 110) if abs(x - LW // 2) < 40 + i * 4 else (90, 60, 120))
        # coqueiros (silhueta)
        for px, h, fl in ((30, 120, 1), (236, 100, -1)):
            for i in range(h):
                xx_ = px + int(fl * 10 * math.sin(i / h * 1.6))
                d.rectangle((xx_, my1 - i, xx_ + 3, my1 - i), fill=(20, 10, 18))
            tx, ty = px + int(fl * 10 * math.sin(1.6)), my1 - h
            for a in range(0, 360, 45):
                for k in range(26):
                    x2 = tx + math.cos(math.radians(a)) * k
                    y2 = ty + math.sin(math.radians(a)) * k * 0.5 + (k * k) / 60
                    d.rectangle((x2, y2, x2 + 2, y2 + 1), fill=(20, 10, 18))
        d.rectangle((mx0, my0, mx1, my1), outline=(70, 60, 60), width=2)
        d.line((LW // 2, my0, LW // 2, my1), fill=(70, 60, 60), width=2)
    else:
        d.rectangle((mx0, my0, mx1, my1), fill=(24, 22, 26), outline=(70, 64, 66), width=2)
        for k in range(0, 400, 46):
            d.line((mx0 + k, my1, mx0 + k + 70, my0), fill=(32, 30, 36), width=3)
            d.line((mx0 + k + 8, my1, mx0 + k + 78, my0), fill=(29, 27, 32), width=1)
        d.rectangle((mx0, my0, mx1, my1), outline=(70, 64, 66), width=2)
        # reflexo do rack no espelho
        for x in range(20, LW - 20, 22):
            d.rectangle((x, 250, x + 10, 256), fill=(34, 32, 36))
    # neon tubo
    for k, c in ((3, (60, 10, 14)), (2, (110, 16, 24)), (1, RED_L)):
        d.line((mx0, my0 - 5, mx1, my0 - 5), fill=c, width=k * 2 - 1)
    # letreiro neon no topo (área decorativa)
    neon = txt('OX TRAINING CENTER', 'press', 8, fill=RED_L, shadow=0)
    gl = Image.new('RGBA', im.size)
    paste(gl, txt('OX TRAINING CENTER', 'press', 8, fill=RED_D), LW // 2, 28, resample=Image.NEAREST)
    gl = gl.filter(ImageFilter.MaxFilter(3))
    im.alpha_composite(gl)
    paste(im, neon, LW // 2, 28, resample=Image.NEAREST)
    d = ImageDraw.Draw(im)
    # placar
    d.rectangle((LW - 62, 40, LW - 10, 56), fill=DARK, outline=(60, 56, 56))
    tiny(d, '31/12' if kind != 'nutri' else ' OX ', LW - 55, 46, RED_L)
    # rack de halteres
    d.rectangle((6, 306, LW - 6, 309), fill=(46, 44, 48), outline=DARK)
    d.rectangle((6, 326, LW - 6, 329), fill=(46, 44, 48), outline=DARK)
    for x in range(10, LW - 20, 20):
        draw_dumbbell(d, x, 300, RED if (x // 20) % 3 == 0 else (60, 60, 66))
        draw_dumbbell(d, x + 4, 320, (60, 60, 66))
    d.rectangle((8, 309, 11, HORIZON), fill=(40, 38, 42))
    d.rectangle((LW - 12, 309, LW - 9, HORIZON), fill=(40, 38, 42))
    # chão emborrachado
    d.rectangle((0, HORIZON, LW, LH), fill=(20, 19, 18))
    d.line((0, HORIZON, LW, HORIZON), fill=(70, 18, 22))
    d.line((0, HORIZON + 1, LW, HORIZON + 1), fill=(36, 14, 16))
    r = random.Random(4)
    for y in range(HORIZON + 4, LH, 22):
        d.line((0, y, LW, y), fill=(14, 13, 12))
    for x in range(-200, LW + 200, 34):
        d.line((LW // 2 + (x - LW // 2) * 0.5, HORIZON, x, LH), fill=(15, 14, 13))
    for _ in range(900):
        d.point((r.randint(0, LW), r.randint(HORIZON + 2, LH)), fill=(30, 28, 26))
    # reflexo neon no chão
    for y in range(HORIZON + 3, HORIZON + 30, 3):
        d.line((40, y, LW - 40, y), fill=(34, 15, 17))
    # props
    draw_bench(d, 196, 382)
    draw_kettlebell(d, 238, 382)
    draw_bottle(d, 96, 380)
    draw_towel(d, 202, 376)
    draw_whey(d, 150, 404)
    draw_rope(d, 70, 446)
    draw_kettlebell(d, 6, 440)
    for i, r_ in enumerate((14, 12, 10)):
        paste(im, plate_img(r_, RED if i == 0 else (60, 60, 66), ['20', '10', '5'][i]), 150 + i * 6, 452 - i * 3, resample=Image.NEAREST)
    if kind == 'nutri':
        return im
    # árvore de Natal de anilhas
    ty = HORIZON + 4
    for i, wdt in enumerate((44, 38, 32, 26, 20, 14, 8)):
        y = ty - i * 9
        x0 = 232 - wdt // 2
        d.rectangle((x0, y - 7, x0 + wdt, y), fill=(24, 24, 26), outline=DARK)
        d.line((x0 + 1, y - 6, x0 + wdt - 1, y - 6), fill=RED if i % 2 == 0 else (60, 60, 66))
        d.line((x0 + 1, y - 1, x0 + wdt - 1, y - 1), fill=(10, 10, 10))
    return im


def tree_lights(layer, t, kind):
    d = ImageDraw.Draw(layer)
    ty = HORIZON + 4
    k = int(t * 4)
    cols = [RED_L, GOLD, CREAM, (90, 200, 120)]
    for i, wdt in enumerate((44, 38, 32, 26, 20, 14)):
        y = ty - i * 9 - 4
        x0 = 232 - wdt // 2
        for j, x in enumerate(range(x0 + 3, x0 + wdt - 1, 6)):
            d.point((x, y), fill=cols[(i + j + k) % 4])
    # estrela
    sy = ty - 7 * 9 - 2
    c = GOLD if k % 2 else CREAM
    d.line((232, sy - 4, 232, sy + 4), fill=c)
    d.line((228, sy, 236, sy), fill=c)
    d.point((231, sy - 1), fill=c); d.point((233, sy + 1), fill=c)
    d.point((231, sy + 1), fill=c); d.point((233, sy - 1), fill=c)
    # pisca-pisca no espelho
    for j, x in enumerate(range(12, LW - 10, 10)):
        y = 124 + int(2 * math.sin(j * 1.3))
        d.point((x, y), fill=cols[(j + k) % 4])
        d.point((x, y - 1), fill=(40, 30, 30))


def snow(layer, t, n=60):
    d = ImageDraw.Draw(layer)
    for i in range(n):
        r = random.Random(i * 31 + 7)
        x0, y0, sp = r.uniform(0, LW), r.uniform(0, LH), r.uniform(18, 40)
        y = (y0 + sp * t) % LH
        x = (x0 + 4 * math.sin(t * 1.5 + i)) % LW
        sz = 2 if i % 5 == 0 else 1
        d.rectangle((int(x), int(y), int(x) + sz - 1, int(y) + sz - 1), fill=CREAM if i % 3 else (180, 170, 160))


# ------------------------------------------------------------------ HUD / UI (alta resolução)
def frame_box(dst, x0, y0, x1, y1, fill=(14, 13, 12, 230), border=CREAM, inner=RED, bw=6):
    d = ImageDraw.Draw(dst)
    c = 8  # cantos chanfrados em degrau
    d.rectangle((x0 + c, y0, x1 - c, y1), fill=fill)
    d.rectangle((x0, y0 + c, x1, y1 - c), fill=fill)
    d.rectangle((x0 + c, y0, x1 - c, y0 + bw), fill=border)
    d.rectangle((x0 + c, y1 - bw, x1 - c, y1), fill=border)
    d.rectangle((x0, y0 + c, x0 + bw, y1 - c), fill=border)
    d.rectangle((x1 - bw, y0 + c, x1, y1 - c), fill=border)
    d.rectangle((x0 + bw, y0 + bw, x1 - bw, y0 + bw + 4), fill=inner)
    d.rectangle((x0 + bw, y1 - bw - 4, x1 - bw, y1 - bw), fill=inner)
    d.rectangle((x0 + bw, y0 + bw, x0 + bw + 4, y1 - bw), fill=inner)
    d.rectangle((x1 - bw - 4, y0 + bw, x1 - bw, y1 - bw), fill=inner)


def bar(dst, x0, y0, x1, y1, u, col, col_hi, blink=False):
    d = ImageDraw.Draw(dst)
    d.rectangle((x0, y0, x1, y1), fill=DARK)
    d.rectangle((x0, y0, x1, y1), outline=CREAM, width=4)
    w = int((x1 - x0 - 12) * clamp(u))
    if w > 0:
        d.rectangle((x0 + 6, y0 + 6, x0 + 6 + w, y1 - 6), fill=col)
        d.rectangle((x0 + 6, y0 + 6, x0 + 6 + w, y0 + 6 + (y1 - y0 - 12) // 3), fill=col_hi)
        for sx in range(x0 + 6, x0 + 6 + w, 24):
            d.line((sx, y0 + 6, sx, y1 - 6), fill=DARK)


def hud(dst, t, sch):
    if t < 0.25:
        return
    a = clamp((t - 0.25) / 0.12)
    layer = Image.new('RGBA', (W, 220))
    # retrato
    frame_box(layer, 30, 4, 190, 204)
    if PERSONAGEM:
        fc = face(sch['portrait'](t)).crop((0, 0, 140, 186))
        paste(layer, fc, 40, 12, 'lt')
        paste(layer, txt('EDSON', 'press', 32, fill=CREAM, shadow=4, shcol=RED_D), 208, 10, 'lt')
        paste(layer, txt('CONSULTOR OX', 'press', 16, fill=GOLD), 400, 22, 'lt')
    else:
        # emblema de texto no lugar do retrato (sem personagem inventado)
        paste(layer, txt('OX', 'anton', 110, fill=CREAM, stroke=4, sfill=DARK, shadow=6, shcol=RED), 110, 90)
        paste(layer, txt('STORE', 'press', 16, fill=GOLD), 110, 176)
        paste(layer, txt(sch['c']['brand'], 'press', 32, fill=CREAM, shadow=4, shcol=RED_D), 208, 10, 'lt')
        paste(layer, txt('P1', 'press', 16, fill=GOLD), 560, 22, 'lt')
    hp = ease_out((t - 0.3) / 0.6)
    bar(layer, 208, 54, 866, 102, hp, GOLD, (255, 236, 160))
    pw = sch['power'](t)
    full = pw >= 0.999
    pc = RED if not (full and int(t * 10) % 2) else RED_L
    bar(layer, 208, 118, 700, 156, pw, pc, (255, 120, 120))
    paste(layer, txt('MAX!' if full else 'POWER', 'press', 24, fill=GOLD if full else CREAM), 718, 124, 'lt')
    # timer
    frame_box(layer, 884, 4, 1050, 140)
    rem = max(0, int(math.ceil(DUR - t)))
    paste(layer, txt(f'{rem:02d}', 'press', 64, fill=CREAM, shadow=6, shcol=RED), 967, 70)
    paste(layer, txt('TIME', 'press', 16, fill=GOLD), 967, 170)
    # combo / natal tag
    if sch['c']['bg'] != 'nutri':
        paste(layer, txt('NATAL', 'press', 16, fill=RED_L), 967, 196)
    paste(dst, layer, 0, 258, 'lt', alpha=a)


# ------------------------------------------------------------------ cronograma por vídeo
def build_schedule(cid):
    c = COMBOS[cid]
    items = c['items']
    n = len(items)
    t0, t1 = 2.0, 6.0
    L = (t1 - t0) / n
    ev = []          # áudio
    shakes = []      # (t, amp, dur)
    flashes = []     # (t, dur, strength)
    slots = []
    boss = c['bg'] == 'boss'

    # Abertura
    if boss:
        ev += [(0.1, 'zap', None), (0.45, 'round', None), (0.95, 'impact', dict(big=1.3)),
               (0.98, 'explosion', None)]
        shakes += [(0.95, 28, 0.45)]
        flashes += [(0.95, 0.12, 0.9)]
    else:
        ev += [(0.2, 'round', None), (0.95, 'impact', None)]
        shakes += [(0.95, 20, 0.35)]
        flashes += [(0.95, 0.08, 0.6)]
    ev += [(0.35, 'swoosh', None), (1.05, 'swoosh', dict(d=0.2, up=False)), (1.4, 'impact', dict(big=0.6)),
           (1.42, 'ding', None)]
    shakes += [(1.4, 10, 0.2)]
    for k in range(5):
        ev.append((0.32 + k * 0.1, 'tick', None))

    for i, (key, fx) in enumerate(items):
        s = t0 + i * L
        rev = s + 0.38 * L
        absorb = s + 0.82 * L
        slots.append(dict(key=key, fx=fx, s=s, L=L, rev=rev, absorb=absorb, i=i))
        if fx == 'loot':
            ev += [(s, 'swoosh', dict(d=0.25, up=False)), (rev - 0.02, 'impact', dict(big=0.8)),
                   (rev, 'explosion', dict(d=0.5)), (rev + 0.05, 'coin', None)]
            shakes += [(rev, 16, 0.25)]
            flashes += [(rev, 0.06, 0.5)]
        elif fx == 'chest':
            ev += [(s + 0.05, 'impact', dict(big=0.5)), (s + 0.2 * L, 'blip', dict(n=60)),
                   (rev, 'fanfare', None)]
            shakes += [(s + 0.05, 8, 0.15)]
        elif fx == 'power':
            ev += [(s, 'zap', None), (s + 0.12 * L, 'zap', dict(d=0.25)), (s + 0.05, 'powerup', dict(d=0.6)),
                   (rev, 'impact', dict(big=0.7)), (rev + 0.03, 'ding', None)]
            shakes += [(s, 10, 0.3), (rev, 14, 0.2)]
            flashes += [(s + 0.02, 0.05, 0.7), (s + 0.12 * L, 0.05, 0.5), (rev, 0.06, 0.6)]
        elif fx == 'halo':
            ev += [(s, 'chime', None), (rev, 'ding', None), (rev + 0.1, 'coin', None)]
            flashes += [(rev, 0.1, 0.35)]
        elif fx == 'roll':
            ev += [(s, 'swoosh', dict(d=0.35)), (s + 0.3 * L, 'impact', dict(big=0.9)),
                   (s + 0.3 * L + 0.02, 'explosion', dict(d=0.4)), (rev, 'coin', None)]
            shakes += [(s + 0.3 * L, 18, 0.3)]
            flashes += [(s + 0.3 * L, 0.05, 0.4)]
        elif fx == 'drop':
            ev += [(s, 'swoosh', dict(d=0.3, up=False)), (rev - 0.01, 'impact', dict(big=1.5)),
                   (rev, 'explosion', dict(d=0.45)), (rev + 0.07, 'ding', None)]
            shakes += [(rev, 32, 0.45)]
            flashes += [(rev, 0.06, 0.55)]
        elif fx == 'transform':
            ev += [(s, 'transform', None), (rev, 'impact', dict(big=0.6)), (rev + 0.02, 'powerup', dict(d=0.35))]
            shakes += [(rev, 12, 0.2)]
            flashes += [(rev, 0.06, 0.5)]
        ev += [(rev + 0.08, 'ding', None) if i > 0 else (rev + 0.08, 'blip', dict(n=84))]
        ev += [(absorb, 'swoosh', dict(d=0.18, up=False)), (absorb + 0.15, 'coin', None)]
    ev += [(t1 - 0.25, 'powerup', dict(d=0.4))]

    # Preço
    tp0, tp1 = 6.15, 6.7
    for k in range(10):
        ev.append((tp0 + k * (tp1 - tp0) / 10, 'tick', None))
    ev += [(6.0, 'swoosh', None), (tp1, 'impact', dict(big=1.0)), (tp1 + 0.01, 'fanfare', None),
           (tp1 + 0.02, 'explosion', dict(d=0.6))]
    shakes += [(tp1, 18, 0.3)]
    flashes += [(tp1, 0.08, 0.5)]
    # Fechamento
    ev += [(8.0, 'impact', dict(big=1.1 if boss else 0.8)), (8.02, 'fanfare', None)]
    if boss:
        ev += [(8.03, 'explosion', None)]
    shakes += [(8.0, 22 if boss else 12, 0.3)]
    flashes += [(8.0, 0.1, 0.7)]
    ev += [(8.55, 'swoosh', dict(d=0.2))]
    for k in range(0, 46, 2):
        ev.append((8.7 + k * 0.022, 'blip', dict(n=72 + (k % 5))))
    ev += [(9.45, 'coin', None)]

    def power(t):
        v = 0
        for sl in slots:
            if t >= sl['absorb'] + 0.15:
                v += 1
            elif t >= sl['absorb']:
                v += (t - sl['absorb']) / 0.15
        return v / n

    def portrait(t):
        if t < 2.0:
            return 'neutro'
        if t < 6.0:
            return 'confiante'
        if t < 8.0:
            return 'sorriso'
        return 'sabichao'

    return dict(c=c, cid=cid, slots=slots, ev=ev, shakes=shakes, flashes=flashes,
                power=power, portrait=portrait, boss=boss, L=L, tp0=tp0, tp1=tp1)


# ------------------------------------------------------------------ desenho das peças na vitrine
def item_show(back, top_hi, t, sl, sch):
    key, fx, s, L, rev, absorb = sl['key'], sl['fx'], sl['s'], sl['L'], sl['rev'], sl['absorb']
    if t < s or t > absorb + 0.2:
        return
    cx, cy = ITEM_C
    lcx, lcy = cx // S, cy // S
    ih = item_h(key)
    has_alt = 'alt' in ITEMS[key]
    img = piece_img(key, ih, 'alt' if has_alt else 'main')   # chega mostrando a frente
    u = t - s
    floor_lo = FEET_Y // S - 2

    # --- efeitos de entrada (baixa res, atrás)
    if fx == 'loot':
        fall = clamp(u / (rev - s))
        if t < rev:
            py = -20 + (lcy + 10) * fall * fall
            draw_plate(back, lcx, int(py), 16, RED, '10', ang=int(u * 600) % 360)
            d = ImageDraw.Draw(back)
            for k in range(3):
                d.line((lcx - 8 + k * 8, int(py) - 30, lcx - 8 + k * 8, int(py) - 18), fill=(90, 80, 76))
        particles(back, t - rev, sl['i'] * 11 + 1, lcx, lcy, n=40, spd=110, g=160, life=0.7)
        # estilhaços da anilha
        if 0 <= t - rev < 0.6:
            r = random.Random(sl['i'])
            d = ImageDraw.Draw(back)
            tt = t - rev
            for k in range(10):
                a = r.uniform(0, 2 * math.pi); v = r.uniform(50, 90)
                x = lcx + math.cos(a) * v * tt; y = lcy + math.sin(a) * v * tt + 150 * tt * tt
                d.rectangle((x, y, x + 3, y + 2), fill=(30, 30, 32), outline=DARK)
    elif fx == 'chest':
        ou = clamp((u - 0.2 * L) / (0.15 * L))
        if ou > 0:
            draw_rays(back, lcx, lcy, 80, t * 40, (96, 30, 30))
            d = ImageDraw.Draw(back)
            for y in range(lcy - 70, floor_lo - 22, 2):
                hw = 10 + (floor_lo - y) * 0.12 * ou
                for x in range(int(lcx - hw), int(lcx + hw), 2):
                    if (x + y // 2) % 4 == 0:
                        d.point((x, y), fill=(255, 226, 150))
        if t < absorb:
            drop = clamp(u / 0.12)
            draw_chest(back, lcx, int(floor_lo - (1 - drop) * 120), ou)
        particles(back, t - rev, 77 + sl['i'], lcx, lcy, n=30, spd=80, g=40, life=0.9, cols=(GOLD, CREAM))
    elif fx == 'power':
        if u < 0.3 * L:
            for k in range(3):
                if int(t * 30) % 3 != k:
                    draw_lightning(back, lcx + (k - 1) * 40, 60, lcx + (k - 1) * 10, lcy + 20, seed=int(t * 30) + k,
                                   col=RED_L if sch['c']['bg'] == 'nutri' else CREAM)
        draw_rays(back, lcx, lcy, 90, -t * 60, (90, 22, 26))
        particles(back, t - rev, 5 + sl['i'], lcx, lcy, n=36, spd=120, g=60, life=0.7)
    elif fx == 'halo':
        d = ImageDraw.Draw(back)
        bw = 34
        for y in range(0, floor_lo, 2):
            for x in range(lcx - bw, lcx + bw, 2):
                if (x + y // 2) % 4 == 0 and abs(x - lcx) < bw * (0.6 + 0.4 * math.sin(t * 3 + y * 0.05)):
                    d.point((x, y), fill=(120, 96, 70))
        for i in range(16):
            r = random.Random(i + 40)
            px = lcx + r.randint(-60, 60)
            py = lcy + r.randint(-90, 80)
            if (int(t * 8) + i) % 3 == 0:
                d.line((px - 2, py, px + 2, py), fill=CREAM)
                d.line((px, py - 2, px, py + 2), fill=CREAM)
            else:
                d.point((px, py), fill=GOLD)
        draw_rays(back, lcx, lcy, 86, t * 25, (80, 60, 40))
    elif fx == 'roll':
        hit = s + 0.3 * L
        if t < hit:
            uu = (t - s) / (hit - s)
            px = LW + 30 - (LW + 30 - (lcx + 20)) * uu
            draw_plate(back, int(px), floor_lo - 17, 17, RED, '20', ang=int(uu * 900))
        d = ImageDraw.Draw(back)
        if t < hit:
            draw_crate(d, lcx - 16, floor_lo - 26, 32, 26)
        else:
            r = random.Random(3)
            tt = t - hit
            for k in range(14):
                a = r.uniform(math.pi * 1.05, math.pi * 1.95); v = r.uniform(40, 110)
                x = lcx + math.cos(a) * v * tt; y = floor_lo - 13 + math.sin(a) * v * tt + 200 * tt * tt
                if y < floor_lo + 4:
                    d.rectangle((x, y, x + 5, y + 2), fill=(110, 70, 36), outline=DARK)
            dust(back, tt, lcx, floor_lo - 4, seed=9, n=10, life=0.6)
            draw_rays(back, lcx, lcy, 84, t * 50, (90, 22, 26))
        particles(back, t - hit, 99, lcx, floor_lo - 13, n=30, spd=100, g=180, life=0.6, up=True)
    elif fx == 'drop':
        tt = t - rev
        by = (cy + ih // 2) // S
        if tt >= 0:
            d = ImageDraw.Draw(back)
            for k in range(3):   # ondas de choque no chão
                rr = int(20 + (60 + k * 20) * ease_out(tt / 0.5))
                if tt < 0.5 + k * 0.05:
                    d.ellipse((lcx - rr, by - rr // 5, lcx + rr, by + rr // 5), outline=(RED_L, RED, RED_D)[k])
            dust(back, tt, lcx, by, seed=21, n=14, life=0.7)
            particles(back, tt, 23, lcx, by - 4, n=40, spd=120, g=220, life=0.6, up=True)
            draw_rays(back, lcx, lcy, 88, t * 45, (90, 22, 26))
    elif fx == 'transform':
        draw_rays(back, lcx, lcy, 90, t * 70, (60, 40, 70) if sch['c']['bg'] == 'summer' else (90, 22, 26))

    # --- peça (alta res)
    if fx == 'drop' and t < rev:
        fu = clamp(u / (rev - s))
        y = -400 + (cy + 400) * fu * fu
        paste(top_hi, img, cx, int(y))
        return
    if t < rev and fx not in ('transform', 'halo', 'chest'):
        return
    bob = q(10 * math.sin(t * 5), 2)
    if fx == 'chest' and t < rev:
        rise = clamp((u - 0.3 * L) / (rev - s - 0.3 * L))
        if rise <= 0:
            return
        y = FEET_Y - 60 - (FEET_Y - 60 - cy) * ease_out(rise)
        paste(top_hi, img, cx, int(y), scale=0.35 + 0.65 * rise)
        return
    if fx == 'halo' and t < rev:
        dd = ease_out(u / (rev - s))
        paste(top_hi, img, cx, int(cy - 500 * (1 - dd)), alpha=dd)
        return
    if fx == 'transform' and t < rev:
        tu = u / (rev - s)
        gx, gy = 5, 6
        tw, th = img.width // gx + 1, img.height // gy + 1
        x0, y0 = cx - img.width // 2, cy - img.height // 2
        for j in range(gy):
            for i in range(gx):
                r = random.Random(i * 13 + j * 7)
                delay = r.uniform(0, 0.55)
                pu = ease_out((tu - delay) / 0.4)
                if pu <= 0:
                    continue
                ox, oy = r.choice([-1, 1]) * r.randint(200, 700), r.randint(-600, 600)
                tile = img.crop((i * tw, j * th, (i + 1) * tw, (j + 1) * th))
                px = x0 + i * tw + q(ox * (1 - pu))
                py = y0 + j * th + q(oy * (1 - pu))
                paste(top_hi, tile, px, py, 'lt', alpha=min(1, pu * 2))
        return

    if t > absorb:
        au = clamp((t - absorb) / 0.18)
        tx, ty = (CHAR_X, FEET_Y - 330) if PERSONAGEM else ABSORB
        x = cx + (tx - cx) * ease_out(au)
        y = cy + (ty - cy) * ease_out(au) - 120 * math.sin(au * math.pi)
        paste(top_hi, piece_img(key, ih), int(x), int(y), scale=1 - 0.9 * au)
        return
    pop = ease_back((t - rev) / 0.18) if t >= rev else 1
    sc = 0.6 + 0.4 * pop
    tu = t - rev
    if ITEMS[key].get('pair'):
        # par de meias: mesma foto duplicada, quicando e girando (giro = escala horizontal)
        one = item_img(key, ih)
        off = (one.width + PAIR_GAP) // 2
        for j, side in enumerate((-1, 1)):
            ph = tu - j * 0.12
            spin = clamp(ph / 0.45)
            xs = abs(math.cos(spin * 2 * math.pi)) if 0 < spin < 1 else 1.0
            hop = q(abs(math.sin(t * 6.5 + j * 1.6)) * 46, 4)
            sh = shine(one, (ph - 0.5) / 0.35) if ph > 0.5 else one
            put(top_hi, sh, cx + side * int(off * sc), cy - hop, scale=sc, xs=max(0.06, xs))
    elif has_alt:
        # flip 3D falso: frente -> costas (estampa grande), depois brilho passa pela estampa
        f = clamp((tu - 0.18) / 0.26)
        view = 'alt' if f < 0.5 else 'main'
        xs = max(0.04, abs(math.cos(f * math.pi)))
        im = piece_img(key, ih, view)
        if view == 'main':
            im = shine(im, (tu - 0.5) / 0.4)
        put(top_hi, im, cx, cy + bob, scale=sc, xs=xs)
    else:
        put(top_hi, shine(img, (tu - 0.25) / 0.4), cx, cy + bob, scale=sc)
    if fx == 'halo':
        d = ImageDraw.Draw(back)
        hy = (cy - ih // 2 - 40) // S + bob // S
        d.ellipse((lcx - 22, hy - 5, lcx + 22, hy + 5), outline=GOLD, width=2)
        d.ellipse((lcx - 20, hy - 3, lcx + 20, hy + 3), outline=(255, 240, 180), width=1)
    # label
    lab = txt(ITEMS[key]['label'], 'anton', 64, fill=CREAM, stroke=5, sfill=DARK, shadow=6, shcol=RED)
    if lab.width > 760:
        lab = lab.resize((760, int(lab.height * 760 / lab.width)), Image.LANCZOS)
    la = clamp((t - rev) / 0.12)
    paste(top_hi, lab, cx, cy + ih // 2 + 70, alpha=la)
    # textos de efeito
    tag = {'chest': 'ITEM GET!', 'power': 'POWER UP!', 'transform': 'TRANSFORM!', 'halo': 'BLESSED!',
           'loot': 'LOOT!', 'roll': 'CRASH!', 'drop': 'IMPACT!'}[fx]
    if 0 <= tu < 0.6 * L:
        im = txt(tag, 'press', 48, fill=GOLD, stroke=0, shadow=6, shcol=RED_D)
        paste(top_hi, im, 600, 1490 + (0 if tu > 0.1 else q((0.1 - tu) * 600)))


def combo_counter(dst, t, sch):
    shown = [sl for sl in sch['slots'] if t >= sl['rev']]
    if not shown or t > 6.05:
        return
    sl = shown[-1]
    k = len(shown)
    u = (t - sl['rev']) / 0.2
    sc = 1.0 + 0.6 * (1 - ease_out(u))
    x, y = 1046, 740
    num = txt(str(k), 'anton', 190, fill=GOLD, stroke=6, sfill=DARK, shadow=8, shcol=RED)
    paste(dst, num, x, y, 'rt', scale=sc)
    paste(dst, txt('HIT' if k == 1 else 'HITS', 'press', 32, fill=CREAM, shadow=4, shcol=RED_D), x, y + 214, 'rt')
    if k >= 2 and int(t * 8) % 2 == 0:
        paste(dst, txt('COMBO!', 'press', 24, fill=RED_L, shadow=4, shcol=DARK), x, y + 262, 'rt')


# ------------------------------------------------------------------ personagem
def character(dst, back, t, sch):
    walk0, walk1 = 0.2, 1.05
    feet = FEET_Y
    if t < walk0:
        return
    if t < walk1:
        u = (t - walk0) / (walk1 - walk0)
        x = -140 + (CHAR_X + 140) * u
        step = int(t * 10)
        dy = -6 if step % 2 else 0
        spr = 'side'
        if step % 2 == 0:
            dust(back, (t * 10 % 1) * 0.3, int(x) // S - 6, feet // S - 1, seed=step, n=3, life=0.3)
        paste(dst, sprite(spr), int(x), feet + dy, 'mb', resample=Image.NEAREST)
        return
    x = CHAR_X
    dy = 0
    spr = 'front'
    # idle: respira 3px
    if (int(t * FPS) // 10) % 2:
        dy = -3
    # pulo da vitória
    tj = t - sch['tp1']
    if 0 <= tj < 0.5:
        dy = -q(170 * 4 * (tj / 0.5) * (1 - tj / 0.5), 3)
    dust(back, tj - 0.5, x // S, feet // S - 1, seed=5, n=8, life=0.45)
    tf = t - 8.0
    if 0 <= tf < 0.4:
        dy = -q(110 * 4 * (tf / 0.4) * (1 - tf / 0.4), 3)
    # vira (pose de costas rápida no 'turn') ao chegar
    if walk1 <= t < walk1 + 0.08:
        spr = 'back'
    paste(dst, sprite(spr), x, feet + dy, 'mb', resample=Image.NEAREST)
    # flash branco ao absorver a peça
    for sl in sch['slots']:
        if sl['absorb'] + 0.12 <= t < sl['absorb'] + 0.24:
            paste(dst, sprite_white(spr), x, feet + dy, 'mb', alpha=0.85, resample=Image.NEAREST)


def aura_level(t, sch):
    lv = 0.0
    for sl in sch['slots']:
        if sl['fx'] in ('power', 'transform') and sl['s'] <= t < sl['s'] + sl['L']:
            lv = max(lv, 1.0)
        if sl['absorb'] + 0.1 <= t < sl['absorb'] + 0.5:
            lv = max(lv, 0.6)
    if 5.75 <= t < 6.3:
        lv = max(lv, 1.2)
    if sch['boss'] and t >= 1.1:
        lv = max(lv, 0.5)
    return lv


# ------------------------------------------------------------------ fases de texto
def opening(dst, t, sch):
    boss = sch['boss']
    cx, cy = W // 2, 1020
    if boss:
        if 0.05 <= t < 0.9:
            band = Image.new('RGBA', (W, 220), RED + (230,))
            d = ImageDraw.Draw(band)
            off = int(t * 400) % 80
            for x in range(-80, W + 80, 80):
                d.polygon([(x + off, 0), (x + off + 40, 0), (x + off - 20, 30), (x + off - 60, 30)], fill=DARK)
                d.polygon([(x + off, 190), (x + off + 40, 190), (x + off - 20, 220), (x + off - 60, 220)], fill=DARK)
            if int(t * 8) % 2 == 0:
                paste(band, txt('WARNING!', 'anton', 120, fill=CREAM, stroke=4, sfill=DARK), W // 2, 110)
            paste(dst, band, 0, cy - 110, 'lt', alpha=clamp((0.9 - t) / 0.1))
            paste(dst, txt('FINAL BOSS SE APROXIMA', 'press', 32, fill=GOLD, shadow=4, shcol=DARK), cx, cy + 150)
    else:
        if 0.15 <= t < 0.92:
            u = (t - 0.15) / 0.15
            sc = 1 + 1.5 * (1 - ease_out(u))
            paste(dst, txt(f'ROUND {sch["cid"]}', 'press', 96, fill=CREAM, shadow=10, shcol=RED),
                  cx, cy, scale=sc, alpha=clamp(u * 2), resample=Image.NEAREST)
    if 0.95 <= t < 1.65:
        u = (t - 0.95) / 0.12
        sc = 1 + 1.2 * (1 - ease_out(u))
        a = clamp((1.65 - t) / 0.15)
        paste(dst, txt('FIGHT!', 'anton', 300, fill=RED, stroke=8, sfill=CREAM, shadow=14, shcol=DARK),
              cx, cy, scale=sc, alpha=a)


def title(dst, t, sch):
    if t < 1.38:
        return
    u = (t - 1.38) / 0.14
    sc = 1 + 1.0 * (1 - ease_out(u))
    a = clamp(u * 2)
    paste(dst, txt(sch['c']['sub'], 'press', 32, fill=GOLD, shadow=4, shcol=RED_D), W // 2, 512, alpha=a)
    name = txt(sch['c']['name'], 'anton', 190, fill=CREAM, stroke=6, sfill=DARK, shadow=12, shcol=RED)
    if name.width > 1000:
        name = name.resize((1000, int(name.height * 1000 / name.width)), Image.LANCZOS)
    paste(dst, name, W // 2, 640, scale=sc, alpha=a)


def fmt_price(v, dec):
    if dec:
        s = f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    else:
        s = f'{int(round(v))}'
    return s


def lineup(dst, back, t, sch):
    if t < 6.0:
        return
    keys = [sl['key'] for sl in sch['slots']]
    n = len(keys)
    hmax = {2: 380, 3: 320, 4: 270}[n]
    ws = []
    for k in keys:
        f = 0.8 if ITEMS[k].get('pair') else (0.7 if k.startswith('bone') else 1.0)
        ws.append(piece_img(k, int(hmax * f)))
    gap = 10
    total = sum(i.width for i in ws) + gap * (n - 1)
    sc = min(1.0, 1040 / total)
    x = W // 2 - total * sc / 2
    y = 900
    ox, oy = (CHAR_X, FEET_Y - 330) if PERSONAGEM else ABSORB
    draw_rays(back, LW // 2, y // S, 120, t * 30, (70, 20, 24))
    for i, im in enumerate(ws):
        u = clamp((t - 6.0 - i * 0.07) / 0.22)
        if u <= 0:
            x += (im.width + gap) * sc
            continue
        tx = x + im.width * sc / 2
        sx = ox + (tx - ox) * ease_out(u)
        sy = oy + (y - oy) * ease_out(u)
        bob = q(6 * math.sin(t * 4 + i), 2)
        paste(dst, im, int(sx), int(sy) + bob, scale=sc * (0.3 + 0.7 * ease_out(u)))
        x += (im.width + gap) * sc


def price(dst, back, t, sch):
    if t < sch['tp0']:
        return
    p = sch['c']['price']
    dec = ',' in p
    target = float(p.replace('.', '').replace(',', '.'))
    u = clamp((t - sch['tp0']) / (sch['tp1'] - sch['tp0']))
    val = target * ease_out(u)
    s = fmt_price(val if u < 1 else target, dec)
    if u >= 1:
        s = p
    stamp = t - sch['tp1']
    sc = 1.0
    if 0 <= stamp < 0.15:
        sc = 1 + 0.5 * (1 - stamp / 0.15)
    col = CREAM if (stamp < 0 or int(t * 6) % 2 == 0) else GOLD
    cx = 640 if PERSONAGEM else W // 2
    if t < 8.0:
        rs = txt('R$', 'anton', 110, fill=GOLD, stroke=5, sfill=DARK, shadow=8, shcol=RED)
        big = txt(s, 'anton', 260, fill=col, stroke=7, sfill=DARK, shadow=14, shcol=RED)
        if stamp >= 0:
            # estrelinhas
            particles(back, stamp, 321, cx // S, 1250 // S, n=50, spd=140, g=60, life=0.9)
        tot = rs.width + 10 + big.width
        sc = min(sc, (W - 60) / tot)
        cx = int(clamp(cx, 30 + tot * sc / 2, W - 30 - tot * sc / 2))
        x0 = cx - tot * sc / 2
        paste(dst, rs, int(x0 + rs.width * sc / 2), 1230, scale=sc)
        paste(dst, big, int(x0 + (rs.width + 10) * sc + big.width * sc / 2), 1260, scale=sc)
        if t >= sch['tp1']:
            pill_t = sch['c']['pill']
            pt = txt(pill_t, 'inter800', 36, fill=CREAM)
            pill = Image.new('RGBA', (pt.width + 48, pt.height + 28))
            d = ImageDraw.Draw(pill)
            d.rectangle((6, 0, pill.width - 7, pill.height - 1), fill=RED)
            d.rectangle((0, 6, pill.width - 1, pill.height - 7), fill=RED)
            d.rectangle((6, pill.height - 6, pill.width - 7, pill.height - 1), fill=RED_D)
            paste(pill, pt, pill.width // 2, pill.height // 2 - 2)
            a = clamp((t - sch['tp1'] - 0.1) / 0.15)
            paste(dst, pill, cx, 1440, alpha=a)
    else:
        # preço vira selo ao lado da vitrine
        if t < 8.45:   # deixa o YOU WIN / K.O. limpo
            return
        u2 = ease_out((t - 8.45) / 0.25)
        big = txt('R$ ' + p, 'anton', 100, fill=CREAM, stroke=5, sfill=DARK, shadow=8, shcol=RED)
        tag = Image.new('RGBA', (big.width + 50, big.height + 30))
        d = ImageDraw.Draw(tag)
        d.rectangle((0, 0, tag.width - 1, tag.height - 1), fill=RED, outline=CREAM, width=6)
        paste(tag, big, tag.width // 2, tag.height // 2)
        tag = tag.rotate(6, Image.BICUBIC, expand=True)
        tx_ = 690 if PERSONAGEM else W // 2
        paste(dst, tag, int(640 + (tx_ - 640) * u2), int(1260 + (1140 - 1260) * u2))


def closing(dst, t, sch):
    if t < 8.0:
        return
    tw = t - 8.0
    if tw < 0.6:
        u = ease_back(tw / 0.18)
        a = clamp((0.6 - tw) / 0.12)
        if sch['boss']:
            im = txt('K.O.!', 'anton', 360, fill=RED, stroke=10, sfill=CREAM, shadow=16, shcol=DARK)
        else:
            im = txt('YOU WIN!', 'anton', 260, fill=GOLD, stroke=8, sfill=DARK, shadow=14, shcol=RED)
        paste(dst, im, W // 2, 1150, scale=max(0.05, u), alpha=a)
    # caixa de diálogo
    if tw >= 0.5:
        u = ease_out((tw - 0.5) / 0.15)
        x0, x1 = (330, 1050) if PERSONAGEM else (90, 990)
        y0, y1 = 1236, 1556
        ym = (y0 + y1) // 2
        hh = int((y1 - y0) / 2 * u)
        if hh < 10:
            return
        box = Image.new('RGBA', (W, H))
        frame_box(box, x0, ym - hh, x1, ym + hh, fill=(14, 13, 12, 240))
        dst.alpha_composite(box)
        if u < 1:
            return
        # etiqueta do nome
        tag = txt('EDSON', 'press', 24, fill=CREAM)
        d = ImageDraw.Draw(dst)
        d.rectangle((x0 + 24, y0 - 22, x0 + 24 + tag.width + 24, y0 + 18), fill=RED, outline=CREAM, width=4)
        paste(dst, tag, x0 + 36 + tag.width // 2, y0 - 2)
        lines = ['Toque no link e fale', 'com o Edson,', 'consultor OX']
        full = ' '.join(lines)
        nshow = int((tw - 0.7) * 60)
        y = y0 + 40
        used = 0
        for ln in lines:
            k = clamp(nshow - used, 0, len(ln))
            used += len(ln) + 1
            if k <= 0:
                break
            paste(dst, txt(ln[:int(k)], 'inter800', 50, fill=CREAM), x0 + 40, y, 'lt')
            y += 66
        if nshow >= len(full):
            pu = ease_back((tw - 0.7 - len(full) / 60) / 0.2)
            ph = txt('WhatsApp (48) 99222-7299', 'inter800', 40, fill=GOLD)
            paste(dst, ph, x0 + 40, y + 6, 'lt', alpha=clamp(pu))
            if int(t * 4) % 2 == 0:
                ax, ay = x1 - 44, y1 - 44
                ImageDraw.Draw(dst).polygon([(ax - 16, ay - 8), (ax + 16, ay - 8), (ax, ay + 10)], fill=RED_L)


# ------------------------------------------------------------------ frame
def render_frame(args):
    cid, f = args
    sch = SCH[cid]
    t = f / FPS
    c = sch['c']
    kind = c['bg']
    back = background(kind).copy()
    if kind == 'boss':
        pulse = Image.new('RGBA', (LW, LH), (120, 10, 16, int(40 + 30 * math.sin(t * 6))))
        back.alpha_composite(pulse)
        if int(t * 10) % 17 == 0:
            draw_lightning(back, random.Random(int(t * 10)).randint(20, 250), 120, random.Random(int(t * 10) + 1).randint(20, 250), 300, int(t * 10))
    if kind != 'nutri':
        tree_lights(back, t, kind)
    if kind not in ('summer', 'nutri'):
        snow(back, t)
    else:
        d = ImageDraw.Draw(back)
        for i in range(30):  # vagalumes/brilhos de verão
            r = random.Random(i)
            x = (r.uniform(0, LW) + t * r.uniform(3, 8)) % LW
            y = r.uniform(120, 360) + 4 * math.sin(t * 2 + i)
            if (int(t * 6) + i) % 4:
                d.point((int(x), int(y)), fill=(255, 210, 120))

    # anilha de 20 kg da abertura
    if 0.55 <= t < 2.0:
        land = 0.95
        lx = 150
        if t < land:
            u = (t - 0.55) / (land - 0.55)
            y = -20 + (FEET_Y // S - 18 + 20) * u * u
            draw_plate(back, lx, int(y), 18, RED, '20', ang=int(t * 500))
        else:
            tt = t - land
            x = lx + 260 * tt * tt * 1.5 + 30 * tt
            draw_plate(back, int(x), FEET_Y // S - 18, 18, RED, '20', ang=-int(tt * 720))
            dust(back, tt, lx, FEET_Y // S - 2, seed=3, n=12, life=0.6)
            particles(back, tt, 17, lx, FEET_Y // S - 6, n=40, spd=110, g=200, life=0.6, up=True)

    if PERSONAGEM:
        aura(back, t, aura_level(t, sch))
    top_lo = Image.new('RGBA', (LW, LH))
    hi = Image.new('RGBA', (W, H))
    for sl in sch['slots']:
        item_show(back, hi, t, sl, sch)
    lineup(hi, back, t, sch)
    ch = Image.new('RGBA', (W, H))
    if PERSONAGEM:
        character(ch, back, t, sch)
    # dust desenhado em back depois do upscale? -> refaz upscale leve só se necessário
    frame = back.resize((W, H), Image.NEAREST)
    frame.alpha_composite(ch)
    frame.alpha_composite(hi)
    frame.alpha_composite(top_lo.resize((W, H), Image.NEAREST))
    opening(frame, t, sch)
    title(frame, t, sch)
    combo_counter(frame, t, sch)
    pr = Image.new('RGBA', (W, H))
    plo = Image.new('RGBA', (LW, LH))
    price(pr, plo, t, sch)
    frame.alpha_composite(plo.resize((W, H), Image.NEAREST))
    frame.alpha_composite(pr)
    closing(frame, t, sch)
    hud(frame, t, sch)

    # flash
    fl = 0
    for (t0, dur, st) in sch['flashes']:
        if t0 <= t < t0 + dur:
            fl = max(fl, st)
    if t < 0.12:
        fl = max(fl, 0)
    if fl:
        frame = Image.blend(frame, Image.new('RGBA', (W, H), (255, 250, 240, 255)), fl * 0.6)
    # tremor de tela
    dx = dy = 0
    for (t0, amp, dur) in sch['shakes']:
        if t0 <= t < t0 + dur:
            k = 1 - (t - t0) / dur
            r = random.Random(int(t * FPS) * 7 + int(t0 * 100))
            dx += q(r.uniform(-1, 1) * amp * k)
            dy += q(r.uniform(-1, 1) * amp * k)
    if dx or dy:
        sh = Image.new('RGBA', (W, H), BG + (255,))
        sh.paste(frame, (dx, dy))
        frame = sh
    # fade in / out
    fade = 1.0
    if t < 0.15:
        fade = t / 0.15
    if t > DUR - 0.3:
        fade = max(0, (DUR - t) / 0.3)
    out = frame.convert('RGB')
    if fade < 1:
        out = Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), out, fade)
    return out.tobytes()


SCH = {cid: build_schedule(cid) for cid in COMBOS}


def render_video(cid, workers=4):
    c = COMBOS[cid]
    os.makedirs(OUT, exist_ok=True)
    sch = SCH[cid]
    wav = os.path.join(OUT, f'.audio_{cid}.wav')
    audio.build_audio(wav, DUR, sch['ev'], c['mood'])
    mp4 = os.path.join(OUT, c['file'] + '.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
           '-r', str(FPS), '-i', '-', '-i', wav,
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-tune', 'animation',
           '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.2', '-maxrate', '30M', '-bufsize', '60M',
           '-c:a', 'aac', '-b:a', '256k', '-ar', '44100', '-movflags', '+faststart', '-shortest', mp4]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(workers) as pool:
        for buf in pool.imap(render_frame, [(cid, f) for f in range(NF)], chunksize=3):
            p.stdin.write(buf)
    p.stdin.close()
    p.wait()
    # capa
    cover = Image.frombytes('RGB', (W, H), render_frame((cid, int(7.6 * FPS))))
    cover.save(os.path.join(OUT, c['file'] + '-capa.png'))
    os.remove(wav)
    print('ok', mp4)


if __name__ == '__main__':
    arg = sys.argv[1]
    if '--frames' in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
        cid = int(arg)
        for tt in ts:
            im = Image.frombytes('RGB', (W, H), render_frame((cid, int(tt * FPS))))
            pth = os.path.join(OUT, '..', '..', f'test_{cid}_{tt}.png')
            im.save(sys.argv[sys.argv.index('--out') + 1] + f'/f{cid}_{tt}.png' if '--out' in sys.argv else pth)
    else:
        ids = list(COMBOS) if arg == 'all' else [int(x) for x in arg.split(',')]
        for cid in ids:
            render_video(cid)
