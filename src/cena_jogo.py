"""A cena de jogo: mundo + interface (corações, moedas, chefe), pausa e transições de fase."""
import math

import pygame

import ui
from cenas import Cena, FimDeJogo, Menu, Titulo, TelaOpcoes
from classes import CLASSES, FASES, NOMES_FASES, Sessao
from config import ALTURA, LARGURA
from idiomas import t
from mundo import Mundo


class CenaJogo(Cena):
    def __init__(self, sessao):
        self.sessao = sessao
        self.inicio = (sessao.vida, sessao.moedas, sessao.pontos)
        self.mundo = None
        self.pausado = False
        self.menu_pausa = Menu([t("continuar"), t("opcoes"), t("menu_principal")], 110, 190)
        self.dica = 420

    def entrar(self, app):
        if self.mundo is None:
            self.mundo = Mundo(self.sessao.fase, self.sessao, app.audio)

    def _repetir(self):
        s = Sessao(self.sessao.personagem)
        s.fase = self.sessao.fase
        s.moedas, s.pontos = self.inicio[1], self.inicio[2]
        return CenaJogo(s)

    def atualizar(self, app):
        c = app.controle
        m = self.mundo
        if self.pausado:
            r = self.menu_pausa.atualizar(c, app)
            if c.pausa_nova or r == 0:
                self.pausado = False
            elif r == 1:
                app.ir_para(TelaOpcoes(lambda: _Retomar(self)))
            elif r == 2:
                app.ir_para(Titulo())
            return
        entrada = c.ler()
        if entrada.pausa and m.fim is None:
            self.pausado = True
            app.audio.tocar("clique")
            return
        m.atualizar(entrada)
        if self.dica > 0:
            self.dica -= 1
        if m.fim == "morreu":
            app.ir_para(FimDeJogo(self.sessao, False, self._repetir))
        elif m.fim == "fase":
            i = FASES.index(self.sessao.fase)
            self.sessao.fase = FASES[i + 1]
            self.sessao.vida = min(self.sessao.vida_max, self.sessao.vida + 2)
            app.ir_para(CenaJogo(self.sessao))
        elif m.terminou:
            app.ir_para(FimDeJogo(self.sessao, True, lambda: CenaJogo(Sessao(self.sessao.personagem))))

    # ---------- desenho ----------
    def desenhar(self, tela):
        m = self.mundo
        m.desenhar(tela)
        self._interface(tela)
        if self.pausado:
            ui.escurecer(tela, 150)
            ui.texto(tela, t("pausado"), (LARGURA // 2, 70), ui.OURO, 34, centro=True)
            self.menu_pausa.desenhar(tela)

    def _interface(self, tela):
        m, j = self.mundo, self.mundo.jogador
        # corações
        n = j.vida_max // 2
        for i in range(n):
            est = max(0, min(2, j.vida - i * 2))
            tela.blit(ui.coracao(est), (8 + (i % 8) * 11, 8 + (i // 8) * 10))
        y = 10 + ((n - 1) // 8 + 1) * 10
        tela.blit(ui.moeda_icone(), (8, y))
        ui.texto(tela, str(self.sessao.moedas), (19, y - 1), ui.OURO, 16)
        ui.texto(tela, f"{self.sessao.pontos}", (LARGURA - 40 if False else 8, y + 11), (200, 190, 170), 14)
        # barra do poder (teclado)
        app_toque = self._toque_ativo
        if not app_toque:
            c = CLASSES[j.personagem]
            pronto = 1 - j.esp_cd / max(1, j.esp_cd_max) if j.personagem != "lobo" else j.tempo_lobo / 480
            if j.personagem == "metamorfo" and j.esp_cd <= 0:
                pronto = 1
            ui.texto(tela, f"K: {c['esp_nome']}", (8, ALTURA - 24), ui.BRANCO if pronto >= 1 else ui.CINZA, 14)
            ui.barra(tela, (8, ALTURA - 11, 74, 5), max(0, min(1, pronto)), (110, 150, 240) if pronto >= 1 else (90, 90, 120))
        # chefe
        ch = m.chefe
        if ch and ch.vivo and ch.estado != "surgindo":
            ui.texto(tela, t("chefe"), (LARGURA // 2, ALTURA - 32), (240, 210, 140), 16, centro=True)
            ui.barra(tela, (LARGURA // 2 - 110, ALTURA - 18, 220, 8), ch.hp / ch.hp_max, (190, 30, 50))
        # título da fase
        if m.titulo_t > 0 and not self.pausado:
            k = min(1.0, m.titulo_t / 40, (150 - m.titulo_t) / 30)
            s = pygame.Surface((LARGURA, 50), pygame.SRCALPHA)
            s.fill((0, 0, 0, int(150 * max(0, k))))
            tela.blit(s, (0, 96))
            img1 = ui.fonte(18).render(f"Fase {self.sessao.fase}", False, (200, 170, 100))
            img2 = ui.texto_grande(NOMES_FASES[self.sessao.fase], 28, 1, (240, 224, 190), (180, 140, 90))
            for im in (img1, img2):
                im.set_alpha(int(255 * max(0, k)))
            tela.blit(img1, ((LARGURA - img1.get_width()) // 2, 100))
            tela.blit(img2, ((LARGURA - img2.get_width()) // 2, 116))
        # dica de controles
        if self.dica > 0 and not self.pausado and self.sessao.fase == "1-1":
            txt = t("dica_toque") if app_toque else t("dica_teclado")
            ui.texto(tela, txt, (LARGURA // 2, 160), (230, 220, 200), 16, centro=True)
        if not self.pausado:
            self._controles(tela)

    _toque_ativo = False

    def _controles(self, tela):
        j = self.mundo.jogador
        pronto = 1.0 if j.personagem == "lobo" else 1 - j.esp_cd / max(1, j.esp_cd_max)
        self._ctrl.desenhar(tela, pronto)


class _Retomar(Cena):
    """Volta das opções para a mesma partida em pausa."""
    def __new__(cls, cena):
        cena.pausado = True
        return cena
