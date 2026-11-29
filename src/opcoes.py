"""Opções do jogador (valem enquanto o jogo está aberto)."""


class Opcoes:
    def __init__(self):
        self.som = True
        self.volume = 6            # efeitos, 0 a 10
        self.musica = 6            # música, 0 a 10
        self.toque = "auto"        # "auto", "ligado" ou "desligado"
        self.tela_cheia = False


opcoes = Opcoes()


def alternar_tela_cheia():
    """Tela cheia no PC (pygame) e no navegador (API do browser). Nunca derruba o jogo."""
    import sys
    try:
        if sys.platform == "emscripten":
            import platform
            doc = platform.window.document
            if doc.fullscreenElement:
                doc.exitFullscreen()
            else:
                doc.documentElement.requestFullscreen()
        else:
            import pygame
            pygame.display.toggle_fullscreen()
    except Exception:
        pass
