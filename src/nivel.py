"""Masmorra vista de cima: lê o mapa em texto, desenha chão/paredes e responde colisões.

Visão 3/4: paredes que têm chão logo abaixo mostram a "frente" de tijolos;
as demais mostram só o "topo" escuro.
"""
import math
import random

import pygame

from config import TAM

# paleta de pedra sombria
CHAO_A, CHAO_B = (50, 42, 52), (45, 37, 47)
JUNTA = (34, 28, 36)
MUSGO = (62, 98, 56)
FRENTE = (84, 70, 80)
FRENTE_LUZ = (118, 101, 112)
FRENTE_SOMBRA = (54, 43, 54)
MASSA = (46, 36, 47)
TOPO = (28, 22, 31)
TOPO_BORDA = (56, 46, 58)


TEMAS = {   # capítulo -> paleta (capítulo 2: cidade afogada e gelada)
    "1": None,
    "2": dict(CHAO_A=(34, 52, 68), CHAO_B=(30, 46, 62), JUNTA=(20, 32, 46), MUSGO=(80, 170, 170),
              FRENTE=(66, 100, 124), FRENTE_LUZ=(120, 176, 200), FRENTE_SOMBRA=(40, 66, 86),
              MASSA=(30, 50, 70), TOPO=(14, 22, 36), TOPO_BORDA=(44, 74, 96)),
}
_PADRAO = {k: v for k, v in globals().items() if k in ("CHAO_A", "CHAO_B", "JUNTA", "MUSGO", "FRENTE", "FRENTE_LUZ",
                                                        "FRENTE_SOMBRA", "MASSA", "TOPO", "TOPO_BORDA")}


def _aplicar_tema(cap):
    """Troca a paleta global (só existe uma fase ativa por vez)."""
    g = globals()
    g.update(_PADRAO)
    if TEMAS.get(cap):
        g.update(TEMAS[cap])


