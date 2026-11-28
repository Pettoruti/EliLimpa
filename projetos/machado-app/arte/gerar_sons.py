"""Gera os sons do Machadada por síntese (sem gravações de terceiros).

Uso: python3 gerar_sons.py ../assets/sons

Ideia: um choque real não tem "nota". Em vez de poucas senoides limpas (que soam
como sino/campainha), cada som usa centenas de ressonâncias aleatórias e muito
amortecidas, um estalo de ruído no impacto e um corpo grave de pancada.
"""
import os
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100


def t_(d):
    return np.arange(int(SR * d)) / SR


def filt(x, lo=None, hi=None, ordem=4):
    if lo and hi:
        sos = butter(ordem, [lo, hi], btype="band", fs=SR, output="sos")
    elif lo:
        sos = butter(ordem, lo, btype="high", fs=SR, output="sos")
    else:
        sos = butter(ordem, hi, btype="low", fs=SR, output="sos")
    return sosfilt(sos, x)


def modos(rng, tt, n, fmin, fmax, dmin, dmax, inclinacao=0.5):
    """Banco de ressonâncias aleatórias (frequências log-uniformes, decaimentos variados)."""
    f = np.exp(rng.uniform(np.log(fmin), np.log(fmax), n))
    d = rng.uniform(dmin, dmax, n) * (f / fmin) ** 0.25  # agudos morrem mais rápido
    a = rng.uniform(0.2, 1, n) * (fmin / f) ** inclinacao
    fase = rng.uniform(0, 2 * np.pi, n)
    out = np.zeros_like(tt)
    for i in range(0, n, 32):
        s = slice(i, i + 32)
        out += np.sum(
            a[s, None] * np.exp(-d[s, None] * tt) * np.sin(2 * np.pi * f[s, None] * tt + fase[s, None]),
            axis=0,
        )
    return out / np.sqrt(n)


def env(tt, ataque, decai):
    return (1 - np.exp(-tt / ataque)) * np.exp(-tt * decai)


def sala(rng, x, rt=0.35, mix=0.12):
    """Reverb curto de ambiente, para não soar 'seco de computador'."""
    ti = t_(rt)
    ir = rng.standard_normal(len(ti)) * np.exp(-6.9 * ti / rt)
    ir = filt(ir, hi=6000)
    ir /= np.sqrt(np.sum(ir ** 2))
    molhado = fftconvolve(x, ir)[: len(x)]
    return x + mix * molhado * np.max(np.abs(x)) / (np.max(np.abs(molhado)) + 1e-9)


