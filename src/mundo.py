"""O mundo de uma fase: jogador, inimigos, salas que trancam, itens, luz e câmera."""
import math
import random

import pygame

import armas
import salvar
import inimigos as ini
import recursos
from camera import Camera
from classes import CLASSES, NOMES_FASES
from config import ALTURA, LARGURA, TAM
from efeitos import Efeitos
from jogador import Jogador
from dados import ARMAS, ITENS_LOJA
from minimapa import Minimapa
from nivel import Nivel
from ui import fonte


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
        if self.tipo in ("moeda", "gema") and d < 46 and j.vivo:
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
            elif self.tipo == "gema":
                m.sessao.gemas += 1
                m.efeitos.texto(jx, jy - 18, "+1 gema", (130, 210, 255))
                m.efeitos.faiscas(jx, jy - 6, (130, 210, 255), 8, 1.2, 20)
                m.audio.tocar("beno")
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
        elif self.tipo == "gema":
            bob = int(math.sin(self.t / 10) * 2)
            pts = [(x, y - 11 + bob), (x + 4, y - 7 + bob), (x, y - 2 + bob), (x - 4, y - 7 + bob)]
            pygame.draw.polygon(tela, (40, 90, 190), pts)
            pygame.draw.polygon(tela, (130, 210, 255), [(x, y - 10 + bob), (x + 2, y - 7 + bob), (x, y - 4 + bob), (x - 2, y - 7 + bob)])
            tela.fill((255, 255, 255), (x - 1, y - 9 + bob, 1, 2))
        else:
            from ui import coracao
            bob = int(math.sin(self.t / 12) * 2)
            tela.blit(coracao(2), (x - 4, y - 11 + bob))


