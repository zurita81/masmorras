"""Gera os efeitos sonoros do jogo por síntese (sem direitos autorais).

Versão "suave": ondas senoidais/FM com envelopes, ruído filtrado em bandas, pequena reverberação
e normalização por som. Sem ondas quadradas agressivas -> não satura no celular.
Saída: assets/sons/<nome>.ogg (44,1 kHz mono)

Uso:  python tools/gerar_sons.py        (precisa de numpy, scipy e ffmpeg)
"""
import os
import subprocess
import tempfile
import wave

import numpy as np
from scipy import signal

# --- funções usadas pelo gerador de música (continuam a 22,05 kHz) ---
TAXA = 22050


def quadrada(freq, duty=0.5):
    fase = np.cumsum(freq / TAXA)
    return np.where((fase % 1.0) < duty, 1.0, -1.0)


def triangular(freq):
    fase = np.cumsum(freq / TAXA)
    return 2 * np.abs(2 * (fase % 1.0) - 1) - 1


def passa_baixa(x, k):
    return signal.lfilter([k], [1, -(1 - k)], x)


# --- motor de síntese dos efeitos ---
SR = 44100
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "assets", "sons")
rng = np.random.default_rng(7)


def T(d):
    return np.arange(int(SR * d)) / SR


def seno(f, d=None, fase0=0.0):
    f = np.full(int(SR * d), float(f)) if np.isscalar(f) else np.asarray(f, dtype=float)
    return np.sin(2 * np.pi * np.cumsum(f / SR) + fase0)


def sweep(f0, f1, d, curva=1.0):
    k = (T(d) / d) ** curva
    return f0 + (f1 - f0) * k


def fm(f, d, razao=2.0, indice=3.0, queda=6.0):
    """Modulação de frequência: timbre de sino/cristal com brilho que decai."""
    t = T(d)
    f = np.full(len(t), float(f)) if np.isscalar(f) else np.asarray(f, dtype=float)
    ind = indice * np.exp(-queda * t)
    mod = np.sin(2 * np.pi * np.cumsum(f * razao / SR)) * ind
    return np.sin(2 * np.pi * np.cumsum(f / SR) + mod)


def serra(f, d):
    f = np.full(int(SR * d), float(f)) if np.isscalar(f) else np.asarray(f, dtype=float)
    return 2 * ((np.cumsum(f / SR)) % 1.0) - 1


def ruido(d):
    return rng.standard_normal(int(SR * d))


def banda(x, lo, hi, ordem=2):
    hi = min(hi, SR / 2 - 100)
    sos = signal.butter(ordem, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def grave(x, corte, ordem=2):
    return signal.sosfilt(signal.butter(ordem, corte, btype="low", fs=SR, output="sos"), x)


def agudo(x, corte, ordem=2):
    return signal.sosfilt(signal.butter(ordem, corte, btype="high", fs=SR, output="sos"), x)


def env(d, ataque=0.005, queda=6.0):
    t = T(d)
    return np.minimum(1.0, t / max(ataque, 1e-4)) * np.exp(-queda * t / d)


def sino_env(d, ataque=0.003, queda=5.0):
    t = T(d)
    return np.minimum(1.0, t / ataque) * np.exp(-queda * t)


def sopro(d, pico=0.5):
    """Envelope em arco (sobe e desce), bom para 'whooshes'."""
    k = np.linspace(0, 1, int(SR * d))
    return np.sin(np.pi * np.clip(k / (2 * pico), 0, 0.5 * 2) * 0.5 * 2 / 1) ** 2 if False else np.sin(np.pi * k ** (np.log(0.5) / np.log(pico))) ** 2


def mistura(*partes):
    n = max(len(p) for p in partes)
    s = np.zeros(n)
    for p in partes:
        s[: len(p)] += p
    return s


def atraso(x, seg, ganho=1.0):
    return np.concatenate([np.zeros(int(SR * seg)), x * ganho])


def eco(x, tempo=0.11, vezes=3, queda=0.35):
    out = np.concatenate([x, np.zeros(int(SR * tempo * vezes) + 1)])
    for i in range(1, vezes + 1):
        out[int(SR * tempo * i): int(SR * tempo * i) + len(x)] += x * queda ** i
    return out


def reverb(x, cauda=0.35, molhado=0.22):
    """Reverberação curta: ruído filtrado com queda exponencial (convolução)."""
    n = int(SR * cauda)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (SR * cauda / 5))
    ir = grave(ir, 5000)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    molh = signal.fftconvolve(x, ir)[: len(x) + n]
    seco = np.concatenate([x, np.zeros(len(molh) - len(x))])
    return seco * (1 - molhado) + molh * molhado * 2.2


