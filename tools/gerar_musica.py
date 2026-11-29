"""Compõe as músicas do jogo por código (sem direitos autorais).

Saída: assets/musica/menu.ogg, masmorra.ogg, chefe.ogg  (loops perfeitos)
Quer usar uma música sua? Troque o arquivo com o MESMO nome (.ogg) em assets/musica/.

Uso:  python tools/gerar_musica.py     (precisa de numpy e ffmpeg)
"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gerar_sons import TAXA, passa_baixa, quadrada, triangular  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "assets", "musica")
rng = np.random.default_rng(11)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


class Faixa:
    def __init__(self, bpm, compassos):
        self.bpm = bpm
        self.batida = 60.0 / bpm
        self.total = compassos * 4 * self.batida
        self.buf = np.zeros(int(TAXA * self.total) + TAXA)

    def pos(self, batidas):
        return int(TAXA * batidas * self.batida)

    def nota(self, batida, dur, midi, onda="tri", vol=0.3, queda=3.0, duty=0.5, vib=0.0, ataque=0.01):
        n = int(TAXA * dur * self.batida)
        t = np.arange(n) / TAXA
        f = hz(midi) * (1 + vib * np.sin(2 * np.pi * 5.5 * t))
        fase = np.cumsum(f / TAXA)
        if onda == "tri":
            s = 2 * np.abs(2 * (fase % 1) - 1) - 1
        elif onda == "sq":
            s = np.where((fase % 1) < duty, 1.0, -1.0)
        else:
            s = np.sin(2 * np.pi * fase)
        env = np.minimum(1, t / ataque) * np.exp(-queda * t / (n / TAXA))
        i = self.pos(batida)
        fim = min(len(self.buf), i + n)
        self.buf[i:fim] += (s * env * vol)[: fim - i]

    def ruido(self, batida, dur, vol=0.2, k=0.5, queda=12.0):
        n = int(TAXA * dur)
        r = passa_baixa(rng.uniform(-1, 1, n), k) * np.exp(-queda * np.arange(n) / TAXA)
        i = self.pos(batida)
        fim = min(len(self.buf), i + n)
        self.buf[i:fim] += (r * vol)[: fim - i]

    def bumbo(self, batida, vol=0.5):
        n = int(TAXA * 0.18)
        t = np.arange(n) / TAXA
        f = 120 * np.exp(-t * 22) + 40
        s = np.sin(2 * np.pi * np.cumsum(f / TAXA)) * np.exp(-t * 16)
        i = self.pos(batida)
        fim = min(len(self.buf), i + n)
        self.buf[i:fim] += (s * vol)[: fim - i]

    def saida(self):
        n = int(TAXA * self.total)
        x = self.buf[:n].copy()
        cauda = self.buf[n:]
        x[: len(cauda)] += cauda[: len(x)]   # a cauda das últimas notas volta ao começo (loop sem emenda)
        return x


def acorde(tonica, tipo):
    return tonica + np.array({"m": [0, 3, 7], "M": [0, 4, 7], "dim": [0, 3, 6]}[tipo])


def menu():
    f = Faixa(72, 8)
    prog = [(57, "m"), (53, "M"), (50, "m"), (52, "M")] * 2   # Lá menor, Fá, Ré menor, Mi
    for c, (raiz, tipo) in enumerate(prog):
        b0 = c * 4
        notas = acorde(raiz, tipo)
        for m in notas:
            f.nota(b0, 4.2, m - 12, "tri", 0.10, 0.6, ataque=0.4)
        f.nota(b0, 4.2, raiz - 24, "sin", 0.18, 0.4, ataque=0.1)
        for k in range(8):   # arpejo suave
            f.nota(b0 + k * 0.5, 0.6, notas[[0, 1, 2, 1, 0, 2, 1, 2][k]] + 12, "sq", 0.045, 5.0, 0.25)
    mel = [(0, 69, 2), (2, 72, 1), (3, 71, 1), (4, 69, 1.5), (5.5, 67, 0.5), (6, 65, 2),
           (8, 62, 2), (10, 65, 1), (11, 64, 1), (12, 64, 3), (16, 69, 2), (18, 72, 1),
           (19, 76, 1), (20, 74, 1.5), (21.5, 72, 0.5), (22, 69, 2), (24, 65, 2), (26, 64, 1),
           (27, 62, 1), (28, 64, 3.5)]
    for b, m, d in mel:
        f.nota(b, d, m, "tri", 0.2, 1.4, vib=0.004, ataque=0.03)
    return f.saida()


def masmorra():
    f = Faixa(78, 8)
    raizes = [40, 40, 41, 40, 43, 41, 40, 39]       # Mi grave com tensão (Fá, Sol, Ré#)
    for c, r in enumerate(raizes):
        b0 = c * 4
        f.nota(b0, 4.2, r, "sin", 0.30, 0.5, ataque=0.5)
        f.nota(b0, 4.2, r + 7, "tri", 0.07, 0.7, ataque=0.6)
        f.bumbo(b0, 0.30)
        f.bumbo(b0 + 2.5, 0.20)
        for k in range(4):
            f.ruido(b0 + k + 0.5, 0.05, 0.05, 0.7, 40)
    # notas "assombradas", esparsas
    esparsas = [(1.5, 76), (3.0, 75), (7.5, 79), (9.0, 77), (12.5, 75), (14.0, 76), (17.5, 83),
                (19.0, 82), (22.5, 79), (25, 76), (27.5, 75), (30, 74)]
    for b, m in esparsas:
        f.nota(b, 1.6, m, "sq", 0.05, 1.8, 0.125, vib=0.006, ataque=0.05)
        f.nota(b + 0.75, 1.6, m, "sq", 0.025, 1.8, 0.125, vib=0.006, ataque=0.05)  # eco
    return f.saida()


def chefe():
    f = Faixa(148, 16)
    prog = [(38, "m"), (34, "M"), (36, "M"), (33, "M")] * 4   # Ré menor, Sib, Dó, Lá
    for c, (raiz, tipo) in enumerate(prog):
        b0 = c * 4
        notas = acorde(raiz + 12, tipo)
        for k in range(8):   # baixo em colcheias
            f.nota(b0 + k * 0.5, 0.45, raiz + (12 if k % 4 == 3 else 0), "sq", 0.16, 6.0, 0.5)
        for k in range(4):
            f.bumbo(b0 + k, 0.5)
        f.ruido(b0 + 1, 0.12, 0.28, 0.6, 14)
        f.ruido(b0 + 3, 0.12, 0.28, 0.6, 14)
        for k in range(8):
            f.ruido(b0 + k * 0.5 + 0.25, 0.03, 0.06, 0.9, 60)
        for m in notas:
            f.nota(b0, 4, m + 12, "tri", 0.06, 1.0, ataque=0.02)
    motivo = [(0, 74, 0.75), (0.75, 77, 0.75), (1.5, 76, 0.5), (2, 74, 1), (3, 72, 1),
              (4, 70, 0.75), (4.75, 74, 0.75), (5.5, 73, 0.5), (6, 70, 1), (7, 69, 1)]
    for rep in range(4):
        for b, m, d in motivo:
            if rep % 2 == 1:
                m += 5 if b < 4 else 3
            f.nota(rep * 16 + b + (8 if rep >= 2 else 0) * 0, d, m + 12 * (rep // 2), "sq", 0.10, 3.0, 0.25, vib=0.003)
    return f.saida()


def salvar(nome, onda):
    onda = np.asarray(onda, dtype=float)
    onda = passa_baixa(onda, 0.6)
    onda = onda / (np.max(np.abs(onda)) or 1) * 0.5
    dados = (onda * 32767).astype("<i2")
    os.makedirs(SAIDA, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, nome + ".wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(TAXA)
            w.writeframes(dados.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "3",
                        os.path.join(SAIDA, nome + ".ogg")], check=True)
    return len(dados) / TAXA


if __name__ == "__main__":
    for nome, fn in (("menu", menu), ("masmorra", masmorra), ("chefe", chefe)):
        print(f"  {nome:<9} {salvar(nome, fn()):5.1f}s")
