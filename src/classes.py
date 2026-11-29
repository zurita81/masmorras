"""Estatísticas dos personagens jogáveis e dados da sessão (vida, moedas, pontos)."""

# vida em meios-corações; recarga em quadros (60 por segundo)
CLASSES = {
    "cavaleiro": dict(vida=12, vel=1.0, golpe="espada", dano=2, recarga=24, alcance=32, arco=2.3,
                      especial="escudo", esp_nome="Escudo Sagrado", esp_recarga=600,
                      estrelas=(5, 4, 3), ataque_nome="Espada em arco"),
    "mago": dict(vida=6, vel=1.0, golpe="magia", dano=2, recarga=20, alcance=170, arco=0,
                 especial="nova", esp_nome="Nova Arcana", esp_recarga=480,
                 estrelas=(2, 5, 3), ataque_nome="Raio arcano"),
    "druida": dict(vida=10, vel=1.0, golpe="espinho", dano=2, recarga=26, alcance=150, arco=0,
                   especial="cura", esp_nome="Bênção da Mata", esp_recarga=720,
                   estrelas=(4, 3, 3), ataque_nome="Espinho teleguiado"),
    "arqueiro": dict(vida=8, vel=1.1, golpe="flecha", dano=2, recarga=15, alcance=210, arco=0,
                     especial="chuva", esp_nome="Chuva de Flechas", esp_recarga=540,
                     estrelas=(3, 4, 4), ataque_nome="Flecha veloz"),
    "metamorfo": dict(vida=8, vel=1.0, golpe="garra", dano=2, recarga=18, alcance=24, arco=2.6,
                      especial="lobo", esp_nome="Forma de Lobo", esp_recarga=300,
                      estrelas=(3, 3, 4), ataque_nome="Garras"),
    "lobo": dict(vida=8, vel=1.35, golpe="mordida", dano=3, recarga=14, alcance=26, arco=2.8,
                 especial="lobo", esp_nome="Voltar", esp_recarga=300,
                 estrelas=(3, 5, 5), ataque_nome="Mordida"),
}
ORDEM = ("cavaleiro", "mago", "druida", "arqueiro", "metamorfo")
FASES = ("1-1", "1-2", "1-3", "1-4")
NOMES_FASES = {"1-1": "Portão da Cripta", "1-2": "Catacumbas",
               "1-3": "Salão das Armaduras", "1-4": "Trono do Rei Esquecido"}


class Sessao:
    """O que acompanha o jogador de uma fase para outra."""

    def __init__(self, personagem):
        self.personagem = personagem
        self.vida_max = CLASSES[personagem]["vida"]
        self.vida = self.vida_max
        self.moedas = 0
        self.pontos = 0
        self.fase = FASES[0]
