"""Gera os efeitos sonoros retrô do jogo por código (sem direitos autorais).

Cada som é sintetizado com ondas quadradas, ruído e varreduras de frequência,
no estilo dos jogos de 8 bits. Saída: assets/sons/<nome>.ogg

Uso:  python tools/gerar_sons.py        (precisa de numpy e ffmpeg)
"""
import os
import subprocess
import tempfile
import wave

import numpy as np

TAXA = 22050
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "assets", "sons")
rng = np.random.default_rng(7)  # semente fixa: os sons saem sempre iguais


def tempo(dur):
    return np.arange(int(TAXA * dur)) / TAXA


def quadrada(freq, duty=0.5):
    fase = np.cumsum(freq / TAXA)
    return np.where((fase % 1.0) < duty, 1.0, -1.0)


def triangular(freq):
    fase = np.cumsum(freq / TAXA)
    return 2 * np.abs(2 * (fase % 1.0) - 1) - 1


def ruido(n):
    return rng.uniform(-1, 1, n)


def varredura(f0, f1, dur, curva=1.0):
    k = (tempo(dur) / dur) ** curva
    return f0 + (f1 - f0) * k


def envelope(n, ataque=0.005, queda=3.0):
    t = np.arange(n) / TAXA
    a = np.minimum(1.0, t / max(ataque, 1e-4))
    return a * np.exp(-queda * t / (n / TAXA))


def passa_baixa(x, k):
    """Filtro simples (k de 0 a 1: quanto menor, mais abafado)."""
    y = np.zeros_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += k * (v - acc)
        y[i] = acc
    return y


def notas(lista, onda=quadrada, dur_nota=0.09, queda=4.0):
    pedacos = []
    for f in lista:
        n = int(TAXA * dur_nota)
        som = onda(np.full(n, f)) if f else np.zeros(n)
        pedacos.append(som * envelope(n, queda=queda))
    return np.concatenate(pedacos)


# ---------------- os sons ----------------
def passo():
    n = int(TAXA * 0.07)
    return passa_baixa(ruido(n), 0.18) * envelope(n, queda=9) * 1.6


def espada():
    d = 0.16
    n = int(TAXA * d)
    chiado = passa_baixa(ruido(n), 0.5) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    tom = quadrada(varredura(900, 300, d)) * 0.25 * envelope(n, queda=6)
    return chiado * 0.9 + tom


def acerto():
    d = 0.12
    n = int(TAXA * d)
    return (ruido(n) * 0.7 + quadrada(varredura(260, 70, d)) * 0.6) * envelope(n, 0.002, 7)


def dano():
    d = 0.30
    n = int(TAXA * d)
    vibrato = varredura(420, 90, d) * (1 + 0.04 * np.sin(2 * np.pi * 30 * tempo(d)))
    return (quadrada(vibrato, 0.35) * 0.7 + ruido(n) * 0.25) * envelope(n, 0.002, 4)


def moeda():
    return np.concatenate([quadrada(np.full(int(TAXA * 0.06), 988)) * 0.6,
                           quadrada(np.full(int(TAXA * 0.22), 1319)) * 0.6
                           * envelope(int(TAXA * 0.22), queda=5)])


def flecha():
    d = 0.18
    n = int(TAXA * d)
    return (passa_baixa(ruido(n), 0.35) * 0.6 * envelope(n, 0.01, 6)
            + triangular(varredura(1200, 500, d)) * 0.35 * envelope(n, queda=7))


def magia():
    d = 0.35
    n = int(TAXA * d)
    base = triangular(varredura(300, 1100, d, 1.4)) * (1 + 0.3 * np.sin(2 * np.pi * 18 * tempo(d)))
    brilho = quadrada(varredura(600, 2200, d, 1.4)) * 0.18
    return (base * 0.6 + brilho) * envelope(n, 0.02, 3.5)


def uivo():
    d = 0.9
    n = int(TAXA * d)
    f = np.interp(np.linspace(0, 1, n), [0, 0.25, 0.7, 1], [330, 620, 600, 300])
    f = f * (1 + 0.012 * np.sin(2 * np.pi * 6 * tempo(d)))
    onda = triangular(f) * 0.7 + quadrada(f * 2, 0.25) * 0.12
    return onda * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.7


