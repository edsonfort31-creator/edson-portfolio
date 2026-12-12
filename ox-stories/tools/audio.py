"""Áudio chiptune 16 bits sintetizado por código: trilha em loop + efeitos. Nada é baixado."""
import numpy as np, wave

SR = 44100

def note_hz(n):                      # n = semitons a partir de A4
    return 440.0 * 2 ** (n / 12)
NOTES = {'C': -9, 'C#': -8, 'D': -7, 'D#': -6, 'E': -5, 'F': -4, 'F#': -3, 'G': -2, 'G#': -1, 'A': 0, 'A#': 1, 'B': 2}
def hz(name):                        # 'A4', 'C#5'
    return note_hz(NOTES[name[:-1]] + 12 * (int(name[-1]) - 4))

def env(n, a=0.005, d=0.08, s=0.6, r=0.05):
    t = np.arange(n) / SR; dur = n / SR
    e = np.where(t < a, t / a, np.where(t < a + d, 1 - (1 - s) * (t - a) / d, s))
    rel = np.clip((dur - t) / r, 0, 1)
    return e * rel

def pulse(f, n, duty=0.25):
    ph = (np.arange(n) * f / SR) % 1.0
    return np.where(ph < duty, 1.0, -1.0)

def tri(f, n):
    ph = (np.arange(n) * f / SR) % 1.0
    return 4 * np.abs(ph - 0.5) - 1

def noise(n, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, n)

def place(buf, sig, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig)); buf[i:j] += sig[:j - i] * gain

# ------------------------------------------------------------------ trilha
def music(dur, bpm=132, key_shift=0, seed=1, parts=('bass', 'arp', 'lead', 'drums')):
    """Loop de 4 compassos (Am - F - C - G) estilo arcade de luta."""
    n = int(dur * SR); buf = np.zeros(n)
    st = 60 / bpm / 4                     # semicolcheia
    prog = [('A2', [0, 3, 7]), ('F2', [0, 4, 7]), ('C3', [0, 4, 7]), ('G2', [0, 4, 7])]
    lead = ['A4', 'C5', 'E5', 'A5', 'G5', 'E5', 'C5', 'E5', 'F5', 'E5', 'C5', 'A4', 'B4', 'C5', 'D5', 'E5',
            'A4', 'C5', 'E5', 'G5', 'A5', 'G5', 'E5', 'G5', 'D5', 'E5', 'D5', 'B4', 'G4', 'B4', 'D5', 'G5']
    rhythm = [1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1]   # padrão do lead (16 passos)
    step = 0; t = 0.0
    while t < dur:
        bar = (step // 16) % 4; s16 = step % 16
        root, chord = prog[bar]; rf = hz(root) * 2 ** (key_shift / 12)
        # baixo pulsado (oitavas)
        if 'bass' in parts and s16 % 2 == 0:
            f = rf * (2 if s16 % 4 == 2 else 1); m = int(st * 0.9 * SR)
            place(buf, pulse(f, m, 0.5) * env(m, d=0.05, s=0.5, r=0.02), t, 0.20)
        # arpejo rápido (canal 2)
        f = rf * 4 * 2 ** (chord[s16 % 3] / 12); m = int(st * 0.7 * SR)
        if 'arp' in parts: place(buf, pulse(f, m, 0.125) * env(m, d=0.03, s=0.3, r=0.02), t, 0.055)
        # melodia (canal 1)
        if 'lead' in parts and rhythm[s16]:
            li = (bar % 2) * 16 + s16; f = hz(lead[li]) * 2 ** (key_shift / 12); m = int(st * 1.6 * SR)
            v = pulse(f, m, 0.25) + 0.3 * pulse(f * 1.003, m, 0.25)
            place(buf, v * env(m, d=0.1, s=0.5, r=0.04), t, 0.085)
        # bateria
        if 'drums' in parts and s16 in (0, 8, 10):
            m = int(0.16 * SR); tt = np.arange(m) / SR
            k = np.sin(2 * np.pi * np.cumsum(150 * np.exp(-tt * 28) + 45) / SR) * np.exp(-tt * 18)
            place(buf, k, t, 0.42)
        if 'drums' in parts and s16 in (4, 12):
            m = int(0.14 * SR); tt = np.arange(m) / SR
            sn = noise(m, step) * np.exp(-tt * 26) + 0.4 * tri(190, m) * np.exp(-tt * 30)
            place(buf, sn, t, 0.22)
        if 'drums' in parts and s16 % 2 == 1:
            m = int(0.035 * SR); hh = np.diff(noise(m + 1, step + 99)) * np.exp(-np.arange(m) / SR * 120)
            place(buf, hh, t, 0.07)
        step += 1; t += st
    return buf

# ------------------------------------------------------------------ efeitos
def sfx_coin():
    a = int(0.07 * SR); b = int(0.32 * SR)
    s1 = pulse(hz('B5'), a, 0.5) * 0.8
    s2 = pulse(hz('E6'), b, 0.5) * env(b, d=0.25, s=0.0, r=0.05) * 0.8
    return np.concatenate([s1, s2])

def sfx_powerup():
    out = []
    for i, nm in enumerate(['C5', 'E5', 'G5', 'C6', 'E6', 'G6', 'C7']):
        m = int(0.055 * SR); out.append(pulse(hz(nm), m, 0.25) * env(m, a=0.002, d=0.03, s=0.7, r=0.01) * (0.6 + 0.05 * i))
    m = int(0.25 * SR); out.append(pulse(hz('C7'), m, 0.25) * env(m, d=0.2, s=0.0, r=0.05) * 0.8)
    return np.concatenate(out)

def sfx_plate():
    """Impacto de anilha: baque grave + clangor metálico inarmônico."""
    m = int(0.9 * SR); t = np.arange(m) / SR
    thud = np.sin(2 * np.pi * np.cumsum(110 * np.exp(-t * 12) + 48) / SR) * np.exp(-t * 9)
    clang = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * dmp) * g
                for f, dmp, g in ((523, 6, 0.35), (1187, 8, 0.25), (1876, 10, 0.18), (2950, 14, 0.12)))
    crack = noise(m, 5) * np.exp(-t * 40) * 0.6
    return np.tanh(1.6 * (thud + clang + crack)) * 0.9

