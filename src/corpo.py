"""Corpo com caixa nos pés que anda pelo mapa sem atravessar paredes."""
import pygame


class Corpo:
    def __init__(self, x, y, larg, alt):
        self.x = float(x)   # centro dos pés
        self.y = float(y)   # linha dos pés
        self.larg, self.alt = larg, alt

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.larg / 2), int(self.y - self.alt), self.larg, self.alt)

    def _livre(self, nivel, x, y):
        r = pygame.Rect(int(x - self.larg / 2), int(y - self.alt), self.larg, self.alt)
        for _ in nivel.paredes_em(r):
            return False
        return True

    def mover(self, dx, dy, nivel, atravessa=False):
        """Move em passos de até 1 pixel. Devolve (bateu_x, bateu_y)."""
        if atravessa:
            self.x += dx
            self.y += dy
            return False, False
        bateu = [False, False]
        for eixo, d in ((0, dx), (1, dy)):
            if not d:
                continue
            n = int(abs(d)) + 1
            passo = d / n
            for _ in range(n):
                nx = self.x + (passo if eixo == 0 else 0)
                ny = self.y + (passo if eixo == 1 else 0)
                if self._livre(nivel, nx, ny):
                    self.x, self.y = nx, ny
                else:
                    bateu[eixo] = True
                    break
        return bateu[0], bateu[1]
