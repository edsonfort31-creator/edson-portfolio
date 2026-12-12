"""Motor comum dos stories OX: cenário pixel art, HUD arcade, cards, texto, efeitos e encode.
Tudo local (Pillow + numpy + ffmpeg). Sprites do character sheet usados sem redesenho, ampliados só por NEAREST inteiro."""
import os, math, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, 'sprites')
FNT = os.path.join(ROOT, 'fonts')
W, H, FPS = 1080, 1920, 30
SAFE_TOP, SAFE_BOT = 250, 1920 - 340          # 250 px livres no topo, 340 px livres embaixo

BG = (14, 13, 12); GLOW = (58, 13, 16); RED = (200, 32, 43); CREAM = (241, 230, 207)
DARK = (21, 17, 16); RED_D = (110, 18, 24); GOLD = (255, 196, 64)

# ---------------------------------------------------------------- registro de layout (teste automático de enquadramento)
LAYOUT = {'on': False, 'items': [], 'close': None, 'split': False, 'fast': False, 'keep': os.environ.get('OX_KEEP', '1') == '1'}
def layout_reset(on=True):
    LAYOUT.update(on=on, items=[], close=None, split=False)
def rec(kind, box, **kw):
    """Registra um elemento desenhado no quadro (coordenadas de tela 1080x1920)."""
    if LAYOUT['on']: LAYOUT['items'].append(dict(kind=kind, box=tuple(int(v) for v in box), **kw))

# ---------------------------------------------------------------- fontes
_fc = {}
def font(name, size):
    k = (name, size)
    if k not in _fc:
        f = {'anton': 'anton-latin-400-normal', 'px': 'press-start-2p-latin-400-normal',
             'inter': 'inter-latin-700-normal', 'inter9': 'inter-latin-900-normal',
             'inter5': 'inter-latin-500-normal', 'inter8': 'inter-latin-800-normal'}[name]
        _fc[k] = ImageFont.truetype(os.path.join(FNT, f + '.woff'), size)
    return _fc[k]

def text_size(t, f):
    b = f.getbbox(t); return b[2] - b[0], b[3] - b[1]

def draw_text(img, xy, t, f, fill=CREAM, anchor='la', shadow=None, sdist=6, stroke=0, stroke_fill=BG, pixel=False, alpha=255):
    """Texto nítido direto no canvas RGB. shadow = sombra dura deslocada (16 bits). pixel=True sem antialias (Press Start 2P)."""
    if alpha <= 0: return
    d = ImageDraw.Draw(img, 'RGBA')
    if pixel: d.fontmode = '1'
    x, y = xy; a = int(alpha)
    if LAYOUT['on'] and img.size == (W, H):
        b = d.textbbox((x, y), t, font=f, anchor=anchor, stroke_width=stroke)
        if shadow is not None: b = (b[0], b[1], b[2] + max(sdist, 0), b[3] + max(sdist, 0))
        rec('text', b, txt=t)
    if shadow is not None:
        d.text((x + sdist, y + sdist), t, font=f, fill=tuple(shadow[:3]) + (a,), anchor=anchor, stroke_width=stroke, stroke_fill=tuple(shadow[:3]) + (a,))
    d.text((x, y), t, font=f, fill=tuple(fill[:3]) + (a,), anchor=anchor, stroke_width=stroke, stroke_fill=tuple(stroke_fill[:3]) + (a,))

def wrap(t, f, maxw):
    words, lines, cur = t.split(' '), [], ''
    for w_ in words:
        tt = (cur + ' ' + w_).strip()
        if text_size(tt, f)[0] <= maxw: cur = tt
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

# ---------------------------------------------------------------- sprites
_sc = {}
def sprite(name, scale=1, flip=False):
    k = (name, scale, flip)
    if k not in _sc:
        im = Image.open(os.path.join(SPR, name + '.png')).convert('RGBA')
        if scale != 1: im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        _sc[k] = im
    return _sc[k]

