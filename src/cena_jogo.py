"""A cena de jogo: mundo + interface (corações, moedas, minimapa, chefe), pausa, mercador e fases."""
import pygame

import historia as H
import salvar
import ui
from cenas import Cena, FimDeJogo, Menu, TelaOpcoes, Titulo, _quebrar_linhas
from classes import CLASSES, FASES, NOMES_FASES, Sessao
from config import ALTURA, LARGURA
from dados import ARMAS, ITENS_LOJA, achar_arma
from idiomas import t
from mundo import Mundo


class CenaJogo(Cena):
    musica = "masmorra"

    def __init__(self, sessao):
        self.sessao = sessao
        self.inicio = (sessao.vida, sessao.moedas, sessao.pontos)
        self.mundo = None
        self.pausado = False
        self.loja = False
        self.lore = None          # (título, texto) de um pergaminho aberto
        self.dialogo = None       # [(nome, texto)] em andamento
        self.dia_i = 0
        self.dia_t = 0
        self.dia_depois = None
        self.bencao = None        # lista de ids oferecidos no altar
        self.ben_sel = 0
        self.loja_sel = 0
        self.loja_msg = ("", 0)
        self.menu_pausa = Menu([t("continuar"), t("opcoes"), t("menu_principal")], 110, 190)
        self.dica = 420

    def entrar(self, app):
        if self.mundo is None:
            self.mundo = Mundo(self.sessao.fase, self.sessao, app.audio)
        self._itens_rect = [pygame.Rect(70, 70 + i * 40, 340, 36) for i in range(3)]
        self._sair_rect = pygame.Rect(180, 196, 120, 22)

    def _guardar(self):
        """Soma as gemas da partida ao progresso salvo."""
        s = self.sessao
        if s.gemas:
            salvar.dados["gemas"] += s.gemas
            s.gemas_total += s.gemas
            s.gemas = 0
        salvar.dados["recorde"] = max(salvar.dados.get("recorde", 0), s.pontos)
        salvar.gravar()

    def _repetir(self):
        s = Sessao(self.sessao.personagem)
        s.fase = self.sessao.fase
        s.ng = self.sessao.ng
        s.moedas, s.pontos = self.inicio[1], self.inicio[2]
        return CenaJogo(s)

    # ---------- lógica ----------
    def atualizar(self, app):
        c = app.controle
        m = self.mundo
        ch = m.chefe
        app.audio.musica("chefe" if ch and ch.vivo else ("masmorra" if m.fim is None else app.audio.faixa))
        if self.dialogo or self.lore:
            self._ler(app, c)
            return
        if self.bencao:
            self._escolher_bencao(app, c)
            return
        if self.loja:
            self._loja(app, c)
            return
        if self.pausado:
            r = self.menu_pausa.atualizar(c, app)
            if c.pausa_nova or r == 0:
                self.pausado = False
            elif r == 1:
                app.ir_para(TelaOpcoes(lambda: _Retomar(self)))
            elif r == 2:
                self._guardar()
                app.ir_para(Titulo())
            return
        self.mundo._toque = self._toque_ativo
        c.painel_trocar = self.mundo.painel_rect if self.mundo.arma_perto else None
        entrada = c.ler()
        if entrada.pausa and m.fim is None:
            self.pausado = True
            app.audio.tocar("clique")
            return
        m.atualizar(entrada)
        if m.abrir_dialogo:
            self._iniciar_dialogo(m.abrir_dialogo[0], m.abrir_dialogo[1])
            m.abrir_dialogo = None
            return
        if m.abrir_lore:
            self.lore, m.abrir_lore = m.abrir_lore, None
            self.dia_t = 0
            return
        if m.abrir_bencao:
            self.bencao, self.ben_sel = m.abrir_bencao, 1
            m.abrir_bencao = None
            c.limpar_toques() if hasattr(c, "limpar_toques") else None
            return
        if m.abrir_loja:
            m.abrir_loja = False
            if not m.vendedor_falou and self.sessao.fase in H.MERCADOR_FALAS:
                m.vendedor_falou = True
                self._iniciar_dialogo(H.MERCADOR_FALAS[self.sessao.fase], "loja")
                return
            self.loja, self.loja_sel = True, 0
            app.audio.tocar("clique")
            return
        if self.dica > 0:
            self.dica -= 1
        if m.fim == "morreu":
            self.sessao.gemas += FASES.index(self.sessao.fase) + self.sessao.abates // 12   # cada partida rende gemas
            self._guardar()
            app.ir_para(FimDeJogo(self.sessao, False, self._repetir))
        elif m.fim == "fase":
            i = FASES.index(self.sessao.fase)
            self.sessao.fase = FASES[i + 1]
            self.sessao.gemas += 3
            self.sessao.vida = min(self.sessao.vida_max, self.sessao.vida + 2)
            self._guardar()
            app.ir_para(CenaJogo(self.sessao))
            app._vel = 0.045   # transição lenta: deixa o som do portal terminar
        elif m.terminou:
            self.sessao.gemas += 5
            self._guardar()
            from cenas_extra import Historia
            slug = self.sessao.personagem
            antiga = self.sessao
            s = self.sessao
            heroi = [(H.FINAL_HEROI.get(slug, H.FINAL_HEROI["metamorfo"]), "luz")]
            if s.fase == "1-4":   # fim do Capítulo 1: segue direto para o Capítulo 2
                s.fase = "2-1"
                s.vida = s.vida_max
                slides = heroi + (H.EPILOGO_VERDADEIRO if s.paginas >= 3 else H.EPILOGO) + H.INTRO_C2
                app.ir_para(Historia(slides, lambda: CenaJogo(s)))
            else:
                from classes import sessao_ng
                novo = lambda: CenaJogo(sessao_ng(slug, antiga))
                fim = H.EPILOGO_FINAL_VERDADEIRO if s.paginas >= 6 else H.EPILOGO_FINAL
                app.ir_para(Historia(fim, lambda: FimDeJogo(s, True, novo)))

    def _iniciar_dialogo(self, falas, depois):
        self.dialogo, self.dia_i, self.dia_t, self.dia_depois = list(falas), 0, 0, depois

    def _ler(self, app, c):
        """Pergaminho ou diálogo: texto aparece letra por letra; toque/Enter fecha ou avança."""
        texto = self.lore[1] if self.lore else self.dialogo[self.dia_i][1]
        self.dia_t += 1
        pronto = self.dia_t * 1.6 >= len(texto)
        clique = bool(c.teclas_novas & {pygame.K_RETURN, pygame.K_SPACE, pygame.K_f, pygame.K_j}) or bool(c.toques)
        if not clique:
            return
        if not pronto:
            self.dia_t = 9999
            return
        app.audio.tocar("clique")
        self.dia_t = 0
        if self.lore:
            self.lore = None
        else:
            self.dia_i += 1
            if self.dia_i >= len(self.dialogo):
                depois, self.dialogo = self.dia_depois, None
                if depois == "loja":
                    self.loja, self.loja_sel = True, 0

    def _quebrar(self, texto, largura=34):
        linhas, atual = [], ""
        for p in texto.split():
            if len(atual) + len(p) + 1 > largura:
                linhas.append(atual)
                atual = p
            else:
                atual = (atual + " " + p).strip()
        linhas.append(atual)
        return linhas

    def _desenhar_leitura(self, tela):
        ui.escurecer(tela, 150)
        if self.lore:
            titulo, texto, cor, moldura = self.lore[0], self.lore[1], (226, 208, 160), (170, 140, 90)
            r = pygame.Rect(50, 70, 380, 112)
        else:
            nome, texto = self.dialogo[self.dia_i]
            titulo = nome
            cor, moldura = ((240, 130, 140), (150, 40, 60)) if "Rei" in nome else ((130, 210, 255), (60, 110, 160)) if nome == "Ossian" else ((235, 228, 215), (110, 100, 125))
            r = pygame.Rect(30, 174, 420, 82)
        ui.painel(tela, r, False)
        pygame.draw.rect(tela, moldura, r, 1)
        y = r.y + 8
        if titulo:
            ui.texto(tela, titulo, (r.x + 12, y), cor, 20)
            y += 20
        mostrado = texto[: int(self.dia_t * 1.6)]
        for ln in self._quebrar(mostrado, 44 if not self.lore else 40):
            ui.texto(tela, ln, (r.x + 12, y), (235, 228, 215), 17, sombra=False)
            y += 14
        if self.dia_t * 1.6 >= len(texto) and (self.dia_t // 20) % 2 == 0:
            ui.texto(tela, "▼" if False else "continuar...", (r.right - 10, r.bottom - 16), (170, 160, 180), 13, direita=True, sombra=False)

    def _cartas_rect(self):
        return [pygame.Rect(22 + i * 148, 70, 138, 132) for i in range(3)]

    def _escolher_bencao(self, app, c):
        n = len(self.bencao)
        if pygame.K_LEFT in c.teclas_novas:
            self.ben_sel = (self.ben_sel - 1) % n
        if pygame.K_RIGHT in c.teclas_novas:
            self.ben_sel = (self.ben_sel + 1) % n
        esc = None
        if c.teclas_novas & {pygame.K_RETURN, pygame.K_SPACE}:
            esc = self.ben_sel
        for k, tecla in enumerate((pygame.K_1, pygame.K_2, pygame.K_3)):
            if tecla in c.teclas_novas and k < n:
                esc = k
        for x, y in c.toques:
            for i, r in enumerate(self._cartas_rect()[:n]):
                if r.collidepoint(x, y):
                    self.ben_sel = esc = i
        if esc is not None:
            self.mundo.aplicar_bencao(self.bencao[esc])
            self.bencao = None

    def _desenhar_bencao(self, tela):
        from dados import BENCAOS, RARIDADE_COR, RARIDADE_NOME
        ui.escurecer(tela, 175)
        ui.texto(tela, "Altar de Bênçãos", (LARGURA // 2, 14), (210, 150, 255), 34, centro=True)
        ui.texto(tela, "Escolha uma (toque, setas + Enter ou teclas 1-2-3)", (LARGURA // 2, 46), (200, 190, 210), 15, centro=True)
        for i, (id_, r) in enumerate(zip(self.bencao, self._cartas_rect())):
            nome, desc, rar, mx = BENCAOS[id_]
            cor = RARIDADE_COR[rar]
            ui.painel(tela, r, i == self.ben_sel)
            pygame.draw.rect(tela, cor, r, 1)
            ui.texto(tela, nome, (r.centerx, r.y + 12), cor, 20, centro=True)
            ui.texto(tela, ["Comum", "Rara", "Épica"][rar], (r.centerx, r.y + 30), cor, 13, centro=True, sombra=False)
            # descrição em até 3 linhas
            palavras, linha, y = desc.split(), "", r.y + 54
            for p in palavras:
                if len(linha) + len(p) + 1 > 17:
                    ui.texto(tela, linha, (r.centerx, y), (235, 228, 215), 16, centro=True, sombra=False)
                    linha, y = p, y + 14
                else:
                    linha = (linha + " " + p).strip()
            ui.texto(tela, linha, (r.centerx, y), (235, 228, 215), 16, centro=True, sombra=False)
            tem = self.sessao.perks.get(id_, 0)
            if tem:
                ui.texto(tela, f"Você tem: {tem}", (r.centerx, r.bottom - 14), (170, 160, 180), 13, centro=True, sombra=False)
            ui.texto(tela, str(i + 1), (r.x + 6, r.y + 4), (150, 140, 160), 14, sombra=False)

    def _loja(self, app, c):
        m = self.mundo
        n = 4
        if pygame.K_UP in c.teclas_novas:
            self.loja_sel = (self.loja_sel - 1) % n
        if pygame.K_DOWN in c.teclas_novas:
            self.loja_sel = (self.loja_sel + 1) % n
        ativar = None
        if c.teclas_novas & {pygame.K_RETURN, pygame.K_SPACE}:
            ativar = self.loja_sel
        for x, y in c.toques:
            for i, r in enumerate(self._itens_rect):
                if r.collidepoint(x, y):
                    self.loja_sel = ativar = i
            if self._sair_rect.collidepoint(x, y):
                ativar = 3
        if c.pausa_nova:
            ativar = 3
        if ativar == 3:
            self.loja = False
            app.audio.tocar("clique")
        elif ativar is not None:
            self.loja_msg = (m.comprar(ativar), 100)
        if self.loja_msg[1]:
            self.loja_msg = (self.loja_msg[0], self.loja_msg[1] - 1)

    # ---------- desenho ----------
    def desenhar(self, tela):
        m = self.mundo
        m.desenhar(tela)
        self._interface(tela)
        if self.dialogo or self.lore:
            self._desenhar_leitura(tela)
        elif self.bencao:
            self._desenhar_bencao(tela)
        elif self.loja:
            self._desenhar_loja(tela)
        elif self.pausado:
            ui.escurecer(tela, 150)
            ui.texto(tela, t("pausado"), (LARGURA // 2, 70), ui.OURO, 34, centro=True)
            self.menu_pausa.desenhar(tela)

    def _desenhar_loja(self, tela):
        m = self.mundo
        ui.escurecer(tela, 170)
        ui.texto(tela, "Mercador", (LARGURA // 2, 14), ui.OURO, 34, centro=True)
        ui.texto(tela, "Moedas: %d" % self.sessao.moedas, (LARGURA // 2, 44), (250, 215, 100), 22, centro=True)
        for i, ((id_, vendido), r) in enumerate(zip(m.estoque, self._itens_rect)):
            nome, desc, preco = ITENS_LOJA[id_]
            ui.painel(tela, r, i == self.loja_sel)
            cor = ui.CINZA if vendido else ui.BRANCO
            ui.texto(tela, nome, (r.x + 10, r.y + 5), cor if vendido else ui.OURO, 19)
            ui.texto(tela, desc, (r.x + 10, r.y + 20), cor, 15, sombra=False)
            ui.texto(tela, "Vendido" if vendido else f"{preco} moedas", (r.right - 10, r.y + 11),
                     ui.CINZA if vendido else ((250, 215, 100) if self.sessao.moedas >= preco else (230, 110, 100)),
                     18, direita=True)
        ui.botao(tela, self._sair_rect, "Sair", self.loja_sel == 3, tam=18)
        if self.loja_msg[1]:
            ui.texto(tela, self.loja_msg[0], (LARGURA // 2, 226), (255, 235, 180), 20, centro=True)

    def _interface(self, tela):
        m, j = self.mundo, self.mundo.jogador
        n = j.vida_max // 2
        for i in range(n):
            est = max(0, min(2, int(j.vida - i * 2)))
            tela.blit(ui.coracao(est), (8 + (i % 8) * 11, 8 + (i // 8) * 10))
        y = 10 + ((n - 1) // 8 + 1) * 10
        tela.blit(ui.moeda_icone(), (8, y))
        ui.texto(tela, str(self.sessao.moedas), (19, y - 1), ui.OURO, 16)
        ui.texto(tela, "◆ %d" % self.sessao.gemas if False else "gemas %d" % self.sessao.gemas, (50, y - 1), (130, 210, 255), 14)
        ui.texto(tela, f"{self.sessao.pontos}", (8, y + 11), (200, 190, 170), 14)
        _a = achar_arma(self.sessao.personagem, self.sessao.arma)
        arma = _a[1] if _a else ""
        ui.texto(tela, arma, (8, y + 23), (170, 160, 150), 13, sombra=False)
        nb = sum(self.sessao.perks.values())
        if nb:
            ui.texto(tela, f"Bênçãos: {nb}", (8, y + 34), (190, 130, 240), 13, sombra=False)
        if self.sessao.lore:
            ui.texto(tela, f"Pergaminhos: {self.sessao.lore}", (8, y + 45), (226, 208, 160), 13, sombra=False)
        if not self.pausado and not self.loja and not self.bencao:
            m.minimapa.desenhar(tela, m, m.tempo)
        if m.combo >= 2:
            ui.texto(tela, f"COMBO x{min(m.combo, 8)}", (LARGURA // 2, 8), (255, 200, 90), 20, centro=True)
        if not self._toque_ativo:
            c = CLASSES[j.personagem]
            pronto = 1 - j.esp_cd / max(1, j.esp_cd_max) if j.personagem != "lobo" else j.tempo_lobo / 480
            if j.personagem == "metamorfo" and j.esp_cd <= 0:
                pronto = 1
            ui.texto(tela, f"E: {c['esp_nome']}", (8, ALTURA - 24), ui.BRANCO if pronto >= 1 else ui.CINZA, 14)
            ui.barra(tela, (8, ALTURA - 11, 74, 5), max(0, min(1, pronto)),
                     (110, 150, 240) if pronto >= 1 else (90, 90, 120))
        mc = m.minichefe
        if mc and mc.vivo and not (m.chefe and m.chefe.vivo):
            ui.texto(tela, mc.nome, (LARGURA // 2, ALTURA - 32), (240, 170, 150), 16, centro=True)
            ui.barra(tela, (LARGURA // 2 - 90, ALTURA - 18, 180, 8), max(0, mc.hp / mc.hp_max), (210, 60, 80))
        ch = m.chefe
        if ch and ch.vivo and ch.estado != "surgindo":
            ui.texto(tela, getattr(ch, "nome", None) or t("chefe"), (LARGURA // 2, ALTURA - 32), (240, 210, 140), 16, centro=True)
            ui.barra(tela, (LARGURA // 2 - 110, ALTURA - 18, 220, 8), ch.hp / ch.hp_max, (190, 30, 50))
        if m.aviso_t > 0:
            ui.texto(tela, m.aviso_txt, (LARGURA // 2, 70), (255, 235, 170), 24, centro=True)
        if m.titulo_t > 0 and not self.pausado:
            k = min(1.0, m.titulo_t / 40, (150 - m.titulo_t) / 30)
            s = pygame.Surface((LARGURA, 84), pygame.SRCALPHA)
            s.fill((0, 0, 0, int(150 * max(0, k))))
            tela.blit(s, (0, 90))
            img1 = ui.fonte(18).render(f"Fase {self.sessao.fase}" + (f"  -  Novo Jogo+ {self.sessao.ng}" if self.sessao.ng else ""), False, (200, 170, 100))
            img2 = ui.texto_grande(NOMES_FASES[self.sessao.fase], 28, 1, (240, 224, 190), (180, 140, 90))
            img3 = ui.fonte(17).render(H.FASE_HEROI.get(self.sessao.personagem, {}).get(self.sessao.fase, H.FASE_TEXTO[self.sessao.fase]), False, (190, 180, 200))
            img4 = ui.fonte(16).render(H.SILENCIO.get(self.sessao.fase, ""), False, (200, 110, 130))
            for im in (img1, img2, img3, img4):
                im.set_alpha(int(255 * max(0, k)))
            tela.blit(img1, ((LARGURA - img1.get_width()) // 2, 93))
            tela.blit(img2, ((LARGURA - img2.get_width()) // 2, 108))
            tela.blit(img3, ((LARGURA - img3.get_width()) // 2, 134))
            tela.blit(img4, ((LARGURA - img4.get_width()) // 2, 153))
        if self.dica > 0 and not self.pausado and self.sessao.fase == "1-1":
            txt = t("dica_toque") if self._toque_ativo else t("dica_teclado")
            ui.texto(tela, txt, (LARGURA // 2, 168), (230, 220, 200), 16, centro=True)
        if not self.pausado and not self.loja:
            pronto = 1.0 if j.personagem == "lobo" else 1 - j.esp_cd / max(1, j.esp_cd_max)
            self._ctrl.desenhar(tela, pronto, 1 - j.dash_cd / 42)


class _Retomar(Cena):
    """Volta das opções para a mesma partida em pausa."""
    def __new__(cls, cena):
        cena.pausado = True
        return cena
