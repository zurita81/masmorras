"""Opções do jogador (valem enquanto o jogo está aberto)."""


class Opcoes:
    def __init__(self):
        self.som = True
        self.volume = 7            # efeitos, 0 a 10
        self.musica = 5            # música, 0 a 10
        self.toque = "auto"        # "auto", "ligado" ou "desligado"
        self.tela_cheia = False


opcoes = Opcoes()
