"""Inimigos da Cripta dos Esquecidos e o chefe, o Rei Esquecido."""
import math
import random

import pygame

import recursos
from corpo import Corpo
from projeteis import Proj

DEFS = {
    "esqueleto": dict(nome="Esqueleto", hp=3, vel=0.75, larg=10, alt=7, hl=12, ha=20, pontos=10,
                      alcance=22, prep=30, golpe=10, recarga=55, dano=1, tam=32),
    "morcego": dict(nome="Morcego", hp=2, vel=1.25, larg=8, alt=6, hl=12, ha=12, pontos=8,
                    contato=1, tam=32),
    "fantasma": dict(nome="Fantasma", hp=3, vel=0.6, larg=10, alt=7, hl=12, ha=18, pontos=15,
                     contato=1, atravessa=True, tam=32),
    "cultista": dict(nome="Cultista", hp=3, vel=0.65, larg=10, alt=7, hl=12, ha=22, pontos=20,
                     prep=40, recarga=120, dano=1, tam=32),
    "armadura": dict(nome="Armadura Maldita", hp=9, vel=0.5, larg=14, alt=9, hl=16, ha=26, pontos=30,
                     alcance=28, prep=48, golpe=14, recarga=75, dano=2, tam=32, pesado=True),
    "capitao": dict(nome="Capitão Ossário", hp=26, vel=0.62, larg=14, alt=9, hl=16, ha=26, pontos=250,
                    alcance=28, prep=48, golpe=14, recarga=75, dano=2, tam=32, pesado=True),
    # ---- Capítulo 2: Cidade Afogada ----
    "afogado": dict(nome="Afogado", hp=6, vel=0.7, larg=10, alt=7, hl=12, ha=20, pontos=18,
                    alcance=22, prep=26, golpe=10, recarga=50, dano=1, tam=32),
    "medusa": dict(nome="Medusa Fantasma", hp=4, vel=0.55, larg=10, alt=7, hl=12, ha=18, pontos=26,
                   contato=1, atravessa=True, tam=32, rajada=3, prep=44, recarga=150),
    "gelado": dict(nome="Cultista Gélido", hp=4, vel=0.7, larg=10, alt=7, hl=12, ha=22, pontos=30,
                   prep=34, recarga=105, dano=1, tam=32, rajada=2),
    "sentinela": dict(nome="Sentinela de Gelo", hp=14, vel=0.5, larg=14, alt=9, hl=16, ha=26, pontos=48,
                      alcance=28, prep=44, golpe=14, recarga=70, dano=2, tam=32, pesado=True),
    "marinheiro": dict(nome="Marinheiro Sem Nome", hp=34, vel=0.66, larg=14, alt=9, hl=16, ha=26, pontos=320,
                       alcance=28, prep=44, golpe=14, recarga=70, dano=2, tam=32, pesado=True),
    "dama": dict(nome="Dama das Marés", hp=40, vel=0.7, larg=14, alt=9, hl=16, ha=26, pontos=380,
                 alcance=28, prep=44, golpe=14, recarga=70, dano=2, tam=32, pesado=True),
    "mimico": dict(nome="Baú Mímico", hp=7, vel=0.95, larg=12, alt=8, hl=16, ha=14, pontos=45,
                   alcance=22, prep=20, golpe=14, recarga=40, dano=1, tam=32),
    "rei": dict(nome="Rei Esquecido", hp=60, vel=0.55, larg=22, alt=12, hl=26, ha=44, pontos=300,
                tam=64, pesado=True),
}
LETRAS = {"s": "esqueleto", "b": "morcego", "g": "fantasma", "c": "cultista",
          "a": "armadura", "R": "rei", "K": "capitao",
          "w": "afogado", "m": "medusa", "y": "gelado", "e": "sentinela", "k": "marinheiro", "q": "dama"}
MINICHEFES = ("capitao", "marinheiro", "dama")
SANGUE_COR = {"esqueleto": (220, 210, 190), "morcego": (150, 60, 90), "fantasma": (170, 200, 255),
              "cultista": (170, 60, 200), "armadura": (190, 190, 210), "rei": (255, 200, 90),
              "mimico": (200, 130, 60), "capitao": (230, 90, 90),
              "afogado": (110, 200, 190), "medusa": (230, 130, 220), "gelado": (150, 220, 255),
              "sentinela": (180, 225, 250), "marinheiro": (90, 200, 200), "dama": (160, 230, 255), "silencio": (150, 90, 230)}

