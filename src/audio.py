"""Efeitos sonoros e música. Se o computador não tiver áudio, o jogo continua sem som (sem erro).

Quer usar sua própria música? Troque assets/musica/menu.ogg, masmorra.ogg ou chefe.ogg
(também funciona com .mp3: coloque o arquivo com o mesmo nome).
"""
import os

import pygame

import recursos
from opcoes import opcoes

NOMES = ("passo", "espada", "acerto", "dano", "moeda", "flecha", "magia", "uivo",
         "sala_fecha", "sala_abre", "clique", "vitoria", "derrota", "chefe",
         "dano_cavaleiro", "dano_mago", "dano_druida", "dano_arqueiro", "dano_metamorfo", "dano_lobo",
         "atq_cavaleiro", "atq_mago", "atq_druida", "atq_arqueiro", "atq_metamorfo", "atq_lobo",
         "morte_inimigo", "esp_escudo", "esp_nova", "esp_cura", "esp_chuva", "beno", "onda")

# volume de cada som (0 a 1); passos bem baixinhos para não cansar
VOLUMES = {"passo": 0.18, "clique": 0.45, "acerto": 0.35, "moeda": 0.35, "morte_inimigo": 0.4,
           "atq_cavaleiro": 0.38, "atq_mago": 0.34, "atq_druida": 0.38, "atq_arqueiro": 0.38,
           "atq_metamorfo": 0.38, "atq_lobo": 0.38, "espada": 0.4, "magia": 0.4, "flecha": 0.4}
PADRAO = 0.5
VOLUME_MUSICA = 0.28
# intervalo mínimo (ms) entre dois sons iguais: evita "metralhadora" de sons que satura
INTERVALO = {"passo": 200, "acerto": 90, "moeda": 80, "morte_inimigo": 120, "dano": 250}
INTERVALO_PADRAO = 70


class Audio:
    def __init__(self):
        self.sons = {}
        self.base = {}
        self.ativo = False
        self.mudo = False
        self.faixa = None
        self.ultimo = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, channels=1)
            pygame.mixer.set_num_channels(10)
            for nome in NOMES:
                try:
                    self.sons[nome] = pygame.mixer.Sound(recursos.caminho("sons", f"{nome}.ogg"))
                    self.base[nome] = VOLUMES.get(nome, PADRAO)
                except (pygame.error, FileNotFoundError):
                    pass
            self.ativo = True
            self.aplicar_volume()
        except (pygame.error, NotImplementedError):
            self.ativo = False

    def aplicar_volume(self):
        for nome, som in self.sons.items():
            som.set_volume(self.base[nome] * opcoes.volume / 10)
        if self.ativo:
            try:
                pygame.mixer.music.set_volume(0 if (self.mudo or not opcoes.som) else
                                              VOLUME_MUSICA * opcoes.musica / 10)
            except pygame.error:
                pass

    def tocar(self, nome):
        if self.ativo and opcoes.som and not self.mudo and nome in self.sons:
            agora = pygame.time.get_ticks()
            if agora - self.ultimo.get(nome, -9999) < INTERVALO.get(nome, INTERVALO_PADRAO):
                return
            self.ultimo[nome] = agora
            self.sons[nome].play()

    def musica(self, nome):
        """Toca (em loop) a música 'nome'; None para parar. Não reinicia se já estiver tocando."""
        if not self.ativo or nome == self.faixa:
            return
        self.faixa = nome
        try:
            if nome is None:
                pygame.mixer.music.fadeout(600)
                return
            for ext in (".ogg", ".mp3"):
                caminho = recursos.caminho("musica", nome + ext)
                if os.path.exists(caminho):
                    pygame.mixer.music.load(caminho)
                    self.aplicar_volume()
                    pygame.mixer.music.play(-1, fade_ms=800)
                    return
        except pygame.error:
            pass

    def alternar_mudo(self):
        self.mudo = not self.mudo
        if self.mudo and self.ativo:
            pygame.mixer.stop()
        self.aplicar_volume()