def formante(x, f1, f2, q=6.0):
    """Dá cor de vogal a uma voz (dois ressonadores)."""
    out = 0
    for f, g in ((f1, 1.0), (f2, 0.6)):
        b, a = signal.iirpeak(f, q, fs=SR)
        out = out + signal.lfilter(b, a, x) * g
    return out


def voz(f0, f1, d, vogal=(600, 1100), vib=0.02, fundo=0.15):
    t = T(d)
    f = sweep(f0, f1, d) * (1 + vib * np.sin(2 * np.pi * 7 * t))
    return formante(serra(f, d), *vogal) * 0.25 + grave(ruido(d), 1800) * fundo * 0.3


# ---------------- sons ----------------
def passo():
    d = 0.09
    return grave(ruido(d), 500) * env(d, 0.004, 11) * 1.4 + seno(sweep(110, 60, d), d) * env(d, 0.003, 12) * 0.5


def espada():  # golpe de inimigo
    d = 0.22
    w = banda(ruido(d), 700, 3200) * sopro(d, 0.45)
    return w * 0.9 + fm(sweep(520, 220, d), d, 1.5, 1.2, 12) * env(d, 0.01, 9) * 0.2


def acerto():
    d = 0.16
    batida = seno(sweep(170, 55, d), d) * env(d, 0.002, 14)
    estalo = banda(ruido(d), 1200, 5000) * env(d, 0.001, 55)
    return batida * 0.9 + estalo * 0.35


def dano():
    d = 0.34
    return voz(330, 130, d, (700, 1200)) * env(d, 0.01, 4) * 1.3 + seno(sweep(120, 60, d), d) * env(d, 0.004, 9) * 0.4


def moeda():
    a = fm(1318, 0.30, 2.0, 1.6, 9) * sino_env(0.30, 0.002, 9) * 0.55
    b = fm(1760, 0.45, 2.0, 1.2, 8) * sino_env(0.45, 0.002, 6.5) * 0.5
    return reverb(mistura(a, atraso(b, 0.07)), 0.25, 0.18)


def flecha():  # flecha inimiga
    d = 0.26
    return agudo(ruido(d), 1400) * sopro(d, 0.35) * 0.35 + fm(sweep(1500, 600, d), d, 1.0, 0.8, 8) * env(d, 0.005, 9) * 0.25


def magia():  # magia inimiga
    d = 0.45
    return reverb(fm(sweep(280, 900, d, 1.4), d, 2.0, 2.2, 3.0) * sopro(d, 0.6) * 0.6
                  + banda(ruido(d), 1500, 4500) * sopro(d, 0.6) * 0.15, 0.3, 0.2)


def uivo():
    d = 1.1
    t = T(d)
    k = np.linspace(0, 1, len(t))
    f = np.interp(k, [0, 0.22, 0.7, 1], [300, 560, 540, 270]) * (1 + 0.018 * np.sin(2 * np.pi * 5.5 * t))
    onda = seno(f, d) * 0.7 + seno(f * 2, d) * 0.25 + seno(f * 3, d) * 0.1
    return reverb(onda * np.sin(np.pi * k) ** 0.8, 0.5, 0.25)


def sala_fecha():
    d = 0.7
    k = np.linspace(0, 1, int(SR * d))
    pedra = grave(ruido(d), 380) * np.sin(np.pi * k) ** 1.5 * 1.2
    baque = seno(sweep(95, 38, d, 0.5), d) * env(d, 0.003, 6) * 0.9
    return reverb(pedra * 0.7 + baque, 0.3, 0.15)


def sala_abre():
    d = 0.9
    k = np.linspace(0, 1, int(SR * 0.55))
    pedra = grave(ruido(0.55), 450) * np.sin(np.pi * k) * 1.0
    sino1 = fm(659, 0.5, 2, 1.5, 7) * sino_env(0.5, 0.004, 6) * 0.5
    sino2 = fm(988, 0.6, 2, 1.2, 6) * sino_env(0.6, 0.004, 5) * 0.5
    return reverb(mistura(pedra * 0.7, atraso(sino1, 0.35), atraso(sino2, 0.48)), 0.4, 0.2)


