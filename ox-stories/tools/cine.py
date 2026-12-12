"""Motor 'cinema' dos stories OX: mundo em pixels de arte (1 px de arte = S px de tela, S inteiro),
câmera em passos inteiros, parallax em 3 camadas, personagem chibi a 12 fps, pós-produção de filme.
Personagem: só quadros da sprite sheet de animação (sem redesenho), ampliados por NEAREST."""
import os, math, random, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from engine import (LAYOUT, rec, W, H, FPS, BG, GLOW, RED, CREAM, DARK, RED_D, GOLD, font, draw_text, text_size, wrap,
                    clamp, prog, ease_out, ease_in, back_out, BAYER, ROOT)

ANIM = os.path.join(ROOT, 'sprites', 'anim')
CHAR_FPS = 12
META = json.load(open(os.path.join(ANIM, 'meta.json')))
AX, BASE = META['anchor']                      # âncora do quadro: x=80 (centro), y=140 (pés)

# ------------------------------------------------------------------ personagem
_fc = {}
def frame_img(name, flip=False):
    k = (name, flip)
    if k not in _fc:
        im = Image.open(os.path.join(ANIM, name + '.png')).convert('RGBA')
        _fc[k] = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
    return _fc[k]

CYCLES = {
    'walk': [f'walk_{i:02d}' for i in range(1, 9)],
    'idle': [f'idle_{i:02d}' for i in range(1, 5)],
    'present': [f'present_{i:02d}' for i in (1, 2, 3, 4, 5)],          # entra e segura o braço
    'present_hold': ['present_03', 'present_04', 'present_05', 'present_04'],
    'present_out': ['present_05', 'present_06'],
    'cheer': [f'cheer_{i:02d}' for i in range(1, 7)],
    'pickup': ['pickup_02', 'pickup_04'],                               # 01 e 03 ficam de fora (decisão do cliente)
}

def anim_frame(cycle, t_local, loop=True, fps=CHAR_FPS):
    fr = CYCLES[cycle]; i = int(t_local * fps)
    return fr[i % len(fr)] if loop else fr[min(i, len(fr) - 1)]

# ------------------------------------------------------------------ mundo (pixels de arte)
WW, WH = 720, 480            # camada do meio (personagem), 1 px = 1 px de arte
FLOOR = 396                  # linha dos pés

def _dglow(w, h, cx, cy, r, levels=5, power=1.4, ry=1.25):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - cx) / r) ** 2 + ((yy - cy) / (r * ry)) ** 2)
    t = np.clip(1 - d, 0, 1) ** power
    return np.floor(t * levels + BAYER[yy % 4, xx % 4]) / levels