def flash_white(im, k):
    """Piscar branco (efeito de impacto) mantendo a silhueta."""
    if k <= 0: return im
    a = np.array(im).astype(float); a[:, :, :3] = a[:, :, :3] * (1 - k) + 255 * k
    return Image.fromarray(a.astype(np.uint8), 'RGBA')

# ---------------------------------------------------------------- easing
def clamp(v, a=0, b=1): return max(a, min(b, v))
def prog(t, a, b): return clamp((t - a) / (b - a))
def ease_out(p): return 1 - (1 - p) ** 3
def ease_in(p): return p ** 3
def back_out(p, s=1.8): p -= 1; return p * p * ((s + 1) * p + s) + 1
def snap(v, g=4): return int(round(v / g) * g)          # movimentos em passos de pixel

# ---------------------------------------------------------------- cenário pixel art (baixa resolução x4)
LW, LH, PX = 270, 480, 4
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

def dither_glow(cx, cy, r, levels=5, power=1.4):
    yy, xx = np.mgrid[0:LH, 0:LW]
    d = np.sqrt(((xx - cx) / r) ** 2 + ((yy - cy) / (r * 1.25)) ** 2)
    t = np.clip(1 - d, 0, 1) ** power
    b = BAYER[yy % 4, xx % 4]
    return np.floor(t * levels + b) / levels                 # gradiente com dithering ordenado (16 bits)

def build_gym(variant='gym', seed=7):
    rnd = random.Random(seed)
    t = dither_glow(135, 215, 210)
    base = np.array(BG, float); glow = np.array(GLOW, float)
    arr = base[None, None] * (1 - t[..., None]) + glow[None, None] * t[..., None]
    img = Image.fromarray(arr.astype(np.uint8), 'RGB'); d = ImageDraw.Draw(img)
    # parede: frisos
    for y in range(20, 372, 44): d.line([(0, y), (LW, y)], fill=(24, 20, 19))
    if variant == 'beach':
        draw_beach_window(img, d)
    else:
        # espelho
        d.rectangle([14, 70, 256, 336], fill=(17, 19, 23)); d.rectangle([14, 70, 256, 336], outline=(58, 54, 52))
        d.rectangle([15, 71, 255, 335], outline=(30, 28, 27))
        for i in range(6):
            x0 = 30 + i * 46
            d.line([(x0, 334), (x0 + 60, 74)], fill=(23, 26, 31)); d.line([(x0 + 3, 334), (x0 + 63, 74)], fill=(21, 23, 28))
    # neon vermelho (tubo) acima do espelho
    d.line([(20, 64), (250, 64)], fill=RED); d.line([(20, 63), (250, 63)], fill=(255, 90, 96))
    # rodapé + piso de borracha
    d.rectangle([0, 368, LW, 373], fill=(42, 37, 35)); d.line([(0, 368), (LW, 368)], fill=(70, 60, 56))
    d.rectangle([0, 374, LW, LH], fill=(22, 21, 20))
    for y, c in ((380, 18), (392, 17), (410, 16), (436, 15), (470, 14)):
        d.line([(0, y), (LW, y)], fill=(c, c - 1, c - 2))
    for k in range(-8, 9):                                    # juntas em perspectiva
        d.line([(135 + k * 20, 374), (135 + k * 62, LH)], fill=(16, 15, 14))
    for _ in range(420):
        x, y = rnd.randrange(LW), rnd.randrange(375, LH); d.point((x, y), fill=(31, 29, 28))
    # rack de anilhas (direita)
    d.rectangle([238, 300, 241, 372], fill=(60, 56, 54)); d.rectangle([226, 368, 254, 371], fill=(60, 56, 54))
    for (cx, cy, r, col) in ((246, 344, 22, (24, 22, 22)), (232, 350, 18, RED_D), (250, 356, 14, (34, 31, 30))):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=(8, 7, 7))
        d.ellipse([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3], outline=(52, 46, 44) if col != RED_D else RED)
        d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(90, 84, 80))
    # rack de halteres (centro-baixo)
    d.rectangle([92, 354, 196, 357], fill=(64, 58, 55)); d.rectangle([96, 358, 99, 372], fill=(46, 42, 40)); d.rectangle([189, 358, 192, 372], fill=(46, 42, 40))
    for i, x in enumerate(range(100, 190, 15)):
        s = 3 + (i % 3)
        d.rectangle([x, 350 - s, x + 2, 353], fill=(20, 19, 19)); d.rectangle([x + 9, 350 - s, x + 11, 353], fill=(20, 19, 19))
        d.line([(x + 3, 349), (x + 8, 349)], fill=(150, 140, 132))
        d.point((x, 350 - s), fill=(70, 64, 60)); d.point((x + 9, 350 - s), fill=(70, 64, 60))
    # barra olímpica no suporte (esquerda, atrás do personagem)
    d.rectangle([8, 300, 10, 372], fill=(60, 56, 54)); d.rectangle([84, 300, 86, 372], fill=(60, 56, 54))
    d.line([(0, 306), (96, 306)], fill=(170, 162, 156))
    for x in (14, 72): d.rectangle([x, 292, x + 5, 320], fill=(20, 19, 19), outline=RED_D)
    big = img.resize((W, H), Image.NEAREST)
    # camada de brilho do neon (pulsa por frame)
    neon = Image.new('RGBA', (LW, LH), (0, 0, 0, 0)); nd = ImageDraw.Draw(neon)
    nd.rectangle([18, 58, 252, 70], fill=(200, 32, 43, 90))
    neon = neon.resize((W, H), Image.NEAREST).filter(ImageFilter.GaussianBlur(14))
    neon = np.array(neon).astype(np.float32); neon = neon[:, :, :3] * (neon[:, :, 3:] / 255.0)
    return np.array(big).astype(np.float32), neon