def clique():
    d = 0.06
    return fm(900, d, 2, 1.0, 30) * env(d, 0.001, 18) * 0.5 + banda(ruido(d), 2000, 6000) * env(d, 0.001, 60) * 0.1


def _arpejo(notas, passo_s=0.11, dur=0.7, timbre="sino", queda=5.0):
    partes = []
    for i, f in enumerate(notas):
        if not f:
            continue
        s = (fm(f, dur, 2, 1.4, 6) if timbre == "sino" else seno(f, dur) + 0.3 * seno(f * 2, dur)) * sino_env(dur, 0.004, queda)
        partes.append(atraso(s, i * passo_s))
    return mistura(*partes)


def vitoria():
    return reverb(_arpejo([523, 659, 784, 1047, 0, 784, 1047, 1319], 0.13, 0.9, "sino", 3.5) * 0.6, 0.6, 0.25)


def derrota():
    partes = [atraso((seno(f, 0.9) + 0.3 * seno(f * 2, 0.9)) * sino_env(0.9, 0.02, 2.5) * 0.6, i * 0.3)
              for i, f in enumerate([392, 370, 330, 262])]
    return reverb(mistura(*partes), 0.7, 0.3)


def chefe():
    d = 1.3
    t = T(d)
    k = np.linspace(0, 1, len(t))
    f = sweep(80, 42, d, 0.8) * (1 + 0.05 * np.sin(2 * np.pi * 18 * t))
    rugido = grave(serra(f, d), 700) * 0.7 + grave(ruido(d), 500) * 0.5
    return reverb(rugido * np.sin(np.pi * k) ** 0.6 + seno(sweep(60, 30, d), d) * env(d, 0.02, 3) * 0.6, 0.6, 0.2)


# --- por personagem ---
def dano_cavaleiro():
    d = 0.26
    return voz(170, 100, d, (500, 900)) * env(d, 0.008, 4.5) * 1.3 + grave(ruido(d), 600) * env(d, 0.002, 18) * 0.3


def dano_mago():
    d = 0.24
    return voz(440, 280, d, (800, 1500), 0.03) * env(d, 0.008, 4.5) * 1.2


def dano_druida():
    d = 0.26
    return voz(290, 180, d, (650, 1050), 0.025) * env(d, 0.008, 4.5) * 1.25


def dano_arqueiro():
    d = 0.22
    return voz(350, 210, d, (700, 1300)) * env(d, 0.008, 5) * 1.25


def dano_metamorfo():
    d = 0.28
    return voz(260, 130, d, (600, 1000), 0.04) * env(d, 0.008, 4) * 1.2 + grave(ruido(d), 900) * env(d, 0.003, 12) * 0.25


def dano_lobo():
    d = 0.26
    return voz(720, 300, d, (900, 1700), 0.03) * env(d, 0.006, 4.5) * 1.2


def atq_cavaleiro():
    d = 0.26
    w = banda(ruido(d), 600, 3500) * sopro(d, 0.4)
    anel = fm(1850, d, 2.7, 1.0, 14) * env(d, 0.002, 12) * 0.12
    return w * 0.8 + anel


def atq_mago():
    d = 0.3
    return reverb(fm(sweep(520, 1500, d, 0.8), d, 2, 2.4, 7) * env(d, 0.003, 5.5) * 0.7
                  + fm(sweep(260, 750, d, 0.8), d, 1, 0.6, 7) * env(d, 0.003, 5) * 0.4, 0.25, 0.2)


def atq_druida():
    d = 0.24
    folha = banda(ruido(d), 2000, 5500) * sopro(d, 0.4) * 0.45
    toque = seno(sweep(480, 330, d), d) * env(d, 0.004, 12) * 0.5 + seno(sweep(960, 660, d), d) * env(d, 0.004, 16) * 0.2
    return folha + toque


def atq_arqueiro():
    d = 0.32
    t = T(d)
    corda = (seno(182, d) + 0.5 * seno(364 * 1.01, d) + 0.25 * seno(546, d)) * np.exp(-16 * t) * 0.7
    ar = agudo(ruido(d), 1800) * env(d, 0.012, 14) * 0.18
    return corda + ar