def build_world(variant='gym', seed=3):
    rnd = random.Random(seed)
    # ---------- camada distante (parede, neon) — parallax 0.5
    fw, fh = 720, 480
    t = np.maximum(_dglow(fw, fh, 200, 230, 230), 0.8 * _dglow(fw, fh, 420, 300, 160))
    arr = np.array(BG, float) * (1 - t[..., None]) + np.array(GLOW, float) * t[..., None]
    far = Image.fromarray(arr.astype(np.uint8), 'RGB'); d = ImageDraw.Draw(far)
    for x in range(0, fw, 48): d.line([(x, 0), (x, 372)], fill=(22, 18, 17))           # painéis da parede
    for y in (24, 132): d.line([(0, y), (fw, y)], fill=(26, 21, 20))
    # letreiro neon "OX" em pixels (tubos de 3 px)
    ox, oy = 168, 12
    def tube(pts, w=3):
        for (a, b) in zip(pts, pts[1:]):
            d.line([a, b], fill=(255, 96, 100), width=w)
    d.rounded_rectangle([ox, oy, ox + 40, oy + 44], radius=10, outline=(255, 96, 100), width=3)
    tube([(ox + 52, oy), (ox + 92, oy + 44)]); tube([(ox + 92, oy), (ox + 52, oy + 44)])
    d.line([(40, 118), (680, 118)], fill=RED, width=2); d.line([(40, 117), (680, 117)], fill=(255, 110, 110))
    if variant == 'beach': beach_far(far, d)
    # brilho do neon (camada aditiva, pulsa)
    gl = Image.new('L', (fw, fh), 0); gd = ImageDraw.Draw(gl)
    gd.rounded_rectangle([ox - 6, oy - 6, ox + 98, oy + 50], radius=12, fill=120); gd.rectangle([30, 112, 690, 124], fill=90)
    gl = gl.filter(ImageFilter.GaussianBlur(6))
    glow = (np.array(gl, np.float32) / 255)[..., None] * np.array([200, 32, 43], np.float32)

    # ---------- camada do meio (espelhos, equipamentos, piso) — parallax 1.0
    mid = Image.new('RGBA', (WW, WH), (0, 0, 0, 0)); d = ImageDraw.Draw(mid)
    for i, x0 in enumerate(range(16, WW - 16, 140)):                    # espelhos
        if variant == 'beach':                                         # janelão: a praia aparece ao fundo
            d.rectangle([x0, 140, x0 + 132, 356], outline=(70, 60, 54, 255), width=3)
            d.rectangle([x0 + 65, 140, x0 + 67, 356], fill=(70, 60, 54, 255)); d.rectangle([x0, 247, x0 + 132, 249], fill=(70, 60, 54, 255))
            continue
        d.rectangle([x0, 140, x0 + 132, 356], fill=(18, 17, 20, 150), outline=(60, 56, 54, 255))
        d.rectangle([x0 + 1, 141, x0 + 131, 355], outline=(30, 28, 27, 255))
        for k in range(3):
            xx = x0 + 18 + k * 40
            d.line([(xx, 354), (xx + 40, 143)], fill=(24, 27, 33, 255)); d.line([(xx + 3, 354), (xx + 43, 143)], fill=(21, 24, 29, 255))
    d.rectangle([0, 366, WW, 373], fill=(42, 37, 35, 255)); d.line([(0, 366), (WW, 366)], fill=(72, 62, 58, 255))
    d.rectangle([0, 374, WW, WH], fill=(22, 21, 20, 255))
    for y, c in ((382, 18), (396, 17), (416, 16), (444, 15)): d.line([(0, y), (WW, y)], fill=(c, c - 1, c - 2, 255))
    for k in range(-14, 15): d.line([(360 + k * 26, 374), (360 + k * 70, WH)], fill=(16, 15, 14, 255))
    for _ in range(900): d.point((rnd.randrange(WW), rnd.randrange(376, WH)), fill=(31, 29, 28, 255))
    if variant == 'spin': spin_bikes(d)
    else: gym_equipment(d)
    if variant == 'beach': beach_mid(mid, d)

    # ---------- camada próxima (silhuetas de primeiro plano) — parallax 1.35
    return _near(far, glow, mid)

def gym_equipment(d):
    # rack de agachamento com barra (esquerda)
    for x in (40, 128): d.rectangle([x, 230, x + 4, 372], fill=(62, 58, 56, 255))
    d.rectangle([28, 262, 144, 264], fill=(172, 164, 158, 255))
    for x in (32, 120): d.rectangle([x, 246, x + 7, 280], fill=(20, 19, 19, 255), outline=RED_D + (255,))
    # banco
    d.rectangle([180, 344, 250, 351], fill=(28, 24, 24, 255), outline=(8, 7, 7, 255)); d.rectangle([188, 352, 192, 372], fill=(60, 56, 54, 255)); d.rectangle([238, 352, 242, 372], fill=(60, 56, 54, 255))
    # rack de halteres (direita)
    d.rectangle([450, 352, 600, 356], fill=(64, 58, 55, 255))
    for x in (454, 596): d.rectangle([x, 357, x + 3, 372], fill=(46, 42, 40, 255))
    for i, x in enumerate(range(458, 590, 16)):
        s = 3 + (i % 3)
        d.rectangle([x, 349 - s, x + 3, 351], fill=(20, 19, 19, 255)); d.rectangle([x + 10, 349 - s, x + 13, 351], fill=(20, 19, 19, 255))
        d.line([(x + 4, 347), (x + 9, 347)], fill=(150, 140, 132, 255))
    # árvore de anilhas (direita)
    d.rectangle([652, 300, 655, 372], fill=(60, 56, 54, 255)); d.rectangle([640, 368, 668, 371], fill=(60, 56, 54, 255))
    for (cx, cy, r, col) in ((662, 344, 22, (24, 22, 22)), (646, 350, 18, RED_D), (664, 356, 14, (34, 31, 30))):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,), outline=(8, 7, 7, 255))
        d.ellipse([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3], outline=(RED if col == RED_D else (52, 46, 44)) + (255,))
        d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(90, 84, 80, 255))