def queda_de_tom(tt, f0, f1, k):
    """Senoide com frequência caindo de f0 para f1 (pancada grave)."""
    f = f1 + (f0 - f1) * np.exp(-tt * k)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def salvar(pasta, nome, x, drive=1.0):
    x = x - np.mean(x)
    x /= np.max(np.abs(x)) + 1e-9
    if drive > 1:
        x = np.tanh(x * drive) / np.tanh(drive)
    n = int(0.02 * SR)
    x[-n:] *= np.linspace(1, 0, n)
    x *= 0.95 / (np.max(np.abs(x)) + 1e-9)
    with wave.open(os.path.join(pasta, nome), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def metal(rng):
    """Machado batendo em metal: estalo brilhante, chiado metálico curto, sem nota."""
    tt = t_(0.9)
    n = rng.standard_normal(len(tt))
    estalo = filt(n, lo=1800) * env(tt, 0.0003, 260) * 2.2
    chiado = filt(n, 3000, 9000) * env(tt, 0.001, 22) * 0.55
    brilho = modos(rng, tt, 320, 1600, 11000, 7, 22, 0.35) * 2.4
    corpo = modos(rng, tt, 40, 350, 1600, 18, 40, 0.2) * 1.4
    golpe = queda_de_tom(tt, 260, 140, 40) * env(tt, 0.0005, 45) * 0.5
    x = estalo + chiado + brilho + corpo + golpe
    return sala(rng, x, 0.3, 0.1)


def madeira(rng):
    """Machado cravando na madeira: 'tchok' grave e abafado + estalo de fibras."""
    tt = t_(0.5)
    n = rng.standard_normal(len(tt))
    f0 = rng.uniform(120, 170)
    baque = queda_de_tom(tt, f0, f0 * 0.5, 30) * env(tt, 0.0008, 28) * 1.6
    surdo = filt(n, hi=450) * env(tt, 0.0005, 45) * 3.0
    tronco = modos(rng, tt, 60, 180, 1500, 45, 95, 0.6) * 1.3
    racha = filt(n, 400, 2500) * env(tt, 0.0004, 80) * 0.9
    # lascas: estalinhos rápidos logo depois do golpe
    lascas = np.zeros_like(tt)
    for _ in range(rng.integers(12, 25)):
        ini = int(SR * rng.uniform(0.004, 0.09))
        dur = int(SR * rng.uniform(0.002, 0.006))
        g = rng.standard_normal(dur) * np.hanning(dur) * np.exp(-ini / SR * 25)
        lascas[ini : ini + dur] += g * rng.uniform(0.3, 1)
    lascas = filt(lascas, 1200, 5000) * 0.8
    lamina = modos(rng, tt, 40, 2500, 8000, 60, 120, 0.3) * 0.35
    x = baque + surdo + tronco + racha + lascas + lamina
    return sala(rng, x, 0.35, 0.14)


def pesado(rng):
    """Machado pesado contra escudo: baque grave forte + clang metálico sujo e chocalhado."""
    tt = t_(1.3)
    n = rng.standard_normal(len(tt))
    baque = queda_de_tom(tt, rng.uniform(95, 120), 45, 14) * env(tt, 0.0008, 11) * 1.8
    surdo = filt(n, hi=300) * env(tt, 0.0005, 22) * 4.0
    crunch = filt(n, 250, 2500) * env(tt, 0.0005, 32) * 1.5
    metalico = modos(rng, tt, 280, 450, 6500, 4, 14, 0.45) * 2.6
    # chocalho: placas/rebites vibrando nos primeiros instantes
    trem = 1 + 0.9 * filt(rng.standard_normal(len(tt)), hi=45) / 0.15 * np.exp(-tt * 9)
    metalico *= np.clip(trem, 0, None)
    estalo = filt(n, lo=1200) * env(tt, 0.0003, 160) * 1.2
    x = baque + surdo + crunch + metalico + estalo
    return sala(rng, x, 0.5, 0.15)


def whoosh(rng, d):
    """Balanço no ar: ruído com centro de frequência que sobe e desce (efeito de passagem)."""
    tt = t_(d)
    n = rng.standard_normal(len(tt))
    fc = 350 + 900 * np.sin(np.pi * tt / d) ** 2
    out = np.zeros_like(tt)
    bloco = 512
    for i in range(0, len(tt), bloco):
        c = fc[i]
        seg = n[max(0, i - 2048) : i + bloco]
        y = filt(seg, c * 0.6, c * 1.6, 2)
        out[i : i + bloco] = y[-len(out[i : i + bloco]) :]
    return out * np.sin(np.pi * tt / d) ** 3


if __name__ == "__main__":
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    for k in range(3):
        salvar(pasta, f"metal_{k + 1}.wav", metal(np.random.default_rng(100 + k)), drive=1.6)
        salvar(pasta, f"madeira_{k + 1}.wav", madeira(np.random.default_rng(200 + k)), drive=1.8)
        salvar(pasta, f"guerra_{k + 1}.wav", pesado(np.random.default_rng(300 + k)), drive=2.2)
    for k, d in enumerate([0.36, 0.3]):
        salvar(pasta, f"whoosh_{k + 1}.wav", whoosh(np.random.default_rng(400 + k), d))