def atq_metamorfo():
    d = 0.22
    garra = banda(ruido(d), 900, 4200) * sopro(d, 0.3) * (1 + 0.5 * np.sin(2 * np.pi * 55 * T(d)))
    return garra * 0.6 + grave(ruido(d), 400) * env(d, 0.006, 14) * 0.3


def atq_lobo():
    d = 0.28
    t = T(d)
    rosnado = grave(serra(sweep(125, 85, d) * (1 + 0.08 * np.sin(2 * np.pi * 42 * t)), d), 900) * env(d, 0.01, 6) * 0.7
    return rosnado + banda(ruido(d), 800, 3800) * sopro(d, 0.35) * 0.35


def morte_inimigo():
    d = 0.5
    baque = seno(sweep(140, 40, d, 0.6), d) * env(d, 0.003, 7) * 0.9
    poeira = grave(ruido(d), 1400) * env(d, 0.004, 7) * 0.7
    ossos = fm(sweep(700, 260, 0.2), 0.2, 3, 1.5, 12) * env(0.2, 0.002, 14) * 0.2
    return reverb(mistura(baque, poeira, ossos), 0.3, 0.2)


def esp_escudo():
    return reverb(mistura(_arpejo([392, 523, 659, 784], 0.075, 0.7, "sino", 5) * 0.7,
                          banda(ruido(0.5), 2500, 7000) * sopro(0.5, 0.3) * 0.12), 0.4, 0.25)


def esp_nova():
    d = 0.75
    boom = seno(sweep(110, 30, d, 0.5), d) * env(d, 0.004, 5) * 0.9
    onda = banda(ruido(d), 300, 6000) * sopro(d, 0.25) * 0.7
    brilho = fm(sweep(300, 1400, 0.4, 1.5), 0.4, 2, 2, 6) * env(0.4, 0.004, 5) * 0.4
    return reverb(mistura(boom, onda, brilho), 0.5, 0.22)


def esp_cura():
    return reverb(_arpejo([523, 659, 784, 1047, 784, 1047, 1319], 0.085, 0.75, "sino", 4.5) * 0.65, 0.5, 0.25)


def esp_chuva():
    d = 0.8
    chuva = banda(ruido(d), 3000, 9000) * sopro(d, 0.4) * 0.5
    gotas = np.zeros(int(SR * d))
    for _ in range(14):
        i = int(rng.uniform(0, 0.7) * SR)
        g = fm(rng.uniform(1500, 3200), 0.06, 1.5, 0.8, 30) * env(0.06, 0.001, 20) * 0.15
        gotas[i:i + len(g)] += g[: len(gotas) - i]
    return reverb(chuva + gotas, 0.3, 0.15)


def beno():
    return reverb(mistura(_arpejo([392, 494, 587, 784, 988, 1175], 0.09, 0.9, "sino", 4) * 0.55,
                          _arpejo([196, 247, 294, 392, 494, 587], 0.09, 0.9, "puro", 4) * 0.35), 0.6, 0.28)


def onda():
    d = 0.6
    a = grave(serra(sweep(220, 160, d), d), 900) * env(d, 0.02, 3) * 0.5
    b = grave(serra(sweep(165, 110, d), d), 900) * env(d, 0.02, 3) * 0.4
    return reverb(a + b, 0.35, 0.2)


def portal():
    d = 1.0
    k = np.linspace(0, 1, int(SR * d))
    suave = np.sin(np.pi * k) ** 2
    sopro_ = grave(ruido(d), 700) * suave * 0.8
    tom = (seno(sweep(180, 420, d, 1.4), d) * 0.5 + seno(sweep(270, 630, d, 1.4), d) * 0.25) * suave
    return reverb(sopro_ * 0.5 + tom, 0.5, 0.25)


# --- novos: cofres, mercador, armas ---
def bau_abre():
    d = 0.9
    t = T(0.35)
    rangido = banda(ruido(0.35), 200, 1100) * (1 + 0.8 * np.sin(2 * np.pi * 18 * t)) * np.sin(np.pi * np.linspace(0, 1, len(t))) * 0.5
    brilho = _arpejo([784, 988, 1319, 1568], 0.07, 0.6, "sino", 5) * 0.55
    return reverb(mistura(rangido, atraso(brilho, 0.25)), 0.5, 0.25)