def _near(far, glow, mid):
    nw = 1000; near = Image.new('RGBA', (nw, WH), (0, 0, 0, 0)); d = ImageDraw.Draw(near)
    def plate(cx, cy, r):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 9, 9, 255), outline=(70, 16, 20, 255), width=2)
        d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], outline=(26, 22, 22, 255))
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(40, 36, 35, 255))
    plate(40, 470, 46); plate(560, 476, 40)
    d.rectangle([300, 452, 372, 462], fill=(12, 11, 11, 255)); d.rectangle([292, 444, 304, 470], fill=(12, 11, 11, 255)); d.rectangle([368, 444, 380, 470], fill=(12, 11, 11, 255))
    d.rectangle([860, 300, 884, WH], fill=(12, 11, 11, 255)); d.line([(884, 300), (884, WH)], fill=(80, 20, 24, 255))   # coluna
    return dict(far=far, glow=glow, mid=mid, near=near)

def beach_far(img, d):
    """Praia de verão vista pelos janelões (y 140-356 do mundo), em pixel art com dithering."""
    fw = img.width; a = np.asarray(img).astype(np.float32).copy()
    yy, xx = np.mgrid[0:img.height, 0:fw]
    top, hor = np.array([92, 40, 86]), np.array([255, 170, 80])          # céu: roxo -> laranja no horizonte
    k = np.clip((yy - 130) / (292 - 130), 0, 1); k = np.floor(k * 7 + BAYER[yy % 4, xx % 4]) / 7
    sky = top * (1 - k[..., None]) + hor * k[..., None]
    reg = (yy >= 130) & (yy < 292); a[reg] = sky[reg]
    # sol
    sd = np.sqrt((xx - 196) ** 2 + ((yy - 236) * 1.0) ** 2)
    a[(sd < 26) & reg] = [255, 214, 120]; a[(sd < 22) & reg] = [255, 236, 170]
    # mar
    sea = (yy >= 292) & (yy < 330)
    kk = np.floor(((yy - 292) / 38) * 4 + BAYER[yy % 4, xx % 4]) / 4
    a[sea] = (np.array([40, 110, 160]) * (1 - kk[..., None]) + np.array([20, 60, 110]) * kk[..., None])[sea]
    for y in range(296, 330, 6):                                            # reflexos do sol no mar
        w = 24 - (y - 296) // 2; a[y, 196 - w:196 + w:3] = [255, 214, 140]
    sand = (yy >= 330) & (yy < 368); a[sand] = [226, 182, 120]
    a[sand & ((xx + yy) % 7 == 0)] = [205, 160, 100]
    img.paste(Image.fromarray(a.astype(np.uint8), 'RGB'))
    d = ImageDraw.Draw(img)
    for (px, h) in ((60, 120), (330, 100), (520, 130)):                     # coqueiros (silhueta)
        for i in range(h // 4):
            d.rectangle([px + int(6 * math.sin(i / 8)), 366 - i * 4, px + int(6 * math.sin(i / 8)) + 4, 370 - i * 4], fill=(40, 22, 30))
        tx, ty = px + int(6 * math.sin(h / 32)), 366 - h
        for ang in (-150, -110, -60, -20, 20, 200):
            r = math.radians(ang)
            for j in range(0, 34, 2):
                x = tx + math.cos(r) * j; y = ty + math.sin(r) * j + (j * j) / 60
                d.rectangle([int(x), int(y), int(x) + 3, int(y) + 2], fill=(40, 22, 30))

def beach_mid(img, d):
    # boia e toalha no chão da academia (clima de férias)
    d.ellipse([560, 350, 600, 372], fill=(255, 196, 64, 255), outline=(120, 60, 10, 255), width=2)
    d.ellipse([574, 356, 586, 366], fill=(0, 0, 0, 0))
    for i in range(0, 60, 10): d.rectangle([120 + i, 380, 124 + i, 386], fill=RED + (255,) if (i // 10) % 2 else CREAM + (255,))

def spin_bike(d, x, y=372, s=1.45):
    """Bike de spinning em pixel art (objeto do cenário, desenhado pelo código)."""
    def r(a, b, c, e, col): d.rectangle([int(x + a * s), int(y + b * s), int(x + c * s), int(y + e * s)], fill=col + (255,))
    dark, metal = (58, 52, 52), (130, 122, 116)
    r(-26, -2, 26, 1, dark); r(-24, -4, -18, -2, metal); r(18, -4, 24, -2, metal)          # base
    P = lambda a, b: (int(x + a * s), int(y + b * s))
    d.ellipse([*P(4, -34), *P(28, -10)], fill=(20, 18, 18, 255), outline=RED + (255,), width=3)   # volante
    d.ellipse([*P(13, -25), *P(19, -19)], fill=metal + (255,))
    d.line([P(-14, -2), P(-4, -40)], fill=dark + (255,), width=5)       # tubo do selim
    d.line([P(-6, -30), P(16, -22)], fill=dark + (255,), width=5)       # quadro
    d.line([P(14, -2), P(12, -52)], fill=dark + (255,), width=5)        # coluna do guidão
    r(-12, -44, 2, -40, (40, 36, 35)); r(6, -56, 22, -52, (40, 36, 35)); r(20, -58, 23, -50, metal)   # selim e guidão
    r(-2, -22, 2, -14, RED)                                                                    # pedal

def spin_bikes(d):
    for x in (110, 230, 460, 590): spin_bike(d, x)

# ------------------------------------------------------------------ câmera / composição
PAR = {'far': 0.5, 'mid': 1.0, 'near': 1.35}

_bb = {}
def opaque_box(name):
    """Caixa dos pixels opacos do quadro (coordenadas do canvas 160x144)."""
    if name not in _bb: _bb[name] = frame_img(name).getchannel('A').getbbox()
    return _bb[name]

def union_box(names):
    bs = [opaque_box(n) for n in names]
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))

def keep_in_frame(cam_x, cam_y, S, chars, out_w, out_h, margin=30):
    """Ajusta a câmera (em px de arte inteiros) para o personagem inteiro ficar a >= margin px das bordas."""
    m = -(-margin // S); vw, vh = out_w // S, out_h // S
    for (name, wx, flip, lift) in chars:
        x0, y0, x1, y1 = opaque_box(name); fx = int(wx) - AX; fy = FLOOR - BASE - int(lift)
        cam_x = min(cam_x, fx + x0 - m); cam_x = max(cam_x, fx + x1 + m - vw)
        cam_y = min(cam_y, fy + y0 - m); cam_y = max(cam_y, fy + y1 + m - vh)
    return cam_x, cam_y

def render_view(world, cam_x, cam_y, S, chars=(), t=0.0, bg_blur=0, glow_k=1.0, extra_mid=None, out_w=W, out_h=H,
                dst=(0, 0), region=None, margin=30, keep=True):
    """cam_x, cam_y = canto superior esquerdo da vista em px de arte (inteiros). Retorna imagem out_w x out_h.
    dst/region/margin só servem ao registro de layout: onde a vista será colada e a área (com margem) do personagem."""
    vw, vh = out_w // S, out_h // S
    cam_x = int(clamp(int(cam_x), 0, WW - vw)); cam_y = int(clamp(int(cam_y), 0, WH - vh))
    if keep and LAYOUT.get('keep', True) and not LAYOUT['close']:
        cam_x, cam_y = keep_in_frame(cam_x, cam_y, S, chars, out_w, out_h, margin)
        cam_x = int(clamp(cam_x, 0, WW - vw)); cam_y = int(clamp(cam_y, 0, WH - vh))
    fx, fy = int(cam_x * PAR['far']) + 0, int(cam_y * PAR['far'] + (1 - PAR['far']) * 0)
    far = world['far'].crop((fx, cam_y, fx + vw, cam_y + vh))
    farr = np.asarray(far).astype(np.float32)
    k = glow_k * (0.8 + 0.2 * math.sin(t * 7.1) + (0.35 if int(t * 30) % 53 in (0, 1) else 0))
    farr = np.clip(farr + world['glow'][cam_y:cam_y + vh, fx:fx + vw] * k, 0, 255)
    view = Image.fromarray(farr.astype(np.uint8), 'RGB')
    mid = world['mid'].crop((cam_x, cam_y, cam_x + vw, cam_y + vh)); view.paste(mid, (0, 0), mid)
    if extra_mid: extra_mid(view, cam_x, cam_y)
    if bg_blur:
        view = _hblur(view, bg_blur)
    for (name, wx, flip, lift) in chars:           # wx = posição x do centro do personagem no mundo
        fr = frame_img(name, flip)
        x = int(wx) - (fr.width - AX if flip else AX) - cam_x
        y = FLOOR - BASE - int(lift) - cam_y
        view.paste(fr, (x, y), fr)
        if LAYOUT['on']:
            b = fr.getchannel('A').getbbox(); ox, oy = dst
            rec('char', (ox + (x + b[0]) * S, oy + (y + b[1]) * S, ox + (x + b[2]) * S, oy + (y + b[3]) * S),
                name=name, flip=flip, S=S, sx=ox + x * S, sy=oy + y * S, view=(ox, oy, ox + vw * S, oy + vh * S),
                region=region or (0, 0, W, H), margin=margin)
    nx = int(cam_x * PAR['near'])
    near = world['near'].crop((nx, cam_y, nx + vw, cam_y + vh))
    if bg_blur: near = _hblur(near, int(bg_blur * 1.4))
    view.paste(near, (0, 0), near)
    return view.resize((vw * S, vh * S), Image.NEAREST)

def _hblur(im, r):
    """Borrão de movimento horizontal (só fundo / primeiro plano)."""
    if r <= 0: return im
    a = np.asarray(im).astype(np.float32)
    k = 2 * r + 1; c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r), (0, 0)), mode='edge'), axis=1)
    out = (c[:, k:] - c[:, :-k]) / k
    return Image.fromarray(out[:, :a.shape[1]].astype(np.uint8), im.mode)

