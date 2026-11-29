"""Cenas extras: história (introdução e epílogo), loja de gemas e créditos rolantes."""
import math
import random

import pygame

import recursos
import salvar
import ui
from cenas import Cena, _arco_gotico, _tijolos, tocha_grande
from classes import ORDEM
from config import ALTURA, LARGURA
from dados import ARMAS, MELHORIAS, SKINS
from historia import CREDITOS
from idiomas import t
from ui import BRANCO, CINZA, OURO, OURO_ESC


def _quebrar(texto, tam, largura):
    f = ui.fonte(tam)
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = (atual + " " + palavra).strip()
        if f.size(teste)[0] > largura and atual:
            linhas.append(atual)
            atual = palavra
        else:
            atual = teste
    linhas.append(atual)
    return linhas


class Historia(Cena):
    """Páginas de história com cenário desenhado por código e texto digitado."""
    musica = "menu"

    def __init__(self, paginas, depois, heroi=None):
        self.paginas, self.depois, self.heroi = paginas, depois, heroi
        self.i = 0
        self.t = 0
        self.cx = 0.0
        self.arco = _arco_gotico((150, 70, 210))
        self.tijolos = _tijolos()
        self.estrelas = [(random.randrange(LARGURA), random.randrange(150), random.random()) for _ in range(60)]
        self.pular = pygame.Rect(LARGURA - 74, 6, 68, 18)
        self.quadros = recursos.carregar_topo(heroi, skin=int(salvar.dados["skin_ativa"].get(heroi, 0))) if heroi else None

    def _avancar(self, app):
        texto = self.paginas[self.i][0]
        if self.cx < len(texto):
            self.cx = len(texto)
            return
        app.audio.tocar("clique")
        if self.i + 1 >= len(self.paginas):
            self.cx = len(texto)
            app.ir_para(self.depois())
            return
        self.i += 1
        self.cx = 0.0
        self.t = 0

    def atualizar(self, app):
        self.t += 1
        self.cx += 0.7
        c = app.controle
        if c.teclas_novas & {pygame.K_ESCAPE}:
            app.ir_para(self.depois())
            return
        for x, y in c.toques:
            if self.pular.collidepoint(x, y):
                app.ir_para(self.depois())
                return
            self._avancar(app)
            return
        if c.teclas_novas & {pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER, pygame.K_RIGHT}:
            self._avancar(app)

    # ---------- cenários ----------
    def _ceu(self, tela):
        for y in range(0, 170, 2):
            k = y / 170
            pygame.draw.rect(tela, (int(10 + 30 * k), int(8 + 14 * k), int(30 + 30 * k)), (0, y, LARGURA, 2))
        for x, y, f in self.estrelas:
            if (self.t // 20 + int(f * 10)) % 5:
                tela.fill((220, 220, 240), (x, y, 1, 1))

    def _castelo(self, tela):
        self._ceu(tela)
        pygame.draw.circle(tela, (240, 236, 210), (370, 56), 24)
        pygame.draw.circle(tela, (210, 204, 180), (362, 50), 5)
        pygame.draw.rect(tela, (8, 6, 14), (0, 170, LARGURA, 100))
        for x, h in ((120, 70), (170, 100), (230, 80), (280, 110), (330, 60)):
            pygame.draw.rect(tela, (14, 10, 22), (x, 170 - h, 34, h))
            for k in range(0, 34, 8):
                pygame.draw.rect(tela, (14, 10, 22), (x + k, 170 - h - 6, 5, 6))
            pygame.draw.polygon(tela, (14, 10, 22), [(x + 4, 170 - h), (x + 17, 170 - h - 26), (x + 30, 170 - h)])
            if (x // 10) % 2:
                tela.fill((250, 190, 80), (x + 14, 170 - h + 16, 4, 6))
        for k in range(4):
            bx = (self.t * 1.3 + k * 120) % (LARGURA + 40) - 20
            by = 40 + k * 18 + math.sin(self.t / 9 + k) * 6
            asa = int(math.sin(self.t / 3 + k) * 3)
            pygame.draw.polygon(tela, (6, 4, 10), [(bx - 6, by - asa), (bx, by + 1), (bx + 6, by - asa), (bx, by - 1)])

    def _pacto(self, tela):
        tela.blit(self.tijolos, (0, 0))
        ui.escurecer(tela, 130)
        cx, cy = LARGURA // 2, 110
        for r, a in ((86, 40), (66, 70), (46, 100)):
            s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (160, 40, 200, a), (r, r), r)
            tela.blit(s, (cx - r, cy - r))
        for r in (60, 44):
            pygame.draw.circle(tela, (220, 90, 240), (cx, cy), r, 1)
        for k in range(5):
            a = self.t / 40 + k * math.tau / 5
            a2 = self.t / 40 + (k + 2) * math.tau / 5
            pygame.draw.line(tela, (240, 130, 250), (cx + math.cos(a) * 60, cy + math.sin(a) * 60),
                             (cx + math.cos(a2) * 60, cy + math.sin(a2) * 60), 1)
        pygame.draw.circle(tela, (255, 220, 255), (cx, cy), 4 + (self.t // 6) % 2)

    def _cripta(self, tela):
        tela.blit(self.tijolos, (0, 0))
        tela.blit(self.arco, (0, 0))
        for x in (62, 418):
            tocha_grande(tela, x, 104, self.t)
        pygame.draw.rect(tela, (6, 4, 10), (190, 80, 100, 110))
        pygame.draw.circle(tela, (6, 4, 10), (240, 80), 50)
        s = pygame.Surface((100, 120), pygame.SRCALPHA)
        for r in range(46, 6, -6):
            pygame.draw.circle(s, (170, 90, 230, 12 + (self.t // 8) % 3 * 3), (50, 60), r)
        tela.blit(s, (190, 70))
        if self.quadros:
            img = pygame.transform.scale(self.quadros["cima"][(self.t // 7) % 4], (96, 96))
            tela.blit(img, (192, 110 - (self.t // 7) % 2))

    def _luz(self, tela):
        tela.fill((14, 10, 24))
        cx, cy = LARGURA // 2, 120
        for k in range(10):
            a = k * math.tau / 10 + self.t / 120
            s = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            pygame.draw.polygon(s, (255, 220, 120, 26), [(cx, cy), (cx + math.cos(a - 0.1) * 400, cy + math.sin(a - 0.1) * 400),
                                                         (cx + math.cos(a + 0.1) * 400, cy + math.sin(a + 0.1) * 400)])
            tela.blit(s, (0, 0))
        pygame.draw.circle(tela, (255, 240, 190), (cx, cy), 14 + (self.t // 8) % 3)
        random.seed(self.t // 4)
        for _ in range(3):
            tela.fill((255, 230, 140), (random.randrange(LARGURA), (ALTURA - self.t * 2 + random.randrange(100)) % ALTURA, 2, 2))
        random.seed()

    def desenhar(self, tela):
        texto, cen = self.paginas[self.i]
        getattr(self, "_" + cen)(tela)
        ui.escurecer(tela, 0)
        painel = pygame.Surface((LARGURA, 86), pygame.SRCALPHA)
        painel.fill((6, 4, 12, 210))
        tela.blit(painel, (0, ALTURA - 86))
        pygame.draw.line(tela, OURO_ESC, (0, ALTURA - 86), (LARGURA, ALTURA - 86))
        vis = texto[:int(self.cx)]
        for k, linha in enumerate(_quebrar(texto, 22, LARGURA - 40)):
            ate = max(0, len(vis) - sum(len(l) + 1 for l in _quebrar(texto, 22, LARGURA - 40)[:k]))
            ui.texto(tela, linha[:ate], (20, ALTURA - 76 + k * 20), BRANCO, 22)
        if self.cx >= len(texto) and (self.t // 25) % 2 == 0:
            ui.texto(tela, "▼" if False else "...", (LARGURA - 30, ALTURA - 20), OURO, 18)
        ui.botao(tela, self.pular, "Pular", False, tam=16)


class LojaGemas(Cena):
    musica = "menu"

    def __init__(self):
        self.fundo = _tijolos()
        self.heroi = 0
        self.sel = 0
        self.t = 0
        self.msg, self.msg_t = "", 0
        self.b_voltar = pygame.Rect(14, 246, 90, 20)
        self.abas = [pygame.Rect(14 + i * 40, 28, 36, 30) for i in range(5)]
        self.quadros = {}

    def _slug(self):
        return ORDEM[self.heroi]

    def _linhas(self):
        slug = self._slug()
        d = salvar.dados
        linhas = []
        for i, (nome, custo, _) in enumerate(SKINS[slug]):
            ativa = int(d["skin_ativa"].get(slug, 0)) == i
            tem = salvar.tem_skin(slug, i)
            est = "Equipada" if ativa else ("Equipar" if tem else f"{custo} gemas")
            linhas.append(("skin", i, f"Skin: {nome}", est, ativa, tem))
        for a in ARMAS[slug]:
            ativa = d["arma_ativa"].get(slug, "base") == a[0]
            tem = salvar.tem_arma(a[0] + ":" + slug) if a[0] != "base" else True
            est = "Equipada" if ativa else ("Equipar" if tem else f"{a[3]} gemas")
            linhas.append(("arma", a[0], f"Arma: {a[1]}", est, ativa, tem))
        for k, (nome, desc, custos) in MELHORIAS.items():
            nv = d["melhorias"].get(k, 0)
            est = "Máximo" if nv >= len(custos) else f"{custos[nv]} gemas"
            linhas.append(("mel", k, f"{nome} ({nv}/{len(custos)})", est, nv >= len(custos), nv >= len(custos)))
        return linhas

    def _ativar(self, app, idx):
        linhas = self._linhas()
        tipo, chave, nome, est, ativa, tem = linhas[idx]
        slug = self._slug()
        d = salvar.dados
        if tipo == "mel":
            custos = MELHORIAS[chave][2]
            nv = d["melhorias"].get(chave, 0)
            if nv >= len(custos):
                return
            if d["gemas"] < custos[nv]:
                self.msg, self.msg_t = "Gemas insuficientes", 90
                return
            d["gemas"] -= custos[nv]
            d["melhorias"][chave] = nv + 1
        elif tipo == "skin":
            if not tem:
                custo = SKINS[slug][chave][1]
                if d["gemas"] < custo:
                    self.msg, self.msg_t = "Gemas insuficientes", 90
                    return
                d["gemas"] -= custo
                d["skins"].append(f"{slug}:{chave}")
            d["skin_ativa"][slug] = chave
        else:
            if not tem:
                custo = next(a[3] for a in ARMAS[slug] if a[0] == chave)
                if d["gemas"] < custo:
                    self.msg, self.msg_t = "Gemas insuficientes", 90
                    return
                d["gemas"] -= custo
                d["armas"].append(chave + ":" + slug)
            d["arma_ativa"][slug] = chave
        salvar.gravar()
        app.audio.tocar("beno")

    def atualizar(self, app):
        self.t += 1
        if self.msg_t:
            self.msg_t -= 1
        c = app.controle
        n = 9
        if pygame.K_UP in c.teclas_novas:
            self.sel = (self.sel - 1) % n
        if pygame.K_DOWN in c.teclas_novas:
            self.sel = (self.sel + 1) % n
        if pygame.K_LEFT in c.teclas_novas:
            self.heroi = (self.heroi - 1) % 5
        if pygame.K_RIGHT in c.teclas_novas:
            self.heroi = (self.heroi + 1) % 5
        if c.teclas_novas & {pygame.K_RETURN, pygame.K_SPACE}:
            self._ativar(app, self.sel)
        if pygame.K_ESCAPE in c.teclas_novas:
            from cenas import Titulo
            app.ir_para(Titulo())
            return
        for x, y in c.toques:
            if self.b_voltar.collidepoint(x, y):
                from cenas import Titulo
                app.ir_para(Titulo())
                return
            for i, r in enumerate(self.abas):
                if r.collidepoint(x, y):
                    self.heroi = i
                    app.audio.tocar("clique")
            for i in range(n):
                if pygame.Rect(14, 64 + i * 20, 296, 19).collidepoint(x, y):
                    self.sel = i
                    self._ativar(app, i)

    def desenhar(self, tela):
        tela.blit(self.fundo, (0, 0))
        ui.texto(tela, "Loja de Gemas", (14, 6), OURO, 26)
        ui.texto(tela, f"Gemas: {salvar.dados['gemas']}", (LARGURA - 14, 10), (130, 210, 255), 24, direita=True)
        slug = self._slug()
        skin = int(salvar.dados["skin_ativa"].get(slug, 0))
        for i, (r, s) in enumerate(zip(self.abas, ORDEM)):
            ui.painel(tela, r, i == self.heroi)
            k = (s, int(salvar.dados["skin_ativa"].get(s, 0)))
            if k not in self.quadros:
                self.quadros[k] = recursos.carregar_topo(s, skin=k[1])
            tela.blit(pygame.transform.scale(self.quadros[k]["baixo"][4], (28, 28)), (r.x + 4, r.y + 1))
        linhas = self._linhas()
        for i, (tipo, chave, nome, est, ativa, tem) in enumerate(linhas):
            r = pygame.Rect(14, 64 + i * 20, 296, 19)
            ui.painel(tela, r, i == self.sel, 220)
            ui.texto(tela, nome, (r.x + 8, r.y + 3), BRANCO if tem or ativa else CINZA, 17)
            cor = (120, 230, 130) if ativa else ((130, 210, 255) if not tem else OURO)
            ui.texto(tela, est, (r.right - 8, r.y + 3), cor, 17, direita=True)
        # prévia
        px, py = 330, 66
        ui.painel(tela, (px - 6, py - 6, 150, 170))
        if (slug, skin) not in self.quadros:
            self.quadros[(slug, skin)] = recursos.carregar_topo(slug, skin=skin)
        img = pygame.transform.scale(self.quadros[(slug, skin)]["baixo"][(self.t // 8) % 4], (96, 96))
        tela.blit(img, (px + 21, py))
        ui.texto(tela, t("p_" + slug), (px + 69, py + 98), OURO, 20, centro=True)
        tipo, chave, *_ = linhas[self.sel]
        if tipo == "arma":
            desc = next(a[2] for a in ARMAS[slug] if a[0] == chave)
        elif tipo == "mel":
            desc = MELHORIAS[chave][1]
        else:
            desc = "Muda as cores do herói."
        for k, l in enumerate(_quebrar(desc, 15, 134)):
            ui.texto(tela, l, (px + 69, py + 120 + k * 12), CINZA, 15, centro=True, sombra=False)
        ui.botao(tela, self.b_voltar, t("voltar"), False, tam=18)
        if self.msg_t:
            ui.texto(tela, self.msg, (LARGURA // 2 + 40, 250), (255, 130, 120), 20, centro=True)
        else:
            ui.texto(tela, "Gemas vêm de chefes, baús e inimigos.", (LARGURA // 2 + 60, 250), CINZA, 15, centro=True, sombra=False)


class Creditos(Cena):
    musica = "menu"

    def __init__(self):
        self.t = 0
        self.fundo = _tijolos()
        self.y = float(ALTURA)

    def atualizar(self, app):
        self.t += 1
        self.y -= 0.45
        c = app.controle
        if self.y < -len(CREDITOS) * 20 - 40 or c.toques or c.teclas_novas & {pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE}:
            from cenas import Titulo
            app.audio.tocar("clique")
            app.ir_para(Titulo())

    def desenhar(self, tela):
        tela.blit(self.fundo, (0, 0))
        ui.escurecer(tela, 90)
        for i, (s, tipo) in enumerate(CREDITOS):
            y = self.y + i * 20
            if -30 < y < ALTURA and s:
                if tipo == "t":
                    img = ui.texto_grande(s, 26, 1, (240, 224, 190), (180, 140, 90))
                    tela.blit(img, ((LARGURA - img.get_width()) // 2, y))
                else:
                    ui.texto(tela, s, (LARGURA // 2, y), OURO if tipo in "hs" else BRANCO, 22 if tipo in "hs" else 19, centro=True)
