"""Tira fotos das telas de menu para conferir o visual."""
import os, sys
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import pygame
pygame.init(); pygame.display.set_mode((960, 540))
import cenas
from classes import Sessao
from app import App
tela = pygame.Surface((480, 270))
app = App()
saida = os.path.join(RAIZ, "tools", "fotos"); os.makedirs(saida, exist_ok=True)
def foto(nome, cena, n=40):
    cena.entrar(app)
    for _ in range(n):
        app.controle.novo_quadro(); cena.atualizar(app); cena.desenhar(tela)
    pygame.image.save(tela, os.path.join(saida, nome + ".png"))
foto("m_titulo", cenas.Titulo()); foto("m_selecao", cenas.Selecao())
foto("m_opcoes", cenas.TelaOpcoes(cenas.Titulo)); foto("m_creditos", cenas.Creditos())
s = Sessao("mago"); s.moedas = 12; s.pontos = 340
foto("m_fim", cenas.FimDeJogo(s, True, None), 60)
foto("m_caiu", cenas.FimDeJogo(s, False, None), 60)
imgs = [pygame.image.load(os.path.join(saida, f + ".png")) for f in ("m_titulo", "m_selecao", "m_opcoes", "m_fim")]
m = pygame.Surface((960, 540))
for i, im in enumerate(imgs): m.blit(im, ((i % 2) * 480, (i // 2) * 270))
pygame.image.save(m, os.environ.get("MOSAICO", "/tmp/mosaico_menus.png"))