_folhas = {}


# variantes: (sprite base, paleta escuro/médio/claro). Reaproveitam o desenho e mudam só as cores.
VARIANTES = {
    "capitao": ("armadura", ((90, 20, 30), (200, 70, 70), (255, 190, 170))),
    "afogado": ("esqueleto", ((20, 60, 70), (70, 160, 150), (200, 250, 230))),
    "medusa": ("fantasma", ((90, 30, 110), (210, 110, 220), (255, 230, 255))),
    "gelado": ("cultista", ((20, 50, 120), (90, 170, 240), (225, 248, 255))),
    "sentinela": ("armadura", ((30, 70, 130), (130, 200, 240), (240, 252, 255))),
    "marinheiro": ("armadura", ((15, 55, 65), (60, 170, 170), (210, 255, 240))),
    "dama": ("armadura", ((40, 60, 130), (150, 190, 250), (255, 255, 255))),
    "silencio": ("rei", ((12, 6, 24), (90, 50, 170), (190, 240, 255))),
}


def _recolorir(img, pal):
    esc, med, cla = pal
    s = img.copy()
    w, h = s.get_size()
    for x in range(w):
        for y in range(h):
            r, g, b, a = s.get_at((x, y))
            if a == 0:
                continue
            lum = (r * 0.3 + g * 0.59 + b * 0.11) / 255
            if lum < 0.45:
                k = lum / 0.45
                c = [esc[n] + (med[n] - esc[n]) * k for n in range(3)]
            else:
                k = min(1.0, (lum - 0.45) / 0.45)
                c = [med[n] + (cla[n] - med[n]) * k for n in range(3)]
            s.set_at((x, y), (int(c[0]), int(c[1]), int(c[2]), a))
    return s


def _quadros(slug):
    slug = "esqueleto" if slug == "mimico" else slug   # o Mímico é desenhado por código
    if slug in VARIANTES:
        if slug not in _folhas:
            base, pal = VARIANTES[slug]
            dir_, esq, br, bresq = _quadros(base)
            novo_d = [_recolorir(q, pal) for q in dir_]
            _folhas[slug] = (novo_d, [pygame.transform.flip(q, True, False) for q in novo_d], br, bresq)
        return _folhas[slug]
    if slug not in _folhas:
        folha = pygame.image.load(recursos.caminho("sprites", f"{slug}_inim.png")).convert_alpha()
        t = folha.get_height()
        dir_ = [folha.subsurface((i * t, 0, t, t)).copy() for i in range(folha.get_width() // t)]
        esq = [pygame.transform.flip(q, True, False) for q in dir_]
        brancos = []
        for q in dir_:
            m = pygame.mask.from_surface(q)
            brancos.append(m.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)))
        _folhas[slug] = (dir_, esq, brancos, [pygame.transform.flip(b, True, False) for b in brancos])
    return _folhas[slug]