def sala_fecha():
    d = 0.55
    n = int(TAXA * d)
    grave = quadrada(varredura(110, 45, d, 0.6), 0.5) * 0.8 * envelope(n, 0.003, 5)
    rangido = passa_baixa(ruido(n), 0.08) * 1.4 * np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return grave + rangido * 0.5


def sala_abre():
    d = 0.5
    n = int(TAXA * d)
    rangido = passa_baixa(ruido(n), 0.10) * 1.3 * np.sin(np.pi * np.linspace(0, 1, n))
    campainha = np.concatenate([np.zeros(int(n * 0.45)), notas([659, 988], dur_nota=0.11, queda=3)])
    campainha = np.pad(campainha, (0, max(0, n - len(campainha))))[:n]
    return rangido * 0.6 + campainha * 0.5


def clique():
    n = int(TAXA * 0.05)
    return quadrada(np.full(n, 740)) * 0.5 * envelope(n, 0.001, 8)


def vitoria():
    return notas([523, 659, 784, 1047, 0, 784, 1047], dur_nota=0.13, queda=2.5) * 0.6


def derrota():
    return notas([392, 370, 330, 262], onda=triangular, dur_nota=0.22, queda=1.8) * 0.9


def chefe():
    d = 1.1
    n = int(TAXA * d)
    f = varredura(90, 45, d, 0.8) * (1 + 0.06 * np.sin(2 * np.pi * 22 * tempo(d)))
    return (quadrada(f, 0.3) * 0.7 + passa_baixa(ruido(n), 0.12) * 0.7) * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.5


# ---------------- sons por personagem ----------------
def _grito(f0, f1, dur, duty=0.35, ruidoso=0.25):
    n = int(TAXA * dur)
    f = varredura(f0, f1, dur)
    f = f * (1 + 0.03 * np.sin(2 * np.pi * 28 * tempo(dur)))
    return (quadrada(f, duty) * (1 - ruidoso) + passa_baixa(ruido(n), 0.3) * ruidoso) * envelope(n, 0.004, 5)


def dano_cavaleiro():
    return _grito(150, 85, 0.22, 0.5, 0.35)


def dano_mago():
    return _grito(420, 250, 0.2, 0.25, 0.1)


def dano_druida():
    return _grito(260, 160, 0.22, 0.4, 0.2)


def dano_arqueiro():
    return _grito(330, 190, 0.18, 0.3, 0.2)


def dano_metamorfo():
    return _grito(300, 140, 0.24, 0.45, 0.3)


def dano_lobo():
    return _grito(700, 260, 0.22, 0.2, 0.15)


def atq_cavaleiro():
    d = 0.2
    n = int(TAXA * d)
    chiado = passa_baixa(ruido(n), 0.4) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.2
    metal = (quadrada(varredura(520, 180, d), 0.5) + quadrada(varredura(780, 270, d), 0.25)) * 0.18
    return chiado * 0.8 + metal * envelope(n, queda=7)


def atq_mago():
    d = 0.18
    n = int(TAXA * d)
    return (quadrada(varredura(500, 1500, d), 0.25) * 0.5 + triangular(varredura(250, 750, d)) * 0.5) * envelope(n, 0.002, 6)


def atq_druida():
    d = 0.16
    n = int(TAXA * d)
    return (passa_baixa(ruido(n), 0.7) * 0.6 + triangular(varredura(620, 380, d)) * 0.4) * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.8


def atq_arqueiro():
    d = 0.2
    n = int(TAXA * d)
    corda = triangular(varredura(190, 120, d)) * np.exp(-14 * tempo(d))
    ar = passa_baixa(ruido(n), 0.6) * envelope(n, 0.01, 10) * 0.5
    return corda + ar


def atq_metamorfo():
    d = 0.17
    n = int(TAXA * d)
    return passa_baixa(ruido(n), 0.8) * (np.sin(np.pi * np.linspace(0, 1, n)) ** 0.6) * (1 + 0.6 * quadrada(np.full(n, 60)))


def atq_lobo():
    d = 0.2
    n = int(TAXA * d)
    rosnado = quadrada(varredura(130, 90, d) * (1 + 0.1 * quadrada(np.full(n, 40))), 0.3) * 0.5
    return (rosnado + passa_baixa(ruido(n), 0.5) * 0.5) * envelope(n, 0.003, 8)


