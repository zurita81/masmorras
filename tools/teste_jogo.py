"""Teste automático: um robô joga as 4 fases pelos menus (sem janela).

Uso:  python tools/teste_jogo.py [personagem] [--mortal] [--fotos]
"""
import asyncio
import collections
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["CRIPTA_SAVE"] = "/tmp/cripta_teste_save.json"
if os.path.exists("/tmp/cripta_teste_save.json"):
    os.remove("/tmp/cripta_teste_save.json")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

import pygame  # noqa: E402

import app as app_mod  # noqa: E402
from classes import ORDEM  # noqa: E402
from entrada import Entrada  # noqa: E402

perso = next((a for a in sys.argv[1:] if a in ORDEM), "cavaleiro")
IMORTAL = "--mortal" not in sys.argv
FOTOS = "--fotos" in sys.argv
saida = os.path.join(RAIZ, "tools", "fotos")
if FOTOS:
    os.makedirs(saida, exist_ok=True)


class RelogioFalso:
    def tick(self, *_):
        return 16


pygame.time.Clock = RelogioFalso
log = []
estado = dict(fase_vista=set(), chegou_chefe=False, fim=None, ultimo=0, tiros=0)


def caminho(nivel, ini, objetivos):
    fila = collections.deque([ini])
    veio = {ini: None}
    while fila:
        t = fila.popleft()
        if t in objetivos:
            r = []
            while t:
                r.append(t)
                t = veio[t]
            return r[::-1]
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (t[0] + d[0], t[1] + d[1])
            if v in veio or v in nivel.solidos or v in nivel.portas_fechadas:
                continue
            if not (0 <= v[0] < nivel.cols and 0 <= v[1] < nivel.lins):
                continue
            veio[v] = t
            fila.append(v)
    return None


def robo(app, q):
    nome = type(app.cena).__name__
    c = app.controle
    if app.fase_fade == "saindo":
        return
    if nome == "Abertura":
        c.toques.append((5, 5))
    elif nome == "Titulo" and q > 10:
        r = app.cena.menu.rects[0]
        c.toques.append(r.center)
    elif nome == "Selecao":
        app.cena.sel = ORDEM.index(perso)
        if app.cena.t > 8:
            c.toques.append(app.cena.b_comecar.center)
    elif nome == "Historia":
        if app.cena.t % 6 == 0:
            c.toques.append((100, 100))
    elif nome == "FimDeJogo":
        estado["fim"] = "venceu" if app.cena.venceu else "morreu"
        app.rodando = False
    elif nome == "CenaJogo":
        m = app.cena.mundo
        j = m.jogador
        if getattr(app.cena, "dialogo", None) or getattr(app.cena, "lore", None):
            estado["lidos"] = estado.get("lidos", 0) + 1
            c.teclas_novas.add(pygame.K_RETURN)
            return
        if getattr(app.cena, "bencao", None):
            estado["bencaos"] = estado.get("bencaos", 0) + 1
            c.teclas_novas.add(pygame.K_RETURN)
            return
        if app.cena.loja:
            estado["loja"] = estado.get("loja", 0) + 1
            if estado["loja"] % 3 == 0 and m.sessao.moedas >= 14:
                c.teclas_novas.add(pygame.K_RETURN)
            else:
                c.toques.append(app.cena._sair_rect.center)
            return
        estado["fase_vista"].add(m.fase)
        estado["ondas"] = estado.get("ondas", 0) + (m.aviso_txt == "Segunda onda!" and m.aviso_t == 99)
        estado["baus"] = max(estado.get("baus", 0), sum(b.aberto for b in m.baus))
        if IMORTAL:
            j.vida = j.vida_max
        if m.chefe:
            estado["chegou_chefe"] = True
        if FOTOS and m.tempo in (200, 600, 1200) and m.fase not in estado.get("f" + str(m.tempo), set()):
            estado.setdefault("f" + str(m.tempo), set()).add(m.fase)
            pygame.image.save(app_tela[0], os.path.join(saida, f"{m.fase}_{m.tempo}.png"))
        n = m.nivel
        ini = (j.rect.centerx // 16, (j.rect.bottom - 3) // 16)
        vivos = [e for e in m.inimigos if e.vivo and e.estado != "surgindo"]
        objetivos = None
        if vivos:
            alvo = min(vivos, key=lambda e: math.hypot(e.x - j.rect.centerx, e.y - j.rect.bottom))
            objetivos = {(int(alvo.x) // 16, int(alvo.y) // 16)}
            if math.hypot(alvo.x - j.rect.centerx, alvo.y - j.rect.bottom) < 24:
                objetivos = None
        elif m.nivel.portal and m.portal_aberto() and m.fase not in ("1-4", "2-4"):
            objetivos = set(n.portal)
        else:
            pend = [r for r in n.regioes if r["spawns"] and r["estado"] == "dormindo"]
            if pend:
                objetivos = {(s[1], s[2]) for r in pend[:1] for s in r["spawns"][:1]}
            elif m.nivel.portal:
                objetivos = set(n.portal)
        ent = Entrada(atacar=True)
        # usa o especial de vez em quando
        if q % 240 == 0:
            ent.especial = True
        if objetivos:
            cam = caminho(n, ini, objetivos)
            if cam and len(cam) > 1:
                px, py = cam[1][0] * 16 + 8, cam[1][1] * 16 + 8
                dx, dy = px - j.rect.centerx, py - (j.rect.bottom - 4)
                d = math.hypot(dx, dy) or 1
                ent.ax, ent.ay = dx / d, dy / d
        c.ler = lambda e=ent: e


app_tela = [None]


async def main():
    # captura da tela interna para as fotos
    orig = pygame.Surface

    def hook(app, q):
        app_tela[0] = app.cena and getattr(app, "_ultima", None)
    await app_mod.principal(60 * 60 * 45, robo)

orig_apresentar = app_mod._apresentar


def _ap(janela, tela):
    app_tela[0] = tela
    return orig_apresentar(janela, tela)


app_mod._apresentar = _ap
asyncio.run(main())
print("personagem:", perso, "| fases vistas:", sorted(estado["fase_vista"]),
      "| chegou ao chefe:", estado["chegou_chefe"], "| resultado:", estado["fim"], "| ondas:", estado.get("ondas"), "| lojas:", estado.get("loja"), "| bencaos:", estado.get("bencaos"), "| lidos:", estado.get("lidos"), "| gemas salvas:", __import__("salvar").dados["gemas"])
