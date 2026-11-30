"""Peças de interface em pixel art: textos, botões, corações, painéis."""
import pygame

OURO = (232, 200, 120)
OURO_ESC = (176, 138, 64)
BRANCO = (240, 232, 220)
CINZA = (150, 140, 150)
SANGUE = (190, 40, 56)
FUNDO_BOTAO = (30, 22, 34)

_fontes = {}
_desl = {}   # deslocamento vertical que alinha o topo das letras ao da fonte antiga
_cache_grande = {}


def fonte(tam):
    f = _fontes.get(tam)
    if f is None:
        # VT323 (fonte pixel, licença OFL): nítida e legível em tamanhos pequenos
        try:
            import recursos
            f = pygame.font.Font(recursos.caminho("fontes", "VT323-Regular.ttf"), max(12, 2 * round(tam * 0.86 / 2)))
        except Exception:
            f = pygame.font.Font(None, tam)
        _fontes[tam] = f
        try:
            topo = f.render("H", False, (255, 255, 255)).get_bounding_rect().top
            _desl[tam] = topo - round(tam * 0.06)
        except Exception:
            _desl[tam] = 0
    return f


def texto(tela, s, pos, cor=OURO, tam=18, centro=False, sombra=True, direita=False):
    f = fonte(tam)
    img = f.render(s, False, cor)
    x, y = pos
    y -= _desl.get(tam, 0)
    if centro:
        x -= img.get_width() // 2
    elif direita:
        x -= img.get_width()
    if sombra:
        tela.blit(f.render(s, False, (10, 6, 10)), (x + 1, y + 1))
    tela.blit(img, (x, y))
    return img.get_width()


def texto_grande(s, tam, escala, cor_cima, cor_baixo, borda=(14, 8, 16)):
    """Título "chunky": texto pequeno ampliado sem suavização, com degradê e contorno."""
    chave = (s, tam, escala, cor_cima, cor_baixo, borda)
    if chave in _cache_grande:
        return _cache_grande[chave]
    base = fonte(tam).render(s, False, (255, 255, 255)).convert_alpha()
    base = pygame.transform.scale(base, (base.get_width() * escala, base.get_height() * escala))
    w, h = base.get_size()
    grad = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        k = y / max(1, h - 1)
        c = tuple(int(cor_cima[i] + (cor_baixo[i] - cor_cima[i]) * k) for i in range(3))
        pygame.draw.line(grad, c, (0, y), (w, y))
    grad.blit(base, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    sombra = pygame.Surface((w, h), pygame.SRCALPHA)
    sombra.blit(base, (0, 0))
    sombra.fill(borda + (255,), special_flags=pygame.BLEND_RGBA_MULT)
    saida = pygame.Surface((w + 2 * escala + 2, h + 2 * escala + 2), pygame.SRCALPHA)
    e = escala
    for dx in (-e, 0, e):
        for dy in (-e, 0, e, 2 * e):
            if dx or dy:
                saida.blit(sombra, (e + 1 + dx, e + 1 + dy))
    saida.blit(grad, (e + 1, e + 1))
    _cache_grande[chave] = saida
    return saida


def painel(tela, rect, selecionado=False, alfa=235):
    """Moldura de pedra escura com borda dourada e cantos chanfrados."""
    r = pygame.Rect(rect)
    s = pygame.Surface(r.size, pygame.SRCALPHA)
    cor = OURO if selecionado else (92, 76, 86)
    miolo = FUNDO_BOTAO + (alfa,)
    s.fill(miolo)
    pygame.draw.rect(s, cor, s.get_rect(), 1)
    pygame.draw.rect(s, (60, 48, 62) if not selecionado else OURO_ESC,
                     s.get_rect().inflate(-4, -4), 1)
    for cx, cy in ((0, 0), (r.w - 1, 0), (0, r.h - 1), (r.w - 1, r.h - 1)):
        s.set_at((cx, cy), (0, 0, 0, 0))
    tela.blit(s, r.topleft)


def botao(tela, rect, rotulo, selecionado=False, ativo=True, tam=22):
    painel(tela, rect, selecionado)
    r = pygame.Rect(rect)
    cor = (OURO if selecionado else BRANCO) if ativo else (100, 92, 100)
    texto(tela, rotulo, (r.centerx, r.centery - tam // 4 - 1), cor, tam, centro=True)
    if selecionado:
        for lado in (-1, 1):
            x = r.x + 9 if lado < 0 else r.right - 10
            pts = [(x, r.centery - 4), (x, r.centery + 4), (x + 5 * (-lado), r.centery)]
            pygame.draw.polygon(tela, OURO, pts)


# ---------- ícones ----------
_CORACAO = (
    ".OOO.OOO.",
    "OXXXOXXXO",
    "OXXXXXXXO",
    "OXXXXXXXO",
    ".OXXXXXO.",
    "..OXXXO..",
    "...OXO...",
    "....O....",
)
_icones = {}


def coracao(estado):
    """estado: 0 vazio, 1 meio, 2 cheio."""
    if estado in _icones:
        return _icones[estado]
    s = pygame.Surface((9, 8), pygame.SRCALPHA)
    for y, linha in enumerate(_CORACAO):
        for x, c in enumerate(linha):
            if c == "O":
                s.set_at((x, y), (50, 8, 18))
            elif c == "X":
                cheio = estado == 2 or (estado == 1 and x <= 4)
                cor = (214, 44, 64) if cheio else (64, 26, 38)
                if cheio and (x, y) in ((1, 1), (2, 1), (1, 2)):
                    cor = (255, 150, 150)
                s.set_at((x, y), cor)
    _icones[estado] = s
    return s


def moeda_icone():
    if "moeda" in _icones:
        return _icones["moeda"]
    s = pygame.Surface((8, 8), pygame.SRCALPHA)
    pygame.draw.circle(s, (92, 60, 8), (4, 4), 4)
    pygame.draw.circle(s, (244, 200, 60), (4, 4), 3)
    pygame.draw.rect(s, (255, 240, 150), (2, 2, 2, 2))
    pygame.draw.rect(s, (200, 150, 30), (4, 5, 2, 1))
    _icones["moeda"] = s
    return s


def barra(tela, rect, frac, cor, fundo=(30, 20, 30), borda=(150, 120, 70)):
    r = pygame.Rect(rect)
    pygame.draw.rect(tela, fundo, r)
    if frac > 0:
        pygame.draw.rect(tela, cor, (r.x, r.y, max(1, int(r.w * frac)), r.h))
        pygame.draw.line(tela, tuple(min(255, c + 70) for c in cor), (r.x, r.y),
                         (r.x + max(1, int(r.w * frac)) - 1, r.y))
    pygame.draw.rect(tela, borda, r, 1)


def escurecer(tela, alfa):
    s = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
    s.fill((0, 0, 0, alfa))
    tela.blit(s, (0, 0))
