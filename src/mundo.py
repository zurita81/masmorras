"""O mundo de uma fase: jogador, inimigos, salas que trancam, itens, luz e câmera."""
import math
import random

import pygame

import armas
import inimigos as ini
import recursos
from camera import Camera
from classes import CLASSES, NOMES_FASES
from config import ALTURA, LARGURA, TAM
from efeitos import Efeitos
from jogador import Jogador
from nivel import Nivel


class Item:
    def __init__(self, tipo, x, y, vx=0.0, vy=0.0):
        self.tipo, self.x, self.y = tipo, x, y
        self.vx, self.vy = vx, vy
        self.t = random.randint(0, 60)
        self.vivo = True
        self.atraido = False

    def atualizar(self, m):
        self.t += 1
        j = m.jogador
        jx, jy = j.rect.centerx, j.rect.bottom - 4
        if abs(self.vx) > 0.05 or abs(self.vy) > 0.05:
            nx, ny = self.x + self.vx, self.y + self.vy
            if not m.nivel.solido_em(nx, ny):
                self.x, self.y = nx, ny
            self.vx *= 0.9
            self.vy *= 0.9
        d = math.hypot(jx - self.x, jy - self.y)
        if self.tipo == "moeda" and d < 46 and j.vivo:
            self.atraido = True
        if self.atraido and d > 1:
            self.x += (jx - self.x) / d * 2.4
            self.y += (jy - self.y) / d * 2.4
        if d < 9 and j.vivo:
            if self.tipo == "moeda":
                m.sessao.moedas += 1
                m.sessao.pontos += 5
                m.audio.tocar("moeda")
                self.vivo = False
            elif j.vida < j.vida_max:
                j.vida = min(j.vida_max, j.vida + 2)
                m.efeitos.texto(jx, jy - 18, "+1", (120, 255, 140))
                m.efeitos.faiscas(jx, jy - 6, (255, 120, 140), 8, 1.2, 20)
                m.audio.tocar("moeda")
                self.vivo = False

    def desenhar(self, tela, cx, cy):
        x, y = int(self.x - cx), int(self.y - cy)
        pygame.draw.ellipse(tela, (20, 14, 22), (x - 3, y - 1, 7, 3))
        if self.tipo == "moeda":
            larg = abs(math.cos(self.t / 9)) * 3 + 1
            pygame.draw.ellipse(tela, (150, 100, 20), (x - larg - 1, y - 7, larg * 2 + 2, 7))
            pygame.draw.ellipse(tela, (250, 205, 70), (x - larg, y - 7, larg * 2, 6))
            tela.fill((255, 245, 170), (x - 1, y - 6, 1, 2))
        else:
            from ui import coracao
            bob = int(math.sin(self.t / 12) * 2)
            tela.blit(coracao(2), (x - 4, y - 11 + bob))


