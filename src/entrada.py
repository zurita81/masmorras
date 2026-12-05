"""Entrada unificada: teclado, mouse e toque (joystick virtual + botões na tela)."""
import math
import sys
from dataclasses import dataclass

import pygame

from config import ALTURA, LARGURA
from opcoes import opcoes

BOT_ATQ = (424, 206, 27)    # x, y, raio
BOT_ESP = (368, 232, 18)
BOT_PAUSA = (458, 16, 12)
BOT_DASH = (438, 156, 16)
JOY_R = 30
JOY_PADRAO = (70, 205)

T_ATQ = (pygame.K_j, pygame.K_SPACE, pygame.K_z)
T_ESP = (pygame.K_k, pygame.K_e, pygame.K_x, pygame.K_t, pygame.K_r)
T_DASH = (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LCTRL, pygame.K_l, pygame.K_c)
T_TROCAR = (pygame.K_f, pygame.K_q, pygame.K_RETURN)
T_PAUSA = (pygame.K_ESCAPE, pygame.K_p)


@dataclass
class Entrada:
    esquerda: bool = False
    direita: bool = False
    cima: bool = False
    baixo: bool = False
    ax: float = 0.0   # eixo analógico (joystick de toque), -1 a 1
    ay: float = 0.0
    atacar: bool = False
    especial: bool = False   # só no quadro em que foi apertado
    trocar: bool = False     # trocar de arma (F/Q/Enter ou toque no painel)
    pausa: bool = False
    esquiva: bool = False    # dash: só no quadro em que foi apertado
    mouse: tuple = None      # no PC: posição do mouse (para mirar)


