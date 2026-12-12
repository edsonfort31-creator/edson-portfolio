"""Confere os MP4 finais: formato, áudio, pico, silêncio antes do boom, caixinha limpa nos últimos 2 s, sem telefone no código."""
import subprocess, json, re, glob, os, importlib, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from cine import STICKER
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
VIDS = [('Story-Planos-1-Plus-Premium', 'story1'), ('Story-Planos-2-Week-Weekend', 'story2'),
        ('Story-Planos-3-Ferias', 'story3'), ('Story-Planos-4-Spinning', 'story4')]
def run(c): return subprocess.run(c, capture_output=True)
ok_all = True
for name, mod in VIDS:
    f = f'{OUT}/{name}.mp4'; m = importlib.import_module(mod)
    info = json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f]).stdout)
    v = [s for s in info['streams'] if s['codec_type'] == 'video'][0]; a = [s for s in info['streams'] if s['codec_type'] == 'audio']
    dur = float(info['format']['duration'])
    raw = run(['ffmpeg', '-v', 'error', '-i', f, '-f', 's16le', '-ac', '1', '-ar', '44100', '-']).stdout
    pcm = np.frombuffer(raw, np.int16).astype(float) / 32768
    peak = 20 * np.log10(np.abs(pcm).max())
    sil = pcm[int((m.T_SIL + 0.01) * 44100):int((m.T_BOOM - 0.01) * 44100)]
    sil_db = 20 * np.log10(np.abs(sil).max() + 1e-9)
    # caixinha: interior uniforme e contorno creme em vários quadros dos últimos 2 s
    x0, y0, x1, y1 = STICKER; box_ok = True; inner_means = []
    for ts in np.linspace(dur - 2.0, dur - 0.35, 6):
        fr = run(['ffmpeg', '-v', 'error', '-ss', f'{ts:.2f}', '-i', f, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']).stdout
        img = np.frombuffer(fr, np.uint8).reshape(1920, 1080, 3).astype(int)
        inner = img[y0 + 12:y1 - 12, x0 + 20:x1 - 20]
        edge = img[y0 + 1:y0 + 3, x0 + 60:x1 - 60].mean()
        inner_means.append(inner.mean())
        if inner.std() > 6 or inner.mean() > 30 or edge < 150: box_ok = False
    res = dict(res=f"{v['width']}x{v['height']}", fps=v['r_frame_rate'], codec=v['codec_name'], pix=v['pix_fmt'],
               dur=round(dur, 2), audio=bool(a) and a[0]['codec_name'], peak_db=round(peak, 1), silencio_db=round(sil_db, 1),
               caixinha_limpa=box_ok, tamanho_mb=round(os.path.getsize(f) / 1e6, 1))
    good = res['res'] == '1080x1920' and res['fps'] == '30/1' and res['audio'] == 'aac' and peak < -3 and sil_db < -50 and box_ok
    ok_all &= good
    print(name, res, 'OK' if good else 'FALHOU')
# nenhum telefone nos textos que geram os vídeos
src = ''.join(open(p).read() for p in glob.glob(os.path.join(os.path.dirname(__file__), 'story*.py')) + [os.path.join(os.path.dirname(__file__), 'shots.py'), os.path.join(os.path.dirname(__file__), 'cine.py')])
phones = re.findall(r'\(?\d{2}\)?\s?9?\d{4}-\d{4}|whatsapp', src, re.I)
print('telefone/WhatsApp no código dos stories:', phones or 'nenhum')
print('TUDO OK' if ok_all and not phones else 'VERIFICAR')