# ------------------------------------------------------------------ pós-produção de filme
_post = {}
def _post_init():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    _post['vig'] = np.clip(1 - 0.38 * np.clip(d - 0.55, 0, 1) ** 1.3 * 2.0, 0.55, 1)[..., None]

def film(img, t, ca=0, grain=7, warm=1.0):
    """Color grade (pele quente, sombras frias), vinheta, grão em blocos de 4 px, aberração cromática opcional."""
    if not _post: _post_init()
    a = np.asarray(img).astype(np.float32)
    lum = (a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11)[..., None] / 255
    sh = np.clip(1 - lum * 2.2, 0, 1); hi = np.clip((lum - 0.35) * 1.6, 0, 1)
    a = a + sh * np.array([-3, 1, 9], np.float32) + hi * warm * np.array([10, 4, -8], np.float32)
    a = a * _post['vig']
    rnd = np.random.default_rng(int(t * 12) + 7)               # grão troca a 12 fps (como o personagem)
    g = rnd.normal(0, grain, (H // 4, W // 4, 1)).astype(np.float32)
    a = a + np.repeat(np.repeat(g, 4, 0), 4, 1)
    if ca:
        s = int(ca) // 4 * 4 or 4
        a[..., 0] = np.roll(a[..., 0], s, 1); a[..., 2] = np.roll(a[..., 2], -s, 1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')

def letterbox(img, h_open, color=(0, 0, 0)):
    """Barras pretas: deixa uma faixa central de altura h_open."""
    d = ImageDraw.Draw(img); top = (H - h_open) // 2
    d.rectangle([0, 0, W, top], fill=color); d.rectangle([0, top + h_open, W, H], fill=color)
    rec('bar', (0, 0, W, top)); rec('bar', (0, top + h_open, W, H))


# ------------------------------------------------------------------ CTA final (padrão dos 4 vídeos)
CTA_TEXT = 'Toque no link e fale com o Edson, consultor OX'
STICKER = (160, 1435, 920, 1565)          # caixinha vazia 760x130, inteira acima da margem de 1580 px

def sticker_box(img, t_local):
    """Caixa vazia (sem texto) com contorno fino creme + seta pixelada à esquerda apontando para ela.
    Desenhada por último: nada fica por cima desta área."""
    x0, y0, x1, y1 = STICKER
    d = ImageDraw.Draw(img)
    rec('card', (x0 - 140, y0, x1, y1), what='caixinha+seta')
    d.rounded_rectangle([x0, y0, x1, y1], radius=28, fill=(14, 13, 12), outline=CREAM, width=3)
    u = 10; bob = 10 if int(t_local * 4) % 2 else 0         # seta em pixels de 10 px, balançando para a caixa
    cy = (y0 + y1) // 2; tip = x0 - 16 - bob
    for i in range(5):                                         # ponta (estreita) encostada na caixa
        d.rectangle([tip - (i + 1) * u, cy - i * u - u // 2, tip - i * u - 1, cy + i * u + u // 2 - 1], fill=CREAM)
    d.rectangle([tip - 11 * u, cy - u - u // 2, tip - 5 * u - 1, cy + u + u // 2 - 1], fill=CREAM)   # haste
