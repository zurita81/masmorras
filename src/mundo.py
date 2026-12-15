"""O mundo de uma fase: jogador, inimigos, salas que trancam, itens, luz e câmera."""
import math
import random

import pygame
from icones_armas import icone as icone_arma

import armas
import historia
import salvar
import ui
import inimigos as ini
import recursos
from camera import Camera
from classes import CLASSES, NOMES_FASES
from config import ALTURA, LARGURA, TAM
from efeitos import Efeitos
from jogador import Jogador
from dados import BENCAOS, ARMAS, ARMAS_BAU, ITENS_LOJA, RARIDADE, RARIDADE_COR, RARIDADE_NOME, achar_arma, estatisticas, todas_armas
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
        # dificuldade crescente: (vida, velocidade, ritmo de ataque), inimigos extras e ondas
        self.dif = {"1-1": (1.0, 1.0, 1.1, 1, 2), "1-2": (1.4, 1.1, 1.25, 3, 3),
                    "1-3": (1.8, 1.15, 1.4, 4, 3), "1-4": (2.2, 1.2, 1.5, 4, 3),
                    "2-1": (2.5, 1.2, 1.5, 4, 3), "2-2": (2.8, 1.22, 1.6, 5, 3),
                    "2-3": (3.1, 1.25, 1.7, 5, 4), "2-4": (3.4, 1.28, 1.8, 5, 4)}.get(fase, (1, 1, 1, 0, 1))
        ng = getattr(sessao, "ng", 0)
        if ng:   # Novo Jogo+: tudo mais forte
            d = self.dif
            self.dif = (d[0] * (1 + 0.6 * ng), d[1] + 0.06 * ng, d[2] + 0.12 * ng, d[3] + ng, min(4, d[4] + (1 if ng else 0)))
        ini.Inimigo.DIF = self.dif[:3]
        self.nivel = Nivel(recursos.caminho("niveis", f"{fase}.txt"), fase[0])
        x, y = self.nivel.inicio
        self.jogador = Jogador(x, y, sessao.personagem, sessao.skin, sessao.vel_mult)
        j = self.jogador
        j.vida_max, j.vida = sessao.vida_max, sessao.vida
        j.esp_cd_max = j.esp_cd = CLASSES[sessao.personagem]["esp_recarga"] // 3
        self.camera = Camera(self.nivel.largura_px, self.nivel.altura_px)
        self.camera.centralizar(j.rect)
        self.inimigos, self.proj, self.itens = [], [], []
        self.armas_chao = []
        self._toque = False
        self.motas = [[random.uniform(0, LARGURA), random.uniform(0, ALTURA), random.uniform(-.15, .15),
                       random.uniform(-.25, -.05), random.choice((1, 1, 2))] for _ in range(26)]
        self.arma_perto = None
        self.painel_rect = pygame.Rect(70, 168, 340, 74)
        self.efeitos = Efeitos()
        self.tremor = 0
        self.tempo = 0
        self.fim = None            # None | "morreu" | "fase" | "jogo"
        self.fim_t = 0
        self.regiao_ativa = None
        self.chefe = None
        self.minichefe = None
        cold = fase.startswith("2")
        self._amb, self._amb_c = ((2, 8, 22), (4, 12, 30)) if cold else ((6, 3, 12), (8, 5, 16))
        self.dica_segredo = False
        self.titulo_t = 150
        self.parada = 0
        self.combo = 0
        self.combo_t = 0
        self.dano_t = 0
        self.baus = []
        self.altares = []
        self.abrir_bencao = None
        self.pergaminhos = []
        self.lore_pendente = list(historia.LORE.get(fase, []))
        self.abrir_lore = None
        self.abrir_dialogo = None   # (lista de (nome, texto), depois)
        self.vendedor_falou = False
        self.chefe_falou = False
        self.minichefe_falou = False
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
        for letra, tx, ty in self.nivel.baus_def:   # salas do tesouro: baús comuns e Mímicos disfarçados
            b = Bau(tx * TAM + 8, ty * TAM + 13)
            b.mimico = letra == "N"
            self.baus.append(b)
        for _l, tx, ty in [(0,) + t for t in self.nivel.lores_def]:   # página secreta (sala escondida)
            if fase in historia.LORE_SECRETO:
                pg = Pergaminho(tx * TAM + 8, ty * TAM + 12, historia.LORE_SECRETO[fase])
                pg.secreto = True
                self.pergaminhos.append(pg)
        if self.lore_pendente:   # o primeiro pergaminho fica perto do início
            self.pergaminhos.append(Pergaminho(self.jogador.rect.centerx - 28, self.jogador.rect.bottom - 26, self.lore_pendente.pop(0)))
        # avisos ao entrar em salas especiais (só uma vez)
        self.sala_aviso = {}
        if self.nivel.mercador:
            self.sala_aviso[self.nivel.regiao_de.get(self.nivel.mercador)] = "Sala do Mercador"
        for letra, tx, ty in self.nivel.baus_def:
            self.sala_aviso.setdefault(self.nivel.regiao_de.get((tx, ty)), "Sala do Tesouro... cuidado com os baús!")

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
        perto = [e for e in self.inimigos if e.vivo and math.hypot(e.x - origem[0], e.y - origem[1]) < 70]
        self.sessao.algoz = min(perto, key=lambda e: math.hypot(e.x - origem[0], e.y - origem[1])).d["nome"] if perto else "Projétil"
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
        self._explodir(e)
        cor = ini.SANGUE_COR[e.tipo]
        self.efeitos.faiscas(c.centerx, c.centery, cor, 16, 2.0, 28, 2)
        self.efeitos.anel(c.centerx, c.centery, 2, 16, cor, 10, 1)
        self.sessao.abates += 1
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
        if e.tipo in ini.MINICHEFES:
            self.soltar_arma(c.centerx, c.centery)
            self.soltar_arma(c.centerx + 14, c.centery + 4)
            for _ in range(2):
                self.itens.append(Item("gema", c.centerx, c.centery, random.uniform(-1, 1), random.uniform(-1, 1)))
            self.itens.append(Item("coracao", c.centerx, c.centery + 8))
            self.aviso_txt, self.aviso_t = "Mini-chefe derrotado!", 150
            self.audio.tocar("vitoria")
            self.tremor = 12
        elif e.tipo == "mimico":
            self.soltar_arma(c.centerx, c.centery)
            for _ in range(8):
                a = random.random() * math.tau
                self.itens.append(Item("moeda", c.centerx, c.centery, math.cos(a) * 1.8, math.sin(a) * 1.8))
            self.itens.append(Item("gema", c.centerx, c.centery, 0.8, 0.8))
        elif e.tipo != "rei" and random.random() < (0.16 if e.tipo == "armadura" else 0.025):
            self.soltar_arma(c.centerx, c.centery)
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
                if reg.get("ondas_extra", 0) > 0:
                    reg["ondas_extra"] -= 1
                    sp = reg["spawns"]
                    for letra, tx, ty in random.sample(sp, max(2, len(sp) // 2)):
                        e = ini.criar(letra, tx * TAM + 8, ty * TAM + 12, self.regiao_ativa)
                        self.inimigos.append(e)
                        self.efeitos.anel(e.x, e.y - 4, 2, 18, (220, 70, 90), 40, 1)
                    self.audio.tocar("onda")
                    self.aviso_txt, self.aviso_t = "Última onda!", 100
                    return
                reg["estado"] = "limpa"
                self.nivel.abrir(reg["portas"])
                self.audio.tocar("sala_abre")
                if len(reg["spawns"]) >= 3 and "R" not in [s[0] for s in reg["spawns"]] and random.random() < 0.55:
                    xs = [t[0] for t in reg["tiles"]]
                    ys = [t[1] for t in reg["tiles"]]
                    alvo = (sum(xs) // len(xs), sum(ys) // len(ys))
                    if self.lore_pendente:   # o próximo pergaminho da história
                        px_, py_ = alvo[0] - 2, alvo[1]
                        self.pergaminhos.append(Pergaminho(px_ * TAM + 8, py_ * TAM + 12, self.lore_pendente.pop(0)))
                    if random.random() < 0.75:   # altar de bênção no centro; o baú fica ao lado
                        altar = min((t for t in reg["tiles"] if t not in self.nivel.pilares),
                                    key=lambda t: abs(t[0] - alvo[0]) + abs(t[1] - alvo[1]))
                        self.altares.append(Altar(altar[0] * TAM + 8, altar[1] * TAM + 13))
                        self.efeitos.anel(altar[0] * TAM + 8, altar[1] * TAM + 6, 2, 24, (190, 110, 255), 30, 2)
                        alvo = (alvo[0] + 3, alvo[1])
                        self.aviso_txt, self.aviso_t = "Um altar de bênçãos apareceu!", 110
                    livre = min((t for t in reg["tiles"] if t not in self.nivel.pilares),
                                key=lambda t: abs(t[0] - alvo[0]) + abs(t[1] - alvo[1]))
                    novo = Bau(livre[0] * TAM + 8, livre[1] * TAM + 13)
                    novo.mimico = random.random() < 0.15
                    self.baus.append(novo)
                    self.efeitos.anel(livre[0] * TAM + 8, livre[1] * TAM + 8, 2, 22, (255, 200, 70), 30, 2)
                    self.aviso_txt, self.aviso_t = "Um baú apareceu!", 90
                self.sessao.gemas += 1 if random.random() < 0.5 else 0
                self.regiao_ativa = None
                cx, cy = j.rect.centerx, j.rect.bottom
                for p in reg["portas"]:
                    self.efeitos.faiscas(p[0] * TAM + 8, p[1] * TAM + 8, (230, 190, 90), 6, 1.0, 16)

    def _ativar(self, idx, reg):
        reg["estado"] = "ativa"
        if any(s[0] == "R" for s in reg["spawns"]) and not self.chefe_falou:
            self.chefe_falou = True
            if self.fase.startswith("2"):
                self.abrir_dialogo = (historia.FALAS_SILENCIO.get(self.sessao.personagem, historia.FALAS_SILENCIO["metamorfo"]), None)
            else:
                rei, resp = historia.FALA_REI[self.sessao.personagem if self.sessao.personagem in historia.FALA_REI else "metamorfo"]
                self.abrir_dialogo = ([("Rei Esquecido", rei), ("", resp), ("Rei Esquecido", historia.FALA_REI_FIM)], None)
        if any(s[0] in "Kkq" for s in reg["spawns"]) and not self.minichefe_falou:
            self.minichefe_falou = True
            falas = historia.MINICHEFE_FALAS.get(self.fase, historia.CAPITAO_FALAS)
            self.abrir_dialogo = (falas, None)
        self.regiao_ativa = idx
        self.nivel.fechar(reg["portas"])
        self.audio.tocar("sala_fecha")
        self.tremor = max(self.tremor, 4)
        sp = list(reg["spawns"])
        if len(sp) >= 3 and all(s[0] not in "RKkq" for s in sp):
            # reforços: mais inimigos por sala nas fases avançadas
            tipos = [s[0] for s in sp]
            livres = [t for t in reg["tiles"] if t not in self.nivel.pilares and
                      math.hypot(t[0] * TAM - self.jogador.rect.centerx, t[1] * TAM - self.jogador.rect.bottom) > 90]
            random.shuffle(livres)
            for t in livres[:self.dif[3]]:
                sp.append((random.choice(tipos), t[0], t[1]))
            reg["spawns"] = sp
            reg["ondas_extra"] = self.dif[4] - 2
            extra = random.sample(sp, max(1, int(len(sp) * (0.7 if self.dif[4] < 3 else 0.9))))
            reg["onda2"] = [(l, x, y) for (l, x, y) in extra if all(
                math.hypot(x * TAM - self.jogador.rect.centerx, y * TAM - self.jogador.rect.bottom) > 60 for _ in (0,))]
            reg["onda2"] = reg["onda2"] or extra[:1]
        for letra, tx, ty in reg["spawns"]:
            e = ini.criar(letra, tx * TAM + 8, ty * TAM + 12, idx)
            if e.tipo == "rei":
                if self.fase.startswith("2"):   # Capítulo 2: o chefe é o próprio Silêncio
                    e.quadros = ini._quadros("silencio")
                    e.hp = e.hp_max = int(e.hp_max * 1.45)
                    e.d_pancada = 4
                    e.nome = "O Silêncio"
                self.chefe = e
                self.audio.tocar("chefe")
            elif e.tipo in ini.MINICHEFES:
                e.nome = {"1-3": "General Ferrugem", "1-2": "Capitão Ossário"}.get(self.fase, e.d["nome"])
                self.minichefe = e
                self.audio.tocar("chefe")
                self.aviso_txt, self.aviso_t = "Mini-chefe: " + e.nome + "!", 140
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
        self.sessao.tempo += 1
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
                self.audio.tocar("dash")
                self.efeitos.faiscas(j.rect.centerx, j.rect.bottom - 1, (96, 86, 90), 3, 0.5, 16, 1)
            if j.personagem == "lobo" and self.tempo % 3 == 0 and (abs(j.vx) + abs(j.vy)) > 0.8:   # lobo deixa rastro de sombra
                self.efeitos.particulas.append([j.rect.centerx + random.uniform(-3, 3), j.rect.bottom - 4, 0, -0.05, 14, 14, random.choice(((120, 130, 170), (70, 75, 110))), 2, 0])
            if entrada.esquiva and j.esquivar(entrada):
                self.audio.tocar("passo")
                self.efeitos.faiscas(j.rect.centerx, j.rect.bottom - 2, (170, 200, 230), 8, 1.0, 14, 1)
            if entrada.mouse and entrada.atacar and j.dash_t <= 0:   # PC: mira com o mouse
                ax_, ay_ = entrada.mouse[0] + self.camera.ix - j.peito[0], entrada.mouse[1] + self.camera.iy - j.peito[1]
                if abs(ax_) + abs(ay_) > 4:
                    n_ = math.hypot(ax_, ay_)
                    j.mira = (ax_ / n_, ay_ / n_)
            if entrada.especial:
                armas.especial(self, j)
            if entrada.atacar and j.recarga <= 0:
                armas.atacar(self, j)
                self._quebrar_parede(j)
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
        self._armas_chao(entrada)
        if self.nivel.rachaduras and self.tempo % 20 == 0 and not self.dica_segredo and self.aviso_t <= 0:
            jx, jy = j.rect.center
            for (tx, ty) in self.nivel.rachaduras:
                if abs(tx * TAM + 8 - jx) < 44 and abs(ty * TAM + 8 - jy) < 44:
                    self.dica_segredo = True
                    self.aviso_txt, self.aviso_t = "Essa parede está rachada... ataque!", 150
                    break
        # tochas soltam brasas
        if self.tempo % 12 == 0 and self.nivel.tochas:
            tx, ty = random.choice(self.nivel.tochas)
            self.efeitos.brasas(tx * TAM + 8, ty * TAM + 4)
        # portal
        if self.fim is None and j.vivo and self.nivel.portal_rect and self.fase != "1-4":
            if self.portal_aberto() and j.rect.colliderect(self.nivel.portal_rect):
                self.fim = "fase"
                self.audio.tocar("portal")
        if self.fim == "jogo" and self.fim_t <= 0:
            pass
        self.camera.seguir(j.rect)
        if self.titulo_t > 0:
            self.titulo_t -= 1

    def _quebrar_parede(self, j):
        """Atacar perto de uma parede rachada a destrói e revela a sala secreta."""
        for (tx, ty) in list(self.nivel.rachaduras):
            cx, cy = tx * TAM + TAM // 2, ty * TAM + TAM // 2
            if abs(cx - j.rect.centerx) < 30 and abs(cy - j.rect.centery) < 30:
                self.nivel.quebrar(tx, ty)
                self.efeitos.faiscas(cx, cy, (170, 150, 120), 18, 1.6, 26, 2)
                self.efeitos.anel(cx, cy, 2, 22, (230, 200, 120), 24, 1)
                self.audio.tocar("quebra")
                self.tremor = 8
                self.aviso_txt, self.aviso_t = "Passagem secreta revelada!", 130
                self.sessao.segredos = getattr(self.sessao, "segredos", 0) + 1

    def _interagir(self):
        j = self.jogador
        if not j.vivo:
            return
        jx, jy = j.rect.centerx, j.rect.bottom - 4
        for b in list(self.baus):
            if not b.aberto and math.hypot(b.x - jx, b.y - 4 - jy) < 14:
                if getattr(b, "mimico", False):
                    self._despertar_mimico(b)
                else:
                    self._abrir_bau(b)
        for pg in list(self.pergaminhos):
            if math.hypot(pg.x - jx, pg.y - 4 - jy) < 14 and not self.abrir_lore:
                self.pergaminhos.remove(pg)
                self.abrir_lore = pg.texto
                self.sessao.lore += 1
                if getattr(pg, "secreto", False):
                    self.sessao.paginas += 1
                self.audio.tocar("loja_abre")
                try:
                    ids = salvar.dados.setdefault("lore", [])
                    if pg.texto[0] + self.fase not in ids:
                        ids.append(pg.texto[0] + self.fase)
                except Exception:
                    pass
        for al in self.altares:
            if math.hypot(al.x - jx, al.y - 4 - jy) < 16 and not self.abrir_bencao:
                self.altares.remove(al)
                self.abrir_bencao = self._sortear_bencaos()
                self.audio.tocar("loja_abre")
                break
        idx = self.nivel.regiao_de.get((j.rect.centerx // TAM, (j.rect.bottom - 3) // TAM))
        if idx in self.sala_aviso:
            self.aviso_txt, self.aviso_t = self.sala_aviso.pop(idx), 140
            self.audio.tocar("loja_abre" if "Mercador" in self.aviso_txt else "sala_abre")
        mp = self.nivel.mercador
        if mp:
            d = math.hypot(mp[0] * TAM + 8 - jx, mp[1] * TAM + 14 - jy)
            if d < 22 and not self.merc_perto and self.regiao_ativa is None:
                self.abrir_loja = True
                self.merc_perto = True
            elif d > 48:
                self.merc_perto = False

    def _armas_chao(self, entrada):
        j = self.jogador
        self.arma_perto = None
        if not j.vivo:
            return
        jx, jy = j.rect.centerx, j.rect.bottom - 4
        melhor = 22
        for ac in self.armas_chao:
            ac.t += 1
            if ac.recusa > 0:
                ac.recusa -= 1
                if ac.recusa > 0 and math.hypot(ac.x - jx, ac.y - jy) < 22:
                    continue
            d = math.hypot(ac.x - jx, ac.y - jy)
            if d < melhor:
                melhor, self.arma_perto = d, ac
        if self.arma_perto and entrada.trocar:
            self._trocar_arma(self.arma_perto)
            self.arma_perto = None
        self.armas_chao = [a for a in self.armas_chao if a.vivo]

    def _desenhar_painel(self, tela):
        ac = self.arma_perto
        s = self.sessao
        slug = s.personagem if s.personagem != "lobo" else "metamorfo"
        nova = achar_arma(slug, ac.id)
        atual = achar_arma(slug, s.arma)
        if not nova:
            return
        en, ea = estatisticas(slug, nova[4], s), estatisticas(slug, atual[4] if atual else {}, s)
        r = self.painel_rect
        fundo = pygame.Surface(r.size, pygame.SRCALPHA)
        fundo.fill((14, 8, 20, 225))
        tela.blit(fundo, r.topleft)
        rar = RARIDADE.get(ac.id, 0)
        cor = RARIDADE_COR[rar]
        pygame.draw.rect(tela, cor, r, 1)
        ui.texto(tela, nova[1], (r.x + 6, r.y + 4), cor, 19)
        ui.texto(tela, RARIDADE_NOME[rar], (r.right - 6, r.y + 5), cor, 16, direita=True)
        ic = icone_arma(slug, ac.id)
        pygame.draw.rect(tela, (30, 20, 38), (r.right - 36, r.y + 20, 30, 30))
        pygame.draw.rect(tela, cor, (r.right - 36, r.y + 20, 30, 30), 1)
        tela.blit(ic, (r.right - 35 + 1, r.y + 21 + 1))
        ui.texto(tela, nova[2], (r.x + 6, r.y + 18), (190, 180, 170), 16, sombra=False)

        def linha(x, y, nome, novo, velho, fmt="%g"):
            seta, cc = ("", (220, 220, 220))
            if novo > velho + 1e-6:
                seta, cc = " +", (110, 235, 130)
            elif novo < velho - 1e-6:
                seta, cc = " -", (240, 100, 100)
            ui.texto(tela, f"{nome} {fmt % novo}{seta}", (x, y), cc, 16, sombra=False)
        linha(r.x + 6, r.y + 31, "Dano", en["dano"], ea["dano"])
        linha(r.x + 84, r.y + 31, "Vel", en["vel"], ea["vel"], "%g/s")
        linha(r.x + 160, r.y + 31, "Alcance", en["alcance"], ea["alcance"])
        if en["tiros"] > 1 or ea["tiros"] > 1:
            linha(r.x + 250, r.y + 31, "Tiros", en["tiros"], ea["tiros"])
        ef = ", ".join(en["efeitos"]) or "Sem efeito"
        cores = {"Fogo": (255, 150, 60), "Veneno": (120, 230, 100), "Sangue": (230, 70, 90), "Gelo": (150, 215, 255)}
        ui.texto(tela, "Efeito: " + ef, (r.x + 6, r.y + 44), cores.get(en["efeitos"][0], (230, 215, 120)) if en["efeitos"] else (150, 150, 150), 16, sombra=False)
        ui.texto(tela, f"Atual: {atual[1] if atual else '-'}", (r.x + 6, r.y + 57), (140, 135, 150), 16, sombra=False)
        tecla = "TOQUE AQUI para trocar" if self._toque else "[F] / [Q] / Enter: trocar"
        ui.texto(tela, tecla, (r.right - 6, r.y + 57), (255, 230, 140), 16, direita=True, sombra=False)

    def soltar_arma(self, x, y, arma_id=None, bonus=False):
        """Coloca uma arma no chão (aleatória da classe, diferente da atual, se não for dada)."""
        slug = self.sessao.personagem if self.sessao.personagem != "lobo" else "metamorfo"
        if arma_id is None:
            pool = [a for a in todas_armas(slug) if a[0] != self.sessao.arma and a[0] != "base"]
            peso = [3 if RARIDADE.get(a[0], 0) < 2 else (2 if RARIDADE[a[0]] == 2 else 1) for a in pool]
            fase = {"1-1": 0, "1-2": 1, "1-3": 2, "1-4": 3}.get(self.fase, 0)
            peso = [w * (1 + (fase if RARIDADE.get(a[0], 0) >= 2 else 0)) for w, a in zip(peso, pool)]
            arma_id = random.choices(pool, peso)[0][0]
        self.armas_chao.append(ArmaChao(arma_id, x, y, classe=slug))
        self.efeitos.anel(x, y, 2, 20, RARIDADE_COR[RARIDADE.get(arma_id, 0)], 30, 2)

    def _trocar_arma(self, ac):
        s = self.sessao
        slug = s.personagem if s.personagem != "lobo" else "metamorfo"
        velha = s.arma
        s.set_arma(ac.id)
        ac.vivo = False
        if velha != "base" or True:
            self.armas_chao.append(ArmaChao(velha, ac.x, ac.y, recusa=90, classe=slug))
        a = achar_arma(slug, s.arma)
        self.audio.tocar("arma_equipa")
        self.efeitos.faiscas(ac.x, ac.y - 6, RARIDADE_COR[RARIDADE.get(s.arma, 0)], 14, 1.6, 24)
        self.aviso_txt, self.aviso_t = f"Equipou: {a[1]}", 110

    def _sortear_bencaos(self):
        s = self.sessao
        pool = [k for k, v in BENCAOS.items() if s.perks.get(k, 0) < v[3]]
        peso = [3 if BENCAOS[k][2] == 0 else (2 if BENCAOS[k][2] == 1 else 1) for k in pool]
        escolhidas = []
        while pool and len(escolhidas) < 3:
            k = random.choices(pool, peso)[0]
            i = pool.index(k)
            pool.pop(i)
            peso.pop(i)
            escolhidas.append(k)
        return escolhidas

    def aplicar_bencao(self, id_):
        s, j = self.sessao, self.jogador
        s.aplicar_bencao(id_)
        j.vel_mult = s.vel_mult
        j.definir_personagem(j.personagem)
        j.vida_max, j.vida = s.vida_max, min(s.vida_max, max(j.vida, s.vida if id_ != "coracao" else j.vida + 2))
        self.audio.tocar("beno")
        self.efeitos.anel(j.peito[0], j.peito[1], 3, 30, (190, 110, 255), 24, 2)
        self.efeitos.faiscas(j.peito[0], j.peito[1], (210, 150, 255), 18, 1.8, 26)
        self.aviso_txt, self.aviso_t = "Bênção: " + BENCAOS[id_][0], 120

    def _explodir(self, e):
        n = self.sessao.explosao
        if not n:
            return
        c = e.caixa()
        self.efeitos.anel(c.centerx, c.centery, 4, 34, (255, 150, 60), 12, 2)
        self.efeitos.faiscas(c.centerx, c.centery, (255, 170, 70), 14, 2.2, 22)
        for o in list(self.inimigos):
            if o is not e and o.vivo and math.hypot(o.x - e.x, o.y - e.y) < 38:
                o.levar_dano(self, 2.0 * n, (o.x - e.x, o.y - e.y), 3.0)

    def _despertar_mimico(self, b):
        """O baú era um Mímico! Vira um inimigo que morde."""
        self.baus.remove(b)
        e = ini.Mimico(b.x, b.y + 3)
        self.inimigos.append(e)
        self.audio.tocar("mimico")
        self.efeitos.faiscas(b.x, b.y - 8, (230, 150, 60), 14, 1.8, 24)
        self.efeitos.anel(b.x, b.y - 4, 3, 26, (230, 70, 70), 16, 2)
        self.tremor = max(self.tremor, 6)
        self.aviso_txt, self.aviso_t = "Era um Mímico!", 110

    def _abrir_bau(self, b):
        b.aberto = True
        j = self.jogador
        self.audio.tocar("bau_abre")
        self.efeitos.faiscas(b.x, b.y - 8, (255, 220, 90), 14, 1.8, 26)
        r = random.random()
        if r < 0.5:
            self.soltar_arma(b.x, b.y + 6, bonus=True)
            self.aviso_txt, self.aviso_t = "Uma arma! Chegue perto para ver", 150
        elif r < 0.78:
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
            self.audio.tocar("erro")
            return "Moedas insuficientes"
        s.moedas -= preco
        self.audio.tocar("compra")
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

    Q = 2   # qualidade visual: 2 normal, 1 luz atualizada a cada 2 quadros, 0 vinheta fixa (aparelho fraco)

    def _vinheta(self):
        if getattr(self, "_vin", None) is None:
            s = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            for i in range(14):
                a = int(150 * (1 - i / 14) ** 2)
                pygame.draw.rect(s, self._amb + (a,), (i * 5, i * 3, LARGURA - i * 10, ALTURA - i * 6), 6)
            s.fill(self._amb_c + (70,), special_flags=pygame.BLEND_RGBA_MAX)
            self._vin = s
        return self._vin

    def _iluminar(self, tela, cx, cy):
        if Mundo.Q <= 0:
            tela.blit(self._vinheta(), (0, 0))
            for (tx, ty) in self.nivel.tochas:
                x, y = tx * TAM + 8 - cx, ty * TAM + 10 - cy
                if -50 < x < LARGURA + 50 and -50 < y < ALTURA + 50:
                    tela.blit(self._luz["brilho"], (x - 46, y - 40), special_flags=pygame.BLEND_RGB_ADD)
            return
        if Mundo.Q == 1 and self.tempo % 2 and getattr(self, "_escuro_cache", None) is not None:
            tela.blit(self._escuro_cache, (0, 0))
            return
        self._iluminar_total(tela, cx, cy)

    def _iluminar_total(self, tela, cx, cy):
        """Escuridão com buracos de luz, calculada na METADE da resolução (4x mais rápido)."""
        escuro = pygame.Surface((LARGURA // 2, ALTURA // 2), pygame.SRCALPHA)
        escuro.fill(self._amb_c + (120,))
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
        cheio = pygame.transform.scale(escuro, (LARGURA, ALTURA))
        self._escuro_cache = cheio if Mundo.Q == 1 else None
        tela.blit(cheio, (0, 0))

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
        for al in self.altares:
            al.desenhar(tela, cx, cy, self.tempo)
        for pg in self.pergaminhos:
            pg.desenhar(tela, cx, cy, self.tempo)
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
        for ac in self.armas_chao:
            ac.desenhar(tela, cx, cy, ac is self.arma_perto)
        for mo in self.motas:   # poeira/brasas flutuando no ar
            mo[0] = (mo[0] + mo[2] + math.sin(self.tempo / 40 + mo[1]) * 0.1) % LARGURA
            mo[1] = (mo[1] + mo[3]) % ALTURA
            c = 26 + 18 * mo[4]
            tela.fill((c, c - 4, c - 10), (int(mo[0]), int(mo[1]), mo[4], mo[4]), special_flags=pygame.BLEND_RGB_ADD)
        self.efeitos.desenhar(tela, cx, cy)
        self._iluminar(tela, cx, cy)
        if self.arma_perto:
            self._desenhar_painel(tela)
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


class ArmaChao:
    """Arma caída no chão: brilha na cor da raridade; o jogador escolhe se troca."""
    def __init__(self, id_, x, y, recusa=0, classe="cavaleiro"):
        self.id, self.x, self.y = id_, x, y
        self.classe = classe
        self.t = random.randint(0, 60)
        self.vivo = True
        self.recusa = recusa

    def desenhar(self, tela, cx, cy, perto):
        rar = RARIDADE.get(self.id, 0)
        cor = RARIDADE_COR[rar]
        x, y = int(self.x - cx), int(self.y - cy)
        bob = int(math.sin(self.t / 12) * 2)
        pygame.draw.ellipse(tela, (20, 14, 22), (x - 6, y - 1, 13, 4))
        brilho = 70 + int(40 * math.sin(self.t / 8))
        s = pygame.Surface((26, 26), pygame.SRCALPHA)
        pygame.draw.circle(s, cor + (brilho,), (13, 13), 12)
        tela.blit(s, (x - 13, y - 17 + bob))
        ic = icone_arma(self.classe, self.id)
        tela.blit(ic, (x - ic.get_width() // 2, y - ic.get_height() + bob - 2))
        if rar >= 2 and self.t % 14 == 0:
            tela.fill(cor, (x + random.randint(-6, 6), y - random.randint(8, 18), 1, 1))
        if perto:
            ui.texto(tela, "!", (x, y - 28 + bob), (255, 230, 140), 14, centro=True)


class Altar:
    """Altar de bênçãos: pedestal com uma chama roxa flutuando. Encoste para escolher uma bênção."""
    def __init__(self, x, y):
        self.x, self.y = x, y

    def desenhar(self, tela, cx, cy, t):
        x, y = int(self.x - cx), int(self.y - cy)
        pulso = math.sin(t / 14)
        pygame.draw.ellipse(tela, (18, 12, 26), (x - 9, y - 3, 18, 6))
        pygame.draw.rect(tela, (86, 78, 96), (x - 6, y - 8, 12, 8))
        pygame.draw.rect(tela, (124, 114, 136), (x - 7, y - 10, 14, 3))
        pygame.draw.rect(tela, (60, 52, 70), (x - 4, y - 5, 8, 5))
        oy = y - 20 + int(pulso * 2)
        brilho = pygame.Surface((26, 26), pygame.SRCALPHA)
        pygame.draw.circle(brilho, (170, 90, 255, 70 + int(30 * pulso)), (13, 13), 12)
        tela.blit(brilho, (x - 13, oy - 13))
        pygame.draw.polygon(tela, (200, 140, 255), [(x, oy - 7), (x + 4, oy), (x, oy + 5), (x - 4, oy)])
        pygame.draw.polygon(tela, (255, 235, 255), [(x, oy - 4), (x + 2, oy), (x, oy + 2), (x - 2, oy)])
        if t % 12 == 0:
            tela.fill((220, 170, 255), (x + random.randint(-6, 6), oy - random.randint(6, 16), 1, 1))


class Pergaminho:
    """Pedaço da história: diário do Chanceler, avisos e cartas."""
    def __init__(self, x, y, texto):
        self.x, self.y, self.texto = x, y, texto

    def desenhar(self, tela, cx, cy, t):
        x, y = int(self.x - cx), int(self.y - cy)
        bob = int(math.sin(t / 15) * 2)
        s = pygame.Surface((22, 22), pygame.SRCALPHA)
        pygame.draw.circle(s, (255, 225, 140, 55 + int(25 * math.sin(t / 10))), (11, 11), 10)
        tela.blit(s, (x - 11, y - 18 + bob))
        pygame.draw.rect(tela, (226, 208, 160), (x - 5, y - 12 + bob, 10, 8))
        pygame.draw.rect(tela, (170, 140, 90), (x - 6, y - 13 + bob, 12, 2))
        pygame.draw.rect(tela, (170, 140, 90), (x - 6, y - 5 + bob, 12, 2))
        for k in (-8, -6, -4):
            tela.fill((110, 82, 50), (x - 3, y + k + bob, 6, 1))