def bg_frame(base, neon, t):
    k = 0.75 + 0.25 * math.sin(t * 7.3) + (0.35 if (int(t * 30) % 47) in (0, 1) else 0)   # neon pulsando + piscada
    return Image.fromarray(np.clip(base + neon * k, 0, 255).astype(np.uint8), 'RGB')

def draw_beach_window(img, d):
    pass  # usado no vídeo 3

_SL = None
def scanlines(img, strength=0.07):
    """Linhas de varredura CRT discretas (1 a cada 4 px)."""
    global _SL
    if _SL is None:
        _SL = np.ones((H, 1, 1), np.float32); _SL[3::4] = 1 - strength
    a = np.asarray(img).astype(np.float32) * _SL
    return Image.fromarray(a.astype(np.uint8), 'RGB')

# ---------------------------------------------------------------- UI arcade
def pixel_panel(img, box, fill=DARK, border=RED, inner=CREAM, b=8, alpha=240, notch=True, shadow=True):
    """Painel com borda grossa e cantos em degrau (pixel art), com sombra dura."""
    x0, y0, x1, y1 = [int(v) for v in box]
    d = ImageDraw.Draw(img, 'RGBA'); n = b if notch else 0
    poly = [(x0 + n, y0), (x1 - n, y0), (x1 - n, y0 + n), (x1, y0 + n), (x1, y1 - n), (x1 - n, y1 - n), (x1 - n, y1),
            (x0 + n, y1), (x0 + n, y1 - n), (x0, y1 - n), (x0, y0 + n), (x0 + n, y0 + n)]
    if shadow: d.polygon([(x + 12, y + 12) for x, y in poly], fill=(0, 0, 0, 150))
    d.polygon(poly, fill=tuple(border) + (255,))
    d.rectangle([x0 + b, y0 + b, x1 - b, y1 - b], fill=tuple(fill) + (alpha,))
    d.rectangle([x0 + b + 6, y0 + b + 6, x1 - b - 6, y1 - b - 6], outline=tuple(inner) + (60,), width=2)

