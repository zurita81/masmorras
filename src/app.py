"""Laço principal e gerenciador de telas (quem inicia é o main.py da raiz do projeto).

O laço é "async" de propósito: é o que a ferramenta pygbag exige
para publicar o jogo no navegador (PC e celular).
"""
import asyncio
import time
import sys

import pygame

from audio import Audio
from config import ALTURA, ESCALA_JANELA, FPS, LARGURA
from entrada import Controle
from opcoes import alternar_tela_cheia
from idiomas import t


from mundo import Mundo  # noqa: E402


def _apresentar(janela, tela):
    """Amplia a tela interna para a janela, mantendo a proporção (barras pretas)."""
    jw, jh = janela.get_size()
    esc = min(jw / LARGURA, jh / ALTURA)
    if esc >= 1 and int(esc) >= esc * 0.92 and sys.platform != "emscripten":
        esc = int(esc)  # escala inteira = pixels nítidos; senão preenche a janela (fração)
    tam = (max(1, int(LARGURA * esc)), max(1, int(ALTURA * esc)))
    off = ((jw - tam[0]) // 2, (jh - tam[1]) // 2)
    janela.fill((0, 0, 0))
    if tam == (LARGURA, ALTURA):
        janela.blit(tela, off)
    else:
        janela.blit(pygame.transform.scale(tela, tam), off)
    return esc, off, (jw, jh)


class App:
    def __init__(self):
        self.controle = Controle()
        self.audio = Audio()
        self.cena = None
        self.proxima = None
        self.fade = 0.0      # 0 = claro, 1 = preto
        self.fase_fade = "entrando"
        self.rodando = True

    def ir_para(self, cena, rapido=False):
        if self.proxima is None:
            self.proxima = cena
            self.fase_fade = "saindo"
            self._vel = 0.12 if not rapido else 0.3

    def sair(self):
        self.rodando = False

    def _trocar(self):
        self.cena = self.proxima
        self.proxima = None
        self.fase_fade = "entrando"
        self.audio.pausar()
        try:
            self.cena.entrar(self)
        finally:
            self.audio.retomar()
        self.audio.musica(getattr(self.cena, 'musica', 'menu'))
        self._ligar(self.cena)

    def _ligar(self, cena):
        cena._ctrl = self.controle
        cena._toque_ativo = self.controle.toque_ativo


_ultimo_web = [None]


def _css(el, **estilo):
    for k, v in estilo.items():
        try:
            setattr(el.style, k, v)
        except Exception:
            pass


def _ajustar_web(janela, forcar=False):
    """No navegador: o canvas é 480x270 vezes 2 ou 3 (pixels nítidos e leve para o celular),
    e o CSS o estica para ocupar a maior área possível da janela, centralizado."""
    try:
        import platform
        iw, ih = int(platform.window.innerWidth), int(platform.window.innerHeight)
        if iw < 100 or ih < 100:
            return janela
        doc = platform.window.document
        if forcar:
            _css(doc.body, background="#000", margin="0px", padding="0px", overflow="hidden")
            _css(doc.documentElement, background="#000", margin="0px", padding="0px", overflow="hidden")
        el = doc.querySelector("canvas")
        prop = LARGURA / ALTURA
        if iw / ih > prop:
            ch, cw = ih, ih * prop
        else:
            cw, ch = iw, iw / prop
        # inset 0 + margin auto centraliza sempre, mesmo que o modelo do pygbag tenha margens/transform próprios
        _css(el, position="fixed", left="0px", top="0px", right="0px", bottom="0px", margin="auto",
             padding="0px", border="0px", transform="none", maxWidth="none", maxHeight="none",
             width=f"{cw}px", height=f"{ch}px", imageRendering="pixelated", background="#000")
        tam = (LARGURA, ALTURA)   # sem reescalar no Python: o navegador estica (CSS pixelado), bem mais leve
        if janela.get_size() != tam:
            return pygame.display.set_mode(tam)
    except Exception:
        pass
    return janela


async def principal(max_quadros=None, bot=None):
    try:
        await _jogar(max_quadros, bot)
    except Exception:
        import traceback
        await _mostrar_erro(traceback.format_exc())


async def _mostrar_erro(texto):
    """Se algo quebrar (principalmente no navegador), mostra o erro na tela para facilitar o conserto."""
    print(texto)
    if not pygame.get_init():
        pygame.init()
    janela = pygame.display.get_surface() or pygame.display.set_mode((960, 540))
    fonte = pygame.font.Font(None, max(14, janela.get_width() // 34))
    linhas = []
    for l in texto.splitlines()[-18:]:
        while len(l) > 46:
            linhas.append(l[:46])
            l = l[46:]
        linhas.append(l)
    for _ in range(100000):
        janela.fill((40, 0, 0))
        for i, l in enumerate(linhas[-26:]):
            janela.blit(fonte.render(l, True, (255, 230, 200)), (6, 6 + i * fonte.get_linesize()))
        pygame.display.flip()
        await asyncio.sleep(0.1)
        if any(e.type == pygame.QUIT for e in pygame.event.get()):
            return


async def _jogar(max_quadros=None, bot=None):
    pygame.init()
    web = sys.platform == "emscripten"
    esc0 = ESCALA_JANELA
    try:   # no PC, abre com a maior janela inteira que cabe na tela
        dw, dh = pygame.display.get_desktop_sizes()[0]
        esc0 = max(2, min(dw // LARGURA, (dh - 120) // ALTURA))
    except Exception:
        pass
    janela = pygame.display.set_mode((LARGURA * esc0, ALTURA * esc0), pygame.RESIZABLE)
    if web:
        janela = _ajustar_web(janela, forcar=True)
    pygame.display.set_caption(t("titulo"))
    tela = pygame.Surface((LARGURA, ALTURA))
    janela.fill((20, 14, 24))
    pygame.display.flip()
    await asyncio.sleep(0)
    relogio = pygame.time.Clock()
    from cenas_extra import Abertura
    app = App()
    app.proxima = Abertura()
    app._vel = 0.12
    app._trocar()
    app.fade = 1.0
    quadros = 0
    lento = False
    lentos = 0
    carencia = 0     # quadros sem avaliar o desempenho (depois de um engasgo: troca de fase, voltar à aba)
    t_ant = time.perf_counter()
    esc, off, jtam = 1.0, (0, 0), janela.get_size()
    while app.rodando:
        app.controle.novo_quadro()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                app.rodando = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                alternar_tela_cheia()
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_m:
                app.audio.alternar_mudo()
            else:
                app.controle.evento(ev)
        if bot:
            bot(app, quadros)
        if web and quadros % 30 == 0:
            janela = _ajustar_web(janela, forcar=(quadros % 300 == 0))
        app._ligar(app.cena)
        if app.fase_fade != "saindo":
            app.cena.atualizar(app)
        pular = lento and quadros % 2 == 1   # aparelho fraco: desenha 1 quadro sim, 1 não (a lógica continua)
        if not pular:
            app.cena.desenhar(tela)
        # fade entre telas
        if app.fase_fade == "saindo":
            app.fade = min(1.0, app.fade + app._vel)
            if app.fade >= 1.0:
                app._trocar()
        elif app.fade > 0:
            app.fade = max(0.0, app.fade - app._vel)
        if app.fade > 0 and not pular:
            veu = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            veu.fill((0, 0, 0, int(255 * app.fade)))
            tela.blit(veu, (0, 0))
        if not pular:
            esc, off, jtam = _apresentar(janela, tela)
            app.controle.definir_janela(jtam, esc, off)
            pygame.display.flip()
        relogio.tick(FPS)
        agora = time.perf_counter()
        if agora - t_ant > 0.25:    # quadro muito longo: carregou a fase ou o navegador estava com a aba escondida
            carencia = 90
            lentos = 0
            lento = False
        t_ant = agora
        if carencia > 0:
            carencia -= 1
        elif quadros % 30 == 29:
            fps = relogio.get_fps() if hasattr(relogio, "get_fps") else 60
            if 0 < fps < 40:
                lentos += 1
                if lentos >= 2 and Mundo.Q > 0:   # primeiro baixa a qualidade da luz, depois pula quadros
                    Mundo.Q -= 1
                    lentos = 0
            else:
                lentos = 0
            lento = 0 < fps < 44 and Mundo.Q == 0
        await asyncio.sleep(0)
        quadros += 1
        if max_quadros and quadros >= max_quadros:
            break
    pygame.quit()
