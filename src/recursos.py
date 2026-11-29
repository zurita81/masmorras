"""Carrega imagens e outros arquivos da pasta assets/."""
import os

import pygame

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(RAIZ, "assets")

DIRECOES = ("baixo", "cima", "lado")


def caminho(*partes):
    return os.path.join(ASSETS, *partes)


_cache_topo = {}


def carregar_topo(slug, tam=32, colunas=6, skin=0):
    """Lê assets/sprites/<slug>_topo.png (3 linhas: baixo, cima, lado).

    Devolve {"baixo": [6 quadros], "cima": [...], "lado": [...], "lado_esq": [...]}.
    Quadros 0-3 = andando, 4-5 = parado.
    """
    chave = (slug, skin)
    if chave in _cache_topo:
        return _cache_topo[chave]
    folha = pygame.image.load(caminho("sprites", f"{slug}_topo.png")).convert_alpha()
    if skin:
        from dados import SKINS
        base = slug if slug != "lobo" else "metamorfo"
        folha = _recolorir(folha, SKINS[base][skin][2])
    quadros = {}
    for linha, nome in enumerate(DIRECOES):
        quadros[nome] = [folha.subsurface((c * tam, linha * tam, tam, tam)).copy()
                         for c in range(colunas)]
    quadros["lado_esq"] = [pygame.transform.flip(q, True, False) for q in quadros["lado"]]
    _cache_topo[chave] = quadros
    return quadros


def _recolorir(folha, perm):
    """Troca os canais de cor (ex.: vermelho vira azul) para criar uma skin."""
    nova = folha.copy()
    w, h = nova.get_size()
    for y in range(h):
        for x in range(w):
            c = nova.get_at((x, y))
            if c.a:
                v = (c.r, c.g, c.b)
                nova.set_at((x, y), (v[perm[0]], v[perm[1]], v[perm[2]], c.a))
    return nova