def hud(img, t, fill_p, timer, name_l='EDSON', name_r='OX'):
    """Barras de energia de jogo de luta + timer (y 262-350, abaixo da margem de 250 px)."""
    d = ImageDraw.Draw(img); d.fontmode = '1'
    y = 276; bw = 400
    for side in (0, 1):
        x0 = 40 if side == 0 else W - 40 - bw
        d.rectangle([x0 - 4, y - 4, x0 + bw + 4, y + 36], fill=(0, 0, 0))
        d.rectangle([x0, y, x0 + bw, y + 32], fill=(60, 14, 18))
        fw = int(bw * fill_p)
        if side == 0: d.rectangle([x0, y, x0 + fw, y + 32], fill=RED); d.rectangle([x0, y, x0 + fw, y + 8], fill=(255, 92, 92))
        else: d.rectangle([x0 + bw - fw, y, x0 + bw, y + 32], fill=RED); d.rectangle([x0 + bw - fw, y, x0 + bw, y + 8], fill=(255, 92, 92))
        d.rectangle([x0 - 4, y - 4, x0 + bw + 4, y + 36], outline=CREAM, width=4)
    d.text((44, 328), name_l, font=font('px', 24), fill=CREAM)
    d.text((W - 44, 328), name_r, font=font('px', 24), fill=CREAM, anchor='ra')
    d.text((W // 2, 296), f'{timer:02d}', font=font('px', 40), fill=GOLD, anchor='mm')

def combo(img, t0, t, n, x=1040, y=388):
    """Contador de combo: 'N HITS' com pulso ao incrementar."""
    if n <= 0: return
    p = prog(t, t0, t0 + 0.25); s = 1 + 0.5 * (1 - ease_out(p))
    size = int(56 * s)
    ImageDraw.Draw(img, 'RGBA').rectangle([x - 190, y - 8, x + 14, y + 150], fill=(8, 6, 6, 200))
    draw_text(img, (x, y), f'{n}', font('anton', size), fill=GOLD, anchor='ra', shadow=RED_D, sdist=5)
    draw_text(img, (x, y + size + 6), 'HITS' if n > 1 else 'HIT', font('px', 24), fill=CREAM, anchor='ra', pixel=True)
    if n >= 2: draw_text(img, (x, y + size + 40), 'COMBO!', font('px', 24), fill=RED, anchor='ra', pixel=True)

def sparks(img, t, t0, cx, cy, n=18, seed=1, col=GOLD, dur=0.6, spread=260):
    p = (t - t0) / dur
    if p < 0 or p > 1: return
    rnd = random.Random(seed); d = ImageDraw.Draw(img)
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi); v = rnd.uniform(0.4, 1) * spread
        x = cx + math.cos(a) * v * ease_out(p); y = cy + math.sin(a) * v * ease_out(p) + 120 * p * p
        s = 8 if rnd.random() < 0.6 else 12
        if p > 0.7 and (int(t * 30) + i) % 2: continue
        d.rectangle([snap(x) , snap(y), snap(x) + s - 1, snap(y) + s - 1], fill=col if i % 3 else CREAM)

def shake(t, t0, dur=0.3, amp=16, seed=0):
    p = (t - t0) / dur
    if p < 0 or p > 1: return 0, 0
    r = random.Random(int(t * 30) + seed); a = amp * (1 - p)
    return snap(r.uniform(-a, a)), snap(r.uniform(-a, a))

def flash(img, k, col=(255, 255, 255)):
    if k <= 0: return
    ImageDraw.Draw(img, 'RGBA').rectangle([0, 0, W, H], fill=col + (int(255 * clamp(k)),))

def dim(img, k):
    flash(img, k, (0, 0, 0))

def put(img, spr, x, y):
    img.paste(spr, (int(x), int(y)), spr)

# ---------------------------------------------------------------- encode
def encode(frames_iter, wav, out, crf=15, nframes=None):
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-tune', 'animation',
           '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-shortest',
           '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fr in frames_iter: p.stdin.write(fr.convert('RGB').tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit('ffmpeg falhou')
