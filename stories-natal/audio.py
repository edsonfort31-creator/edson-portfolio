"""Chiptune 8/16 bits sintetizado por código (numpy). Sem samples, sem downloads."""
import numpy as np
import wave

SR = 44100


def _t(d):
    return np.arange(int(d * SR)) / SR


def square(f, d, duty=0.5):
    t = _t(d)
    ph = (t * f) % 1.0
    return np.where(ph < duty, 1.0, -1.0)


def tri(f, d):
    t = _t(d)
    ph = (t * f) % 1.0
    w = 4 * np.abs(ph - 0.5) - 1
    return np.round(w * 8) / 8  # 4-bit stepped triangle (NES-like)


def noise(d, seed=0, period=1):
    rng = np.random.default_rng(seed)
    n = rng.uniform(-1, 1, int(d * SR) // period + 1)
    return np.repeat(n, period)[: int(d * SR)]


def env(n, a=0.002, dcy=0.1, s=0.6, r=0.05, total=None):
    total = n / SR if total is None else total
    t = np.arange(n) / SR
    e = np.ones(n) * s
    e = np.where(t < a, t / max(a, 1e-6), e)
    m = (t >= a) & (t < a + dcy)
    e[m] = 1 - (1 - s) * (t[m] - a) / dcy
    rr = t > total - r
    e[rr] *= np.clip((total - t[rr]) / r, 0, 1)
    return e


def expdec(n, k):
    return np.exp(-np.arange(n) / SR * k)


def lowpass(x, a):
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)


def highpass(x, a):
    return x - lowpass(x, a)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


# ---------------- SFX ----------------
def sfx_coin():
    a = square(midi(83), 0.07, 0.5) * 0.5
    b = square(midi(88), 0.35, 0.5) * 0.5 * expdec(int(0.35 * SR), 9)
    return np.concatenate([a, b])


def sfx_powerup(d=0.55):
    out = []
    notes = [60, 64, 67, 72, 64, 67, 72, 76, 67, 72, 76, 79, 84]
    step = d / len(notes)
    for i, n in enumerate(notes):
        out.append(square(midi(n), step, 0.25) * 0.45 * (0.6 + 0.4 * i / len(notes)))
    x = np.concatenate(out)
    return x * env(len(x), 0.005, 0.05, 0.9, 0.08)


def sfx_impact(big=1.0):
    d = 0.55
    t = _t(d)
    f = 120 * np.exp(-t * 18) + 38
    k = np.sin(2 * np.pi * np.cumsum(f) / SR) * expdec(len(t), 6) * 1.0
    nz = lowpass(noise(d, 3, 2), 0.25) * expdec(len(t), 14) * 1.2
    x = (k + nz) * big
    return np.tanh(x * 1.6) * 0.9


def sfx_swoosh(d=0.28, up=True):
    t = _t(d)
    n = noise(d, 5)
    cut = np.linspace(0.05, 0.5, len(t)) if up else np.linspace(0.5, 0.05, len(t))
    y = np.zeros_like(n); s = 0.0
    for i in range(len(n)):
        s += cut[i] * (n[i] - s); y[i] = s
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
    return y * e * 1.4


def sfx_ding():
    a = tri(midi(91), 0.6) * expdec(int(0.6 * SR), 6) * 0.6
    b = square(midi(96), 0.6, 0.125) * expdec(int(0.6 * SR), 10) * 0.18
    return a + b


def sfx_explosion(d=0.9):
    t = _t(d)
    n = noise(d, 9, 3)
    y = lowpass(n, 0.18) * expdec(len(t), 4.5) * 2.2
    k = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t * 6) + 30) / SR) * expdec(len(t), 5)
    return np.tanh((y + k) * 1.5) * 0.85


def sfx_blip(n=72):
    x = square(midi(n), 0.045, 0.25) * 0.25
    return x * env(len(x), 0.001, 0.01, 0.8, 0.01)


def sfx_tick():
    x = square(midi(96), 0.025, 0.5) * 0.18
    return x * expdec(len(x), 60)


def sfx_fanfare():
    seq = [(72, .09), (72, .09), (72, .09), (79, .45)]
    out = []
    for n, d in seq:
        x = square(midi(n), d, 0.25) * 0.4 + square(midi(n - 12), d, 0.5) * 0.15
        out.append(x * env(len(x), 0.003, 0.03, 0.8, 0.03))
    return np.concatenate(out)


def sfx_round():
    # "gongo" arcade: dois quadrados desafinados + decaimento
    d = 0.8
    x = (square(midi(57), d, 0.5) + square(midi(57) * 1.012, d, 0.5) + square(midi(64), d, 0.25) * 0.6)
    return lowpass(x, 0.35) * expdec(int(d * SR), 3.5) * 0.35


def sfx_zap(d=0.35):
    t = _t(d)
    f = 1800 * np.exp(-t * 9) + 200
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25
    x += noise(d, 11, 4) * 0.25
    return x * expdec(len(t), 7)


