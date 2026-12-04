"""Telas do jogo: título, escolha de personagem, opções, créditos, fim de jogo."""
import math
import random
import sys

import pygame

import recursos
from classes import CLASSES, NOMES_FASES, ORDEM
from config import ALTURA, LARGURA
from idiomas import t
from opcoes import alternar_tela_cheia, opcoes
import ui
from ui import BRANCO, CINZA, OURO, OURO_ESC

WEB = sys.platform == "emscripten"


def _tijolos():
    """Fundo de pedra da cripta, desenhado uma vez."""
    rng = random.Random(7)
    s = pygame.Surface((LARGURA, ALTURA))
    s.fill((26, 20, 30))
    for y in range(0, ALTURA, 14):
        desloc = 0 if (y // 14) % 2 == 0 else 12
        for x in range(-24, LARGURA, 24):
            x0 = x + desloc
            tom = rng.randint(-5, 6)
            pygame.draw.rect(s, (34 + tom, 27 + tom, 38 + tom), (x0 + 1, y + 1, 22, 12))
            pygame.draw.line(s, (46 + tom, 38 + tom, 50 + tom), (x0 + 1, y + 1), (x0 + 22, y + 1))
            pygame.draw.line(s, (18, 13, 20), (x0 + 1, y + 12), (x0 + 22, y + 12))
    # vinheta
    v = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    for i in range(0, 120, 3):
        a = int(150 * (1 - i / 120) ** 2)
        pygame.draw.rect(v, (0, 0, 0, a), (i, i, LARGURA - 2 * i, ALTURA - 2 * i), 3)
    s.blit(v, (0, 0))
    return s


def _arco_gotico(cor_luz):
    s = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    cx = LARGURA // 2
    pts = []
    for k in range(0, 181, 6):
        a = math.radians(k)
        pts.append((cx + math.cos(a) * 118, 96 - math.sin(a) * 118 * 1.05))
    pts = [(cx + 118, 270), (cx + 118, 96)] + pts[::-1][:-1] + [(cx - 118, 96), (cx - 118, 270)]
    pygame.draw.polygon(s, (12, 8, 18, 235), pts)
    pygame.draw.lines(s, (76, 60, 84), False, pts[1:-1], 3)
    glow = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    pygame.draw.circle(glow, cor_luz + (34,), (cx, 150), 110)
    pygame.draw.circle(glow, cor_luz + (30,), (cx, 150), 70)
    s.blit(glow, (0, 0))
    return s


def tocha_grande(tela, x, y, tempo):
    pygame.draw.rect(tela, (50, 38, 36), (x - 3, y, 6, 30))
    pygame.draw.rect(tela, (80, 62, 54), (x - 7, y - 2, 14, 5))
    pygame.draw.rect(tela, (30, 22, 24), (x - 7, y + 3, 14, 2))
    f = (tempo // 5) % 4
    h = (14, 17, 15, 12)[f]
    pygame.draw.polygon(tela, (190, 50, 20), [(x - 8, y - 2), (x, y - 2 - h - 6), (x + 8, y - 2)])
    pygame.draw.polygon(tela, (240, 120, 30), [(x - 6, y - 2), (x + (f - 1), y - 2 - h - 2), (x + 6, y - 2)])
    pygame.draw.polygon(tela, (255, 215, 90), [(x - 3, y - 2), (x, y - 2 - h + 3), (x + 3, y - 2)])


def _quebrar_linhas(*a, **k):
    pass


class Cena:
    musica = "menu"

    def entrar(self, app):
        pass

    def atualizar(self, app):
        pass

    def desenhar(self, tela):
        pass


class Menu:
    """Lista vertical de botões com teclado e toque."""

    def __init__(self, rotulos, y0, larg=170, alt=24, sep=5):
        self.rotulos = list(rotulos)
        self.sel = 0
        self.rects = [pygame.Rect((LARGURA - larg) // 2, y0 + i * (alt + sep), larg, alt)
                      for i in range(len(rotulos))]

    def atualizar(self, ctrl, app):
        """Devolve o índice ativado (ou None)."""
        n = len(self.rects)
        if pygame.K_UP in ctrl.teclas_novas or pygame.K_w in ctrl.teclas_novas:
            self.sel = (self.sel - 1) % n
            app.audio.tocar("clique")
        if pygame.K_DOWN in ctrl.teclas_novas or pygame.K_s in ctrl.teclas_novas:
            self.sel = (self.sel + 1) % n
            app.audio.tocar("clique")
        if ctrl.hover_novo and ctrl.hover:
            for i, r in enumerate(self.rects):
                if r.collidepoint(ctrl.hover) and self.sel != i:
                    self.sel = i
        for x, y in ctrl.toques:
            for i, r in enumerate(self.rects):
                if r.collidepoint(x, y):
                    self.sel = i
                    app.audio.tocar("clique")
                    return i
        if ctrl.teclas_novas & {pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER}:
            app.audio.tocar("clique")
            return self.sel
        return None

    def desenhar(self, tela):
        for i, (r, rot) in enumerate(zip(self.rects, self.rotulos)):
            ui.botao(tela, r, rot, i == self.sel)


class Titulo(Cena):
    def __init__(self):
        self.t = 0
        self.fundo = _tijolos()
        self.arco = _arco_gotico((150, 70, 210))
        itens = [t("iniciar"), "Loja de Gemas", t("opcoes"), t("creditos")] + ([] if WEB else [t("sair")])
        self.menu = Menu(itens, 104, alt=20, sep=3)
        self.b_fs = pygame.Rect(6, 6, 26, 18)
        self.brasas = []
        self.heroi = {s: recursos.carregar_topo(s) for s in ORDEM}

    def atualizar(self, app):
        self.t += 1
        if self.t % 5 == 0:
            self.brasas.append([random.choice((60, 420)) + random.randint(-14, 14), 120,
                                random.uniform(-0.2, 0.2), random.uniform(-0.7, -0.3), random.randint(60, 150)])
        for b in self.brasas:
            b[0] += b[2] + math.sin(self.t / 20 + b[1]) * 0.1
            b[1] += b[3]
            b[4] -= 1
        self.brasas = [b for b in self.brasas if b[4] > 0]
        for x, y in app.controle.toques:
            if self.b_fs.collidepoint(x, y):
                alternar_tela_cheia()
                app.audio.tocar("clique")
                return
        r = self.menu.atualizar(app.controle, app)
        if r is None:
            return
        rot = self.menu.rotulos[r]
        if rot == t("iniciar"):
            app.ir_para(Selecao())
        elif rot == "Loja de Gemas":
            from cenas_extra import LojaGemas
            app.ir_para(LojaGemas())
        elif rot == t("opcoes"):
            app.ir_para(TelaOpcoes(Titulo))
        elif rot == t("creditos"):
            from cenas_extra import Creditos
            app.ir_para(Creditos())
        else:
            app.sair()

    def desenhar(self, tela):
        tela.blit(self.fundo, (0, 0))
        tela.blit(self.arco, (0, 0))
        for x in (62, 418):
            tocha_grande(tela, x, 104, self.t)
            pygame.draw.circle(tela, (255, 140, 40), (x, 94), 3 + (self.t // 5) % 2)
        brilho = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        for x in (62, 418):
            for r in range(52, 8, -6):
                pygame.draw.circle(brilho, (255, 120, 30, 5 + (self.t // 6) % 3), (x, 96), r)
        tela.blit(brilho, (0, 0))
        for b in self.brasas:
            tela.fill((255, 170 - int(b[4] / 2), 60), (int(b[0]), int(b[1]), 1, 1))
        a = ui.texto_grande("CRIPTA DOS", 24, 2, (240, 224, 190), (176, 140, 90))
        b = ui.texto_grande("ESQUECIDOS", 34, 2, (240, 90, 80), (130, 20, 40))
        oy = int(math.sin(self.t / 40) * 2)
        tela.blit(a, ((LARGURA - a.get_width()) // 2, 14 + oy))
        tela.blit(b, ((LARGURA - b.get_width()) // 2, 44 + oy))
        self.menu.desenhar(tela)
        # heróis em fila, respirando
        for i, slug in enumerate(ORDEM):
            img = self.heroi[slug]["baixo"][4 + (self.t // 32 + i) % 2]
            img = pygame.transform.scale(img, (48, 48))
            x = 24 + i * 100 if i < 5 else 0
            tela.blit(img, (x + (0 if i % 2 else 0), 222))
        pygame.draw.line(tela, (60, 48, 64), (0, 268), (LARGURA, 268))
        ui.painel(tela, self.b_fs, False, 200)
        for (px, py, dx, dy) in ((10, 10, 1, 1), (27, 10, -1, 1), (10, 20, 1, -1), (27, 20, -1, -1)):
            pygame.draw.line(tela, OURO, (px, py), (px + 4 * dx, py))
            pygame.draw.line(tela, OURO, (px, py), (px, py + 4 * dy))
        import salvar
        from config import VERSAO
        ui.texto(tela, "v" + VERSAO, (4, ALTURA - 12), (90, 80, 96), 12, sombra=False)
        ui.texto(tela, f"Gemas: {salvar.dados['gemas']}", (LARGURA - 8, 6), (130, 210, 255), 18, direita=True)
        if app_retrato(tela):
            ui.texto(tela, t("gire"), (LARGURA // 2, 4), (255, 200, 120), 16, centro=True)


def app_retrato(tela):
    try:
        w, h = pygame.display.get_surface().get_size()
        return h > w * 1.1
    except Exception:
        return False


class Selecao(Cena):
    def __init__(self):
        self.t = 0
        self.fundo = _tijolos()
        self.sel = 0
        import salvar
        self.quadros = {s: recursos.carregar_topo(s, skin=int(salvar.dados['skin_ativa'].get(s, 0))) for s in ORDEM}
        self.cartas = [pygame.Rect(18 + i * 90, 34, 84, 134) for i in range(5)]
        self.b_voltar = pygame.Rect(16, 242, 96, 22)
        self.b_comecar = pygame.Rect(LARGURA - 16 - 130, 242, 130, 22)

    def atualizar(self, app):
        self.t += 1
        c = app.controle
        if pygame.K_LEFT in c.teclas_novas or pygame.K_a in c.teclas_novas:
            self.sel = (self.sel - 1) % 5
            app.audio.tocar("clique")
        if pygame.K_RIGHT in c.teclas_novas or pygame.K_d in c.teclas_novas:
            self.sel = (self.sel + 1) % 5
            app.audio.tocar("clique")
        for k, slug in ((pygame.K_1, 0), (pygame.K_2, 1), (pygame.K_3, 2), (pygame.K_4, 3), (pygame.K_5, 4)):
            if k in c.teclas_novas:
                self.sel = slug
        comecar = bool(c.teclas_novas & {pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER})
        for x, y in c.toques:
            for i, r in enumerate(self.cartas):
                if r.collidepoint(x, y):
                    if self.sel == i and False:
                        comecar = True
                    self.sel = i
                    app.audio.tocar("clique")
            if self.b_comecar.collidepoint(x, y):
                comecar = True
            if self.b_voltar.collidepoint(x, y):
                app.audio.tocar("clique")
                app.ir_para(Titulo())
                return
        if pygame.K_ESCAPE in c.teclas_novas:
            app.ir_para(Titulo())
            return
        if comecar:
            from cena_jogo import CenaJogo
            from cenas_extra import Historia
            from classes import Sessao
            import historia as H
            app.audio.tocar("espada")
            slug = ORDEM[self.sel]
            paginas = H.INTRO + [(H.HEROIS[slug] + "  " + H.FINAL_INTRO, "cripta")]
            app.ir_para(Historia(paginas, lambda: CenaJogo(Sessao(slug)), slug))

    def desenhar(self, tela):
        tela.blit(self.fundo, (0, 0))
        ui.texto(tela, t("escolha"), (LARGURA // 2, 10), OURO, 26, centro=True)
        for i, (r, slug) in enumerate(zip(self.cartas, ORDEM)):
            sel = i == self.sel
            ui.painel(tela, r, sel)
            c = CLASSES[slug]
            quad = self.quadros[slug]["baixo"]
            f = (self.t // 7) % 4 if sel else 4 + (self.t // 32) % 2
            img = pygame.transform.scale(quad[f], (64, 64))
            if sel:
                halo = pygame.Surface((70, 24), pygame.SRCALPHA)
                pygame.draw.ellipse(halo, (232, 200, 120, 60), halo.get_rect())
                tela.blit(halo, (r.centerx - 35, r.y + 58))
            tela.blit(img, (r.centerx - 32, r.y + 6 - (2 if sel else 0)))
            ui.texto(tela, t("p_" + slug), (r.centerx, r.y + 72), OURO if sel else BRANCO, 18, centro=True)
            for k, (rot, v) in enumerate(zip((t("vida"), t("dano"), t("veloc")), c["estrelas"])):
                y = r.y + 90 + k * 14
                ui.texto(tela, rot, (r.x + 6, y), CINZA, 14, sombra=False)
                for p in range(5):
                    cor = (OURO if p < v else (50, 40, 54))
                    pygame.draw.rect(tela, cor, (r.x + 40 + p * 8, y + 2, 6, 6))
        c = CLASSES[ORDEM[self.sel]]
        ui.painel(tela, (18, 172, LARGURA - 36, 60))
        ui.texto(tela, f"{t('ataque')}: ", (28, 180), OURO_ESC, 17)
        ui.texto(tela, c["ataque_nome"], (28 + 62, 180), BRANCO, 17)
        ui.texto(tela, f"{t('especial')}: ", (28, 200), OURO_ESC, 17)
        ui.texto(tela, c["esp_nome"], (28 + 62, 200), BRANCO, 17)
        ui.texto(tela, DESCRICOES[ORDEM[self.sel]], (28, 216), CINZA, 15, sombra=False)
        ui.botao(tela, self.b_voltar, t("voltar"), False, tam=18)
        ui.botao(tela, self.b_comecar, t("comecar"), True, tam=20)


DESCRICOES = {
    "cavaleiro": "Resistente. O escudo reflete projéteis inimigos.",
    "mago": "Frágil, mas muito forte à distância.",
    "druida": "Espinhos que perseguem e cura que prende inimigos.",
    "arqueiro": "Rápido e certeiro, chove flechas sobre a área.",
    "metamorfo": "Vira lobo: mais veloz e com mordida forte.",
}


class TelaOpcoes(Cena):
    def __init__(self, voltar_para):
        self.voltar_para = voltar_para
        self.fundo = _tijolos()
        self.sel = 0
        linhas = ["som", "volume", "musica", "tela_cheia", "toque", "voltar"]
        self.linhas = linhas
        self.rects = [pygame.Rect(90, 48 + i * 31, 300, 26) for i in range(len(linhas))]

    def _rotulo(self, k):
        if k == "som":
            return f"{t('som')}: {t('ligado') if opcoes.som else t('desligado')}"
        if k == "volume":
            return f"{t('volume')}: " + "|" * opcoes.volume + "." * (10 - opcoes.volume)
        if k == "musica":
            return "Música: " + "|" * opcoes.musica + "." * (10 - opcoes.musica)
        if k == "tela_cheia":
            return f"{t('tela_cheia')}: {t('sim') if opcoes.tela_cheia else t('nao')}"
        if k == "toque":
            return f"{t('toque')}: {t(opcoes.toque)}"
        return t("voltar")

    def _mudar(self, app, k, d):
        if k == "som" and d == 0:
            opcoes.som = not opcoes.som
        elif k == "volume":
            opcoes.volume = max(0, min(10, opcoes.volume + (d or 1)))
            if opcoes.volume > 10 or d == 0 and opcoes.volume == 10:
                pass
            app.audio.aplicar_volume()
        elif k == "musica":
            opcoes.musica = max(0, min(10, opcoes.musica + (d or 1)))
            app.audio.aplicar_volume()
        elif k == "tela_cheia" and d == 0:
            opcoes.tela_cheia = not opcoes.tela_cheia
            alternar_tela_cheia()
        elif k == "toque":
            ordem = ["auto", "ligado", "desligado"]
            opcoes.toque = ordem[(ordem.index(opcoes.toque) + (d or 1)) % 3]
        elif k == "voltar":
            app.ir_para(self.voltar_para())
            return
        app.audio.tocar("clique")

    def atualizar(self, app):
        c = app.controle
        n = len(self.linhas)
        if pygame.K_UP in c.teclas_novas:
            self.sel = (self.sel - 1) % n
        if pygame.K_DOWN in c.teclas_novas:
            self.sel = (self.sel + 1) % n
        k = self.linhas[self.sel]
        if pygame.K_LEFT in c.teclas_novas:
            self._mudar(app, k, -1)
        if pygame.K_RIGHT in c.teclas_novas:
            self._mudar(app, k, 1)
        if c.teclas_novas & {pygame.K_RETURN, pygame.K_SPACE}:
            self._mudar(app, k, 0)
        if pygame.K_ESCAPE in c.teclas_novas:
            app.ir_para(self.voltar_para())
            return
        for x, y in c.toques:
            for i, r in enumerate(self.rects):
                if r.collidepoint(x, y):
                    self.sel = i
                    kk = self.linhas[i]
                    d = 0
                    if kk in ("volume", "toque", "musica"):
                        d = -1 if x < r.x + 60 else 1 if x > r.right - 60 else 0
                        if d == 0 and kk in ("volume", "musica"):
                            d = 1 if x > r.centerx else -1
                    self._mudar(app, kk, d)
                    return

    def desenhar(self, tela):
        tela.blit(self.fundo, (0, 0))
        ui.texto(tela, t("opcoes"), (LARGURA // 2, 14), OURO, 32, centro=True)
        for i, (r, k) in enumerate(zip(self.rects, self.linhas)):
            ui.botao(tela, r, self._rotulo(k), i == self.sel, tam=20)
            if k in ("volume", "toque", "musica"):
                for lado, sinal in ((-1, "<"), (1, ">")):
                    ui.texto(tela, sinal, (r.x + 22 if lado < 0 else r.right - 22, r.centery - 6), OURO_ESC, 20, centro=True)


DICAS = {
    "Esqueleto": "esqueletos golpeiam de perto: recue depois do golpe deles.",
    "Morcego": "morcegos são rápidos: ataque quando eles se aproximam.",
    "Fantasma": "fantasmas atravessam paredes: fique em movimento.",
    "Cultista": "cultistas atiram de longe: use os pilares como cobertura.",
    "Armadura Maldita": "a armadura é lenta: bata e recue, sem ficar parado.",
    "Baú Mímico": "desconfie de baús em salas com vários: alguns mordem!",
    "Rei Esquecido": "o rei muda de fase com pouca vida: guarde o poder especial.",
    "_": "pegue as bênçãos dos altares e gaste moedas na loja entre as lutas.",
}


class FimDeJogo(Cena):
    def __init__(self, sessao, venceu, repetir):
        self.musica = "menu" if venceu else None
        self.sessao, self.venceu, self.repetir = sessao, venceu, repetir
        self.t = 0
        self.fundo = _tijolos()
        rot = ("Novo Jogo+ %d" % (sessao.ng + 1)) if venceu else t("de_novo")
        self.menu = Menu([rot, t("menu_principal")], 188, 200)
        self.brasas = []

    def atualizar(self, app):
        self.t += 1
        if self.venceu and self.t % 3 == 0:
            self.brasas.append([random.randint(0, LARGURA), ALTURA, random.uniform(-0.2, 0.2),
                                random.uniform(-1.0, -0.4), random.randint(80, 200)])
        for b in self.brasas:
            b[0] += b[2]
            b[1] += b[3]
            b[4] -= 1
        self.brasas = [b for b in self.brasas if b[4] > 0]
        if self.t < 30:
            return
        r = self.menu.atualizar(app.controle, app)
        if r == 0:
            app.ir_para(self.repetir())
        elif r == 1:
            app.ir_para(Titulo())

    def desenhar(self, tela):
        tela.blit(self.fundo, (0, 0))
        cor = ((240, 220, 140), (190, 120, 40)) if self.venceu else ((220, 60, 60), (100, 10, 30))
        txt = ui.texto_grande(t("venceu") if self.venceu else t("caiu"), 26, 2, cor[0], cor[1])
        tela.blit(txt, ((LARGURA - txt.get_width()) // 2, 8))
        for b in self.brasas:
            tela.fill((255, 200 - int(b[4] / 2), 70), (int(b[0]), int(b[1]), 2, 2))
        s = self.sessao
        import salvar
        from dados import BENCAOS
        seg = s.tempo // 60
        linhas = [
            (f"Fase {s.fase}: {NOMES_FASES.get(s.fase, '')}", (200, 170, 100)),
            (f"Inimigos derrotados: {s.abates}", BRANCO),
            (f"Tempo: {seg // 60}:{seg % 60:02d}", BRANCO),
            (f"Pontos: {s.pontos}   Recorde: {max(s.pontos, salvar.dados.get('recorde', 0))}", BRANCO),
            (f"Gemas ganhas: +{s.gemas_total}", (130, 210, 255)),
        ]
        if s.perks:
            nomes = ", ".join((BENCAOS[k][0] if k in BENCAOS else k) + (f" x{v}" if v > 1 else "") for k, v in s.perks.items())
            linhas.append(("Bênçãos: " + (nomes if len(nomes) < 46 else nomes[:43] + "..."), (190, 130, 240)))
        if s.lore:
            linhas.append((f"Pergaminhos lidos: {s.lore}", (226, 208, 160)))
        if not self.venceu and s.algoz:
            linhas.append((f"Derrotado por: {s.algoz}", (230, 110, 110)))
        y = 58
        for txt, cor in linhas:
            ui.texto(tela, txt, (LARGURA // 2, y), cor, 16, centro=True)
            y += 13
        if not self.venceu:
            dica = DICAS.get(s.algoz, DICAS["_"])
            ui.texto(tela, "Dica: " + dica, (LARGURA // 2, 164), (170, 165, 150), 14, centro=True, sombra=False)
        if self.t >= 30:
            self.menu.desenhar(tela)
