"""Projéteis: orbes dos inimigos e magias/flechas/espinhos do jogador."""
import math

import pygame

_cache = {}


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
        if self.tempo % 3 == 0:
            m.efeitos.particulas.append([self.x, self.y, 0, 0, 10, 10, self._cor(), 1, 0])

    def _cor(self):
        return {"orbe": (200, 90, 240), "magia": (120, 200, 255), "espinho": (130, 210, 90),
                "flecha": (230, 220, 200)}.get(self.tipo, (255, 255, 255))

    def _bater(self, m):
        cx = self.caixa()
        if self.amigo:
            for e in m.inimigos:
                if e.vivo and id(e) not in self.acertou and cx.colliderect(e.caixa()) and e.estado != "surgindo":
                    self.acertou.add(id(e))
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
        img = _base(self.tipo)
        if self.tipo in ("espinho", "flecha"):
            ang = -math.degrees(math.atan2(self.vy, self.vx))
            img = pygame.transform.rotate(img, ang)
        elif self.tipo == "orbe" and self.tempo % 8 < 4:
            img = pygame.transform.scale(img, (8, 8))
        tela.blit(img, (self.x - img.get_width() / 2 - cx, self.y - img.get_height() / 2 - cy))