class Inimigo(Corpo):
    DIF = (1.0, 1.0, 1.0)   # (vida, velocidade, ritmo de ataque) – definido pelo Mundo conforme a fase

    def __init__(self, tipo, x, y, regiao=None):
        d = DEFS[tipo]
        super().__init__(x, y, d["larg"], d["alt"])
        self.tipo, self.d = tipo, d
        hpm, velm, _ = Inimigo.DIF
        velm *= 1.12   # jogador ficou mais ágil: inimigos acompanham
        self.hp = self.hp_max = max(1, round(d["hp"] * hpm)) if tipo != "rei" else d["hp"] * (1.0 + (hpm - 1) * 0.6)
        self.vel = d["vel"] * velm
        self.regiao = regiao
        self.vivo = True
        self.estado = "surgindo"
        self.t = 50 if tipo != "rei" else 90
        self.tempo = random.randint(0, 60)
        self.kx = self.ky = 0.0
        self.flash = 0
        self.recarga = random.randint(20, 60)
        self.mira = (1.0, 0.0)
        self.direita = True
        self.preso = 0          # enraizado pelo druida
        self.status = {}        # fogo / veneno / sangue -> quadros restantes
        self.cd_contato = 0
        self.quadros = _quadros(tipo)
        self.travado = 0
        self.desvio = 0

    # ---------- geometria ----------
    def caixa(self):
        d = self.d
        return pygame.Rect(int(self.x - d["hl"] / 2), int(self.y - d["ha"]), d["hl"], d["ha"])

    # ---------- dano ----------
    def levar_dano(self, m, dano, dire=(0, 0), recuo=2.0):
        if not self.vivo or self.estado == "surgindo":
            return
        self.hp -= dano
        self.flash = 6
        c = self.caixa()
        m.efeitos.faiscas(c.centerx, c.centery, SANGUE_COR[self.tipo], 6, 1.4, 16)
        m.efeitos.texto(c.centerx, c.top - 4, ('%g' % round(dano, 1)))
        m.audio.tocar("acerto")
        n = math.hypot(*dire) or 1
        f = recuo * (0.3 if self.d.get("pesado") else 1.0)
        self.kx, self.ky = dire[0] / n * f, dire[1] / n * f
        if self.hp <= 0:
            self.vivo = False
            m.matou(self)

    STATUS_COR = {"fogo": (255, 140, 40), "veneno": (110, 220, 90), "sangue": (210, 40, 60)}
    STATUS_INT = {"fogo": 24, "veneno": 40, "sangue": 30}

    def aplicar(self, efeitos):
        for k, v in efeitos.items():
            if v:
                self.status[k] = max(self.status.get(k, 0), int(v))

    def _status(self, m):
        for k in list(self.status):
            self.status[k] -= 1
            if self.status[k] <= 0:
                del self.status[k]
                continue
            if self.status[k] % self.STATUS_INT[k] == 0 and self.vivo:
                c = self.caixa()
                cor = self.STATUS_COR[k]
                m.efeitos.faiscas(c.centerx, c.centery - 2, cor, 4, 0.9, 14)
                self.hp -= 0.5
                self.flash = 3
                m.efeitos.texto(c.centerx, c.top - 4, "0.5", cor)
                if self.hp <= 0:
                    self.vivo = False
                    m.matou(self)
                    return

    # ---------- ciclo ----------
    def atualizar(self, m):
        self.tempo += 1
        if self.status:
            self._status(m)
            if not self.vivo:
                return
        if self.flash:
            self.flash -= 1
        if self.cd_contato:
            self.cd_contato -= 1
        if self.estado == "surgindo":
            self.t -= 1
            if self.t <= 0:
                self.estado = "normal"
            return
        # empurrão
        if abs(self.kx) > 0.05 or abs(self.ky) > 0.05:
            self.mover(self.kx, self.ky, m.nivel, self.d.get("atravessa", False))
            self.kx *= 0.82
            self.ky *= 0.82
        if self.preso > 0:
            self.preso -= 1
            return
        j = m.jogador
        px, py = j.rect.centerx, j.rect.bottom - 2
        dx, dy = px - self.x, py - self.y
        dist = math.hypot(dx, dy) or 1
        self.mira = (dx / dist, dy / dist)
        if self.estado == "normal" or self.tipo != "rei":
            self.direita = dx >= 0
        if j.vivo:
            self.ia(m, j, dx, dy, dist)
        if self.recarga > 0:
            self.recarga -= 1

    def andar(self, m, vx, vy):
        """Anda e, se bater numa parede, desliza ou tenta contornar."""
        bx, by = self.mover(vx, vy, m.nivel)
        if (bx and abs(vy) < 0.05) or (by and abs(vx) < 0.05) or (bx and by):
            self.travado += 1
        else:
            self.travado = max(0, self.travado - 1)
        if self.travado > 8:
            self.desvio = 40 * random.choice((-1, 1))
            self.travado = 0

    def seguir(self, m, dx, dy, dist, vel):
        vx, vy = dx / dist, dy / dist
        if self.desvio:
            s = 1 if self.desvio > 0 else -1
            vx, vy = vx - vy * s * 1.2, vy + vx * s * 1.2
            n = math.hypot(vx, vy) or 1
            vx, vy = vx / n, vy / n
            self.desvio -= s
        self.andar(m, vx * vel, vy * vel)

    def ia(self, m, j, dx, dy, dist):
        getattr(self, "ia_" + self.tipo)(m, j, dx, dy, dist)

    # ---------- comportamentos ----------
    def _corpo_a_corpo(self, m, j, dx, dy, dist):
        d = self.d
        if self.estado == "normal":
            if dist > d["alcance"] * 0.8:
                self.seguir(m, dx, dy, dist, self.vel)
            elif self.recarga <= 0:
                self.estado, self.t = "prep", d["prep"]
                self.mira_golpe = self.mira
        elif self.estado == "prep":
            self.t -= 1
            if self.t <= 0:
                self.estado, self.t = "golpe", d["golpe"]
                self._acertar(m, j)
        elif self.estado == "golpe":
            self.t -= 1
            if self.t <= 0:
                self.estado, self.recarga = "normal", int(d["recarga"] / Inimigo.DIF[2])

    def _acertar(self, m, j):
        d = self.d
        mx, my = self.mira_golpe
        cx, cy = self.x + mx * d["alcance"] * 0.55, self.y - 8 + my * d["alcance"] * 0.55
        r = d["alcance"] * 0.7
        m.efeitos.anel(cx, cy, 4, r, (230, 230, 240), 8, 1)
        m.audio.tocar("espada")
        c = j.caixa
        if math.hypot(c.centerx - cx, c.centery - cy) < r + 5:
            m.dano_jogador(d["dano"], (self.x, self.y))

    ia_esqueleto = _corpo_a_corpo
    ia_armadura = _corpo_a_corpo

    def ia_morcego(self, m, j, dx, dy, dist):
        # voa em curvas e mergulha sobre o jogador
        giro = math.sin(self.tempo / 14.0) * (1.1 if dist > 50 else 0.5)
        ang = math.atan2(dy, dx) + giro
        if (self.tempo // 90) % 3 == 2:      # recua um pouco
            ang += math.pi
        v = self.vel * (1.5 if (self.tempo // 90) % 3 == 1 else 1.0)
        self.andar(m, math.cos(ang) * v, math.sin(ang) * v)
        self._contato(m, j, 1)

    def ia_fantasma(self, m, j, dx, dy, dist):
        v = self.vel * (0.5 if self.tempo % 120 < 40 else 1.0)
        if dist > 4:
            self.mover(dx / dist * v, dy / dist * v, m.nivel, True)
        # fica dentro da sala (fantasmas atravessam paredes, mas não saem dela)
        reg = m.nivel.regioes[self.regiao] if self.regiao is not None else None
        if reg:
            tx, ty = int(self.x) // 16, int((self.y - 2)) // 16
            if (tx, ty) not in reg["tiles"]:
                alvo = min(reg["tiles"], key=lambda t: (t[0] * 16 + 8 - self.x) ** 2 + (t[1] * 16 + 8 - self.y) ** 2)
                ax, ay = alvo[0] * 16 + 8 - self.x, alvo[1] * 16 + 8 - self.y
                n = math.hypot(ax, ay) or 1
                self.mover(ax / n * 0.8, ay / n * 0.8, m.nivel, True)
        self._contato(m, j, 1)

    def _contato(self, m, j, dano):
        if self.cd_contato == 0 and self.caixa().colliderect(j.caixa):
            self.cd_contato = 50
            m.dano_jogador(dano, (self.x, self.y))

    def ia_cultista(self, m, j, dx, dy, dist):
        d = self.d
        if self.estado == "normal":
            if dist < 70:
                self.andar(m, -dx / dist * self.vel, -dy / dist * self.vel)
            elif dist > 120:
                self.seguir(m, dx, dy, dist, self.vel)
            else:
                s = 1 if (self.tempo // 100) % 2 else -1
                self.andar(m, -dy / dist * self.vel * 0.6 * s, dx / dist * self.vel * 0.6 * s)
            if self.recarga <= 0 and dist < 170:
                self.estado, self.t = "prep", d["prep"]
        elif self.estado == "prep":
            self.t -= 1
            if self.t <= 0:
                self.estado, self.t = "golpe", 12
                ox, oy = self.x + (6 if self.direita else -6), self.y - 16
                ang = math.atan2(j.rect.centery - oy, j.rect.centerx - ox)
                n = d.get("rajada", 1)
                for k in range(n):
                    a2 = ang + (k - (n - 1) / 2) * 0.32
                    m.proj.append(Proj(ox, oy, math.cos(a2) * 1.6, math.sin(a2) * 1.6, 1, False, "orbe",
                                       raio=3, vida=170))
                m.audio.tocar("magia")
        elif self.estado == "golpe":
            self.t -= 1
            if self.t <= 0:
                self.estado, self.recarga = "normal", int(d["recarga"] / Inimigo.DIF[2])

    ia_gelado = ia_cultista

    def ia_afogado(self, m, j, dx, dy, dist):
        # enfurece quando está quase morto: corre e bate mais rápido
        if self.hp <= self.hp_max * 0.4:
            if not getattr(self, "furioso", False):
                self.furioso = True
                self.vel *= 1.6
                m.efeitos.anel(self.x, self.y - 8, 3, 18, (120, 240, 220), 14, 1)
            self.recarga = min(self.recarga, 25)
        self._corpo_a_corpo(m, j, dx, dy, dist)

    def ia_medusa(self, m, j, dx, dy, dist):
        d = self.d
        v = self.vel
        if dist > 110:
            self.mover(dx / dist * v, dy / dist * v, m.nivel, True)
        elif dist < 60:
            self.mover(-dx / dist * v, -dy / dist * v, m.nivel, True)
        else:
            s = 1 if (self.tempo // 120) % 2 else -1
            self.mover(-dy / dist * v * 0.7 * s, dx / dist * v * 0.7 * s, m.nivel, True)
        reg = m.nivel.regioes[self.regiao] if self.regiao is not None else None
        if reg:
            tx, ty = int(self.x) // 16, int((self.y - 2)) // 16
            if (tx, ty) not in reg["tiles"]:
                alvo = min(reg["tiles"], key=lambda t: (t[0] * 16 + 8 - self.x) ** 2 + (t[1] * 16 + 8 - self.y) ** 2)
                ax, ay = alvo[0] * 16 + 8 - self.x, alvo[1] * 16 + 8 - self.y
                n = math.hypot(ax, ay) or 1
                self.mover(ax / n * 0.8, ay / n * 0.8, m.nivel, True)
        if self.recarga <= 0 and self.estado == "normal" and dist < 160:
            self.estado, self.t = "prep", d["prep"]
        elif self.estado == "prep":
            self.t -= 1
            if self.t <= 0:
                ang = math.atan2(dy, dx)
                for k in range(d["rajada"]):
                    a2 = ang + (k - (d["rajada"] - 1) / 2) * 0.5
                    m.proj.append(Proj(self.x, self.y - 10, math.cos(a2) * 1.3, math.sin(a2) * 1.3, 1, False, "orbe",
                                       raio=3, vida=160))
                m.audio.tocar("magia")
                self.estado, self.recarga = "normal", int(d["recarga"] / Inimigo.DIF[2])
        self._contato(m, j, 1)

    ia_sentinela = _corpo_a_corpo
    ia_marinheiro = _corpo_a_corpo
    ia_dama = _corpo_a_corpo

    # ---------- desenho ----------
    def _indice(self):
        if self.estado == "prep":
            return 4
        if self.estado == "golpe":
            return 6 if (self.tipo == "rei" and getattr(self, "conjurando", False)) else 5
        if self.tipo == "morcego":
            return (self.tempo // 4) % 4
        andando = abs(self.kx) + abs(self.ky) > 0 or self.estado == "normal"
        return (self.tempo // 8) % 4 if andando else 0

    def desenhar(self, tela, cx, cy):
        dir_, esq, br, bresq = self.quadros
        t = self.d["tam"]
        i = min(self._indice(), len(dir_) - 1)
        lista = dir_ if self.direita else esq
        img = lista[i]
        if self.flash > 0:
            img = (br if self.direita else bresq)[i]
        elif self.estado == "surgindo":
            k = 1 - self.t / 50
            img = img.copy()
            img.set_alpha(int(255 * k))
        elif self.tipo in ("fantasma", "medusa"):
            img = img.copy()
            img.set_alpha(150 + int(60 * math.sin(self.tempo / 15)))
        bob = 0
        if self.tipo == "morcego":
            bob = -int(3 + 2 * math.sin(self.tempo / 6))
        if self.tipo in ("fantasma", "medusa"):
            bob = -int(2 + 2 * math.sin(self.tempo / 20))
        sx = int(self.x - t / 2 - cx)
        sy = int(self.y - t + (4 if t == 32 else 6) - cy) + bob
        if self.estado == "prep" and self.tipo not in ("cultista", "gelado", "medusa"):
            sx += random.choice((-1, 0, 1)) if self.t % 3 == 0 else 0
        if self.preso:
            pygame.draw.circle(tela, (90, 190, 80), (int(self.x - cx), int(self.y - cy)), 8, 1)
        tela.blit(img, (sx, sy))
        if self.estado == "surgindo":
            r = int(14 * (self.t / 50)) + 2
            pygame.draw.circle(tela, (160, 60, 200), (int(self.x - cx), int(self.y - cy - 2)), r, 1)


class Rei(Inimigo):
    def __init__(self, x, y, regiao=None):
        super().__init__("rei", x, y, regiao)
        self.fase = 1
        self.ataque = None
        self.conjurando = False
        self.espera = 70
        self.carga = (0, 0)
        self.rodada = 0

    def levar_dano(self, m, dano, dire=(0, 0), recuo=2.0):
        super().levar_dano(m, dano, dire, recuo)
        if not self.vivo:
            return
        frac = self.hp / self.hp_max
        nova = 3 if frac < 0.33 else 2 if frac < 0.66 else 1
        if nova > self.fase:
            self.fase = nova
            m.audio.tocar("chefe")
            m.tremor = 14
            c = self.caixa()
            m.efeitos.anel(self.x, self.y - 10, 4, 80, (255, 200, 90), 30, 3)
            m.efeitos.faiscas(c.centerx, c.centery, (255, 220, 120), 24, 2.4, 30)
            self.ataque, self.estado, self.espera = None, "normal", 40

    def ia(self, m, j, dx, dy, dist):
        self.direita = dx >= 0 if self.ataque != "investida" else self.carga[0] >= 0
        v = self.vel * (1.0, 1.25, 1.5)[self.fase - 1]
        if self.ataque is None:
            self.estado = "normal"
            if dist > 28:
                self.seguir(m, dx, dy, dist, v)
            self.espera -= 1
            if self.espera <= 0:
                self._escolher(m, dist)
            return
        self.t -= 1
        a = self.ataque
        if a == "pancada":
            if self.estado == "prep" and self.t <= 0:
                self.estado, self.t = "golpe", 16
                m.audio.tocar("espada")
                m.tremor = 10
                m.efeitos.anel(self.x, self.y - 6, 4, 46, (255, 230, 160), 14, 3)
                m.efeitos.faiscas(self.x, self.y - 4, (180, 160, 140), 14, 2.0, 20)
                c = j.caixa
                if math.hypot(c.centerx - self.x, c.centery - self.y) < 46:
                    m.dano_jogador(getattr(self, "d_pancada", 3), (self.x, self.y))
                if self.fase >= 2:
                    self._orbes(m, 8, 0.4, 1.3)
            elif self.estado == "golpe" and self.t <= 0:
                self._fim()
        elif a == "orbes":
            if self.t <= 0:
                self._orbes(m, 12 if self.fase == 2 else 18, random.random() * 3, 1.4)
                m.audio.tocar("magia")
                self._fim()
        elif a == "invocar":
            if self.t <= 0:
                for k in range(2):
                    ang = random.random() * math.tau
                    x, y = self.x + math.cos(ang) * 44, self.y + math.sin(ang) * 30
                    if self._livre(m.nivel, x, y):
                        m.surgir("esqueleto", x, y, self.regiao)
                m.audio.tocar("uivo")
                self._fim()
        elif a == "investida":
            if self.estado == "prep":
                if self.t <= 0:
                    self.estado, self.t = "golpe", 50
                    n = math.hypot(dx, dy) or 1
                    self.carga = (dx / n, dy / n)
            elif self.estado == "golpe":
                bx, by = self.mover(self.carga[0] * 3.4, self.carga[1] * 3.4, m.nivel)
                if self.tempo % 4 == 0:
                    m.efeitos.faiscas(self.x, self.y, (200, 180, 150), 2, 0.8, 12)
                if self.cd_contato == 0 and self.caixa().colliderect(j.caixa):
                    self.cd_contato = 40
                    m.dano_jogador(2, (self.x, self.y))
                if bx or by:
                    m.tremor = 12
                    m.audio.tocar("acerto")
                    m.efeitos.anel(self.x, self.y - 6, 4, 34, (255, 230, 160), 12, 2)
                    self.estado, self.t = "normal", 45     # atordoado
                    self.ataque = "atordoado"
                elif self.t <= 0:
                    self._fim()
        elif a == "atordoado":
            if self.t <= 0:
                self._fim()
        elif a == "conjurar":
            pass

    def _fim(self):
        self.ataque = None
        self.estado = "normal"
        self.conjurando = False
        self.espera = (60, 45, 32)[self.fase - 1] + random.randint(0, 20)

    def _escolher(self, m, dist):
        escolhas = ["pancada", "pancada"]
        if self.fase >= 2:
            escolhas += ["orbes", "orbes"]
            if sum(1 for e in m.inimigos if e.vivo and e.tipo == "esqueleto") < 2:
                escolhas += ["invocar"]
        if self.fase >= 3:
            escolhas += ["investida", "investida"]
        a = random.choice(escolhas)
        if a == "pancada" and dist > 60:
            a = random.choice([x for x in escolhas if x != "pancada"] or ["pancada"])
        self.ataque = a
        if a == "pancada":
            self.estado, self.t = "prep", (55, 45, 36)[self.fase - 1]
            self.t_aviso = self.t
            self.aviso_extra = None
            self.mira_aviso = (self.x, self.y)
        elif a == "orbes":
            self.estado, self.t, self.conjurando = "golpe", 45, True
        elif a == "invocar":
            self.estado, self.t, self.conjurando = "golpe", 55, True
        elif a == "investida":
            self.estado, self.t = "prep", 34

    def _orbes(self, m, n, giro, vel):
        for k in range(n):
            ang = giro + math.tau * k / n
            m.proj.append(Proj(self.x, self.y - 22, math.cos(ang) * vel, math.sin(ang) * vel, 2, False,
                               "orbe", raio=3, vida=260))

    def desenhar(self, tela, cx, cy):
        if self.ataque == "pancada" and self.estado == "prep":
            r = 46
            k = 1 - self.t / max(1, self.t_aviso)
            s = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (220, 40, 50, int(30 + 60 * k)), (r + 1, r + 1), int(r * (0.2 + 0.8 * k)))
            pygame.draw.circle(s, (255, 90, 90, 200), (r + 1, r + 1), r, 1)
            tela.blit(s, (self.x - r - 1 - cx, self.y - 6 - r - 1 - cy))
        super().desenhar(tela, cx, cy)


class MiniChefe(Rei):
    """Mini-chefe de meio de fase: usa os ataques do Rei (pancada, orbes, invocar, investida) com menos vida."""
    NOME = "Capitão Ossário"

    def __init__(self, x, y, regiao=None, tipo="capitao"):
        Inimigo.__init__(self, tipo, x, y, regiao)
        self.fase, self.ataque, self.conjurando = 1, None, False
        self.espera, self.carga, self.rodada = 70, (0, 0), 0
        self.d_pancada = 2
        self.nome = DEFS[tipo]["nome"]

    def _escolher(self, m, dist):
        escolhas = ["pancada", "pancada", "investida"] + (["orbes", "orbes"] if self.fase >= 2 else [])
        if self.fase >= 2 and sum(1 for e in m.inimigos if e.vivo and e.tipo == "esqueleto") < 2:
            escolhas.append("invocar")
        a = random.choice(escolhas)
        if a == "pancada" and dist > 60:
            a = random.choice([x for x in escolhas if x != "pancada"])
        self.ataque = a
        if a == "pancada":
            self.estado, self.t = "prep", (55, 45, 36)[self.fase - 1]
            self.t_aviso = self.t
            self.aviso_extra = None
            self.mira_aviso = (self.x, self.y)
        elif a == "orbes":
            self.estado, self.t, self.conjurando = "golpe", 45, True
        elif a == "invocar":
            self.estado, self.t, self.conjurando = "golpe", 55, True
        elif a == "investida":
            self.estado, self.t = "prep", 34

    def desenhar(self, tela, cx, cy):
        x, y = int(self.x - cx), int(self.y - cy)
        pulso = 0.5 + 0.5 * math.sin(self.tempo / 10)
        aura = pygame.Surface((46, 22), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (220, 40, 60, 60 + int(50 * pulso)), (0, 0, 46, 22))
        tela.blit(aura, (x - 23, y - 9))
        super().desenhar(tela, cx, cy)
        if self.vivo and self.estado != "surgindo":
            k = max(0.0, self.hp / self.hp_max)
            pygame.draw.rect(tela, (20, 8, 14), (x - 17, y - 42, 34, 5))
            pygame.draw.rect(tela, (210, 50, 70), (x - 16, y - 41, int(32 * k), 3))
            pygame.draw.rect(tela, (200, 170, 110), (x - 17, y - 42, 34, 5), 1)


class Mimico(Inimigo):
    """Baú traiçoeiro: parece um baú comum, mas ao ser tocado acorda, persegue e morde."""

    def __init__(self, x, y, regiao=None):
        super().__init__("mimico", x, y, regiao)
        self.t = 20

    def ia_mimico(self, m, j, dx, dy, dist):
        if self.estado == "golpe":   # bote: avança rápido durante a mordida
            self.andar(m, self.mira_golpe[0] * 2.4, self.mira_golpe[1] * 2.4)
            self._contato(m, j, 1)
        self._corpo_a_corpo(m, j, dx, dy, dist)

    def ia(self, m, j, dx, dy, dist):
        self.ia_mimico(m, j, dx, dy, dist)

    def _acertar(self, m, j):
        super()._acertar(m, j)
        m.audio.tocar("mordida")

    def desenhar(self, tela, cx, cy):
        x, y = int(self.x - cx), int(self.y - cy)
        branco = self.flash > 0
        if self.estado == "surgindo":
            abre, pulo = 1.0, int(abs(math.sin(self.t / 3)) * 5)
        elif self.estado == "prep":
            abre, pulo = 1.0, 0
            x += random.choice((-1, 0, 1)) if self.t % 2 == 0 else 0
        elif self.estado == "golpe":
            abre, pulo = 0.0, 1
        else:
            abre = 0.4 + 0.35 * math.sin(self.tempo / 3)
            pulo = int(abs(math.sin(self.tempo / 5)) * 4)
        pygame.draw.ellipse(tela, (16, 10, 20), (x - 9, y - 3, 18, 6))
        y -= pulo
        corpo = (255, 255, 255) if branco else (110, 64, 30)
        tampa = (255, 255, 255) if branco else (140, 84, 40)
        ouro = (255, 255, 255) if branco else (240, 190, 60)
        pygame.draw.rect(tela, corpo, (x - 8, y - 9, 16, 9))
        pygame.draw.rect(tela, (255, 255, 255) if branco else (60, 34, 16), (x - 8, y - 3, 16, 3))
        # boca aberta: língua e dentes
        if abre > 0.15:
            alt = int(2 + abre * 7)
            pygame.draw.rect(tela, (90, 14, 26) if not branco else corpo, (x - 7, y - 9 - 1, 14, 2))
            pygame.draw.rect(tela, (200, 50, 70) if not branco else corpo, (x - 4, y - 9, 8, 2))
            for k in range(-6, 7, 3):
                pygame.draw.polygon(tela, (245, 240, 225), [(x + k, y - 9), (x + k + 2, y - 9), (x + k + 1, y - 6)])
            lid = [(x - 8, y - 9), (x + 8, y - 9), (x + 9, y - 9 - alt - 3), (x - 9, y - 9 - alt - 3)]
            pygame.draw.polygon(tela, tampa, lid)
            pygame.draw.line(tela, ouro, lid[3], lid[2], 1)
            for k in range(-6, 7, 3):
                pygame.draw.polygon(tela, (245, 240, 225), [(x + k, y - 9), (x + k + 2, y - 9), (x + k + 1, y - 12)])
            ey = y - 9 - alt
        else:
            pygame.draw.rect(tela, tampa, (x - 8, y - 14, 16, 6))
            pygame.draw.rect(tela, ouro, (x - 8, y - 14, 16, 1))
            pygame.draw.rect(tela, ouro, (x - 1, y - 11, 2, 4))
            ey = y - 11
        if not branco:   # olhos brilhando
            cor = (255, 70, 70) if self.estado in ("prep", "golpe") else (255, 220, 90)
            tela.fill(cor, (x - 5, ey - 1, 2, 2))
            tela.fill(cor, (x + 3, ey - 1, 2, 2))
        if self.preso:
            pygame.draw.circle(tela, (90, 190, 80), (x, y), 8, 1)


def criar(letra, x, y, regiao):
    tipo = LETRAS[letra]
    if tipo == "rei":
        return Rei(x, y, regiao)
    if tipo in MINICHEFES:
        return MiniChefe(x, y, regiao, tipo)
    return Inimigo(tipo, x, y, regiao)