def mimico():  # o baú era uma armadilha: rugido + mordida
    d = 0.6
    t = T(d)
    rugido = grave(serra(sweep(150, 70, d) * (1 + 0.06 * np.sin(2 * np.pi * 26 * t)), d), 1200) * env(d, 0.01, 4) * 0.9
    dentes = banda(ruido(0.12), 1500, 6000) * env(0.12, 0.001, 40)
    mordida = mistura(atraso(dentes * 0.6, 0.26), atraso(dentes * 0.6, 0.38))
    return reverb(mistura(rugido, mordida), 0.3, 0.18)


def mordida():
    d = 0.2
    return banda(ruido(d), 1200, 6500) * env(d, 0.001, 30) * 0.6 + seno(sweep(130, 60, d), d) * env(d, 0.002, 16) * 0.6


def compra():
    a = fm(1568, 0.25, 2, 1.2, 10) * sino_env(0.25, 0.002, 10) * 0.5
    b = fm(2093, 0.5, 2, 1.0, 7) * sino_env(0.5, 0.002, 6) * 0.5
    c = banda(ruido(0.08), 3000, 8000) * env(0.08, 0.001, 30) * 0.15
    return reverb(mistura(c, a, atraso(b, 0.09)), 0.3, 0.2)


def loja_abre():
    return reverb(mistura(_arpejo([523, 659, 784], 0.09, 0.5, "sino", 6) * 0.5,
                          banda(ruido(0.25), 2500, 7000) * env(0.25, 0.002, 12) * 0.12), 0.35, 0.2)


def arma_equipa():
    d = 0.5
    metal = fm(sweep(1400, 2200, 0.25, 0.5), 0.25, 3.1, 2.0, 12) * env(0.25, 0.002, 12) * 0.35
    arrasto = banda(ruido(d), 1500, 6500) * env(d, 0.004, 14) * 0.35
    return reverb(mistura(arrasto, metal, atraso(fm(1760, 0.4, 2, 1.0, 8) * sino_env(0.4, 0.003, 7) * 0.4, 0.12)), 0.3, 0.2)


def erro():
    d = 0.18
    return seno(sweep(240, 170, d), d) * env(d, 0.004, 9) * 0.5 + grave(serra(sweep(240, 170, d), d), 800) * env(d, 0.004, 9) * 0.2


def dash():  # esquiva: sopro rápido de vento
    d = 0.2
    vento = banda(ruido(d), 700, 4200) * sopro(d, 0.35) * 0.9
    corte = seno(sweep(900, 260, d), d) * env(d, 0.004, 14) * 0.25
    return vento + corte


def efx_fogo():  # camada de fogo: estalo + rugido curto
    d = 0.3
    chama = banda(ruido(d), 500, 3200) * sopro(d, 0.3) * 0.8
    estalo = agudo(ruido(0.05), 2500) * env(0.05, 0.001, 30) * 0.5
    return reverb(mistura(chama, estalo, atraso(estalo * 0.6, 0.09)), 0.2, 0.15)


def efx_gelo():  # camada de gelo: cristal tilintando
    d = 0.4
    a = fm(2093, 0.3, 3.0, 1.2, 9) * sino_env(0.3, 0.002, 9) * 0.5
    b = fm(2793, 0.3, 3.0, 1.0, 10) * sino_env(0.3, 0.002, 10) * 0.4
    return reverb(mistura(a, atraso(b, 0.05), atraso(a * 0.5, 0.11)), 0.3, 0.2)


def efx_veneno():  # camada de veneno: borbulhar
    d = 0.35
    bolhas = np.zeros(int(SR * d))
    for i, t0 in enumerate((0.0, 0.07, 0.15, 0.22)):
        f0 = 260 + 90 * i
        b = seno(sweep(f0, f0 * 2.2, 0.08, 0.7), 0.08) * env(0.08, 0.003, 14) * 0.5
        i0 = int(SR * t0)
        bolhas[i0:i0 + len(b)] += b
    return bolhas + banda(ruido(d), 900, 2600) * sopro(d, 0.4) * 0.25