class Nivel:
    def __init__(self, caminho, capitulo="1"):
        self.capitulo = capitulo
        _aplicar_tema(capitulo)
        with open(caminho, encoding="utf-8") as f:
            linhas = [l.rstrip("\r\n") for l in f if l.strip() and not l.startswith(";")]
        self.cols = len(linhas[0])
        self.lins = len(linhas)
        for i, l in enumerate(linhas):
            if len(l) != self.cols:
                raise ValueError(f"{caminho}: a linha {i + 1} tem {len(l)} colunas "
                                 f"(esperado {self.cols})")
        self.largura_px = self.cols * TAM
        self.altura_px = self.lins * TAM
        self.paredes = set()      # paredes de verdade (desenhadas como parede)
        self.pilares = set()      # sólidos, mas desenhados como colunas
        self.tochas = []          # (tx, ty)
        self.portas = set()       # (tx, ty) de todas as portas
        self.portas_fechadas = set()
        self.portal = []          # tiles do portal de saída
        self.spawns = []          # (letra, tx, ty)
        self.itens = []           # (letra, tx, ty)
        self.mercador = None      # (tx, ty)
        self.lores_def = []       # pergaminhos fixos (páginas secretas)
        self.rachaduras = set()   # paredes rachadas: escondem uma sala secreta
        self.baus_def = []        # (letra, tx, ty): C baú comum, N baú mímico
        self.inicio = (TAM * 2, TAM * 3)  # (x do centro, y dos pés)
        for y, linha in enumerate(linhas):
            for x, c in enumerate(linha):
                if c == "W":
                    self.rachaduras.add((x, y))
                    self.paredes.add((x, y))
                elif c in "#t":
                    self.paredes.add((x, y))
                    if c == "t":
                        self.tochas.append((x, y))
                elif c == "o":
                    self.pilares.add((x, y))
                elif c == "D":
                    self.portas.add((x, y))
                elif c == "X":
                    self.portal.append((x, y))
                elif c == "P":
                    self.inicio = (x * TAM + TAM // 2, y * TAM + TAM // 2 + 6)
                elif c in "sbgcaRKwmyekq":
                    self.spawns.append((c, x, y))
                elif c == "M":
                    self.mercador = (x, y)
                elif c in "CN":
                    self.baus_def.append((c, x, y))
                elif c == "L":
                    self.lores_def.append((x, y))
                elif c == "h":
                    self.itens.append((c, x, y))
        self.solidos = self.paredes | self.pilares
        self._achar_regioes()
        self.imagem = self._pre_desenhar()
        self._portao = self._desenhar_portao()
        self.portal_rect = None
        if self.portal:
            xs = [p[0] for p in self.portal]
            ys = [p[1] for p in self.portal]
            self.portal_rect = pygame.Rect(min(xs) * TAM, min(ys) * TAM,
                                           (max(xs) - min(xs) + 1) * TAM,
                                           (max(ys) - min(ys) + 1) * TAM)

    # ---------- regiões (salas e corredores) ----------
    def _achar_regioes(self):
        self.regiao_de = {}   # tile -> índice
        self.regioes = []     # dict(tiles, spawns, portas, estado)
        for y in range(self.lins):
            for x in range(self.cols):
                t = (x, y)
                if t in self.solidos or t in self.portas or t in self.regiao_de:
                    continue
                idx = len(self.regioes)
                fila, tiles = [t], {t}
                self.regiao_de[t] = idx
                while fila:
                    cx, cy = fila.pop()
                    for v in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if (0 <= v[0] < self.cols and 0 <= v[1] < self.lins and v not in self.solidos
                                and v not in self.portas and v not in self.regiao_de):
                            self.regiao_de[v] = idx
                            tiles.add(v)
                            fila.append(v)
                self.regioes.append(dict(tiles=tiles, spawns=[], portas=set(), estado="dormindo"))
        for letra, x, y in self.spawns:
            self.regioes[self.regiao_de[(x, y)]]["spawns"].append((letra, x, y))
        for (x, y) in self.portas:
            for v in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if v in self.regiao_de:
                    self.regioes[self.regiao_de[v]]["portas"].add((x, y))

    def fechar(self, portas):
        self.portas_fechadas |= set(portas)

    def abrir(self, portas):
        self.portas_fechadas -= set(portas)

    # ---------- colisões ----------
    def paredes_em(self, rect):
        x0, x1 = rect.left // TAM, (rect.right - 1) // TAM
        y0, y1 = rect.top // TAM, (rect.bottom - 1) // TAM
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                t = (tx, ty)
                if t in self.solidos or t in self.portas_fechadas or not (
                        0 <= tx < self.cols and 0 <= ty < self.lins):
                    yield pygame.Rect(tx * TAM, ty * TAM, TAM, TAM)

    def solido_em(self, x, y):
        t = (int(x) // TAM, int(y) // TAM)
        return t in self.solidos or t in self.portas_fechadas

    # ---------- desenho ----------
    def _tem_frente(self, x, y):
        """Parede com chão logo abaixo (dentro do mapa) mostra a face de tijolos."""
        return ((x, y + 1) not in self.paredes) and (y + 1 < self.lins)

    def _pre_desenhar(self):
        img = pygame.Surface((self.largura_px, self.altura_px))
        for y in range(self.lins):
            for x in range(self.cols):
                if (x, y) in self.paredes:
                    tile = self._frente(x, y) if self._tem_frente(x, y) else self._topo(x, y)
                else:
                    tile = self._chao(x, y)
                img.blit(tile, (x * TAM, y * TAM))
                if (x, y) in self.rachaduras:
                    self._rachar(img, x, y)
        self._decorar(img)
        return img

    def _rachar(self, img, x, y):
        """Pinta rachaduras claras numa parede: é o sinal de que dá para quebrá-la."""
        px, py = x * TAM, y * TAM
        cor = (190, 170, 120)
        sombra = (24, 14, 20)
        for (a, b, c, d) in ((8, 1, 6, 5), (6, 5, 10, 8), (10, 8, 7, 12), (7, 12, 9, 15), (6, 5, 2, 7)):
            pygame.draw.line(img, sombra, (px + a + 1, py + b), (px + c + 1, py + d), 1)
            pygame.draw.line(img, cor, (px + a, py + b), (px + c, py + d), 1)

    def quebrar(self, x, y):
        """Quebra a parede rachada (x, y) e redesenha o tile e os vizinhos."""
        t = (x, y)
        if t not in self.rachaduras:
            return
        self.rachaduras.discard(t)
        self.paredes.discard(t)
        self.solidos.discard(t)
        for v in (t, (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            vx, vy = v
            if not (0 <= vx < self.cols and 0 <= vy < self.lins) or v in self.portas:
                continue
            if v in self.paredes:
                tile = self._frente(vx, vy) if self._tem_frente(vx, vy) else self._topo(vx, vy)
            else:
                tile = self._chao(vx, vy)
            self.imagem.blit(tile, (vx * TAM, vy * TAM))
            if v in self.rachaduras:
                self._rachar(self.imagem, vx, vy)

    def _decorar(self, img):
        """Detalhes estáticos pintados uma vez no mapa: ossos, sangue, poças, entulho, teias, estandartes,
        correntes, grades, tapetes das salas especiais e o círculo de runas do chefe."""
        rng = random.Random(len(self.paredes) * 31 + self.cols)
        chao = [(x, y) for y in range(self.lins) for x in range(self.cols)
                if (x, y) not in self.paredes and (x, y) not in self.portas]
        ocupados = set(self.tochas)

        def alfa(w, h):
            return pygame.Surface((w, h), pygame.SRCALPHA)

        # tapetes: sala do mercador e salas com baús
        tapetes = []
        if self.mercador:
            tapetes.append((self.mercador[0] - 3, self.mercador[1] - 1, 7, 3))
        if self.baus_def:
            linhas = {}
            for _l, bx, by in self.baus_def:
                linhas.setdefault(by, []).append(bx)
            for by, xs in linhas.items():
                tapetes.append((min(xs) - 1, by - 1, max(xs) - min(xs) + 3, 3))
        for tx, ty, tw, th in tapetes:
            r = pygame.Rect(tx * TAM, ty * TAM, tw * TAM, th * TAM)
            tap = alfa(r.w, r.h)
            tap.fill((120, 28, 40, 215))
            pygame.draw.rect(tap, (212, 168, 70, 235), tap.get_rect(), 2)
            pygame.draw.rect(tap, (212, 168, 70, 150), tap.get_rect().inflate(-8, -8), 1)
            for k in range(6, r.w - 6, 8):
                pygame.draw.polygon(tap, (212, 168, 70, 170), [(k, r.h // 2 - 3), (k + 3, r.h // 2), (k, r.h // 2 + 3), (k - 3, r.h // 2)])
            for k in range(0, r.w, 3):
                tap.fill((212, 168, 70, 255), (k, 0, 1, 3))
                tap.fill((212, 168, 70, 255), (k, r.h - 3, 1, 3))
            img.blit(tap, r.topleft)
        # círculo de runas do chefe
        for letra, sx, sy in self.spawns:
            if letra == "R":
                cx, cy = sx * TAM + 8, sy * TAM + 8
                rr = alfa(150, 150)
                for raio, a in ((68, 120), (52, 90), (34, 130)):
                    pygame.draw.circle(rr, (150, 30, 50, a), (75, 75), raio, 2)
                for k in range(16):
                    ang = k * math.pi / 8
                    x1, y1 = 75 + math.cos(ang) * 52, 75 + math.sin(ang) * 52
                    x2, y2 = 75 + math.cos(ang) * 66, 75 + math.sin(ang) * 66
                    pygame.draw.line(rr, (190, 50, 70, 150), (x1, y1), (x2, y2), 2)
                    pygame.draw.circle(rr, (220, 70, 90, 170), (int(75 + math.cos(ang + 0.2) * 43), int(75 + math.sin(ang + 0.2) * 43)), 1)
                pygame.draw.polygon(rr, (170, 40, 60, 110), [(75 + math.cos(a_) * 34, 75 + math.sin(a_) * 34) for a_ in (-math.pi / 2, math.pi / 6, 5 * math.pi / 6)], 1)
                img.blit(rr, (cx - 75, cy - 75))
        # decalques no chão
        for (x, y) in chao:
            if (x, y) in ocupados:
                continue
            r = rng.random()
            px, py = x * TAM, y * TAM
            if r < 0.030:      # ossos
                d = alfa(TAM, TAM)
                ox, oy = rng.randint(2, 6), rng.randint(3, 9)
                pygame.draw.line(d, (190, 180, 160, 230), (ox, oy), (ox + 7, oy + rng.randint(-2, 3)), 1)
                pygame.draw.line(d, (150, 140, 125, 230), (ox, oy + 1), (ox + 7, oy + 2), 1)
                d.fill((215, 205, 185, 235), (ox - 1, oy - 1, 2, 2))
                d.fill((215, 205, 185, 235), (ox + 7, oy, 2, 2))
                if rng.random() < 0.3:   # caveira
                    pygame.draw.circle(d, (200, 192, 172, 240), (ox + 3, oy + 5), 3)
                    d.fill((30, 24, 34, 255), (ox + 2, oy + 5, 1, 1))
                    d.fill((30, 24, 34, 255), (ox + 4, oy + 5, 1, 1))
                img.blit(d, (px, py))
            elif r < 0.055:    # mancha de sangue seca
                d = alfa(TAM, TAM)
                cx, cy = rng.randint(5, 10), rng.randint(5, 10)
                for _ in range(5):
                    pygame.draw.circle(d, (92, 18, 28, rng.randint(90, 150)), (cx + rng.randint(-3, 3), cy + rng.randint(-3, 3)), rng.randint(1, 3))
                img.blit(d, (px, py))
            elif r < 0.070:    # poça d'água
                d = alfa(TAM, TAM)
                pygame.draw.ellipse(d, (40, 70, 110, 120), (2, 4, 12, 8))
                pygame.draw.ellipse(d, (90, 130, 180, 90), (4, 5, 6, 3))
                d.fill((190, 220, 255, 150), (5, 6, 2, 1))
                img.blit(d, (px, py))
            elif r < 0.095:    # entulho
                d = alfa(TAM, TAM)
                for _ in range(rng.randint(2, 4)):
                    sx, sy = rng.randint(2, 12), rng.randint(2, 12)
                    pygame.draw.rect(d, (80, 72, 84, 255), (sx, sy, 3, 2))
                    d.fill((110, 102, 116, 255), (sx, sy, 3, 1))
                img.blit(d, (px, py))
        # paredes: estandartes, correntes, grades, teias, caveiras
        for (x, y) in list(self.paredes):
            if not self._tem_frente(x, y) or (x, y) in ocupados:
                continue
            r = rng.random()
            px, py = x * TAM, y * TAM
            if r < 0.07:       # estandarte
                pygame.draw.rect(img, (110, 24, 38), (px + 4, py + 1, 8, 12))
                pygame.draw.polygon(img, (110, 24, 38), [(px + 4, py + 13), (px + 8, py + 10), (px + 12, py + 13)])
                pygame.draw.rect(img, (212, 168, 70), (px + 3, py, 10, 1))
                pygame.draw.polygon(img, (212, 168, 70), [(px + 8, py + 3), (px + 10, py + 6), (px + 8, py + 9), (px + 6, py + 6)], 1)
            elif r < 0.12:     # correntes
                for k in range(1, 13, 3):
                    pygame.draw.ellipse(img, (70, 66, 78), (px + 3, py + k, 3, 3), 1)
                    pygame.draw.ellipse(img, (70, 66, 78), (px + 10, py + k + 1, 3, 3), 1)
            elif r < 0.16:     # grade de ferro
                pygame.draw.rect(img, (14, 10, 18), (px + 3, py + 3, 10, 10))
                for k in (5, 8, 11):
                    pygame.draw.line(img, (88, 84, 96), (px + k, py + 3), (px + k, py + 12))
                pygame.draw.rect(img, (88, 84, 96), (px + 3, py + 3, 10, 10), 1)
            elif r < 0.20:     # caveira encravada
                pygame.draw.circle(img, (188, 180, 160), (px + 8, py + 7), 3)
                img.fill((24, 18, 28), (px + 6, py + 7, 1, 2))
                img.fill((24, 18, 28), (px + 9, py + 7, 1, 2))
                img.fill((188, 180, 160), (px + 6, py + 10, 5, 2))
        for (x, y) in chao:   # teias nos cantos
            if (x - 1, y) in self.paredes and (x, y - 1) in self.paredes and rng.random() < 0.7:
                for k in range(1, 8):
                    img.fill((190, 190, 205), (x * TAM + k, y * TAM, 1, 1)) if k % 2 else None
                pygame.draw.line(img, (170, 170, 190), (x * TAM, y * TAM), (x * TAM + 7, y * TAM + 7))
                pygame.draw.line(img, (150, 150, 170), (x * TAM + 7, y * TAM), (x * TAM, y * TAM + 7))
                pygame.draw.arc(img, (150, 150, 170), (x * TAM - 6, y * TAM - 6, 12, 12), -math.pi / 2, 0)

    def _chao(self, x, y):
        rng = random.Random(x * 7919 + y * 104729)
        s = pygame.Surface((TAM, TAM))
        s.fill(CHAO_A if (x + y) % 2 == 0 else CHAO_B)
        for px in range(TAM):
            for py in range(TAM):
                if rng.random() < 0.10:
                    base = s.get_at((px, py))
                    d = rng.choice((-6, 6))
                    s.set_at((px, py), (base.r + d, base.g + d, base.b + d))
        pygame.draw.line(s, JUNTA, (0, TAM - 1), (TAM - 1, TAM - 1))
        pygame.draw.line(s, JUNTA, (TAM - 1, 0), (TAM - 1, TAM - 1))
        if rng.random() < 0.06:  # rachadura
            x0, y0 = rng.randint(3, 9), rng.randint(3, 9)
            pygame.draw.lines(s, JUNTA, False, [(x0, y0), (x0 + 3, y0 + 2), (x0 + 4, y0 + 5)])
        if rng.random() < 0.05:  # musgo
            for _ in range(7):
                s.set_at((rng.randint(2, 13), rng.randint(2, 13)), MUSGO)
        if (x, y - 1) in self.paredes and self._tem_frente(x, y - 1):  # sombra da parede
            sombra = pygame.Surface((TAM, 1), pygame.SRCALPHA)
            for i, alfa in enumerate((110, 85, 60, 40, 22)):
                sombra.fill((0, 0, 0, alfa))
                s.blit(sombra, (0, i))
        return s

    def _frente(self, x, y):
        rng = random.Random(x * 31337 + y * 7)
        s = pygame.Surface((TAM, TAM))
        s.fill(FRENTE)
        for px in range(TAM):
            for py in range(TAM):
                if rng.random() < 0.12:
                    base = s.get_at((px, py))
                    d = rng.choice((-8, 8))
                    s.set_at((px, py), (base.r + d, base.g + d, base.b + d))
        for ly in (7, 15):
            pygame.draw.line(s, MASSA, (0, ly), (TAM - 1, ly))
        pygame.draw.line(s, MASSA, (7, 0), (7, 6))
        pygame.draw.line(s, MASSA, (3 if y % 2 else 12, 8), (3 if y % 2 else 12, 14))
        pygame.draw.line(s, FRENTE_LUZ, (0, 0), (TAM - 1, 0))
        pygame.draw.line(s, FRENTE_SOMBRA, (0, 14), (TAM - 1, 14))
        return s

    def _topo(self, x, y):
        rng = random.Random(x * 4241 + y * 99991)
        s = pygame.Surface((TAM, TAM))
        s.fill(TOPO)
        for px in range(TAM):
            for py in range(TAM):
                if rng.random() < 0.08:
                    s.set_at((px, py), (36, 29, 39))
        if (x, y - 1) not in self.paredes:  # borda de luz onde a pedra encontra o fundo
            pygame.draw.line(s, TOPO_BORDA, (0, 0), (TAM - 1, 0))
        return s

    def desenhar(self, tela, cam_x, cam_y):
        tela.blit(self.imagem, (-cam_x, -cam_y))

    # ---------- elementos dinâmicos ----------
    def _desenhar_portao(self):
        s = pygame.Surface((TAM, TAM))
        s.fill((26, 20, 30))
        pygame.draw.rect(s, (70, 56, 62), (0, 0, TAM, 3))
        pygame.draw.rect(s, (70, 56, 62), (0, TAM - 3, TAM, 3))
        for bx in (2, 7, 12):
            pygame.draw.rect(s, (96, 82, 78), (bx, 0, 3, TAM))
            pygame.draw.line(s, (150, 130, 112), (bx, 0), (bx, TAM - 1))
            pygame.draw.line(s, (40, 30, 34), (bx + 2, 0), (bx + 2, TAM - 1))
        pygame.draw.line(s, (120, 56, 40), (0, 8), (TAM, 8), 2)
        return s

    def desenhar_portas(self, tela, cx, cy):
        for (x, y) in self.portas_fechadas:
            tela.blit(self._portao, (x * TAM - cx, y * TAM - cy))

    def desenhar_tochas(self, tela, cx, cy, tempo):
        for (x, y) in self.tochas:
            px, py = x * TAM - cx, y * TAM - cy
            if -TAM < px < 480 and -TAM < py < 270:
                f = (tempo // 5 + x * 3) % 4
                pygame.draw.rect(tela, (60, 44, 40), (px + 6, py + 7, 4, 7))     # suporte
                pygame.draw.rect(tela, (30, 22, 24), (px + 5, py + 6, 6, 2))
                h = (5, 6, 5, 4)[f]
                fria = self.capitulo == "2"   # chama azul na cidade gelada
                pygame.draw.polygon(tela, (40, 120, 230) if fria else (230, 90, 30), [(px + 5, py + 6), (px + 8, py + 6 - h - 2), (px + 11, py + 6)])
                pygame.draw.polygon(tela, (130, 220, 255) if fria else (255, 190, 70), [(px + 6, py + 6), (px + 8, py + 6 - h), (px + 10, py + 6)])
                pygame.draw.rect(tela, (225, 250, 255) if fria else (255, 245, 180), (px + 7, py + 4, 2, 2))
