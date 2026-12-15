"""Gera os mapas das fases 1-1 a 1-4 em assets/niveis/*.txt

Cada fase é uma lista de salas ligadas por corredores com portas. Quando o jogador entra
numa sala com inimigos, as portas fecham até todos serem derrotados (estilo Soul Knight).

Legenda dos mapas:
  #  parede            t  parede com tocha        o  pilar
  .  chão              P  início do jogador       D  porta (fecha durante a luta)
  M  mercador   X  portal de saída (2x2)   h  coração no chão
  C  baú comum  N  baú traiçoeiro (parece baú, mas é um Mímico que ataca)
  s  esqueleto   b  morcego   g  fantasma   c  cultista   a  armadura maldita   R  chefe

Uso:  python tools/gerar_mapas.py
"""
import os
import random
from collections import deque

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "assets", "niveis")


def sala(x, y, w, h, inimigos=None, pilares=(), itens="", inicio=False, portal=False, chefe=None, mercador=None, baus=()):
    return dict(mercador=mercador, baus=baus, x=x, y=y, w=w, h=h, inimigos=inimigos or {}, pilares=pilares, itens=itens,
                inicio=inicio, portal=portal, chefe=chefe)


FASES = {
    "1-1": dict(
        titulo="Portão da Cripta", largura=92, altura=36, seed=11,
        salas=[
            sala(3, 8, 12, 10, inicio=True),
            sala(22, 6, 16, 13, {"s": 3}, pilares=[(5, 4), (10, 8)]),
            sala(46, 5, 18, 15, {"s": 3, "b": 2}, pilares=[(4, 4), (13, 4), (4, 10), (13, 10)]),
            sala(72, 7, 15, 12, {"s": 2, "b": 3}, itens="h", portal=True),
            # sala do tesouro (opcional): 1 dos 3 baús é um Mímico
            sala(24, 23, 12, 9, baus=[(2, 4, "C"), (5, 4, "N"), (8, 4, "C")]),
        ],
        ligacoes=[(0, 1), (1, 2), (2, 3), (1, 4)], segredo=[1, 2]),
    "1-2": dict(
        titulo="Catacumbas", largura=100, altura=48, seed=22,
        salas=[
            sala(3, 4, 12, 10, inicio=True),
            sala(22, 3, 17, 13, {"s": 3, "b": 2}, pilares=[(5, 4), (11, 4), (5, 8), (11, 8)]),
            sala(48, 6, 17, 14, {"K": 1, "s": 2}, pilares=[(8, 4), (8, 9)]),   # mini-chefe: Capitão Ossário
            sala(48, 28, 17, 12, {"c": 2, "g": 1, "b": 2}, itens="h", pilares=[(4, 5), (12, 5)]),
            sala(74, 27, 20, 14, {"c": 2, "s": 3, "b": 2, "g": 1}, pilares=[(6, 4), (13, 4), (6, 9), (13, 9)],
                 portal=True),
            sala(3, 19, 12, 9, itens="h", mercador=(6, 4), pilares=[(2, 2), (9, 2)]),   # sala do mercador
            sala(22, 21, 17, 9, baus=[(3, 4, "C"), (6, 4, "C"), (10, 4, "N"), (13, 4, "C")]),   # tesouro
        ],
        ligacoes=[(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (1, 6)], segredo=[2, 3, 1]),
    "1-3": dict(
        titulo="Salão das Armaduras", largura=124, altura=42, seed=33,
        salas=[
            sala(3, 14, 12, 10, inicio=True),
            sala(22, 11, 17, 14, {"a": 1, "s": 2}, pilares=[(5, 5), (11, 5), (5, 9), (11, 9)]),
            sala(46, 5, 18, 15, {"c": 2, "b": 3}, pilares=[(4, 4), (13, 4), (4, 10), (13, 10)], itens="h"),
            sala(72, 10, 19, 16, {"K": 1, "a": 1, "c": 1, "g": 1},   # mini-chefe: General Ferrugem
                 pilares=[(5, 4), (13, 4), (5, 11), (13, 11), (9, 7)]),
            sala(99, 12, 20, 14, {"a": 1, "g": 2, "c": 2, "b": 2}, pilares=[(6, 5), (13, 5), (6, 8), (13, 8)],
                 portal=True),
            sala(22, 29, 17, 9, itens="h", mercador=(8, 4), pilares=[(3, 2), (13, 2)]),   # sala do mercador
            sala(72, 30, 19, 9, baus=[(3, 4, "N"), (6, 4, "C"), (9, 4, "C"), (12, 4, "N"), (15, 4, "C")]),   # tesouro
        ],
        ligacoes=[(0, 1), (1, 2), (2, 3), (3, 4), (1, 5), (3, 6)], segredo=[1, 2, 4]),
    "1-4": dict(
        titulo="Trono do Rei Esquecido", largura=108, altura=40, seed=44,
        salas=[
            sala(3, 12, 11, 10, inicio=True),
            sala(21, 9, 17, 15, {"s": 3, "c": 2, "a": 1}, pilares=[(5, 5), (11, 5), (5, 9), (11, 9)]),
            sala(45, 11, 12, 11, itens="hh", mercador=(6, 3)),
            sala(64, 3, 39, 26, pilares=[(7, 6), (7, 19), (31, 6), (31, 19), (19, 5), (19, 20)],
                 chefe=(27, 13), portal=True),
            sala(21, 28, 17, 9, baus=[(3, 4, "C"), (6, 4, "N"), (9, 4, "C"), (12, 4, "N"), (14, 4, "C")]),   # tesouro
        ],
        ligacoes=[(0, 1), (1, 2), (2, 3), (1, 4)], segredo=[1, 2]),
    # ======================= CAPÍTULO 2: A CIDADE AFOGADA =======================
    "2-1": dict(
        titulo="Cais Afogado", largura=112, altura=44, seed=51,
        salas=[
            sala(3, 14, 12, 10, inicio=True),
            sala(22, 12, 18, 14, {"w": 3, "b": 2}, pilares=[(5, 4), (12, 4), (5, 9), (12, 9)]),
            sala(48, 10, 17, 16, {"w": 3, "m": 1}, pilares=[(4, 5), (12, 5), (4, 10), (12, 10)]),
            sala(73, 12, 16, 13, {"y": 2, "w": 2}, itens="h", pilares=[(7, 5)]),
            sala(96, 10, 14, 16, {"m": 2, "y": 1, "w": 2}, pilares=[(4, 5), (9, 10)], portal=True),
            sala(22, 32, 15, 9, itens="h", mercador=(6, 4), pilares=[(2, 2), (11, 2)]),   # mercadora Brina
            sala(50, 32, 16, 9, baus=[(3, 4, "C"), (6, 4, "N"), (9, 4, "C"), (12, 4, "C")]),   # tesouro
        ],
        ligacoes=[(0, 1), (1, 2), (2, 3), (3, 4), (1, 5), (2, 6)], segredo=[1, 3, 2]),
    "2-2": dict(
        titulo="Canais Congelados", largura=120, altura=46, seed=52,
        salas=[
            sala(3, 16, 12, 10, inicio=True),
            sala(22, 13, 17, 15, {"w": 2, "y": 2, "e": 1}, pilares=[(5, 5), (11, 5), (5, 9), (11, 9)]),
            sala(46, 5, 18, 15, {"m": 2, "w": 2, "y": 1}, itens="h", pilares=[(4, 4), (13, 4), (4, 10), (13, 10)]),
            sala(72, 12, 20, 16, {"k": 1, "w": 2, "y": 1},   # mini-chefe: Marinheiro Sem Nome
                 pilares=[(5, 4), (14, 4), (5, 11), (14, 11), (9, 7)]),
            sala(99, 15, 17, 14, {"e": 2, "y": 2, "m": 1}, pilares=[(5, 5), (11, 8)], portal=True),
            sala(22, 33, 15, 9, itens="h", mercador=(6, 4), pilares=[(2, 2), (11, 2)]),
            sala(72, 34, 19, 9, baus=[(3, 4, "N"), (6, 4, "C"), (9, 4, "C"), (12, 4, "N"), (15, 4, "C")]),
        ],
        ligacoes=[(0, 1), (1, 2), (2, 3), (3, 4), (1, 5), (3, 6)], segredo=[1, 2, 4]),
    "2-3": dict(
        titulo="Catedral Submersa", largura=128, altura=44, seed=53,
        salas=[
            sala(3, 12, 11, 10, inicio=True),
            sala(21, 9, 17, 16, {"e": 1, "y": 2, "w": 2}, pilares=[(4, 4), (12, 4), (4, 11), (12, 11)]),
            sala(45, 6, 18, 15, {"m": 3, "y": 2}, itens="h", pilares=[(4, 4), (13, 4), (4, 10), (13, 10)]),
            sala(70, 10, 20, 16, {"q": 1, "e": 1, "m": 1, "y": 1},   # mini-chefe: Dama das Marés
                 pilares=[(5, 4), (14, 4), (5, 11), (14, 11), (9, 7)]),
            sala(97, 12, 26, 18, {"e": 2, "w": 3, "m": 2, "y": 2}, pilares=[(6, 5), (18, 5), (6, 12), (18, 12), (12, 8)],
                 portal=True),
            sala(21, 29, 16, 9, itens="h", mercador=(7, 4), pilares=[(2, 2), (12, 2)]),
            sala(70, 32, 19, 9, baus=[(3, 4, "C"), (6, 4, "N"), (9, 4, "C"), (12, 4, "N"), (15, 4, "C")]),
        ],
        ligacoes=[(0, 1), (1, 2), (2, 3), (3, 4), (1, 5), (3, 6)], segredo=[1, 2, 4]),
    "2-4": dict(
        titulo="Coração do Abismo", largura=108, altura=40, seed=54,
        salas=[
            sala(3, 12, 11, 10, inicio=True),
            sala(21, 9, 17, 15, {"e": 2, "y": 2, "m": 1, "w": 2}, pilares=[(5, 5), (11, 5), (5, 9), (11, 9)]),
            sala(45, 11, 12, 11, itens="hh", mercador=(6, 3)),
            sala(64, 3, 39, 26, pilares=[(7, 6), (7, 19), (31, 6), (31, 19), (19, 5), (19, 20), (13, 12), (25, 12)],
                 chefe=(27, 13), portal=True),
            sala(21, 28, 17, 9, baus=[(3, 4, "C"), (6, 4, "N"), (9, 4, "C"), (12, 4, "N"), (14, 4, "C")]),
        ],
        ligacoes=[(0, 1), (1, 2), (2, 3), (1, 4)], segredo=[1, 2]),
}


def gerar(nome, cfg):
    W, H = cfg["largura"], cfg["altura"]
    g = [["#"] * W for _ in range(H)]
    rng = random.Random(cfg["seed"])
    salas = cfg["salas"]
    for s in salas:
        for y in range(s["y"], s["y"] + s["h"]):
            for x in range(s["x"], s["x"] + s["w"]):
                g[y][x] = "."
    portas = []
    for ia, ib in cfg["ligacoes"]:
        a, b = salas[ia], salas[ib]
        if b["x"] >= a["x"] + a["w"] + 3:  # horizontal
            y0, y1 = max(a["y"], b["y"]), min(a["y"] + a["h"], b["y"] + b["h"]) - 1
            cy = (y0 + y1 - 1) // 2
            assert y0 <= cy and cy + 1 <= y1, (nome, ia, ib)
            xa, xb = a["x"] + a["w"], b["x"] - 1
            for x in range(xa, xb + 1):
                for dy in (0, 1):
                    g[cy + dy][x] = "."
            for x in (xa, xb):
                for dy in (0, 1):
                    g[cy + dy][x] = "D"
                    portas.append((x, cy + dy))
        else:  # vertical (a em cima, b embaixo ou o contrário)
            if b["y"] < a["y"]:
                a, b = b, a
            assert b["y"] >= a["y"] + a["h"] + 3, (nome, ia, ib)
            x0, x1 = max(a["x"], b["x"]), min(a["x"] + a["w"], b["x"] + b["w"]) - 1
            cx = (x0 + x1 - 1) // 2
            assert x0 <= cx and cx + 1 <= x1, (nome, ia, ib)
            ya, yb = a["y"] + a["h"], b["y"] - 1
            for y in range(ya, yb + 1):
                for dx in (0, 1):
                    g[y][cx + dx] = "."
            for y in (ya, yb):
                for dx in (0, 1):
                    g[y][cx + dx] = "D"
                    portas.append((cx + dx, y))

    # sala secreta: uma câmara escavada na rocha, fechada por uma parede rachada (W) que se quebra atacando
    wx = wy = None
    for idx in (cfg.get("segredo", []) + list(range(len(salas))) if cfg.get("segredo") else []):
        if salas[idx]["inicio"] or salas[idx]["portal"] or salas[idx]["chefe"]:
            continue
        s = salas[idx]
        cx = s["x"] + s["w"] // 2
        for lado in ("cima", "baixo"):
            if lado == "cima":
                y0, wy_ = s["y"] - 6, s["y"] - 1
            else:
                y0, wy_ = s["y"] + s["h"] + 1, s["y"] + s["h"]
            ys = range(y0 - 1, wy_ + 1) if lado == "cima" else range(wy_, y0 + 6)
            xs = range(cx - 5, cx + 6)
            if min(ys) < 1 or max(ys) >= H - 1:
                continue
            if all(g[y][x] == "#" for y in ys for x in xs if not (x == cx and y == wy_)):
                for y in range(y0, y0 + 5):
                    for x in range(cx - 4, cx + 5):
                        g[y][x] = "."
                g[wy_][cx] = "W"
                my = y0 + 2
                for dx in (-2, 0, 2):
                    g[my][cx + dx] = "C"
                g[my + 2][cx] = "h"
                g[my - 1][cx] = "L"
                wx = (cx, wy_)
                break
        if wx:
            break
    if cfg.get("segredo") and not wx:
        raise RuntimeError(f"{nome}: sem espaço para a sala secreta")

    def perto_porta(x, y, r):
        return any(abs(x - px) + abs(y - py) < r for px, py in portas)

    for s in salas:
        for dx, dy in s["pilares"]:
            g[s["y"] + dy][s["x"] + dx] = "o"
        # tochas na parede de cima
        for x in range(s["x"] + 2, s["x"] + s["w"] - 1, 5):
            if g[s["y"] - 1][x] == "#" and not perto_porta(x, s["y"] - 1, 3):
                g[s["y"] - 1][x] = "t"
    for s in salas:
        livres = [(x, y) for y in range(s["y"] + 1, s["y"] + s["h"] - 1)
                  for x in range(s["x"] + 1, s["x"] + s["w"] - 1)
                  if g[y][x] == "." and not perto_porta(x, y, 5)]
        if s["inicio"]:
            g[s["y"] + s["h"] // 2][s["x"] + 3] = "P"
        if s["mercador"]:
            g[s["y"] + s["mercador"][1]][s["x"] + s["mercador"][0]] = "M"
        for bx, by, letra in s["baus"]:
            g[s["y"] + by][s["x"] + bx] = letra
        escolhidos = []

        def sorteia(letra):
            rng.shuffle(livres)
            for (x, y) in livres:
                if g[y][x] != ".":
                    continue
                if any(abs(x - ex) + abs(y - ey) < 4 for ex, ey in escolhidos):
                    continue
                if s["portal"] and x >= s["x"] + s["w"] - 6:
                    continue
                g[y][x] = letra
                escolhidos.append((x, y))
                return
            raise RuntimeError(f"{nome}: sem espaço para {letra}")

        for letra, qtd in s["inimigos"].items():
            for _ in range(qtd):
                sorteia(letra)
        for letra in s["itens"]:
            sorteia(letra)
        if s["chefe"]:
            cx, cy = s["x"] + s["chefe"][0], s["y"] + s["chefe"][1]
            g[cy][cx] = "R"
        if s["portal"]:
            px = s["x"] + s["w"] - 4
            py = s["y"] + s["h"] // 2 - 1
            for dx in (0, 1):
                for dy in (0, 1):
                    g[py + dy][px + dx] = "X"
    # validação: tudo precisa ser alcançável a partir do início, sem atravessar paredes
    inicio = next((x, y) for y in range(H) for x in range(W) if g[y][x] == "P")
    visto = {inicio}
    fila = deque([inicio])
    while fila:
        x, y = fila.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (x + dx, y + dy)
            if v not in visto and 0 <= v[0] < W and 0 <= v[1] < H and g[v[1]][v[0]] not in "#to":
                visto.add(v)
                fila.append(v)
    for y in range(H):
        for x in range(W):
            if g[y][x] not in "#to" and (x, y) not in visto:
                raise RuntimeError(f"{nome}: tile inalcançável em {(x, y)} ({g[y][x]!r})")
    cab = (f"; Fase {nome} - {cfg['titulo']}\n"
           ";   # parede  t tocha  o pilar  . chão  P início  D porta  X portal  h coração  M mercador\n"
           ";   C baú  N baú mímico  W parede rachada (sala secreta)\n"
           ";   s esqueleto  b morcego  g fantasma  c cultista  a armadura  R chefe  K mini-chefe  w afogado  m medusa  y gelado  e sentinela  k/q mini-chefes cap.2\n")
    texto = cab + "\n".join("".join(l) for l in g) + "\n"
    os.makedirs(SAIDA, exist_ok=True)
    with open(os.path.join(SAIDA, f"{nome}.txt"), "w", encoding="utf-8") as f:
        f.write(texto)
    cont = {}
    for linha in g:
        for c in linha:
            if c in "sbgcaRKwmyekq":
                cont[c] = cont.get(c, 0) + 1
    return cont


def main():
    for nome, cfg in FASES.items():
        cont = gerar(nome, cfg)
        print(f"  {nome}  {cfg['titulo']:<26} {cfg['largura']}x{cfg['altura']} tiles  inimigos: {cont}")


if __name__ == "__main__":
    main()
