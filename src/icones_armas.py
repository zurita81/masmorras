"""Ícones das armas: cada arma tem um desenho próprio (forma + cores do efeito), feito por código em pixel art 24x24."""
import math

import pygame

T = 24
ACO = ((196, 204, 216), (120, 130, 150), (70, 76, 92))      # lâmina clara, meio, sombra
OURO = ((255, 226, 120), (214, 160, 50), (140, 92, 30))
COURO = (96, 62, 40)
MADEIRA = ((150, 104, 62), (98, 64, 38))
FOGO = ((255, 220, 90), (255, 130, 40), (200, 50, 30))
VENENO = ((190, 255, 120), (90, 200, 70), (40, 110, 50))
SANGUE = ((255, 130, 130), (210, 40, 60), (120, 16, 36))
GELO = ((225, 250, 255), (120, 210, 245), (60, 130, 200))
RAIO = ((255, 255, 190), (255, 225, 70), (220, 160, 30))
ARCANO = ((230, 200, 255), (160, 110, 240), (90, 60, 170))
MATA = ((190, 240, 130), (100, 190, 80), (50, 120, 60))
OSSO = ((250, 244, 228), (214, 204, 180), (150, 140, 120))

# id da arma -> (forma, paleta, paleta de acento ou None)
DESENHOS = {
    # cavaleiro
    "base_cavaleiro": ("espada", ACO, None), "machado": ("machado", ACO, None), "lanca": ("lanca", ACO, OURO),
    "chama": ("espada", FOGO, FOGO), "peconha": ("espada", VENENO, VENENO), "cutelo": ("cutelo", SANGUE, SANGUE),
    "real": ("coroa", OURO, FOGO),
    # mago
    "base_mago": ("cajado", ARCANO, None), "gelido": ("cristal", GELO, GELO), "trovao": ("raio", RAIO, RAIO),
    "inferno": ("cajado", FOGO, FOGO), "peste": ("cajado", VENENO, VENENO), "tormenta": ("raio", GELO, RAIO),
    "sangrento": ("cajado", SANGUE, SANGUE),
    # druida
    "base_druida": ("ramo", MATA, None), "leque": ("ramo3", MATA, None), "veneno": ("ramo", VENENO, VENENO),
    "brasa": ("ramo3", FOGO, FOGO), "geada": ("ramo", GELO, GELO), "espinheiro": ("ramo5", VENENO, MATA),
    "sangue_v": ("ramo", SANGUE, SANGUE),
    # arqueiro
    "base_arqueiro": ("arco", MADEIRA, None), "longo": ("arcolongo", MADEIRA, OURO), "besta": ("besta", MADEIRA, ACO),
    "flamas": ("arco", MADEIRA, FOGO), "serpente": ("arco", MADEIRA, VENENO), "cacador": ("arcolongo", MADEIRA, SANGUE),
    "tripla": ("arco3", OURO, OURO),
    # metamorfo
    "base_metamorfo": ("garras", OSSO, None), "sangue": ("garras", SANGUE, SANGUE), "presas": ("presas", GELO, GELO),
    "ignea": ("garras", FOGO, FOGO), "toxina": ("garras", VENENO, VENENO), "rasgo": ("garras4", SANGUE, SANGUE),
    "alfa": ("garras4", GELO, SANGUE),
}

_cache = {}


def _lin(s, cor, a, b, w=1):
    pygame.draw.line(s, cor, a, b, w)


def _espada(s, p, ac, larga=False, curva=False):
    cl, cm, cs = p
    # lâmina na diagonal de (5,19) até (20,4)
    for i in range(0, 12):
        x, y = 8 + i, 16 - i
        w = 2 if not larga else 3
        if larga and 3 < i < 10:
            w = 4
        pygame.draw.line(s, cm, (x - 1, y + 1), (x + w - 2, y - w + 1) if False else (x, y), 1)
        pygame.draw.rect(s, cl, (x, y - 1, 2, 2))
        s.set_at((x - 1, y), cm)
        s.set_at((x, y + 1), cs)
        if larga and 3 < i < 10:
            s.set_at((x - 1, y + 1), cm)
            s.set_at((x, y + 2), cs)
            s.set_at((x + 1, y - 2), cl)
    pygame.draw.polygon(s, cl, [(20, 3), (21, 4), (19, 6)])
    # guarda e cabo
    g = OURO if ac is None else (ac[1], ac[2], ac[2])
    _lin(s, OURO[1], (4, 14), (9, 19), 2)
    _lin(s, OURO[0], (4, 13), (8, 17), 1)
    _lin(s, COURO, (7, 18), (3, 22), 2)
    pygame.draw.rect(s, OURO[1], (2, 21, 3, 3))
    if ac is not None:   # veios do efeito na lâmina
        for i in range(3, 11, 3):
            s.set_at((8 + i, 16 - i), ac[0])
            s.set_at((9 + i, 15 - i), ac[1])