def morte_inimigo():
    d = 0.35
    n = int(TAXA * d)
    return (passa_baixa(ruido(n), 0.25) * 0.8 + quadrada(varredura(300, 60, d), 0.3) * 0.4) * envelope(n, 0.003, 6)


def esp_escudo():
    return notas([392, 523, 659, 784], triangular, 0.07, 3.0)


def esp_nova():
    d = 0.5
    n = int(TAXA * d)
    return (quadrada(varredura(200, 1200, d, 2), 0.25) * 0.5 + passa_baixa(ruido(n), 0.4) * 0.4) * envelope(n, 0.01, 3)


def esp_cura():
    return notas([523, 659, 784, 1047, 784, 1047], triangular, 0.08, 3.5)


def esp_chuva():
    n = int(TAXA * 0.6)
    return passa_baixa(ruido(n), 0.5) * envelope(n, 0.05, 2.5) * 0.7


def beno():
    return notas([392, 494, 587, 784, 988], quadrada, 0.09, 3.0) * 0.6 + notas([196, 247, 294, 392, 494], triangular, 0.09, 3.0) * 0.6


def onda():
    return notas([220, 165, 110], quadrada, 0.12, 4.0)


def portal():
    """Passagem entre fases: sopro suave que sobe e some (sem notas agudas nem corte seco)."""
    d = 0.9
    n = int(TAXA * d)
    t = np.linspace(0, 1, n)
    env = np.sin(np.pi * t) ** 2
    sopro = passa_baixa(ruido(n), 0.06 + 0.1 * 0) * 2.2
    tom = np.sin(2 * np.pi * np.cumsum(varredura(180, 420, d, 1.4) / TAXA)) * 0.5
    tom2 = np.sin(2 * np.pi * np.cumsum(varredura(270, 630, d, 1.4) / TAXA)) * 0.25
    return (sopro * 0.5 + tom + tom2) * env


SONS = {
    "portal": portal,
    "passo": passo, "espada": espada, "acerto": acerto, "dano": dano, "moeda": moeda,
    "flecha": flecha, "magia": magia, "uivo": uivo, "sala_fecha": sala_fecha,
    "sala_abre": sala_abre, "clique": clique, "vitoria": vitoria, "derrota": derrota,
    "chefe": chefe,
    "dano_cavaleiro": dano_cavaleiro, "dano_mago": dano_mago, "dano_druida": dano_druida,
    "dano_arqueiro": dano_arqueiro, "dano_metamorfo": dano_metamorfo, "dano_lobo": dano_lobo,
    "atq_cavaleiro": atq_cavaleiro, "atq_mago": atq_mago, "atq_druida": atq_druida,
    "atq_arqueiro": atq_arqueiro, "atq_metamorfo": atq_metamorfo, "atq_lobo": atq_lobo,
    "morte_inimigo": morte_inimigo, "esp_escudo": esp_escudo, "esp_nova": esp_nova,
    "esp_cura": esp_cura, "esp_chuva": esp_chuva, "beno": beno, "onda": onda,
}


def salvar_ogg(nome, onda):
    onda = np.asarray(onda, dtype=float)
    onda = passa_baixa(onda, 0.55)                       # tira a aspereza das ondas quadradas
    n = len(onda)
    f = min(int(TAXA * 0.004), n // 4)                   # entrada/saída suaves (sem estalos)
    if f:
        onda[:f] *= np.linspace(0, 1, f)
        onda[-f:] *= np.linspace(1, 0, f)
    pico = np.max(np.abs(onda)) or 1.0
    onda = np.tanh(onda / pico * 1.1) / np.tanh(1.1)    # compressão leve
    dados = (onda * 0.5 * 32767).astype("<i2")          # volume final moderado
    os.makedirs(SAIDA, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, nome + ".wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(TAXA)
            w.writeframes(dados.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis",
                        "-q:a", "4", os.path.join(SAIDA, nome + ".ogg")], check=True)
    return len(dados) / TAXA


def main():
    for nome, fn in SONS.items():
        dur = salvar_ogg(nome, fn())
        print(f"  {nome:<11} {dur:4.2f}s")
    print("ok:", SAIDA)


if __name__ == "__main__":
    main()
