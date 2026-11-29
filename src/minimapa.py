"""Minimapa que vai sendo revelado conforme você explora a fase."""
import pygame

from config import LARGURA, TAM

LARG, ALT = 84, 52          # tamanho na tela
ESC = 2                     # pixels por bloco
POS = (LARGURA - LARG - 4, 30)


class Minimapa:
    def __init__(self, nivel):
        self.n = nivel
        self.surf = pygame.Surface((nivel.cols * ESC, nivel.lins * ESC), pygame.SRCALPHA)
        self.visto = set()
        self.ultimo = None
        self.base = pygame.Surface((LARG, ALT), pygame.SRCALPHA)

    def revelar(self, tx, ty, raio=7):
        if (tx, ty) == self.ultimo:
            return
        self.ultimo = (tx, ty)
        n = self.n
        for y in range(max(0, ty - raio), min(n.lins, ty + raio + 1)):
            for x in range(max(0, tx - raio), min(n.cols, tx + raio + 1)):
                if (x, y) in self.visto:
                    continue
                self.visto.add((x, y))
                t = (x, y)
                if t in n.paredes or t in n.pilares:
                    cor = (58, 46, 70) if t in n.paredes else (110, 96, 120)
                elif t in n.portas:
                    cor = (200, 130, 60)
                elif t in n.portal:
                    cor = (170, 110, 240)
                else:
                    cor = (104, 92, 116)
                self.surf.fill(cor, (x * ESC, y * ESC, ESC, ESC))

    def desenhar(self, tela, m, tempo):
        j = m.jogador
        tx, ty = j.rect.centerx // TAM, j.rect.bottom // TAM
        self.revelar(tx, ty)
        b = self.base
        b.fill((8, 6, 14, 170))
        cx, cy = tx * ESC, ty * ESC
        src = pygame.Rect(cx - LARG // 2, cy - ALT // 2, LARG, ALT)
        b.blit(self.surf, (0, 0), src)
        for (x, y) in self.n.portas_fechadas:
            px, py = x * ESC - src.x, y * ESC - src.y
            if 0 <= px < LARG and 0 <= py < ALT:
                b.fill((220, 60, 50), (px, py, ESC, ESC))

        def ponto(x, y, cor, tam=2):
            px, py = int(x / TAM * ESC - src.x), int(y / TAM * ESC - src.y)
            if 1 <= px < LARG - 1 and 1 <= py < ALT - 1:
                b.fill(cor, (px - tam // 2, py - tam // 2, tam, tam))
        if m.nivel.mercador:
            ponto(m.nivel.mercador[0] * TAM + 8, m.nivel.mercador[1] * TAM + 8, (250, 210, 70), 3)
        for bau in m.baus:
            if not bau.aberto:
                ponto(bau.x, bau.y, (255, 190, 40), 3)
        for e in m.inimigos:
            if e.vivo and (int(e.x) // TAM, int(e.y) // TAM) in self.visto:
                ponto(e.x, e.y, (240, 70, 70), 2)
        if (tempo // 20) % 2 == 0:
            ponto(j.rect.centerx, j.rect.bottom, (255, 255, 255), 3)
        pygame.draw.rect(b, (120, 100, 70), b.get_rect(), 1)
        tela.blit(b, POS)