def _machado(s, p, ac):
    cl, cm, cs = p
    _lin(s, MADEIRA[1], (5, 21), (17, 5), 3)
    _lin(s, MADEIRA[0], (4, 21), (16, 5), 1)
    pygame.draw.polygon(s, cm, [(12, 3), (21, 3), (22, 10), (16, 12), (15, 8)])
    pygame.draw.polygon(s, cl, [(13, 4), (20, 4), (21, 8), (16, 8)])
    _lin(s, cs, (22, 4), (22, 10), 1)
    pygame.draw.polygon(s, cm, [(11, 8), (7, 10), (11, 12)])
    pygame.draw.rect(s, OURO[1], (14, 9, 3, 3))


def _lanca(s, p, ac):
    cl, cm, cs = p
    _lin(s, MADEIRA[1], (3, 22), (18, 7), 2)
    _lin(s, MADEIRA[0], (3, 21), (17, 7), 1)
    pygame.draw.polygon(s, cl, [(21, 2), (23, 6), (19, 6), (17, 4)] if False else [(22, 1), (23, 7), (17, 9), (15, 3)])
    pygame.draw.polygon(s, cm, [(22, 2), (22, 6), (18, 7)])
    _lin(s, ac[1], (14, 11), (19, 6), 2)    # fita dourada
    _lin(s, ac[0], (13, 12), (16, 15), 1)


def _cutelo(s, p, ac):
    cl, cm, cs = p
    _lin(s, COURO, (3, 22), (9, 16), 3)
    pygame.draw.rect(s, OURO[1], (7, 15, 4, 3))
    pygame.draw.polygon(s, cs, [(9, 15), (12, 6), (22, 1), (23, 11), (15, 18)])
    pygame.draw.polygon(s, cm, [(10, 15), (13, 7), (21, 2), (22, 10), (15, 17)])
    pygame.draw.polygon(s, cl, [(13, 13), (14, 8), (20, 4), (20, 7)])
    pygame.draw.circle(s, cs, (17, 10), 2)     # furo do cutelo
    _lin(s, ac[0], (22, 3), (23, 10), 1)
    for k in range(3):   # gotas de sangue
        s.set_at((12 + k * 3, 19 + k % 2), ac[1])
    s.set_at((16, 21), ac[0])


def _coroa(s, p, ac):
    _espada(s, ACO, FOGO, larga=True)
    # guarda real e brilho dourado
    pygame.draw.polygon(s, p[1], [(2, 15), (4, 11), (6, 14), (8, 11), (10, 15), (9, 19), (3, 19)])
    pygame.draw.rect(s, p[0], (3, 15, 6, 2))
    s.set_at((6, 13), ac[0])
    pygame.draw.rect(s, (220, 40, 60), (5, 16, 2, 2))


def _cajado(s, p, ac, raio=False):
    cl, cm, cs = p
    _lin(s, MADEIRA[1], (4, 22), (16, 10), 3)
    _lin(s, MADEIRA[0], (3, 22), (15, 10), 1)
    pygame.draw.rect(s, OURO[1], (10, 13, 4, 2))
    pygame.draw.circle(s, cs, (18, 6), 5)
    pygame.draw.circle(s, cm, (18, 6), 4)
    pygame.draw.circle(s, cl, (17, 5), 2)
    s.set_at((16, 3), (255, 255, 255))
    for a in range(0, 360, 60):    # fagulhas em volta da gema
        r = math.radians(a)
        s.set_at((int(18 + math.cos(r) * 7), int(6 + math.sin(r) * 7)), cm)


