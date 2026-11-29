"""Efeitos visuais: faíscas, números de dano, golpes de espada, anéis e avisos de área."""
import math
import random

import pygame

from ui import fonte


class Efeitos:
    def __init__(self):
        self.particulas = []   # [x, y, vx, vy, vida, vmax, cor, tam, grav]
        self.textos = []       # [x, y, texto, cor, vida]
        self.arcos = []        # [x, y, ang, raio, arco, vida, cor]
        self.aneis = []        # [x, y, r0, r1, vida, vmax, cor, esp]
        self.avisos = []       # [x, y, raio, vida, vmax, cb, cor]
        self.quedas = []       # flechas caindo: [x, y, vida, vmax]

    # ---------- criação ----------
    def faiscas(self, x, y, cor, n=8, vel=1.6, vida=22, tam=2, grav=0.0):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            v = random.uniform(0.3, 1.0) * vel
            self.particulas.append([x, y, math.cos(a) * v, math.sin(a) * v,
                                    random.randint(vida // 2, vida), vida, cor, tam, grav])

    def brasas(self, x, y, cor=(255, 150, 50)):
        self.particulas.append([x, y, random.uniform(-0.15, 0.15), random.uniform(-0.5, -0.2),
                                random.randint(40, 80), 80, cor, 1, -0.002])

    def texto(self, x, y, s, cor=(255, 235, 200)):
        self.textos.append([x, y, s, cor, 34])

    def arco(self, x, y, ang, raio, arco, cor=(240, 240, 255), vida=9):
        self.arcos.append([x, y, ang, raio, arco, vida, cor])

    def anel(self, x, y, r0, r1, cor, vida=18, esp=2):
        self.aneis.append([x, y, r0, r1, vida, vida, cor, esp])

    def aviso(self, x, y, raio, tempo, cb, cor=(220, 40, 50)):
        self.avisos.append([x, y, raio, tempo, tempo, cb, cor])

    def queda(self, x, y, tempo):
        self.quedas.append([x, y, tempo, tempo])

    # ---------- lógica ----------
    def atualizar(self):
        for p in self.particulas:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += p[8]
            p[2] *= 0.96
            p[4] -= 1
        self.particulas = [p for p in self.particulas if p[4] > 0]
        for t in self.textos:
            t[1] -= 0.35
            t[4] -= 1
        self.textos = [t for t in self.textos if t[4] > 0]
        for a in self.arcos:
            a[5] -= 1
        self.arcos = [a for a in self.arcos if a[5] > 0]
        for a in self.aneis:
            a[4] -= 1
        self.aneis = [a for a in self.aneis if a[4] > 0]
        restantes = []
        for a in self.avisos:
            a[3] -= 1
            if a[3] <= 0:
                if a[5]:
                    a[5]()
            else:
                restantes.append(a)
        self.avisos = restantes
        for q in self.quedas:
            q[2] -= 1
        self.quedas = [q for q in self.quedas if q[2] > 0]

    # ---------- desenho ----------
    def desenhar(self, tela, cx, cy):
        for a in self.avisos:
            x, y, raio, vida, vmax, _, cor = a
            k = 1 - vida / vmax
            s = pygame.Surface((raio * 2 + 2, raio * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(s, cor + (int(40 + 70 * k),), (raio + 1, raio + 1), int(raio * (0.3 + 0.7 * k)))
            pygame.draw.circle(s, cor + (200,), (raio + 1, raio + 1), raio, 1)
            tela.blit(s, (x - raio - 1 - cx, y - raio - 1 - cy))
        for q in self.quedas:
            x, y, vida, vmax = q
            k = vida / vmax
            ya = y - k * 70
            pygame.draw.line(tela, (190, 150, 90), (x - cx, ya - cy - 8), (x - cx, ya - cy), 1)
            pygame.draw.line(tela, (240, 240, 240), (x - cx, ya - cy), (x - cx, ya - cy + 2), 1)
        for a in self.aneis:
            x, y, r0, r1, vida, vmax, cor, esp = a
            k = 1 - vida / vmax
            r = int(r0 + (r1 - r0) * k)
            if r > 0:
                s = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(s, cor + (int(230 * (1 - k)),), (r + 2, r + 2), r, esp)
                tela.blit(s, (x - r - 2 - cx, y - r - 2 - cy))
        for a in self.arcos:
            x, y, ang, raio, arco, vida, cor = a
            k = vida / 9
            pts = []
            n = 10
            for i in range(n + 1):
                t = ang - arco / 2 + arco * i / n
                pts.append((x - cx + math.cos(t) * raio, y - cy + math.sin(t) * raio))
            if len(pts) > 1:
                pygame.draw.lines(tela, cor, False, pts, 3 if k > 0.5 else 1)
                pts2 = [(px - math.cos(ang) * 3, py - math.sin(ang) * 3) for px, py in pts]
                pygame.draw.lines(tela, (150, 170, 230), False, pts2, 1)
        for p in self.particulas:
            x, y, _, _, vida, vmax, cor, tam, _ = p
            if vida < vmax * 0.25:
                cor = tuple(c // 2 for c in cor)
            tela.fill(cor, (int(x - cx), int(y - cy), tam, tam))
        for t in self.textos:
            x, y, s, cor, vida = t
            img = fonte(16).render(s, False, cor)
            sombra = fonte(16).render(s, False, (20, 8, 12))
            px, py = int(x - cx - img.get_width() / 2), int(y - cy)
            tela.blit(sombra, (px + 1, py + 1))
            tela.blit(img, (px, py))