def sfx_swoosh(dur=0.32, up=True):
    m = int(dur * SR); n = noise(m, 3); t = np.linspace(0, 1, m)
    # filtro passa-banda varrendo (média móvel com janela variável)
    out = np.zeros(m); acc = 0.0
    for i in range(m):
        k = 0.02 + 0.35 * (t[i] if up else 1 - t[i])
        acc += k * (n[i] - acc); out[i] = acc
    out = out - np.convolve(out, np.ones(30) / 30, 'same')
    return out * np.sin(np.pi * t) ** 1.5 * 3.2

def sfx_ding():
    m = int(0.9 * SR); t = np.arange(m) / SR; f = 1568
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6) +
            0.2 * pulse(f, m, 0.5)) * np.exp(-t * 4.5) * 0.7

def sfx_blip(f=880):
    m = int(0.03 * SR); return pulse(f, m, 0.5) * env(m, a=0.001, d=0.02, s=0.2, r=0.005) * 0.5

def sfx_select():
    m = int(0.06 * SR)
    return np.concatenate([pulse(hz('E6'), m, 0.5), pulse(hz('A6'), m, 0.5)]) * 0.5

def sfx_hit():
    m = int(0.25 * SR); t = np.arange(m) / SR
    return np.tanh(3 * (noise(m, 11) * np.exp(-t * 22) + np.sin(2 * np.pi * np.cumsum(220 * np.exp(-t * 20) + 60) / SR) * np.exp(-t * 14))) * 0.8

def sfx_fanfare():
    out = []
    for nm, d in (('G5', 0.12), ('G5', 0.12), ('G5', 0.12), ('D#5', 0.36), ('F5', 0.36), ('G5', 0.5)):
        m = int(d * SR); out.append((pulse(hz(nm), m, 0.25) + 0.5 * pulse(hz(nm) / 2, m, 0.5)) * env(m, d=0.05, s=0.7, r=0.03) * 0.5)
    return np.concatenate(out)

SFX = {'coin': sfx_coin, 'powerup': sfx_powerup, 'plate': sfx_plate, 'swoosh': sfx_swoosh, 'ding': sfx_ding,
       'blip': sfx_blip, 'select': sfx_select, 'hit': sfx_hit, 'fanfare': sfx_fanfare}

