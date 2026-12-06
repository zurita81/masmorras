"""Projéteis: orbes dos inimigos e magias/flechas/espinhos do jogador."""
import math
import random

import pygame

_cache = {}

# paleta de cada elemento: (escuro, médio, claro). Armas com efeito soltam projéteis dessa cor.
ELEM = {"fogo": ((150, 30, 20), (255, 120, 40), (255, 235, 120)),
        "gelo": ((40, 100, 180), (130, 215, 255), (240, 252, 255)),
        "veneno": ((40, 90, 40), (130, 225, 80), (220, 255, 150)),
        "sangue": ((90, 10, 30), (215, 40, 65), (255, 150, 150)),
        "raio": ((190, 130, 20), (255, 225, 60), (255, 255, 210))}


def _tingir(img, elem):
    """Recolore um sprite pelo brilho de cada pixel, usando a paleta do elemento."""
    esc, med, cla = ELEM[elem]
    s = img.copy()
    w, h = s.get_size()
    for x in range(w):
        for y in range(h):
            r, g, b, a = s.get_at((x, y))
            if a == 0:
                continue
            lum = (r + g + b) / 765
            if lum < 0.5:
                k = lum / 0.5
                c = [esc[i] + (med[i] - esc[i]) * k for i in range(3)]
            else:
                k = (lum - 0.5) / 0.5
                c = [med[i] + (cla[i] - med[i]) * k for i in range(3)]
            s.set_at((x, y), (int(c[0]), int(c[1]), int(c[2]), a))
    return s


def sprite(tipo, elem=None):
    chave = (tipo, elem)
    if chave not in _cache:
        _cache[chave] = _tingir(_base(tipo), elem) if elem else _base(tipo)
    return _cache[chave]


def _base(tipo):
    if tipo in _cache:
        return _cache[tipo]
    if tipo == "orbe":       # inimigos
        s = pygame.Surface((9, 9), pygame.SRCALPHA)
        pygame.draw.circle(s, (70, 10, 110), (4, 4), 4)
        pygame.draw.circle(s, (190, 70, 230), (4, 4), 3)
        pygame.draw.circle(s, (255, 190, 255), (3, 3), 1)
    elif tipo == "magia":    # mago
        s = pygame.Surface((9, 9), pygame.SRCALPHA)
        pygame.draw.circle(s, (30, 70, 170), (4, 4), 4)
        pygame.draw.circle(s, (110, 190, 255), (4, 4), 3)
        pygame.draw.circle(s, (255, 255, 255), (4, 4), 1)
    elif tipo == "espinho":  # druida
        s = pygame.Surface((11, 5), pygame.SRCALPHA)
        pygame.draw.polygon(s, (30, 90, 40), [(0, 2), (8, 0), (10, 2), (8, 4)])
        pygame.draw.polygon(s, (130, 210, 90), [(2, 2), (8, 1), (9, 2), (8, 3)])
        pygame.draw.rect(s, (230, 250, 160), (8, 2, 2, 1))
    elif tipo == "flecha":   # arqueiro
        s = pygame.Surface((13, 5), pygame.SRCALPHA)
        pygame.draw.line(s, (170, 120, 70), (0, 2), (10, 2))
        pygame.draw.polygon(s, (230, 230, 240), [(9, 0), (12, 2), (9, 4)])
        pygame.draw.line(s, (240, 240, 240), (0, 0), (2, 2))
        pygame.draw.line(s, (240, 240, 240), (0, 4), (2, 2))
    else:
        s = pygame.Surface((3, 3))
    _cache[tipo] = s
    return s


