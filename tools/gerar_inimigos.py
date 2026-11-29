"""Gera os sprites dos inimigos e do chefe (pixel art, olhando para a direita).

Cada inimigo vira uma folha de uma linha:
  colunas 0-3 = andando (4 quadros)
  coluna  4   = preparando o ataque (o jogador vê o aviso e pode desviar)
  coluna  5   = ataque
  coluna  6   = (só o chefe) invocando magia
Os desenhos são de 32x32 pixels; o chefe tem 64x64.

Uso:  python tools/gerar_inimigos.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from gerar_sprites_topo import (AÇO, AÇO_D, AÇO_DD, AÇO_L, BRANCO, BRILHO, CABECA, CIANO, CIANO_D,  # noqa: E402
                                COURO, MARROM, MARROM_D, OSSO, OSSO_D, OURO, OURO_D, OURO_L, OUT,
                                PELE_D, ROXO, ROXO_D, ROXO_DD, ROXO_L, RUBI, RUBI_D, RUBI_L, SAIDA,
                                VISOR, ÂMBAR, Tela, caixa, forma, pernas_lado, tunica)

OSSO_L = (246, 240, 222, 255)
OSSO_DD = (118, 108, 94, 255)
OLHO_VERMELHO = (255, 70, 70, 255)
OLHO_REI = (120, 255, 200, 255)
MORC, MORC_L, MORC_D, MORC_ASA = (86, 66, 104, 255), (122, 98, 142, 255), (52, 40, 66, 255), (64, 44, 82, 255)
CAPA, CAPA_L, CAPA_D = (104, 24, 44, 255), (150, 40, 62, 255), (66, 14, 30, 255)


# ---------------- utilidades ----------------
def fase_de(q):
    andando = q < 4
    fase = q if andando else 0
    u = -1 if (andando and q in (1, 3)) else 0
    return andando, fase, u


def deslocar(t, dx, dy=0):
    n = Tela(t.w, t.h, t.sombra)
    for (x, y), c in t.p.items():
        n.px(x + dx, y + dy, c)
    return n


def espelhar(t):
    n = Tela(t.w, t.h, t.sombra)
    for (x, y), c in t.p.items():
        n.px(t.w - 1 - x, y, c)
    return n


def dentro(px, py, pts):
    ok = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi:
            ok = not ok
        j = i
    return ok


def poligono(t, pts, cor):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        for x in range(int(min(xs)), int(max(xs)) + 1):
            if dentro(x + 0.5, y + 0.5, pts):
                t.px(x, y, cor)


def lamina(t, x0, y0, x1, y1, cor=AÇO, luz=AÇO_L, esp=1):
    """Lâmina de espada: linha grossa com o fio claro em cima."""
    for k in range(esp + 1):
        if abs(y1 - y0) > abs(x1 - x0):
            t.linha(x0 + k, y0, x1 + k, y1, cor)
        else:
            t.linha(x0, y0 + k, x1, y1 + k, cor)
    t.linha(x0, y0, x1, y1, luz)


# ---------------- ESQUELETO ----------------
def esqueleto(q):
    t = Tela()
    andando, fase, u = fase_de(q)
    xt, xf = {0: (11, 17), 1: (14, 15), 2: (17, 11), 3: (15, 14)}[fase] if andando else (13, 16)
    lev = 1 if (andando and fase in (1, 3)) else 0
    for x0, l, cor in ((xt, 0, OSSO_D), (xf, lev, OSSO)):
        t.ret(x0 + 1, 25 - l, x0 + 2, 28 - l, cor)
        t.px(x0 + 1, 26 - l, OSSO_DD)
        t.ret(x0, 29 - l, x0 + 4, 29 - l, cor)
    caixa(t, 12, 22 + u, 18, 24 + u, OSSO_D, OSSO, OSSO_DD)
    forma(t, [(22, 10, 16), (23, 10, 16), (24, 11, 15), (25, 11, 14), (26, 12, 13)], u, RUBI, RUBI_L, RUBI_D)
    t.ret(11, 14 + u, 12, 23 + u, OSSO_D)
    caixa(t, 12, 14 + u, 19, 21 + u, OSSO, OSSO_L, OSSO_D)
    for y in (16, 18, 20):
        t.ret(13, y + u, 18, y + u, VISOR)
    # braço e espada (a espada vai antes da cabeça, para a cabeça ficar na frente)
    if q == 4:
        t.ret(17, 11 + u, 19, 15 + u, OSSO)
        lamina(t, 19, 10 + u, 8, 0, FERR := (126, 84, 58, 255), AÇO)
        t.ret(17, 9 + u, 21, 10 + u, MARROM_D)
    elif q == 5:
        t.ret(19, 17 + u, 23, 18 + u, OSSO)
        lamina(t, 24, 18 + u, 31, 27, AÇO_D, AÇO_L)
        t.ret(22, 15 + u, 23, 21 + u, MARROM_D)
    else:
        t.ret(19, 15 + u, 22, 16 + u, OSSO)
        lamina(t, 23, 16 + u, 30, 16 + u, AÇO_D, AÇO_L)
        t.ret(22, 14 + u, 22, 19 + u, MARROM_D)
    # cabeça
    caixa(t, 14, 4 + u, 21, 11 + u, OSSO, OSSO_L, OSSO_D, cantos=((14, 4 + u), (21, 4 + u)))
    t.ret(18, 6 + u, 20, 8 + u, VISOR)
    t.px(19, 7 + u, OLHO_VERMELHO)
    t.px(20, 7 + u, OLHO_VERMELHO)
    t.ret(21, 9 + u, 21, 10 + u, OSSO_D)
    caixa(t, 15, 12 + u, 21, 13 + u, OSSO_D, OSSO, OSSO_DD)
    for x in (16, 18, 20):
        t.px(x, 12 + u, VISOR)
    if q == 4:
        t.ret(16, 13 + u, 20, 14 + u, VISOR)  # boca aberta
    t.ret(15, 14 + u, 16, 14 + u, OSSO_D)
    return t.imagem()


# ---------------- MORCEGO ----------------
def _asa(ang):
    t = Tela(32, 32, False)
    ombro = (14.0, 15.0)

    def ponta(a, L):
        r = math.radians(a)
        return (ombro[0] - math.cos(r) * L, ombro[1] + math.sin(r) * L)

    tips = [(ang - 30, 12), (ang, 14), (ang + 30, 11)]
    pts = [ombro]
    for i, (a, L) in enumerate(tips):
        pts.append(ponta(a, L))
        if i < 2:
            pts.append(ponta((a + tips[i + 1][0]) / 2, 7))
    pts.append((13.0, 20.0))
    poligono(t, pts, MORC_ASA)
    for a, L in tips:
        px_, py_ = ponta(a, L)
        t.linha(14, 15, round(px_), round(py_), MORC_L)
    return t


def morcego(q):
    t = Tela()
    ang = {0: -55, 1: -20, 2: 35, 3: 0, 4: -10, 5: 40}[q]
    esq = _asa(ang)
    dir_ = espelhar(esq)
    t.p.update(esq.p)
    t.p.update(dir_.p)
    forma(t, [(13, 14, 17), (14, 13, 18), (15, 13, 18), (16, 13, 18), (17, 13, 18), (18, 14, 17),
              (19, 14, 17), (20, 15, 16)], 0, MORC, MORC_L, MORC_D)
    forma(t, [(5, 12, 13), (6, 12, 14), (7, 12, 14)], 0, MORC_D, MORC, MORC_D)
    forma(t, [(5, 18, 19), (6, 17, 19), (7, 17, 19)], 0, MORC_D, MORC, MORC_D)
    forma(t, [(8, 13, 18), (9, 12, 19), (10, 12, 19), (11, 12, 19), (12, 13, 18), (13, 13, 18)], 0, MORC, MORC_L, MORC_D)
    t.px(14, 10, OLHO_VERMELHO)
    t.px(17, 10, OLHO_VERMELHO)
    t.px(14, 9, RUBI_D)
    t.px(17, 9, RUBI_D)
    if q >= 4:
        t.ret(14, 12, 17, 14, VISOR)
    t.px(14, 13 if q < 4 else 14, BRANCO)
    t.px(17, 13 if q < 4 else 14, BRANCO)
    t.ret(15, 20, 16, 22, MORC_D)
    return t.imagem()


# ---------------- FANTASMA ----------------
def fantasma(q):
    andando, fase, _ = fase_de(q)
    u = [0, -1, -2, -1][fase] if andando else (-2 if q == 4 else 0)
    t = Tela(32, 32, False)
    base, luz, som = (206, 226, 244, 255), (240, 248, 255, 255), (140, 166, 206, 255)
    for y in range(6 + u, 30):
        yc = 13 + u
        hw = math.sqrt(max(0, 49 - (y - yc) ** 2)) if y <= yc else 7 + min(2.2, (y - yc) * 0.2)
        xa, xb = round(16 - hw), round(15 + hw)
        for x in range(xa, xb + 1):
            fim = 27 + round(1.7 * math.sin((x + fase * 2.4) * 0.85))
            if y > fim:
                continue
            t.px(x, y, luz if x <= xa + 1 else som if x >= xb - 1 else base)
    t.ret(12, 11 + u, 14, 14 + u, VISOR)
    t.ret(18, 11 + u, 20, 14 + u, VISOR)
    t.px(14, 12 + u, CIANO)
    t.px(20, 12 + u, CIANO)
    if q == 4:
        t.ret(15, 16 + u, 18, 22 + u, VISOR)
        t.ret(8, 5 + u, 10, 15 + u, base)
        t.ret(21, 5 + u, 23, 15 + u, som)
    else:
        t.ret(15, 16 + u, 17, 18 + u, VISOR)
        t.ret(20, 18 + u, 27, 20 + u, base)
        t.ret(20, 18 + u, 27, 18 + u, luz)
        t.ret(27, 17 + u, 28, 21 + u, luz)
    img = t.imagem() if q != 5 else deslocar(t, 3, 0).imagem()
    return img


# ---------------- CULTISTA ----------------
def cultista(q):
    t = Tela()
    andando, fase, u = fase_de(q)
    pal = ((58, 34, 66, 255), (92, 56, 100, 255), (34, 20, 42, 255))
    tunica(t, "lado", fase, andando, u, pal, (RUBI, RUBI_D))
    t.ret(11, 21, 19, 21, RUBI_D)
    forma(t, CABECA, u, *pal)
    forma(t, [(3, 11, 16), (2, 11, 14)], u, *pal)
    t.ret(15, 7 + u, 20, 12 + u, VISOR)
    t.px(18, 9 + u, OLHO_VERMELHO)
    t.px(19, 9 + u, OLHO_VERMELHO)
    t.ret(17, 12 + u, 20, 13 + u, (190, 180, 200, 255))
    mao = (190, 180, 200, 255)
    if q == 4:
        caixa(t, 15, 10 + u, 19, 13 + u, *pal)
        t.ret(19, 8 + u, 21, 10 + u, mao)
        caixa(t, 20, 2 + u, 25, 7 + u, ROXO_L, BRANCO, ROXO, cantos=((20, 2 + u), (25, 2 + u), (20, 7 + u), (25, 7 + u)))
        t.px(22, 4 + u, BRANCO)
    elif q == 5:
        caixa(t, 16, 18 + u, 24, 20 + u, *pal)
        t.ret(24, 18 + u, 26, 20 + u, mao)
        caixa(t, 27, 16 + u, 31, 21 + u, ROXO_L, BRANCO, ROXO, cantos=((27, 16 + u), (31, 16 + u), (27, 21 + u), (31, 21 + u)))
        t.ret(24, 18 + u, 26, 19 + u, mao)
    else:
        caixa(t, 15, 18 + u, 21, 21 + u, *pal)
        t.ret(21, 19 + u, 23, 21 + u, mao)
        caixa(t, 24, 17 + u, 27, 20 + u, ROXO_L, BRANCO, ROXO, cantos=((24, 17 + u), (27, 17 + u), (24, 20 + u), (27, 20 + u)))
        t.px(25, 18 + u, BRANCO)
    t.px(14, 19 + u, BRANCO)  # amuleto
    return t.imagem()


# ---------------- ARMADURA AMALDIÇOADA ----------------
def armadura(q):
    t = Tela()
    andando, fase, u = fase_de(q)
    pernas_lado(t, fase, andando, (AÇO_D, AÇO, AÇO_DD), (AÇO_DD, AÇO_D, OUT))
    forma(t, [(22, 10, 19), (23, 10, 19), (24, 11, 18)], u, AÇO_D, AÇO, AÇO_DD)
    caixa(t, 9, 12 + u, 20, 22 + u, AÇO_D, AÇO, AÇO_DD)
    t.ret(11, 16 + u, 18, 16 + u, ROXO_L)
    t.ret(11, 19 + u, 18, 19 + u, ROXO)
    t.ret(14, 12 + u, 15, 22 + u, AÇO_DD)
    # espada grande
    if q == 4:
        t.ret(15, 9 + u, 18, 14 + u, AÇO)
        lamina(t, 15, 9 + u, 3, 0, AÇO_D, AÇO_L, 2)
        t.ret(14, 8 + u, 17, 9 + u, OURO_D)
    elif q == 5:
        t.ret(17, 15 + u, 23, 18 + u, AÇO)
        lamina(t, 24, 17 + u, 31, 30, AÇO_D, AÇO_L, 2)
        t.ret(22, 14 + u, 23, 21 + u, OURO_D)
    else:
        t.ret(16, 15 + u, 21, 18 + u, AÇO)
        lamina(t, 22, 18 + u, 31, 24 + u, AÇO_D, AÇO_L, 2)
        t.ret(21, 15 + u, 22, 21 + u, OURO_D)
    # ombreira com espinhos
    caixa(t, 8, 10 + u, 15, 17 + u, AÇO, AÇO_L, AÇO_DD)
    for (x, y) in ((9, 8), (12, 7), (15, 9)):
        t.px(x, y + u, OSSO)
        t.px(x, y + 1 + u, AÇO_L)
    # elmo com chifres
    forma(t, [(2, 14, 19), (3, 13, 20)] + [(y, 12, 21) for y in range(4, 11)] + [(11, 13, 20)], u, AÇO_D, AÇO, AÇO_DD)
    t.linha(13, 4 + u, 9, 0 + u, OSSO)
    t.linha(14, 4 + u, 10, 0 + u, OSSO_D)
    t.linha(19, 3 + u, 22, 0 + u, OSSO_D)
    t.ret(16, 7 + u, 21, 8 + u, VISOR)
    t.ret(18, 7 + u, 20, 7 + u, ROXO_L)
    t.ret(16, 10 + u, 21, 10 + u, AÇO_DD)
    return t.imagem()


# ---------------- REI ESQUECIDO (CHEFE, 64x64) ----------------
def rei(q):
    t = Tela(64, 64)
    andando, fase, u = fase_de(q)
    d = {1: 2, 3: -2}.get(fase, 0) if andando else 0
    # capa atrás
    cp = [(26, 20 + u), (14, 24 + u), (7 + d, 46), (3 + d, 58), (10 + d, 55), (15 + d, 61), (22 + d, 56), (28, 59), (31, 42)]
    poligono(t, cp, CAPA)
    poligono(t, [(26, 24 + u), (16, 28 + u), (10 + d, 46), (8 + d, 54), (20 + d, 50)], CAPA_D)
    t.linha(14, 24 + u, 7 + d, 46, OURO_D)
    # pernas
    xt, xf = {0: (20, 34), 1: (26, 28), 2: (34, 20), 3: (28, 26)}[fase] if andando else (24, 30)
    lev = 2 if (andando and fase in (1, 3)) else 0
    for x0, l, c in ((xt, 0, (AÇO_DD, AÇO_D, OUT)), (xf, lev, (AÇO_D, AÇO, AÇO_DD))):
        caixa(t, x0, 44, x0 + 5, 56 - l, *c)
        t.ret(x0 + 1, 49 - l, x0 + 4, 50 - l, OSSO_D)
        caixa(t, x0 - 1, 57 - l, x0 + 8, 60 - l, AÇO_DD, AÇO_D, OUT)
    # cintura e saiote de placas
    caixa(t, 22, 40 + u, 38, 46, AÇO_D, AÇO, AÇO_DD)
    t.ret(22, 42 + u, 38, 42 + u, OURO_D)
    for x in (24, 28, 32, 36):
        t.ret(x, 44, x + 1, 47, CAPA)
    # tronco com costelas à mostra
    caixa(t, 22, 22 + u, 38, 40 + u, AÇO_D, AÇO, AÇO_DD)
    t.ret(26, 26 + u, 34, 37 + u, VISOR)
    for y in (28, 31, 34):
        t.ret(26, y + u, 34, y + u, OSSO_D)
    t.ret(29, 29 + u, 31, 32 + u, CIANO_D)
    t.px(30, 30 + u, CIANO)
    t.px(30, 31 + u, BRANCO)
    # braço distante e ombreiras
    caixa(t, 18, 19 + u, 26, 27 + u, AÇO_D, AÇO, AÇO_DD)
    for (x, y) in ((19, 16), (22, 15), (25, 17)):
        t.ret(x, y + u, x, y + 3 + u, OSSO)
    # arma e braço próximo (depende do quadro)
    if q == 4:
        caixa(t, 36, 14 + u, 42, 24 + u, AÇO_D, AÇO, AÇO_DD)
        caixa(t, 42, 8 + u, 46, 18 + u, AÇO, AÇO_L, AÇO_DD)
        caixa(t, 43, 0 + u, 47, 14 + u, AÇO, AÇO_L, AÇO_DD)
        t.ret(45, 2 + u, 45, 13 + u, AÇO_D)
        caixa(t, 40, 15 + u, 50, 17 + u, OURO, OURO_L, OURO_D)
    elif q == 5:
        caixa(t, 36, 28, 46, 33, AÇO_D, AÇO, AÇO_DD)
        caixa(t, 46, 27, 51, 33, AÇO, AÇO_L, AÇO_DD)
        for off in range(-2, 3):
            t.linha(50, 29 + off, 63, 52 + off, AÇO if off else AÇO_L)
        t.linha(50, 27, 63, 50, AÇO_L)
        caixa(t, 46, 23, 49, 36, OURO, OURO_L, OURO_D)
        for (x, y) in ((56, 58), (59, 56), (62, 59), (60, 61), (54, 60)):
            t.px(x, y, ÂMBAR)
    elif q == 6:
        caixa(t, 36, 24, 50, 29, AÇO_D, AÇO, AÇO_DD)
        caixa(t, 50, 26, 56, 32, AÇO, AÇO_L, AÇO_DD)
        caixa(t, 52, 34, 55, 59, AÇO, AÇO_L, AÇO_DD)
        caixa(t, 48, 32, 59, 34, OURO, OURO_L, OURO_D)
        t.ret(53, 36, 53, 57, AÇO_D)
        caixa(t, 38, 6 + u, 44, 12 + u, ROXO_L, BRANCO, ROXO)
        for (x, y) in ((36, 4), (46, 4), (47, 10), (35, 11), (41, 2), (41, 15)):
            t.px(x, y + u, ROXO_L)
    else:
        caixa(t, 36, 24 + u, 44, 28 + u, AÇO_D, AÇO, AÇO_DD)
        caixa(t, 44, 26 + u, 48, 29 + u, OSSO, OSSO_L, OSSO_D)
        caixa(t, 47, 24 + u, 51, 31 + u, AÇO, AÇO_L, AÇO_DD)
        caixa(t, 48, 21 + u, 50, 34 + u, OURO, OURO_L, OURO_D)
        caixa(t, 51, 25 + u, 62, 29 + u, AÇO, AÇO_L, AÇO_DD)
        t.ret(52, 27 + u, 61, 27 + u, AÇO_D)
        t.px(63, 27 + u, AÇO_L)
    caixa(t, 30, 18 + u, 42, 28 + u, AÇO, AÇO_L, AÇO_DD)
    for (x, y) in ((34, 16), (38, 15), (41, 17)):
        t.ret(x, y + u, x, y + 3 + u, OSSO)
    t.ret(31, 22 + u, 41, 22 + u, OURO_D)
    # pescoço, crânio, mandíbula e coroa
    t.ret(28, 17 + u, 34, 21 + u, OSSO_D)
    caixa(t, 26, 5 + u, 38, 18 + u, OSSO, OSSO_L, OSSO_D, cantos=((26, 5 + u), (38, 5 + u)))
    caixa(t, 30, 18 + u, 38, 22 + u, OSSO_D, OSSO, OSSO_DD)
    for x in (31, 33, 35, 37):
        t.px(x, 19 + u, VISOR)
    t.ret(32, 9 + u, 37, 13 + u, VISOR)
    big = 2 if q in (4, 6) else 1
    t.ret(34, 10 + u, 36 + big - 1, 11 + u + (big - 1), OLHO_REI)
    t.ret(38, 14 + u, 38, 16 + u, OSSO_DD)
    t.ret(26, 3 + u, 38, 5 + u, OURO_D)
    t.ret(26, 3 + u, 38, 3 + u, OURO)
    for x in (27, 30, 33, 36):
        t.ret(x, 0 + u, x + 1, 2 + u, OURO)
        t.px(x, 0 + u, OURO_L)
    t.px(32, 4 + u, RUBI_L)
    img = t.imagem()
    return img


INIMIGOS = [
    ("esqueleto", "Esqueleto", esqueleto, 32, 6),
    ("morcego", "Morcego", morcego, 32, 6),
    ("fantasma", "Fantasma", fantasma, 32, 6),
    ("cultista", "Cultista", cultista, 32, 6),
    ("armadura", "Armadura Maldita", armadura, 32, 6),
    ("rei", "Rei Esquecido (chefe)", rei, 64, 7),
]


def main():
    os.makedirs(SAIDA, exist_ok=True)
    try:
        fonte = ImageFont.load_default(size=18)
    except TypeError:
        fonte = ImageFont.load_default()
    linhas = []
    for slug, nome, fn, tam, cols in INIMIGOS:
        folha = Image.new("RGBA", (tam * cols, tam), (0, 0, 0, 0))
        for q in range(cols):
            folha.paste(fn(q), (q * tam, 0))
        folha.save(os.path.join(SAIDA, f"{slug}_inim.png"))
        linhas.append((nome, folha, tam))
    esc, marg = 4, 12
    larg = 32 * 7 * esc + marg * 2
    alt = sum(24 + t * (2 if t == 64 else esc) + 16 for _, _, t in linhas) + marg * 2
    prev = Image.new("RGBA", (larg, alt), (26, 20, 24, 255))
    dr = ImageDraw.Draw(prev)
    y = marg
    for nome, folha, tam in linhas:
        e = 2 if tam == 64 else esc
        dr.text((marg, y), nome, fill=(232, 200, 120, 255), font=fonte)
        y += 24
        for c in range(folha.width // tam):
            dr.rectangle([marg + c * tam * e, y, marg + (c + 1) * tam * e - 1, y + tam * e - 1],
                         fill=(40, 32, 38, 255) if c % 2 == 0 else (46, 38, 44, 255))
        prev.alpha_composite(folha.resize((folha.width * e, folha.height * e), Image.NEAREST), (marg, y))
        y += tam * e + 16
    prev.convert("RGB").crop((0, 0, larg, y)).save(os.path.join(SAIDA, "preview_inimigos.png"))
    print("ok:", SAIDA)


if __name__ == "__main__":
    main()