class Controle:
    def __init__(self):
        self.ponteiros = {}      # id -> dict(x, y, papel)
        self.toques = []         # toques novos neste quadro (coordenadas internas)
        self.teclas_novas = set()
        self.especial_novo = False
        self.esquiva_nova = False
        self.trocar_novo = False
        self.painel_trocar = None
        self.pausa_nova = False
        self.dedo_detectado = False
        self.joy = None          # (id, base_x, base_y)
        self.hover = None
        self.hover_novo = False
        self.esc, self.off = 1.0, (0, 0)
        self.janela = (LARGURA, ALTURA)
        if sys.platform == "emscripten":
            try:
                import platform
                if platform.window.navigator.maxTouchPoints > 0:
                    self.dedo_detectado = True
            except Exception:
                pass

    # ---------- estado ----------
    @property
    def toque_ativo(self):
        if opcoes.toque == "ligado":
            return True
        if opcoes.toque == "desligado":
            return False
        return self.dedo_detectado

    def definir_janela(self, tam, esc, off):
        self.janela, self.esc, self.off = tam, esc, off

    def novo_quadro(self):
        self.toques = []
        self.teclas_novas = set()
        self.especial_novo = False
        self.esquiva_nova = False
        self.trocar_novo = False
        self.pausa_nova = False
        self.hover_novo = False

    def _interno(self, px, py):
        return ((px - self.off[0]) / self.esc, (py - self.off[1]) / self.esc)

    # ---------- eventos ----------
    def evento(self, ev):
        if ev.type == pygame.KEYDOWN:
            self.teclas_novas.add(ev.key)
            if ev.key in T_ESP:
                self.especial_novo = True
            if ev.key in T_DASH:
                self.esquiva_nova = True
            if ev.key in T_TROCAR:
                self.trocar_novo = True
            if ev.key in T_PAUSA:
                self.pausa_nova = True
        elif ev.type == pygame.FINGERDOWN:
            self.dedo_detectado = True
            x, y = self._interno(ev.x * self.janela[0], ev.y * self.janela[1])
            self._descer(("d", ev.finger_id), x, y)
        elif ev.type == pygame.FINGERMOTION:
            x, y = self._interno(ev.x * self.janela[0], ev.y * self.janela[1])
            self._mover(("d", ev.finger_id), x, y)
        elif ev.type == pygame.FINGERUP:
            self._subir(("d", ev.finger_id))
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if getattr(ev, "touch", False) or self.dedo_detectado:
                return
            self._descer("m", *self._interno(*ev.pos))
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 3:
            if not (getattr(ev, "touch", False) or self.dedo_detectado) and self.pontos_ok():
                self.especial_novo = True   # botão direito = poder
        elif ev.type == pygame.MOUSEMOTION:
            if not (getattr(ev, "touch", False) or self.dedo_detectado):
                self.hover = self._interno(*ev.pos)
                self.hover_novo = True
                if "m" in self.ponteiros:
                    self._mover("m", *self.hover)
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            self._subir("m")

    def pontos_ok(self):
        return True

    def _dentro(self, circ, x, y):
        return math.hypot(x - circ[0], y - circ[1]) <= circ[2] + 8

    def _descer(self, pid, x, y):
        self.toques.append((x, y))
        papel = None
        if self.painel_trocar is not None and self.painel_trocar.collidepoint(x, y):
            self.trocar_novo = True
            self.ponteiros[pid] = dict(x=x, y=y, papel="painel")
            return
        if self.toque_ativo:
            if self._dentro(BOT_PAUSA, x, y):
                papel = "pausa"
                self.pausa_nova = True
            elif self._dentro(BOT_DASH, x, y):
                papel = "dash"
                self.esquiva_nova = True
            elif self._dentro(BOT_ATQ, x, y):
                papel = "atq"
            elif self._dentro(BOT_ESP, x, y):
                papel = "esp"
                self.especial_novo = True
            elif x < LARGURA * 0.55 and self.joy is None:
                papel = "joy"
                self.joy = (pid, x, y)
        self.ponteiros[pid] = dict(x=x, y=y, papel=papel)

    def _mover(self, pid, x, y):
        p = self.ponteiros.get(pid)
        if p:
            p["x"], p["y"] = x, y

    def _subir(self, pid):
        p = self.ponteiros.pop(pid, None)
        if p and p["papel"] == "joy":
            self.joy = None

    # ---------- leitura ----------
    def ler(self):
        t = pygame.key.get_pressed()
        e = Entrada(
            esquerda=t[pygame.K_LEFT] or t[pygame.K_a],
            direita=t[pygame.K_RIGHT] or t[pygame.K_d],
            cima=t[pygame.K_UP] or t[pygame.K_w],
            baixo=t[pygame.K_DOWN] or t[pygame.K_s],
            atacar=any(t[k] for k in T_ATQ),
            especial=self.especial_novo,
            esquiva=self.esquiva_nova,
            mouse=None if self.toque_ativo else self.hover,
            trocar=self.trocar_novo,
            pausa=self.pausa_nova,
        )
        for pid, p in self.ponteiros.items():
            if p["papel"] == "atq":
                e.atacar = True
            elif p["papel"] is None and pid == "m" and not self.toque_ativo:
                e.atacar = True   # no PC, segurar o botão do mouse ataca
            elif p["papel"] == "joy" and self.joy and self.joy[0] == pid:
                dx, dy = p["x"] - self.joy[1], p["y"] - self.joy[2]
                d = math.hypot(dx, dy)
                if d > JOY_R:        # a base acompanha o dedo, como em Soul Knight
                    self.joy = (pid, self.joy[1] + dx / d * (d - JOY_R), self.joy[2] + dy / d * (d - JOY_R))
                    dx, dy = p["x"] - self.joy[1], p["y"] - self.joy[2]
                    d = JOY_R
                if d > JOY_R * 0.25:
                    e.ax, e.ay = dx / JOY_R, dy / JOY_R
        return e

    # ---------- desenho dos controles ----------
    def desenhar(self, tela, esp_pronto=1.0, dash_pronto=1.0):
        if not self.toque_ativo:
            return
        s = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        base = (self.joy[1], self.joy[2]) if self.joy else JOY_PADRAO
        pygame.draw.circle(s, (255, 255, 255, 40), base, JOY_R, 2)
        pygame.draw.circle(s, (255, 255, 255, 18), base, JOY_R)
        knob = base
        for pid, p in self.ponteiros.items():
            if p["papel"] == "joy":
                dx, dy = p["x"] - base[0], p["y"] - base[1]
                d = math.hypot(dx, dy) or 1
                k = min(1, JOY_R / d)
                knob = (base[0] + dx * k, base[1] + dy * k)
        pygame.draw.circle(s, (255, 255, 255, 90), (int(knob[0]), int(knob[1])), 11)
        ativo_atq = any(p["papel"] == "atq" for p in self.ponteiros.values())
        pygame.draw.circle(s, (220, 60, 60, 150 if ativo_atq else 90), BOT_ATQ[:2], BOT_ATQ[2])
        pygame.draw.circle(s, (255, 200, 180, 170), BOT_ATQ[:2], BOT_ATQ[2], 2)
        cor_e = (90, 120, 230, 140) if esp_pronto >= 1 else (60, 60, 80, 120)
        pygame.draw.circle(s, cor_e, BOT_ESP[:2], BOT_ESP[2])
        pygame.draw.circle(s, (200, 220, 255, 170), BOT_ESP[:2], BOT_ESP[2], 2)
        if esp_pronto < 1:
            r = pygame.Rect(BOT_ESP[0] - 12, BOT_ESP[1] - 12, 24, 24)
            pygame.draw.arc(s, (230, 230, 255, 200), r, math.pi / 2,
                            math.pi / 2 + math.tau * esp_pronto, 3)
        # ícones: espada no ataque, estrela no especial, pausa
        x, y = BOT_ATQ[:2]
        pygame.draw.line(s, (255, 235, 220, 220), (x - 8, y + 8), (x + 8, y - 8), 3)
        pygame.draw.line(s, (255, 235, 220, 220), (x - 7, y - 1), (x + 1, y + 7), 2)
        x, y = BOT_ESP[:2]
        for ang in range(0, 360, 90):
            a = math.radians(ang)
            pygame.draw.line(s, (255, 255, 255, 220), (x, y), (x + math.cos(a) * 9, y + math.sin(a) * 9), 2)
        x, y = BOT_DASH[:2]
        pygame.draw.circle(s, (70, 190, 140, 130) if dash_pronto >= 1 else (50, 70, 70, 110), (x, y), BOT_DASH[2])
        pygame.draw.circle(s, (200, 255, 225, 170), (x, y), BOT_DASH[2], 2)
        for oy in (-5, 0, 5):   # ícone: três riscos de velocidade
            pygame.draw.line(s, (255, 255, 255, 220), (x - 8, y + oy), (x + 4 - abs(oy) // 2, y + oy), 2)
        pygame.draw.polygon(s, (255, 255, 255, 230), [(x + 3, y - 6), (x + 10, y), (x + 3, y + 6)])
        if dash_pronto < 1:
            r = pygame.Rect(x - 13, y - 13, 26, 26)
            pygame.draw.arc(s, (230, 255, 240, 200), r, math.pi / 2, math.pi / 2 + math.tau * dash_pronto, 3)
        x, y = BOT_PAUSA[:2]
        pygame.draw.circle(s, (0, 0, 0, 110), (x, y), BOT_PAUSA[2])
        pygame.draw.rect(s, (255, 255, 255, 220), (x - 4, y - 5, 3, 10))
        pygame.draw.rect(s, (255, 255, 255, 220), (x + 2, y - 5, 3, 10))
        tela.blit(s, (0, 0))