def _cristal(s, p, ac):
    cl, cm, cs = p
    _lin(s, MADEIRA[1], (4, 22), (16, 11), 3)
    _lin(s, MADEIRA[0], (3, 22), (15, 11), 1)
    pygame.draw.polygon(s, cs, [(18, 0), (23, 6), (20, 14), (16, 14), (13, 6)])
    pygame.draw.polygon(s, cm, [(18, 1), (22, 6), (19, 12), (16, 7)])
    pygame.draw.polygon(s, cl, [(18, 1), (16, 7), (18, 10), (19, 4)])
    pygame.draw.rect(s, OURO[1], (13, 13, 5, 2))


def _raio(s, p, ac):
    cl, cm, cs = p
    _lin(s, MADEIRA[1], (4, 22), (15, 12), 3)
    _lin(s, MADEIRA[0], (3, 22), (14, 12), 1)
    pygame.draw.rect(s, OURO[1], (11, 13, 4, 2))
    pts = [(20, 0), (14, 7), (18, 7), (13, 15), (22, 5), (18, 5), (22, 0)]
    pygame.draw.polygon(s, ac[2], pts)
    pygame.draw.polygon(s, ac[1], [(20, 1), (15, 7), (19, 7), (14, 13), (21, 5), (17, 5), (21, 1)])
    pygame.draw.circle(s, p[1], (13, 12), 2)
    s.set_at((12, 11), p[0])


def _ramo(s, p, ac, espinhos=1):
    cl, cm, cs = p
    _lin(s, (92, 62, 40), (3, 22), (17, 8), 3)
    _lin(s, (130, 90, 56), (2, 22), (16, 8), 1)
    # galhos e folhas/espinhos
    pontas = {1: [(17, 8, 21, 2)], 3: [(17, 8, 21, 2), (17, 8, 23, 8), (17, 8, 14, 1)],
              5: [(17, 8, 21, 2), (17, 8, 23, 8), (17, 8, 14, 1), (13, 12, 20, 14), (11, 13, 8, 7)]}[espinhos]
    for (a, b, c, d) in pontas:
        _lin(s, (92, 62, 40), (a, b), (c, d), 1)
        pygame.draw.polygon(s, cm, [(c - 2, d), (c, d - 2), (c + 2, d), (c, d + 2)])
        s.set_at((c, d - 1), cl)
        s.set_at((c, d + 1), cs)
    if espinhos == 1:
        pygame.draw.circle(s, cm, (19, 5), 3)
        pygame.draw.circle(s, cl, (18, 4), 1)
    for k in range(3):
        s.set_at((6 + k * 3, 19 - k * 3 - 1), cm)