def mix(dur, events, out_wav, bpm=132, key_shift=0, music_gain=0.55):
    """events = [(t, 'nome', ganho)]. Pico normalizado em -3 dBFS, fade in/out de 0,3 s."""
    n = int(dur * SR)
    m = music(dur, bpm, key_shift) * music_gain
    fx = np.zeros(n); cache = {}
    for t, name, g in events:
        if name not in cache: cache[name] = SFX[name]()
        place(fx, cache[name], t, g)
    mixd = m + fx
    # leve compressão suave para o mix não estourar
    mixd = np.tanh(mixd * 1.1) / np.tanh(1.1)
    f = int(0.3 * SR); ramp = np.linspace(0, 1, f)
    mixd[:f] *= ramp; mixd[-f:] *= ramp[::-1]
    peak = np.abs(mixd).max(); mixd *= (10 ** (-5 / 20)) / peak   # margem: o AAC sobe ~1,5 dB; resultado final <= -3 dB
    st = np.stack([mixd, mixd], 1)
    pcm = (st * 32767).astype(np.int16)
    with wave.open(out_wav, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return out_wav


# ------------------------------------------------------------------ camadas de cinema
def sfx_tick():
    """Tique de relógio: clique curto e seco."""
    m = int(0.03 * SR); t = np.arange(m) / SR
    return (np.sin(2 * np.pi * 3100 * t) * 0.6 + np.diff(noise(m + 1, 21)) * 0.8) * np.exp(-t * 260)

def sfx_tock():
    m = int(0.03 * SR); t = np.arange(m) / SR
    return (np.sin(2 * np.pi * 2300 * t) * 0.6 + np.diff(noise(m + 1, 22)) * 0.6) * np.exp(-t * 240)

def sfx_sub():
    """Pulso grave nos cortes importantes."""
    m = int(0.45 * SR); t = np.arange(m) / SR
    return np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t * 9) + 42) / SR) * np.exp(-t * 7) * (1 - np.exp(-t * 400))

def sfx_boom():
    """Golpe de sub-baixo: queda de 90 a 28 Hz + estalo + cauda longa."""
    m = int(2.6 * SR); t = np.arange(m) / SR
    sub = np.sin(2 * np.pi * np.cumsum(62 * np.exp(-t * 3.2) + 28) / SR) * np.exp(-t * 1.5)
    crack = noise(m, 40) * np.exp(-t * 30) * 0.7
    body = np.convolve(noise(m, 41), np.ones(60) / 60, 'same') * np.exp(-t * 2.2) * 2.0
    return np.tanh(1.8 * (sub * 1.1 + crack + body)) * (1 - np.exp(-t * 600))

def riser(dur, seed=0):
    """Tom de Shepard: parece subir sem parar. Volume cresce até o fim."""
    m = int(dur * SR); t = np.arange(m) / SR; out = np.zeros(m)
    n_oct, base, rate = 7, 40.0, 0.55                     # sobe 0,55 oitava por segundo
    for k in range(n_oct):
        pos = (k + rate * t) % n_oct                          # posição em oitavas (volta ao grave)
        f = base * 2 ** pos
        amp = np.exp(-0.5 * ((pos - n_oct / 2) / 1.2) ** 2)
        out += np.sin(2 * np.pi * np.cumsum(f) / SR) * amp
    trem = 1 + 0.25 * np.sin(2 * np.pi * (4 + 6 * t / dur) * t)   # pulsação acelerando
    return out / n_oct * 2.2 * (t / dur) ** 1.6 * trem

def sfx_whip():
    return sfx_swoosh(0.22, up=True) * 1.2

def sfx_crash():
    """Crash zoom: swoosh curto subindo + impacto."""
    return np.concatenate([sfx_swoosh(0.14, up=True), np.zeros(1)]) * 1.2

SFX.update({'tick': sfx_tick, 'tock': sfx_tock, 'sub': sfx_sub, 'boom': sfx_boom, 'whip': sfx_whip, 'crash': sfx_crash})

def mix_cine(dur, events, out_wav, sections, silence=None, risers=(), bpm=128):
    """sections = [(t0, t1, parts, ganho)] trechos da trilha (cada um começa no tempo forte);
    risers = [(t0, t1, ganho)]; silence = (t0, t1) zera tudo (silêncio total antes do impacto)."""
    n = int(dur * SR); buf = np.zeros(n)
    for (t0, t1, parts, g) in sections:
        seg = music(t1 - t0 + 0.01, bpm, parts=parts) * g
        f = int(0.04 * SR); seg[-f:] *= np.linspace(1, 0, f)
        place(buf, seg, t0)
    for (t0, t1, g) in risers: place(buf, riser(t1 - t0), t0, g)
    cache = {}
    for t, name, g in events:
        if name not in cache: cache[name] = SFX[name]()
        place(buf, cache[name], t, g)
    buf = np.tanh(buf * 1.1) / np.tanh(1.1)
    if silence:
        a, b = int(silence[0] * SR), int(silence[1] * SR); r = int(0.012 * SR)
        buf[a - r:a] *= np.linspace(1, 0, r); buf[a:b] = 0
    f = int(0.3 * SR); ramp = np.linspace(0, 1, f); buf[:f] *= ramp; buf[-f:] *= ramp[::-1]
    buf *= (10 ** (-6.5 / 20)) / np.abs(buf).max()        # margem para o AAC: pico final <= -3 dB
    pcm = (np.stack([buf, buf], 1) * 32767).astype(np.int16)
    with wave.open(out_wav, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return out_wav
