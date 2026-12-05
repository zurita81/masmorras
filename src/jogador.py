"""Jogador visto de cima: movimento em 8 direções, colisão com paredes e animação.

A posição é sempre em pixels inteiros e o movimento é feito pixel a pixel,
assim o personagem nunca "treme" nem atravessa uma parede.
O corpo de colisão é só uma caixa pequena nos pés (como em Zelda/Soul Knight):
a cabeça pode passar "por trás" das paredes.
"""
import math
import pygame

import recursos
from classes import CLASSES
from entrada import Entrada  # noqa: F401  (reexportado para os testes)

# ---------- ajustes de sensação (mexa aqui para mudar o jogo) ----------
VEL = 2.0       # velocidade andando (pixels por quadro, 60 quadros por segundo)
ACEL = 0.55     # quão rápido chega na velocidade máxima
DASH_VEL = 5.2   # velocidade da esquiva
DASH_QUADROS = 9
DASH_RECARGA = 42
ATRITO = 0.65   # quão rápido para ao soltar as teclas


def _aproximar(valor, alvo, passo):
    if valor < alvo:
        return min(alvo, valor + passo)
    return max(alvo, valor - passo)


class Jogador:
    LARG, ALT = 12, 8  # caixa de colisão nos pés

    def __init__(self, x_centro, y_pes, personagem="cavaleiro", skin=0, vel_mult=1.0):
        self.x = int(x_centro - self.LARG // 2)
        self.y = int(y_pes - self.ALT)
        self.rx = 0.0  # restos fracionários do movimento
        self.ry = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.direcao = "baixo"
        self.olhando_direita = True
        self.tempo = 0
        self.deu_passo = False  # vira True no quadro em que um pé toca o chão (para o som)
        self.personagem = None
        self.vel = VEL
        self.mira = (0.0, 1.0)     # direção para onde ataca (vetor unitário)
        self.vida = self.vida_max = 8
        self.invul = 0             # quadros sem poder levar dano
        self.flash = 0
        self.recarga = 0           # quadros até poder atacar de novo
        self.esp_cd = 0
        self.esp_cd_max = 1
        self.escudo = 0
        self.dash_t = 0            # quadros restantes da esquiva
        self.dash_cd = 0
        self.dash_dir = (0.0, 1.0)
        self.tempo_lobo = 0
        self.atq_anim = 0
        self.vivo = True
        self.skin = skin
        self.vel_mult = vel_mult
        self.definir_personagem(personagem)

    def definir_personagem(self, slug):
        """Troca os desenhos (e a velocidade) do personagem. O lobo corre mais que os humanos."""
        self.personagem = slug
        self.quadros = recursos.carregar_topo(slug, skin=self.skin)
        self.vel = VEL * CLASSES[slug]["vel"] * self.vel_mult

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y, self.LARG, self.ALT)

    @property
    def andando(self):
        return math.hypot(self.vx, self.vy) > 0.3

    # ---------- lógica ----------
    def atualizar(self, entrada, nivel):
        self.tempo += 1
        dx = int(entrada.direita) - int(entrada.esquerda)
        dy = int(entrada.baixo) - int(entrada.cima)
        mag = 1.0
        if entrada.ax or entrada.ay:   # joystick de toque: velocidade proporcional
            dx, dy = entrada.ax, entrada.ay
            mag = min(1.0, math.hypot(dx, dy))
        if self.invul > 0:
            self.invul -= 1
        if self.flash > 0:
            self.flash -= 1
        if self.recarga > 0:
            self.recarga -= 1
        if self.atq_anim > 0:
            self.atq_anim -= 1
        if self.esp_cd > 0 and self.tempo_lobo <= 0:
            self.esp_cd -= 1
        if self.escudo > 0:
            self.escudo -= 1
        if self.dash_cd > 0:
            self.dash_cd -= 1
        if self.dash_t > 0:
            self.dash_t -= 1
            self.vx, self.vy = self.dash_dir[0] * DASH_VEL, self.dash_dir[1] * DASH_VEL
            self.invul = max(self.invul, 3)
            self._mover(nivel, 0)
            self._mover(nivel, 1)
            if self.dash_t == 0:
                self.vx *= 0.3
                self.vy *= 0.3
            return
        if dx or dy:
            n = math.hypot(dx, dy)  # na diagonal não anda mais rápido
            alvo_x, alvo_y, passo = dx / n * self.vel * mag, dy / n * self.vel * mag, ACEL
            self.mira = (dx / n, dy / n)
        else:
            alvo_x = alvo_y = 0.0
            passo = ATRITO
        self.vx = _aproximar(self.vx, alvo_x, passo)
        self.vy = _aproximar(self.vy, alvo_y, passo)

        self._virar(dx, dy)

        self._mover(nivel, 0)
        self._mover(nivel, 1)
        # um passo a cada 14 quadros (a cada 2 trocas de quadro da animação)
        self.deu_passo = self.andando and self.tempo % 14 == 0

    def esquivar(self, entrada):
        """Dash curto na direção do movimento (ou da mira), com invulnerabilidade. Retorna True se começou."""
        if self.dash_cd > 0 or self.dash_t > 0 or not self.vivo:
            return False
        dx = int(entrada.direita) - int(entrada.esquerda)
        dy = int(entrada.baixo) - int(entrada.cima)
        if entrada.ax or entrada.ay:
            dx, dy = entrada.ax, entrada.ay
        if not (dx or dy):
            dx, dy = self.mira
        n = math.hypot(dx, dy) or 1.0
        self.dash_dir = (dx / n, dy / n)
        self.dash_t, self.dash_cd = DASH_QUADROS, DASH_RECARGA
        self.invul = max(self.invul, DASH_QUADROS + 6)
        self._virar(dx, dy)
        return True

    def _virar(self, dx, dy):
        if abs(dx) > 0.01 and abs(dx) >= abs(dy) * 0.8:
            self.direcao = "lado"
            self.olhando_direita = dx > 0
        elif dy > 0.01:
            self.direcao = "baixo"
        elif dy < -0.01:
            self.direcao = "cima"

    def mirar(self, vx, vy):
        """Vira o personagem para um vetor (usado ao atacar)."""
        self.mira = (vx, vy)
        self._virar(vx, vy)

    @property
    def peito(self):
        r = self.rect
        return (r.centerx, r.bottom - 10)

    @property
    def caixa(self):
        """Área em que o jogador pode ser atingido (maior que a caixa dos pés)."""
        r = self.rect
        return pygame.Rect(r.x, r.bottom - 18, r.w, 18)

    def _mover(self, nivel, eixo):
        if eixo == 0:
            self.rx += self.vx
            passos = int(self.rx)
            self.rx -= passos
        else:
            self.ry += self.vy
            passos = int(self.ry)
            self.ry -= passos
        sinal = 1 if passos > 0 else -1
        for _ in range(abs(passos)):
            alvo = self.rect.move(sinal if eixo == 0 else 0, sinal if eixo == 1 else 0)
            if any(alvo.colliderect(p) for p in nivel.paredes_em(alvo)):
                if eixo == 0:
                    self.vx, self.rx = 0.0, 0.0
                else:
                    self.vy, self.ry = 0.0, 0.0
                break
            if eixo == 0:
                self.x += sinal
            else:
                self.y += sinal

    # ---------- desenho ----------
    def desenhar(self, tela, cam_x, cam_y):
        nome = self.direcao
        if nome == "lado" and not self.olhando_direita:
            nome = "lado_esq"
        if self.andando:
            i = (self.tempo // 7) % 4          # 4 quadros de caminhada
        else:
            i = 4 + (self.tempo // 32) % 2     # 2 quadros respirando
        img = self.quadros[nome][i]
        if self.flash > 0 and self.flash % 4 < 2:
            img = _branco(img)
        elif self.invul > 0 and self.invul % 6 < 3 and self.flash == 0:
            return
        r = self.rect
        # sprite 32x32: pés na linha 29 e corpo centrado na coluna 16
        tela.blit(img, (r.centerx - 16 - cam_x, r.bottom - 30 - cam_y))


_brancos = {}


def _branco(img):
    k = id(img)
    if k not in _brancos:
        m = pygame.mask.from_surface(img)
        _brancos[k] = (m.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)), img)
    return _brancos[k][0]