class Proj:
    def __init__(self, x, y, vx, vy, dano, amigo, tipo, raio=3, vida=120, perfura=False,
                 tele=0.0, recuo=2.0):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.dano, self.amigo, self.tipo = dano, amigo, tipo
        self.raio, self.vida, self.perfura = raio, vida, perfura
        self.tele, self.recuo = tele, recuo
        self.acertou = set()
        self.gelo = 0
        self.vamp = 0
        self.fx = {}
        self.elem = None
        self.vivo = True
        self.tempo = 0

    def caixa(self):
        r = self.raio
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def atualizar(self, m):
        self.tempo += 1
        self.vida -= 1
        if self.vida <= 0:
            self.vivo = False
            return
        if self.tele and self.amigo:     # espinho do druida procura o inimigo mais perto
            alvo = m.inimigo_mais_perto(self.x, self.y, 120)
            if alvo:
                c = alvo.caixa().center
                ang = math.atan2(c[1] - self.y, c[0] - self.x)
                v = math.hypot(self.vx, self.vy)
                atual = math.atan2(self.vy, self.vx)
                d = (ang - atual + math.pi) % math.tau - math.pi
                atual += max(-self.tele, min(self.tele, d))
                self.vx, self.vy = math.cos(atual) * v, math.sin(atual) * v
        passos = max(1, int(math.hypot(self.vx, self.vy)))
        for _ in range(passos):
            self.x += self.vx / passos
            self.y += self.vy / passos
            if m.nivel.solido_em(self.x, self.y):
                self.vivo = False
                m.efeitos.faiscas(self.x, self.y, self._cor(), 5, 1.0, 14)
                return
            if self._bater(m):
                return
        self._rastro(m)

    def _rastro(self, m):
        """Cada elemento deixa um rastro diferente: fogo sobe, gelo brilha, veneno pinga, sangue cai, raio estala."""
        e = self.elem
        pt = m.efeitos.particulas   # [x, y, vx, vy, vida, vida_max, cor, tamanho, gravidade]
        if not e:
            if self.tempo % 3 == 0:
                pt.append([self.x, self.y, 0, 0, 10, 10, self._cor(), 1, 0])
            return
        esc, med, cla = ELEM[e]
        if e == "fogo":
            if self.tempo % 2 == 0:
                pt.append([self.x + random.uniform(-1, 1), self.y, random.uniform(-.2, .2), -0.35, 16, 16, random.choice((med, cla, esc)), 1, -0.01])
        elif e == "gelo":
            if self.tempo % 3 == 0:
                pt.append([self.x + random.uniform(-3, 3), self.y + random.uniform(-3, 3), 0, 0, 18, 18, random.choice((cla, med)), 1, 0])
        elif e == "veneno":
            if self.tempo % 3 == 0:
                pt.append([self.x, self.y, 0, 0.1, 18, 18, random.choice((med, esc)), 1, 0.04])
        elif e == "sangue":
            if self.tempo % 2 == 0:
                pt.append([self.x, self.y, random.uniform(-.2, .2), 0.2, 14, 14, random.choice((med, esc)), 1, 0.05])
        elif e == "raio":
            if self.tempo % 2 == 0:
                pt.append([self.x + random.uniform(-4, 4), self.y + random.uniform(-4, 4), 0, 0, 6, 6, random.choice((cla, med)), 1, 0])

    def _cor(self):
        if self.elem:
            return ELEM[self.elem][1]
        return {"orbe": (200, 90, 240), "magia": (120, 200, 255), "espinho": (130, 210, 90),
                "flecha": (230, 220, 200)}.get(self.tipo, (255, 255, 255))

    def _bater(self, m):
        cx = self.caixa()
        if self.amigo:
            for e in m.inimigos:
                if e.vivo and id(e) not in self.acertou and cx.colliderect(e.caixa()) and e.estado != "surgindo":
                    self.acertou.add(id(e))
                    if self.elem:
                        m.efeitos.faiscas(self.x, self.y, ELEM[self.elem][1], 7, 1.4, 16)
                        m.efeitos.faiscas(self.x, self.y, ELEM[self.elem][2], 3, 0.8, 10)
                    dx, dy = self.vx, self.vy
                    e.levar_dano(m, self.dano, (dx, dy), self.recuo)
                    if self.gelo:
                        e.preso = max(e.preso, self.gelo)
                    if self.fx:
                        e.aplicar(self.fx)
                    if self.vamp:
                        from armas import _heal
                        _heal(m, m.jogador, self.vamp)
                    if not self.perfura:
                        self.vivo = False
                        return True
        else:
            j = m.jogador
            if j.vivo and cx.colliderect(j.caixa):
                if j.escudo > 0:     # escudo do cavaleiro reflete
                    self.amigo = True
                    self.vx, self.vy = -self.vx * 1.2, -self.vy * 1.2
                    self.acertou = set()
                    m.efeitos.faiscas(self.x, self.y, (150, 200, 255), 6)
                    m.audio.tocar("acerto")
                    return False
                m.dano_jogador(self.dano, (self.x - self.vx * 4, self.y - self.vy * 4))
                self.vivo = False
                return True
        return False

    def desenhar(self, tela, cx, cy):
        img = sprite(self.tipo, self.elem if self.amigo else None)
        if self.tipo in ("espinho", "flecha"):
            ang = -math.degrees(math.atan2(self.vy, self.vx))
            img = pygame.transform.rotate(img, ang)
        elif self.tipo == "orbe" and self.tempo % 8 < 4:
            img = pygame.transform.scale(img, (8, 8))
        tela.blit(img, (self.x - img.get_width() / 2 - cx, self.y - img.get_height() / 2 - cy))
