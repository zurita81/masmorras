"""Efeitos sonoros e música. Se o computador não tiver áudio, o jogo continua sem som (sem erro).

Quer usar sua própria música? Troque assets/musica/menu.ogg, masmorra.ogg ou chefe.ogg
(também funciona com .mp3: coloque o arquivo com o mesmo nome).
"""
import os
import sys

import pygame

import recursos
from opcoes import opcoes

NOMES = ("passo", "espada", "acerto", "dano", "moeda", "flecha", "magia", "uivo",
         "portal", "sala_fecha", "sala_abre", "clique", "vitoria", "derrota", "chefe",
         "dano_cavaleiro", "dano_mago", "dano_druida", "dano_arqueiro", "dano_metamorfo", "dano_lobo",
         "atq_cavaleiro", "atq_mago", "atq_druida", "atq_arqueiro", "atq_metamorfo", "atq_lobo",
         "morte_inimigo", "esp_escudo", "esp_nova", "esp_cura", "esp_chuva", "beno", "onda",
         "bau_abre", "mimico", "mordida", "compra", "loja_abre", "arma_equipa", "erro",
         "dash", "efx_fogo", "efx_gelo", "efx_veneno", "efx_sangue", "efx_raio", "pesada", "quebra")

# volume de cada som (0 a 1); passos bem baixinhos para não cansar
VOLUMES = {"passo": 0.16, "clique": 0.2, "acerto": 0.2, "moeda": 0.2, "morte_inimigo": 0.24,
           "atq_cavaleiro": 0.2, "atq_mago": 0.2, "atq_druida": 0.2, "atq_arqueiro": 0.2,
           "atq_metamorfo": 0.2, "atq_lobo": 0.2, "espada": 0.2, "magia": 0.2, "flecha": 0.2,
           "mordida": 0.25, "mimico": 0.28, "bau_abre": 0.24, "compra": 0.22, "loja_abre": 0.22, "arma_equipa": 0.22,
           "dash": 0.2, "efx_fogo": 0.16, "efx_gelo": 0.16, "efx_veneno": 0.16, "efx_sangue": 0.16, "efx_raio": 0.16,
           "pesada": 0.2, "quebra": 0.26}
PADRAO = 0.24
VOLUME_MUSICA = 0.2
# intervalo mínimo (ms) entre dois sons iguais: evita "metralhadora" de sons que satura
INTERVALO = {"passo": 200, "acerto": 110, "moeda": 80, "morte_inimigo": 120, "dano": 250}
INTERVALO_PADRAO = 90
PRIORIDADE = {"dano", "dano_cavaleiro", "dano_mago", "dano_druida", "dano_arqueiro", "dano_metamorfo",
              "dano_lobo", "mimico", "mordida", "portal", "sala_fecha", "sala_abre", "derrota", "vitoria", "chefe", "beno", "bau_abre", "compra", "quebra"}


class Audio:
    def __init__(self):
        self.sons = {}
        self.base = {}
        self.ativo = False
        self.mudo = False
        self.faixa = None
        self.ultimo = {}
        self.som_musica = None
        self._cache_musica = {}   # músicas já carregadas: trocar de faixa não decodifica de novo (evita engasgo)
        self.web = sys.platform == "emscripten"
        try:
            if not pygame.mixer.get_init():
                if sys.platform == "emscripten":   # navegador/celular: buffer grande evita chiado
                    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=4096)
                else:
                    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
            pygame.mixer.set_num_channels(8)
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
            vol = 0 if (self.mudo or not opcoes.som) else VOLUME_MUSICA * opcoes.musica / 10
            try:
                pygame.mixer.music.set_volume(vol)
                if self.som_musica:
                    self.som_musica.set_volume(vol)
            except pygame.error:
                pass

    def tocar(self, nome):
        if self.ativo and opcoes.som and not self.mudo and nome in self.sons:
            agora = pygame.time.get_ticks()
            if agora - self.ultimo.get(nome, -9999) < INTERVALO.get(nome, INTERVALO_PADRAO):
                return
            # limitador: com muitos sons ao mesmo tempo, descarta os menos importantes (evita saturar)
            ocupados = sum(1 for i in range(pygame.mixer.get_num_channels()) if pygame.mixer.Channel(i).get_busy())
            if ocupados >= 5 and nome not in PRIORIDADE:
                return
            self.ultimo[nome] = agora
            self.sons[nome].play()

    def musica(self, nome):
        """Toca (em loop) a música 'nome'; None para parar. Não reinicia se já estiver tocando."""
        if not self.ativo or nome == self.faixa:
            return
        self.faixa = nome
        try:
            if self.som_musica:
                self.som_musica.fadeout(500)
                self.som_musica = None
            if nome is None:
                pygame.mixer.music.fadeout(600)
                return
            for ext in (".ogg", ".mp3"):
                caminho = recursos.caminho("musica", nome + ext)
                if os.path.exists(caminho) and self.web:
                    if nome not in self._cache_musica:
                        self._cache_musica[nome] = pygame.mixer.Sound(caminho)   # carrega inteira na memória
                    self.som_musica = self._cache_musica[nome]
                    self.aplicar_volume()
                    self.som_musica.play(-1, fade_ms=800)
                    return
                if os.path.exists(caminho):
                    pygame.mixer.music.load(caminho)
                    self.aplicar_volume()
                    pygame.mixer.music.play(-1, fade_ms=800)
                    return
        except pygame.error:
            pass

    def pausar(self):
        """Congela o som durante um trabalho pesado (montar a fase): evita o 'toquinho' de áudio travado."""
        if self.ativo:
            try:
                pygame.mixer.pause()
                pygame.mixer.music.pause()
            except pygame.error:
                pass

    def retomar(self):
        if self.ativo:
            try:
                pygame.mixer.unpause()
                pygame.mixer.music.unpause()
            except pygame.error:
                pass

    def alternar_mudo(self):
        self.mudo = not self.mudo
        if self.mudo and self.ativo:
            pygame.mixer.stop()
        self.aplicar_volume()