def sfx_transform():
    out = []
    for i, n in enumerate([48, 55, 52, 59, 55, 62, 60, 67]):
        x = square(midi(n), 0.06, 0.5) * 0.3 + noise(0.06, i, 8) * 0.12
        out.append(x * env(len(x), 0.001, 0.02, 0.6, 0.01))
    return np.concatenate(out)


def sfx_chime():
    out = np.zeros(int(1.0 * SR))
    for i, n in enumerate([84, 88, 91, 96, 91, 96]):
        x = tri(midi(n), 0.5) * expdec(int(0.5 * SR), 7) * 0.35
        s = int(i * 0.07 * SR)
        out[s:s + len(x)] += x[: len(out) - s]
    return out


SFX = {
    'coin': sfx_coin, 'powerup': sfx_powerup, 'impact': sfx_impact, 'swoosh': sfx_swoosh,
    'ding': sfx_ding, 'explosion': sfx_explosion, 'blip': sfx_blip, 'tick': sfx_tick,
    'fanfare': sfx_fanfare, 'round': sfx_round, 'zap': sfx_zap, 'transform': sfx_transform,
    'chime': sfx_chime,
}


# ---------------- MÚSICA ----------------
def music(dur, mood='fight'):
    CH = {
        'fight': (132, [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]], 57,
                  [12, None, 7, None, 10, None, 12, 15, None, 14, 12, None, 10, None, 7, None]),
        'boss': (140, [[50, 53, 57], [48, 52, 55], [46, 50, 53], [45, 49, 52]], 50,
                 [12, None, 12, 13, None, 12, 10, None, 8, None, 7, None, 8, 10, None, 7]),
        'summer': (128, [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]], 60,
                   [12, None, 7, None, 9, None, 12, 16, None, 14, 12, None, 9, None, 7, None]),
    }
    bpm, chords, root, hook = CH[mood]
    step = 60 / bpm / 4  # semicolcheia
    n = int(dur * SR) + SR
    out = np.zeros(n)

    def add(x, t, g):
        s = int(t * SR)
        if s >= n:
            return
        e = min(n, s + len(x))
        out[s:e] += x[: e - s] * g

    def chord(_root, idx):
        return chords[idx]

    total_steps = int(dur / step) + 2
    for s in range(total_steps):
        t = s * step
        bar = (s // 16) % 4
        st = s % 16
        ch = chord(root, bar)
        # bass (triangle) — oitavado
        if st % 2 == 0:
            bn = ch[0] - 12 + (12 if st % 4 == 2 else 0)
            x = tri(midi(bn), step * 1.9)
            add(x * env(len(x), 0.002, 0.03, 0.8, 0.02), t, 0.55)
        # arpejo (square 12.5%)
        an = ch[st % 3] + 12 + (12 if (st // 3) % 2 else 0)
        x = square(midi(an), step * 0.9, 0.125)
        add(x * env(len(x), 0.001, 0.03, 0.5, 0.02), t, 0.10)
        # hook melódico (square 25%) nos compassos 2 e 4 em loop
        hn = hook[st]
        if hn is not None and bar in (0, 2):
            x = square(midi(root + hn + (0 if bar == 0 else -2)), step * 1.8, 0.25)
            add(x * env(len(x), 0.002, 0.05, 0.6, 0.04), t, 0.13)
        # bateria
        if st in (0, 6, 8) or (mood == 'boss' and st in (3, 11)):
            tt = _t(0.18)
            k = np.sin(2 * np.pi * np.cumsum(150 * np.exp(-tt * 30) + 45) / SR) * expdec(len(tt), 18)
            add(k, t, 0.7)
        if st in (4, 12):
            x = noise(0.16, s, 2) * expdec(int(0.16 * SR), 22) + square(190, 0.16) * expdec(int(0.16 * SR), 30) * 0.4
            add(x, t, 0.32)
        if st % 2 == 1 or mood == 'boss':
            x = highpass(noise(0.04, s + 99), 0.6) * expdec(int(0.04 * SR), 80)
            add(x, t, 0.16)
    return out[: int(dur * SR)]


def build_audio(path, dur, events, mood='fight'):
    m = music(dur, mood)
    fx = np.zeros_like(m)
    duck = np.ones_like(m)
    for (t, name, kw) in events:
        x = SFX[name](**kw) if kw else SFX[name]()
        s = int(t * SR)
        if s >= len(fx):
            continue
        e = min(len(fx), s + len(x))
        fx[s:e] += x[: e - s]
        if name in ('impact', 'explosion', 'fanfare', 'powerup'):
            d = int(0.35 * SR)
            ee = min(len(duck), s + d)
            duck[s:ee] = np.minimum(duck[s:ee], np.linspace(0.45, 1.0, ee - s))
    mix = m * 0.55 * duck + fx * 0.9
    # fade in/out 0.3 s
    f = int(0.3 * SR)
    mix[:f] *= np.linspace(0, 1, f)
    mix[-f:] *= np.linspace(1, 0, f)
    peak = np.max(np.abs(mix))
    mix = mix / peak * (10 ** (-3 / 20))
    st = np.stack([mix, mix], 1)
    pcm = (st * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