class Mundo:
    def __init__(self, fase, sessao, audio):
        self.fase, self.sessao, self.audio = fase, sessao, audio
        self.nivel = Nivel(recursos.caminho("niveis", f"{fase}.txt"))
        x, y = self.nivel.inicio
        self.jogador = Jogador(x, y, sessao.personagem)
        j = self.jogador
        j.vida_max, j.vida = sessao.vida_max, sessao.vida
        j.esp_cd_max = j.esp_cd = CLASSES[sessao.personagem]["esp_recarga"] // 3
        self.camera = Camera(self.nivel.largura_px, self.nivel.altura_px)
        self.camera.centralizar(j.rect)
        self.inimigos, self.proj, self.itens = [], [], []
        self.efeitos = Efeitos()
        self.tremor = 0
        self.tempo = 0
        self.fim = None            # None | "morreu" | "fase" | "jogo"
        self.fim_t = 0
        self.regiao_ativa = None
        self.chefe = None
        self.titulo_t = 150
        self.cortina = 0
        self._luz = self._criar_luzes()
        for letra, tx, ty in self.nivel.itens:
            self.itens.append(Item("coracao", tx * TAM + 8, ty * TAM + 12))

    # ---------- consultas ----------
    def inimigo_mais_perto(self, x, y, raio):
        melhor, md = None, raio
        for e in self.inimigos:
            if not e.vivo or e.estado == "surgindo":
                continue
            c = e.caixa().center
            d = math.hypot(c[0] - x, c[1] - y)
            if d < md:
                melhor, md = e, d
        return melhor

    def surgir(self, tipo, x, y, regiao):
        e = ini.Inimigo(tipo, x, y, regiao)
        self.inimigos.append(e)
        self.efeitos.faiscas(x, y - 6, (170, 70, 220), 8, 1.2, 18)
        return e

    # ---------- eventos do jogo ----------
    def dano_jogador(self, dano, origem):
        j = self.jogador
        if not j.vivo or j.invul > 0 or j.escudo > 0:
            return
        j.vida -= dano
        j.invul, j.flash = 80, 10
        self.tremor = max(self.tremor, 6)
        self.audio.tocar("dano")
        self.efeitos.faiscas(j.peito[0], j.peito[1], (210, 40, 60), 9, 1.8, 20)
        self.efeitos.texto(j.peito[0], j.peito[1] - 20, f"-{max(1, dano // 2) if dano > 1 else '½'}",
                           (255, 110, 110))
        dx, dy = j.rect.centerx - origem[0], j.rect.centery - origem[1]
        n = math.hypot(dx, dy) or 1
        j.vx, j.vy = dx / n * 3.2, dy / n * 3.2
        if j.vida <= 0:
            j.vida = 0
            j.vivo = False
            self.fim_t = 110
            self.audio.tocar("derrota")
            self.efeitos.faiscas(j.peito[0], j.peito[1], (200, 40, 60), 26, 2.2, 36)

    def matou(self, e):
        c = e.caixa()
        cor = ini.SANGUE_COR[e.tipo]
        self.efeitos.faiscas(c.centerx, c.centery, cor, 16, 2.0, 28, 2)
        self.efeitos.anel(c.centerx, c.centery, 2, 16, cor, 10, 1)
        self.sessao.pontos += e.d["pontos"]
        self.tremor = max(self.tremor, 3 if e.tipo != "rei" else 16)
        n = 3 if e.tipo == "rei" else 1
        if e.tipo == "rei":
            n = 14
        for _ in range(n):
            if e.tipo == "rei" or random.random() < 0.6:
                a = random.random() * math.tau
                self.itens.append(Item("moeda", c.centerx, c.centery, math.cos(a) * 1.8, math.sin(a) * 1.8))
        if e.tipo != "rei" and random.random() < 0.07:
            self.itens.append(Item("coracao", c.centerx, c.centery, 0.5, 0.5))
        if e.tipo == "rei":
            self.audio.tocar("vitoria")
            for o in self.inimigos:
                if o is not e and o.vivo:
                    o.vivo = False
                    self.matou_simples(o)
            self.proj = [p for p in self.proj if p.amigo]
            self.fim = "jogo"
            self.fim_t = 200

    def matou_simples(self, e):
        c = e.caixa()
        self.efeitos.faiscas(c.centerx, c.centery, ini.SANGUE_COR[e.tipo], 10, 1.6, 22)

    # ---------- salas ----------
    def _checar_salas(self):
        j = self.jogador
        tx, ty = j.rect.centerx // TAM, (j.rect.bottom - 3) // TAM
        idx = self.nivel.regiao_de.get((tx, ty))
        if idx is not None and self.regiao_ativa is None:
            reg = self.nivel.regioes[idx]
            if reg["estado"] == "dormindo" and reg["spawns"]:
                longe = all(max(abs(tx - px), abs(ty - py)) >= 2 for px, py in reg["portas"])
                if longe:
                    self._ativar(idx, reg)
        if self.regiao_ativa is not None:
            reg = self.nivel.regioes[self.regiao_ativa]
            if not any(e.vivo and e.regiao == self.regiao_ativa for e in self.inimigos):
                reg["estado"] = "limpa"
                self.nivel.abrir(reg["portas"])
                self.audio.tocar("sala_abre")
                self.regiao_ativa = None
                cx, cy = j.rect.centerx, j.rect.bottom
                for p in reg["portas"]:
                    self.efeitos.faiscas(p[0] * TAM + 8, p[1] * TAM + 8, (230, 190, 90), 6, 1.0, 16)

    def _ativar(self, idx, reg):
        reg["estado"] = "ativa"
        self.regiao_ativa = idx
        self.nivel.fechar(reg["portas"])
        self.audio.tocar("sala_fecha")
        self.tremor = max(self.tremor, 4)
        for letra, tx, ty in reg["spawns"]:
            e = ini.criar(letra, tx * TAM + 8, ty * TAM + 12, idx)
            if e.tipo == "rei":
                self.chefe = e
                self.audio.tocar("chefe")
            self.inimigos.append(e)
            self.efeitos.anel(e.x, e.y - 4, 2, 18 if e.tipo != "rei" else 36, (170, 70, 220), 40, 1)

    def portal_aberto(self):
        if not self.nivel.portal:
            return False
        idx = self.nivel.regiao_de.get(self.nivel.portal[0])
        reg = self.nivel.regioes[idx]
        return reg["estado"] != "ativa" and not (reg["spawns"] and reg["estado"] == "dormindo")

    # ---------- ciclo ----------
    def atualizar(self, entrada):
        self.tempo += 1
        j = self.jogador
        if self.tremor > 0:
            self.tremor -= 1
        if j.vivo and self.fim != "jogo":
            j.atualizar(entrada, self.nivel)
            if j.deu_passo:
                self.audio.tocar("passo")
            if entrada.especial:
                armas.especial(self, j)
            if entrada.atacar and j.recarga <= 0:
                armas.atacar(self, j)
            if j.tempo_lobo > 0:
                j.tempo_lobo -= 1
                if j.tempo_lobo == 0:
                    armas.voltar_metamorfo(self, j)
        elif not j.vivo:
            self.fim_t -= 1
            if self.fim_t <= 0:
                self.fim = "morreu"
        else:   # venceu o chefe: o herói só respira
            j.atualizar(type(entrada)(), self.nivel)
            self.fim_t -= 1
            self.cortina = min(1.0, self.cortina + 1 / 150) if self.fim_t < 150 else 0
        self.sessao.vida = j.vida
        if j.vivo and self.fim is None:
            self._checar_salas()
        for e in self.inimigos:
            if e.vivo:
                e.atualizar(self)
        self.inimigos = [e for e in self.inimigos if e.vivo]
        for p in self.proj:
            p.atualizar(self)
        self.proj = [p for p in self.proj if p.vivo]
        for it in self.itens:
            it.atualizar(self)
        self.itens = [i for i in self.itens if i.vivo]
        self.efeitos.atualizar()
        # tochas soltam brasas
        if self.tempo % 12 == 0 and self.nivel.tochas:
            tx, ty = random.choice(self.nivel.tochas)
            self.efeitos.brasas(tx * TAM + 8, ty * TAM + 4)
        # portal
        if self.fim is None and j.vivo and self.nivel.portal_rect and self.fase != "1-4":
            if self.portal_aberto() and j.rect.colliderect(self.nivel.portal_rect):
                self.fim = "fase"
                self.audio.tocar("vitoria")
        if self.fim == "jogo" and self.fim_t <= 0:
            pass
        self.camera.seguir(j.rect)
        if self.titulo_t > 0:
            self.titulo_t -= 1

    @property
    def terminou(self):
        return self.fim_t <= 0 and self.fim == "jogo"

    # ---------- luz ----------
    def _criar_luzes(self):
        def grad(r, a):
            s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            for i in range(r, 0, -2):
                k = i / r
                pygame.draw.circle(s, (255, 255, 255, int(a * (1 - k) ** 0.8)), (r, r), i)
            return s

        def brilho(r, cor):
            s = pygame.Surface((r * 2, r * 2))
            for i in range(r, 0, -2):
                k = 1 - i / r
                pygame.draw.circle(s, tuple(int(c * k * k) for c in cor), (r, r), i)
            return s
        return dict(jogador=grad(130, 200), tocha=[grad(r, 170) for r in (60, 64, 58)],
                    brilho=brilho(46, (70, 34, 8)))

    def _iluminar(self, tela, cx, cy):
        escuro = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        escuro.fill((8, 5, 16, 120))
        j = self.jogador
        L = self._luz
        px, py = j.rect.centerx - cx, j.rect.bottom - 12 - cy
        escuro.blit(L["jogador"], (px - 130, py - 130), special_flags=pygame.BLEND_RGBA_SUB)
        for (tx, ty) in self.nivel.tochas:
            x, y = tx * TAM + 8 - cx, ty * TAM + 10 - cy
            if -80 < x < LARGURA + 80 and -80 < y < ALTURA + 80:
                img = L["tocha"][(self.tempo // 6 + tx) % 3]
                r = img.get_width() // 2
                tela.blit(L["brilho"], (x - 46, y - 40), special_flags=pygame.BLEND_RGB_ADD)
                escuro.blit(img, (x - r, y - r), special_flags=pygame.BLEND_RGBA_SUB)
        # inimigos e projéteis também iluminam um pouco
        for p in self.proj:
            x, y = int(p.x - cx), int(p.y - cy)
            escuro.blit(L["tocha"][2], (x - 58, y - 58), special_flags=pygame.BLEND_RGBA_SUB)
        tela.blit(escuro, (0, 0))

    # ---------- desenho ----------
    def desenhar(self, tela):
        sx = sy = 0
        if self.tremor > 0:
            sx, sy = random.randint(-1, 1) * min(3, self.tremor), random.randint(-1, 1) * min(3, self.tremor)
        cx, cy = self.camera.ix + sx, self.camera.iy + sy
        tela.fill((10, 8, 12))
        n = self.nivel
        n.desenhar(tela, cx, cy)
        n.desenhar_tochas(tela, cx, cy, self.tempo)
        n.desenhar_portas(tela, cx, cy)
        self._desenhar_portal(tela, cx, cy)
        for it in self.itens:
            it.desenhar(tela, cx, cy)
        fila = []
        for (x, y) in n.pilares:
            if -TAM < x * TAM - cx < LARGURA and -40 < y * TAM - cy < ALTURA + 40:
                fila.append(((y + 1) * TAM, "p", (x, y)))
        for e in self.inimigos:
            fila.append((e.y, "e", e))
        j = self.jogador
        if j.vivo:
            fila.append((j.rect.bottom, "j", j))
        fila.sort(key=lambda t: t[0])
        for _, k, o in fila:
            if k == "p":
                self._pilar(tela, o[0] * TAM - cx, o[1] * TAM - cy)
            else:
                o.desenhar(tela, cx, cy)
        if j.vivo and j.escudo > 0:
            r = 17 + int(math.sin(self.tempo / 4) * 1.5)
            s = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (120, 180, 255, 60), (r + 1, r + 1), r)
            pygame.draw.circle(s, (190, 225, 255, 200), (r + 1, r + 1), r, 2)
            tela.blit(s, (j.peito[0] - r - 1 - cx, j.peito[1] - r - 1 - cy))
        for p in self.proj:
            p.desenhar(tela, cx, cy)
        self.efeitos.desenhar(tela, cx, cy)
        self._iluminar(tela, cx, cy)
        if self.cortina > 0:
            s = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            s.fill((255, 255, 255, int(255 * self.cortina)))
            tela.blit(s, (0, 0))

    _pil_img = None

    def _pilar(self, tela, x, y):
        if Mundo._pil_img is None:
            s = pygame.Surface((TAM, 32), pygame.SRCALPHA)
            pygame.draw.rect(s, (28, 22, 30), (1, 29, 14, 3))              # sombra
            pygame.draw.rect(s, (90, 76, 86), (1, 24, 14, 6))               # base
            pygame.draw.rect(s, (120, 104, 114), (1, 24, 14, 1))
            pygame.draw.rect(s, (96, 82, 92), (3, 6, 10, 19))               # fuste
            pygame.draw.rect(s, (130, 114, 124), (3, 6, 2, 19))
            pygame.draw.rect(s, (62, 50, 62), (11, 6, 2, 19))
            for ly in (10, 15, 20):
                pygame.draw.line(s, (70, 58, 70), (3, ly), (12, ly))
            pygame.draw.rect(s, (112, 96, 106), (0, 2, 16, 5))              # capitel
            pygame.draw.rect(s, (146, 128, 138), (0, 2, 16, 1))
            pygame.draw.rect(s, (60, 48, 60), (0, 6, 16, 1))
            Mundo._pil_img = s
        tela.blit(Mundo._pil_img, (x, y - 16))

    def _desenhar_portal(self, tela, cx, cy):
        r = self.nivel.portal_rect
        if not r:
            return
        aberto = self.portal_aberto()
        c = (r.centerx - cx, r.centery - cy)
        if aberto:
            for i in range(4):
                a = self.tempo / 14 + i * 1.57
                rr = 14 - i * 3
                pygame.draw.ellipse(tela, [(60, 20, 120), (110, 50, 190), (170, 110, 240), (230, 200, 255)][i],
                                    (c[0] - rr, c[1] - rr * 0.8 + math.sin(a) * 1.5, rr * 2, rr * 1.6), 0)
            if self.tempo % 6 == 0:
                self.efeitos.faiscas(r.centerx + random.randint(-10, 10), r.centery + 8, (190, 140, 255), 1, 0.6, 20, 1, -0.02)
        else:
            pygame.draw.ellipse(tela, (36, 28, 44), (c[0] - 14, c[1] - 11, 28, 22))
            pygame.draw.ellipse(tela, (70, 56, 80), (c[0] - 14, c[1] - 11, 28, 22), 1)