def efx_sangue():  # camada de sangue: golpe molhado
    d = 0.22
    chape = grave(ruido(d), 900) * env(d, 0.002, 16) * 0.9
    baque = seno(sweep(150, 60, d), d) * env(d, 0.002, 14) * 0.6
    return chape + baque


def efx_raio():  # camada de trovão: estalo elétrico
    d = 0.3
    zap = agudo(ruido(d), 1800) * env(d, 0.001, 22) * 0.6
    ar = fm(sweep(1800, 300, d, 0.6), d, 3, 3.5, 12) * env(d, 0.001, 10) * 0.4
    return reverb(zap + ar, 0.25, 0.18)


def pesada():  # arma pesada: baque grave
    d = 0.3
    return seno(sweep(130, 45, d, 0.6), d) * env(d, 0.002, 9) * 1.0 + grave(ruido(d), 600) * env(d, 0.002, 18) * 0.5


def quebra():  # parede secreta quebrando
    d = 0.6
    pedra = grave(ruido(d), 1200) * env(d, 0.002, 7) * 0.9
    rachado = agudo(ruido(0.12), 1500) * env(0.12, 0.001, 25) * 0.5
    baque = seno(sweep(110, 40, d, 0.5), d) * env(d, 0.003, 8) * 0.8
    return reverb(mistura(pedra, baque, rachado, atraso(rachado * 0.5, 0.15)), 0.35, 0.2)


SONS = {
    "passo": passo, "espada": espada, "acerto": acerto, "dano": dano, "moeda": moeda,
    "flecha": flecha, "magia": magia, "uivo": uivo, "sala_fecha": sala_fecha,
    "sala_abre": sala_abre, "clique": clique, "vitoria": vitoria, "derrota": derrota,
    "chefe": chefe,
    "dano_cavaleiro": dano_cavaleiro, "dano_mago": dano_mago, "dano_druida": dano_druida,
    "dano_arqueiro": dano_arqueiro, "dano_metamorfo": dano_metamorfo, "dano_lobo": dano_lobo,
    "atq_cavaleiro": atq_cavaleiro, "atq_mago": atq_mago, "atq_druida": atq_druida,
    "atq_arqueiro": atq_arqueiro, "atq_metamorfo": atq_metamorfo, "atq_lobo": atq_lobo,
    "morte_inimigo": morte_inimigo, "esp_escudo": esp_escudo, "esp_nova": esp_nova,
    "esp_cura": esp_cura, "esp_chuva": esp_chuva, "beno": beno, "onda": onda, "portal": portal,
    "bau_abre": bau_abre, "mimico": mimico, "mordida": mordida, "compra": compra,
    "loja_abre": loja_abre, "arma_equipa": arma_equipa, "erro": erro,
    "dash": dash, "efx_fogo": efx_fogo, "efx_gelo": efx_gelo, "efx_veneno": efx_veneno, "efx_sangue": efx_sangue,
    "efx_raio": efx_raio, "pesada": pesada, "quebra": quebra,
}


def salvar_ogg(nome, onda_):
    x = np.asarray(onda_, dtype=float)
    x = x - np.mean(x)
    x = agudo(x, 40, 1)                                   # remove energia inaudível que só suja o volume
    x = grave(x, 11000, 2)                                # tira o chiado agudo (celular/fone barato)
    n = len(x)
    f = min(int(SR * 0.004), n // 4)
    if f:
        x[:f] *= np.linspace(0, 1, f)
    fim = min(int(SR * 0.02), n // 3)
    x[-fim:] *= np.linspace(1, 0, fim) ** 2               # saída suave (sem estalo)
    pico = np.max(np.abs(x)) or 1.0
    x = x / pico
    x = np.tanh(x * 1.3) / np.tanh(1.3)                   # compressão leve
    dados = (x * 0.62 * 32767).astype("<i2")              # pico ~ -4 dB: o volume final fica no Audio
    os.makedirs(SAIDA, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, nome + ".wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(dados.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis",
                        "-q:a", "5", os.path.join(SAIDA, nome + ".ogg")], check=True)
    return len(dados) / SR, float(np.sqrt(np.mean(x ** 2)))


def main():
    for nome, fn in SONS.items():
        dur, rms = salvar_ogg(nome, fn())
        print(f"  {nome:<15} {dur:4.2f}s  rms {rms:.2f}")
    print("ok:", SAIDA)


if __name__ == "__main__":
    main()
