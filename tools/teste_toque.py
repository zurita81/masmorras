"""Simula dedos no celular: toca nos menus, usa joystick, ataque e poder."""
import os, sys
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import pygame
pygame.init(); pygame.display.set_mode((960, 540))
import cenas
from app import App
from cena_jogo import CenaJogo
from classes import Sessao
from config import LARGURA, ALTURA
ok = True
def confere(nome, cond):
    global ok
    ok &= bool(cond); print(("  OK    " if cond else "  FALHOU ") + nome)
def dedo(app, tipo, fid, x, y):
    # coordenadas internas -> normalizadas da janela 960x540 (esc 2)
    ev = pygame.event.Event(tipo, finger_id=fid, x=x * 2 / 960, y=y * 2 / 540)
    app.controle.evento(ev)
app = App(); app.controle.definir_janela((960, 540), 2, (0, 0))
tela = pygame.Surface((LARGURA, ALTURA))
# menu por toque
tit = cenas.Titulo(); tit.entrar(app)
app.controle.novo_quadro(); dedo(app, pygame.FINGERDOWN, 1, *tit.menu.rects[0].center)
confere("dedo detectado", app.controle.dedo_detectado)
confere("toque no Iniciar", tit.menu.atualizar(app.controle, app) == 0)
dedo(app, pygame.FINGERUP, 1, 0, 0)
confere("controles de toque ativos no modo auto", app.controle.toque_ativo)
# jogo
cj = CenaJogo(Sessao("cavaleiro")); cj.entrar(app); app._ligar(cj)
m = cj.mundo; j = m.jogador
x0 = j.rect.x
app.controle.novo_quadro(); dedo(app, pygame.FINGERDOWN, 2, 70, 205)
for i in range(30):
    app.controle.novo_quadro()
    if i == 0: dedo(app, pygame.FINGERMOTION, 2, 100, 205)
    cj.atualizar(app)
confere("joystick move o jogador para a direita", j.rect.x > x0 + 15)
dedo(app, pygame.FINGERUP, 2, 100, 205)
for _ in range(30): app.controle.novo_quadro(); cj.atualizar(app)
parado = j.rect.x
for _ in range(10): app.controle.novo_quadro(); cj.atualizar(app)
confere("solta o dedo e para", j.rect.x == parado)
from entrada import BOT_ATQ, BOT_ESP
app.controle.novo_quadro(); dedo(app, pygame.FINGERDOWN, 3, BOT_ATQ[0], BOT_ATQ[1])
app.controle.novo_quadro(); e = app.controle.ler()
confere("botão de ataque", e.atacar)
dedo(app, pygame.FINGERUP, 3, 0, 0)
app.controle.novo_quadro(); dedo(app, pygame.FINGERDOWN, 4, BOT_ESP[0], BOT_ESP[1])
e = app.controle.ler(); confere("botão de poder", e.especial)
cj.atualizar(app); confere("poder gasta a recarga", j.esp_cd > 0 or j.escudo > 0)
dedo(app, pygame.FINGERUP, 4, 0, 0)
app.controle.novo_quadro(); dedo(app, pygame.FINGERDOWN, 5, 458, 16)
cj.atualizar(app); confere("botão de pausa", cj.pausado)
cj.desenhar(tela)
pygame.image.save(tela, os.path.join(RAIZ, "tools", "fotos", "toque.png"))
print("TUDO CERTO" if ok else "HÁ FALHAS"); sys.exit(0 if ok else 1)
