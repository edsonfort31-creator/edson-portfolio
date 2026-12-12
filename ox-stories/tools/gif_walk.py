"""GIF de 3 s: caminhada (câmera acompanhando com parallax) + apresentação. Personagem a 12 fps, cena a 30 fps."""
import os, subprocess
from cine import *
OUT = os.path.join(ROOT, 'out'); TMP = '/tmp/claude-0/s/672846126639/scratchpad/gif'
os.makedirs(TMP, exist_ok=True)
world = build_world(); S = 4
X0, SPEED, T_STOP = 150, 70, 1.55
for i in range(90):
    if False: pass
    t = i / FPS
    if t < T_STOP:
        cx = X0 + SPEED * t; chars = [(anim_frame('walk', t), cx, False, 0)]
    else:
        cx = X0 + SPEED * T_STOP; tl = t - T_STOP
        if tl < 0.25: nm = anim_frame('idle', tl)
        else: nm = anim_frame('present', tl - 0.25, loop=False) if tl < 0.25 + 5 / 12 else anim_frame('present_hold', tl - 0.25 - 5 / 12)
        chars = [(nm, cx, False, 0)]
    # câmera: acompanha com atraso suave; trava ao parar; leve push vertical
    tgt = X0 + SPEED * min(t, T_STOP) - (W // S) // 2 - 10
    cam = int(tgt)
    img = render_view(world, cam, 0, S, chars, t)
    img = film(img, t, grain=0)
    full = film(render_view(world, cam, 0, S, chars, t), t)
    full.save(f'{TMP}/F{i:03d}.png')
    img.resize((540, 960), Image.NEAREST).save(f'{TMP}/f{i:03d}.png')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', f'{TMP}/F%03d.png', '-c:v', 'libx264', '-crf', '15',
                '-pix_fmt', 'yuv420p', '-tune', 'animation', f'{OUT}/gif-andando-apresentando.mp4'], check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', f'{TMP}/f%03d.png', '-vf',
                'fps=15,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none', '-loop', '0',
                f'{OUT}/gif-andando-apresentando.gif'], check=True)
print('ok')