class Mundo:
    def __init__(self, fase, sessao, audio):
        self.fase, self.sessao, self.audio = fase, sessao, audio
        self.nivel = Nivel(recursos.caminho("niveis", f"{fase}.txt"))
        x, y = self.nivel.inicio
        self.jogador = Jogador(x, y, sessao.personagem, sessao.skin, sessao.vel_mult)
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
        self.parada = 0
        self.combo = 0
        self.combo_t = 0
        self.dano_t = 0
        self.baus = []
        self.aviso_txt, self.aviso_t = "", 0
        self.minimapa = Minimapa(self.nivel)
        self.abrir_loja = False
        self.merc_perto = False
        rng = random.Random(hash(fase) & 0xffff)
        self.estoque = [[k, False] for k in rng.sample(list(ITENS_LOJA), 3)]
        self._vig = None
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
        self.dano_t = 22
        self.parada = 4
        self.audio.tocar("dano_" + j.personagem)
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
        self.combo = self.combo + 1 if self.combo_t > 0 else 1
        self.combo_t = 150
        self.sessao.pontos += e.d["pontos"] * max(1, min(self.combo, 8))
        self.parada = 12 if e.tipo == "rei" else 3
        self.audio.tocar("morte_inimigo")
        if self.sessao.vamp and random.random() < self.sessao.vamp and self.jogador.vida < self.jogador.vida_max:
            self.jogador.vida = min(self.jogador.vida_max, self.jogador.vida + 1)
            self.efeitos.texto(c.centerx, c.top - 14, "+½", (120, 255, 140))
        if random.random() < (0.07 if e.tipo != "rei" else 0):
            self.itens.append(Item("gema", c.centerx, c.centery, 0.6, 0.6))
        if e.tipo == "rei":
            for _ in range(10):
                a = random.random() * math.tau
                self.itens.append(Item("gema", c.centerx, c.centery, math.cos(a) * 2, math.sin(a) * 2))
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
                if reg.get("onda2"):
                    for letra, tx, ty in reg.pop("onda2"):
                        e = ini.criar(letra, tx * TAM + 8, ty * TAM + 12, self.regiao_ativa)
                        self.inimigos.append(e)
                        self.efeitos.anel(e.x, e.y - 4, 2, 18, (170, 70, 220), 40, 1)
                    self.audio.tocar("onda")
                    self.aviso_txt, self.aviso_t = "Segunda onda!", 100
                    return
                reg["estado"] = "limpa"
                self.nivel.abrir(reg["portas"])
                self.audio.tocar("sala_abre")
                if len(reg["spawns"]) >= 3 and "R" not in [s[0] for s in reg["spawns"]] and random.random() < 0.55:
                    xs = [t[0] for t in reg["tiles"]]
                    ys = [t[1] for t in reg["tiles"]]
                    alvo = (sum(xs) // len(xs), sum(ys) // len(ys))
                    livre = min((t for t in reg["tiles"] if t not in self.nivel.pilares),
                                key=lambda t: abs(t[0] - alvo[0]) + abs(t[1] - alvo[1]))
                    self.baus.append(Bau(livre[0] * TAM + 8, livre[1] * TAM + 13))
                    self.efeitos.anel(livre[0] * TAM + 8, livre[1] * TAM + 8, 2, 22, (255, 200, 70), 30, 2)
                    self.aviso_txt, self.aviso_t = "Um baú apareceu!", 90
                self.sessao.gemas += 1 if random.random() < 0.5 else 0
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
        sp = reg["spawns"]
        if len(sp) >= 3 and all(s[0] != "R" for s in sp):
            extra = random.sample(sp, max(1, int(len(sp) * 0.7)))
            reg["onda2"] = [(l, x, y) for (l, x, y) in extra if all(
                math.hypot(x * TAM - self.jogador.rect.centerx, y * TAM - self.jogador.rect.bottom) > 60 for _ in (0,))]
            reg["onda2"] = reg["onda2"] or extra[:1]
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
        if self.dano_t > 0:
            self.dano_t -= 1
        if self.aviso_t > 0:
            self.aviso_t -= 1
        if self.combo_t > 0:
            self.combo_t -= 1
            if self.combo_t == 0:
                self.combo = 0
        if self.parada > 0:     # "hit stop": o jogo congela um instante ao acertar, dá peso aos golpes
            self.parada -= 1
            self.efeitos.atualizar()
            return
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
        self._interagir()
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

    def _interagir(self):
        j = self.jogador
        if not j.vivo:
            return
        jx, jy = j.rect.centerx, j.rect.bottom - 4
        for b in self.baus:
            if not b.aberto and math.hypot(b.x - jx, b.y - 4 - jy) < 14:
                self._abrir_bau(b)
        mp = self.nivel.mercador
        if mp:
            d = math.hypot(mp[0] * TAM + 8 - jx, mp[1] * TAM + 14 - jy)
            if d < 22 and not self.merc_perto and self.regiao_ativa is None:
                self.abrir_loja = True
                self.merc_perto = True
            elif d > 48:
                self.merc_perto = False

    def _abrir_bau(self, b):
        b.aberto = True
        j = self.jogador
        self.audio.tocar("beno")
        self.efeitos.faiscas(b.x, b.y - 8, (255, 220, 90), 14, 1.8, 26)
        r = random.random()
        outras = [a for a in ARMAS[self.sessao.personagem] if a[0] not in ("base", self.sessao.arma)]
        if r < 0.4 and outras:
            a = random.choice(outras)
            self.sessao.set_arma(a[0])
            self.aviso_txt, self.aviso_t = f"Arma encontrada: {a[1]}!", 180
        elif r < 0.75:
            for _ in range(random.randint(8, 14)):
                ang = random.random() * math.tau
                self.itens.append(Item("moeda", b.x, b.y - 6, math.cos(ang) * 1.8, math.sin(ang) * 1.8))
            self.aviso_txt, self.aviso_t = "Tesouro!", 100
        else:
            self.itens.append(Item("coracao", b.x, b.y - 6, 0.6, 0.6))
            for _ in range(2):
                self.itens.append(Item("gema", b.x, b.y - 6, random.uniform(-1.5, 1.5), random.uniform(-1.5, 1.5)))
            self.aviso_txt, self.aviso_t = "Cura e gemas!", 100

    def comprar(self, i):
        """Compra o item i do estoque do mercador. Devolve mensagem."""
        id_, vendido = self.estoque[i]
        nome, desc, preco = ITENS_LOJA[id_]
        s, j = self.sessao, self.jogador
        if vendido:
            return "Já vendido"
        if s.moedas < preco:
            return "Moedas insuficientes"
        s.moedas -= preco
        self.estoque[i][1] = True
        if id_ == "pocao":
            j.vida = min(j.vida_max, j.vida + 4)
        elif id_ == "vida":
            s.vida_max += 2
            j.vida_max += 2
            j.vida += 2
        elif id_ == "dano":
            s.dano_mult *= 1.2
        elif id_ == "vel":
            s.vel_mult *= 1.1
            j.vel_mult = s.vel_mult
            j.definir_personagem(j.personagem)
        elif id_ == "recarga":
            s.esp_mult *= 0.75
        elif id_ == "vamp":
            s.vamp += 0.10
        elif id_ == "ataque":
            s.ataque_mult *= 0.85
        s.vida = j.vida
        self.audio.tocar("moeda")
        self.efeitos.faiscas(j.peito[0], j.peito[1] - 6, (250, 210, 80), 10, 1.4, 22)
        return f"Comprou: {nome}"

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
        return dict(jogador=grad(65, 200), tocha=[grad(r, 170) for r in (30, 32, 29)],
                    brilho=brilho(46, (70, 34, 8)))

    def _iluminar(self, tela, cx, cy):
        """Escuridão com buracos de luz, calculada na METADE da resolução (4x mais rápido)."""
        escuro = pygame.Surface((LARGURA // 2, ALTURA // 2), pygame.SRCALPHA)
        escuro.fill((8, 5, 16, 120))
        j = self.jogador
        L = self._luz
        px, py = (j.rect.centerx - cx) // 2, (j.rect.bottom - 12 - cy) // 2
        escuro.blit(L["jogador"], (px - 65, py - 65), special_flags=pygame.BLEND_RGBA_SUB)
        for (tx, ty) in self.nivel.tochas:
            x, y = tx * TAM + 8 - cx, ty * TAM + 10 - cy
            if -80 < x < LARGURA + 80 and -80 < y < ALTURA + 80:
                img = L["tocha"][(self.tempo // 6 + tx) % 3]
                r = img.get_width() // 2
                tela.blit(L["brilho"], (x - 46, y - 40), special_flags=pygame.BLEND_RGB_ADD)
                escuro.blit(img, (x // 2 - r, y // 2 - r), special_flags=pygame.BLEND_RGBA_SUB)
        for p in self.proj:
            x, y = int(p.x - cx) // 2, int(p.y - cy) // 2
            escuro.blit(L["tocha"][2], (x - 29, y - 29), special_flags=pygame.BLEND_RGBA_SUB)
        tela.blit(pygame.transform.scale(escuro, (LARGURA, ALTURA)), (0, 0))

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
        for b in self.baus:
            b.desenhar(tela, cx, cy)
        fila = []
        for (x, y) in n.pilares:
            if -TAM < x * TAM - cx < LARGURA and -40 < y * TAM - cy < ALTURA + 40:
                fila.append(((y + 1) * TAM, "p", (x, y)))
        for e in self.inimigos:
            fila.append((e.y, "e", e))
        if n.mercador:
            fila.append((n.mercador[1] * TAM + 14, "m", n.mercador))
        j = self.jogador
        if j.vivo:
            fila.append((j.rect.bottom, "j", j))
        fila.sort(key=lambda t: t[0])
        for _, k, o in fila:
            if k == "p":
                self._pilar(tela, o[0] * TAM - cx, o[1] * TAM - cy)
            elif k == "m":
                self._mercador(tela, o[0] * TAM - cx, o[1] * TAM - cy)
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
        if self.dano_t > 0:
            if self._vig is None:
                v = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
                for i in range(0, 40, 2):
                    pygame.draw.rect(v, (200, 20, 30, int(190 * (1 - i / 40) ** 2)), (i, i, LARGURA - 2 * i, ALTURA - 2 * i), 2)
                self._vig = v
            self._vig.set_alpha(int(255 * self.dano_t / 22))
            tela.blit(self._vig, (0, 0))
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


    def _mercador(self, tela, x, y):
        t = self.tempo
        bob = int(math.sin(t / 25) * 1)
        pygame.draw.ellipse(tela, (16, 10, 20), (x + 1, y + 11, 14, 5))
        pygame.draw.polygon(tela, (70, 40, 100), [(x + 3, y + 14), (x + 13, y + 14), (x + 11, y - 2 + bob), (x + 5, y - 2 + bob)])
        pygame.draw.polygon(tela, (100, 60, 140), [(x + 5, y + 14), (x + 8, y + 2 + bob), (x + 8, y + 14)])
        pygame.draw.circle(tela, (50, 28, 76), (x + 8, y - 3 + bob), 5)
        tela.fill((255, 220, 90), (x + 6, y - 3 + bob, 1, 1))
        tela.fill((255, 220, 90), (x + 9, y - 3 + bob, 1, 1))
        lx, ly = x + 14, y + 4 + int(math.sin(t / 15) * 1.5)
        pygame.draw.rect(tela, (90, 70, 40), (lx, ly, 3, 4))
        tela.fill((255, 200, 80) if (t // 6) % 3 else (255, 240, 150), (lx + 1, ly + 1, 1, 2))
        if self.merc_perto is False and self.regiao_ativa is None:
            txt = fonte(14).render("Mercador", False, (250, 215, 100))
            tela.blit(txt, (x + 8 - txt.get_width() // 2, y - 16))


class Bau:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.aberto = False

    def desenhar(self, tela, cx, cy):
        x, y = int(self.x - cx) - 8, int(self.y - cy) - 12
        pygame.draw.ellipse(tela, (16, 10, 20), (x, y + 10, 16, 5))
        pygame.draw.rect(tela, (110, 64, 30), (x + 1, y + 5, 14, 8))
        pygame.draw.rect(tela, (60, 34, 16), (x + 1, y + 11, 14, 2))
        if self.aberto:
            pygame.draw.rect(tela, (140, 84, 40), (x + 1, y, 14, 4))
            pygame.draw.rect(tela, (255, 220, 90), (x + 3, y + 5, 10, 2))
        else:
            pygame.draw.rect(tela, (140, 84, 40), (x + 1, y + 2, 14, 5))
            pygame.draw.rect(tela, (240, 190, 60), (x + 7, y + 4, 2, 4))
            pygame.draw.rect(tela, (240, 190, 60), (x + 1, y + 2, 14, 1))