def _arco(s, p, ac, longo=False, triplo=False):
    cl, cm = p[0], p[1]
    cor = cl if triplo else MADEIRA[0]
    sombra = OURO[2] if triplo else MADEIRA[1]
    alt = 11 if longo else 9
    cx, cy = 10, 12
    pts = []
    for i in range(-alt, alt + 1):
        pts.append((cx + int(6 * math.cos(i / alt * 1.3)) + (3 if longo else 0) - 2, cy + int(i * (1.0 if longo else 1.15))))
    for a, b in zip(pts, pts[1:]):
        _lin(s, sombra, (a[0] + 1, a[1]), (b[0] + 1, b[1]), 2)
        _lin(s, cor, a, b, 1)
    _lin(s, (235, 235, 240), pts[0], pts[-1], 1)    # corda
    # flecha(s)
    pontas = [(0, 0)] if not triplo else [(0, -5), (0, 0), (0, 5)]
    for (ox, oy) in pontas:
        _lin(s, MADEIRA[0], (pts[0][0] + 1, 12 + oy), (20, 12 + oy // 2 - 2 * (oy != 0) * (1 if oy < 0 else -1) if False else 12 + oy), 1)
        pygame.draw.polygon(s, ACO[0] if ac is None or ac is OURO else ac[1],
                            [(23, 12 + oy), (19, 10 + oy), (19, 14 + oy)])
        pygame.draw.rect(s, (200, 60, 60), (pts[0][0] + 2, 11 + oy, 2, 3))
    if ac is not None and ac not in (OURO, ACO):   # fita do efeito no arco
        for i in range(-4, 5, 4):
            s.set_at((pts[len(pts) // 2 + i][0] - 1, pts[len(pts) // 2 + i][1]), ac[0])
            s.set_at((pts[len(pts) // 2 + i][0] - 2, pts[len(pts) // 2 + i][1]), ac[1])


def _besta(s, p, ac):
    pygame.draw.rect(s, MADEIRA[1], (4, 10, 17, 4))
    pygame.draw.rect(s, MADEIRA[0], (4, 10, 17, 2))
    pygame.draw.polygon(s, MADEIRA[1], [(3, 10), (0, 14), (6, 14)])
    # arcos de aço
    _lin(s, ac[2], (17, 2), (21, 12), 3)
    _lin(s, ac[2], (17, 22), (21, 12), 3)
    _lin(s, ac[0], (16, 2), (20, 12), 1)
    _lin(s, ac[0], (16, 22), (20, 12), 1)
    _lin(s, (235, 235, 240), (17, 2), (12, 12), 1)
    _lin(s, (235, 235, 240), (17, 22), (12, 12), 1)
    pygame.draw.polygon(s, ACO[0], [(23, 12), (18, 10), (18, 14)])
    _lin(s, MADEIRA[0], (12, 12), (18, 12), 1)


def _garras(s, p, ac, n=3, curva=1):
    cl, cm, cs = p
    for i in range(n):
        ox = 4 + i * (13 // (n - 1))
        # garra curva (foice): nasce larga em cima e termina em ponta curvada
        pts = [(ox + int(5 * math.sin(t / 19 * 1.6)) - t // 6, 1 + t) for t in range(0, 21)]
        for k, (x, y) in enumerate(pts):
            w = 4 if k < 7 else 3 if k < 13 else 2 if k < 18 else 1
            pygame.draw.rect(s, cs, (x - w // 2 + 1, y, w, 1))
            pygame.draw.rect(s, cm, (x - w // 2, y, w, 1))
            s.set_at((x - w // 2, y), cl)
    pygame.draw.rect(s, cs, (1, 0, 22, 2))     # pulso
    pygame.draw.rect(s, cm, (1, 0, 22, 1))
    if ac is not None:
        for i in range(5):
            s.set_at((3 + i * 4, 1), ac[0])


def _presas(s, p, ac):
    cl, cm, cs = p
    for (cx, inv) in ((7, 0), (17, 0)):
        pygame.draw.polygon(s, cs, [(cx - 5, 2), (cx + 5, 2), (cx + 1, 21)])
        pygame.draw.polygon(s, cm, [(cx - 4, 2), (cx + 4, 2), (cx + 1, 18)])
        pygame.draw.polygon(s, cl, [(cx - 3, 3), (cx, 3), (cx, 14)])
    for x in (4, 10, 14, 20):
        s.set_at((x, 22), ac[0])
        s.set_at((x + 1, 21), ac[1])


FORMAS = {
    "espada": lambda s, p, a: _espada(s, p, a),
    "machado": _machado, "lanca": _lanca, "cutelo": _cutelo, "coroa": _coroa,
    "cajado": _cajado, "cristal": _cristal, "raio": _raio,
    "ramo": lambda s, p, a: _ramo(s, p, a, 1), "ramo3": lambda s, p, a: _ramo(s, p, a, 3),
    "ramo5": lambda s, p, a: _ramo(s, p, a, 5),
    "arco": lambda s, p, a: _arco(s, p, a), "arcolongo": lambda s, p, a: _arco(s, p, a, longo=True),
    "arco3": lambda s, p, a: _arco(s, p, a, triplo=True), "besta": _besta,
    "garras": lambda s, p, a: _garras(s, p, a, 3), "garras4": lambda s, p, a: _garras(s, p, a, 4),
    "presas": _presas,
}


def icone(classe, id_):
    """Surface 24x24 com o desenho da arma (com contorno escuro). Guarda em cache."""
    chave = (classe, id_)
    if chave in _cache:
        return _cache[chave]
    d = DESENHOS.get(id_) or DESENHOS.get(f"{id_}_{classe}") or DESENHOS.get(f"base_{classe}")
    s = pygame.Surface((T, T), pygame.SRCALPHA)
    try:
        forma, pal, ac = d
        FORMAS[forma](s, pal, ac)
    except Exception:
        pygame.draw.line(s, (200, 200, 210), (4, 20), (20, 4), 3)
    # contorno escuro de 1 px
    m = pygame.mask.from_surface(s)
    sil = m.to_surface(setcolor=(18, 10, 20, 255), unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface((T + 2, T + 2), pygame.SRCALPHA)
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(sil, (dx, dy))
    out.blit(s, (1, 1))
    _cache[chave] = out
    return out
