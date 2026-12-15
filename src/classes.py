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
FASES = ("1-1", "1-2", "1-3", "1-4", "2-1", "2-2", "2-3", "2-4")
NOMES_FASES = {"1-1": "Portão da Cripta", "1-2": "Catacumbas",
               "1-3": "Salão das Armaduras", "1-4": "Trono do Rei Esquecido",
               "2-1": "Cais Afogado", "2-2": "Canais Congelados",
               "2-3": "Catedral Submersa", "2-4": "Coração do Abismo"}


class Sessao:
    """O que acompanha o jogador de uma fase para outra."""

    def __init__(self, personagem):
        import salvar
        from dados import ARMAS, MELHORIAS
        self.personagem = personagem
        mel = salvar.dados["melhorias"]
        self.vida_max = CLASSES[personagem]["vida"] + 2 * mel.get("vida", 0)
        self.vida = self.vida_max
        self.moedas = 10 * mel.get("ouro", 0)
        self.pontos = 0
        self.fase = FASES[0]
        self.gemas = 0            # ganhas nesta partida (somadas ao salvo no fim)
        self.dano_mult = 1.0 + 0.1 * mel.get("dano", 0)
        self.vel_mult = 1.0
        self.ataque_mult = 0.85   # menor = ataca mais rápido
        self.esp_mult = 1.0
        self.vamp = 0.0
        self.skin = int(salvar.dados["skin_ativa"].get(personagem, 0))
        self.arma = salvar.dados["arma_ativa"].get(personagem, "base")
        self.arma_mods = {}
        self.set_arma(self.arma)
        self.compras = []
        self.lore = 0
        self.paginas = 0   # páginas secretas encontradas (final verdadeiro)
        self.abates = 0
        self.tempo = 0            # quadros jogados
        self.algoz = ""          # quem causou o último dano
        self.gemas_total = 0      # gemas ganhas na partida inteira
        self.ng = 0               # nível do Novo Jogo+ (0 = normal)
        self.perks = {}           # bênçãos escolhidas nesta partida
        self.crit = 0.0
        self.explosao = 0
        self.fx_perk = {}         # fogo / veneno / sangue / gelo vindos de bênçãos
        self.tiros_extra = 0

    def mods(self):
        """Modificadores da arma já somados às bênçãos."""
        m = dict(self.arma_mods)
        for k, v in self.fx_perk.items():
            m[k] = max(m.get(k, 0), v)
        if self.tiros_extra:
            m["tiros"] = int(m.get("tiros", 1)) + self.tiros_extra
            m["arco"] = m.get("arco", 1.0) * (1 + 0.25 * self.tiros_extra)
        return m

    def aplicar_bencao(self, id_):
        self.perks[id_] = self.perks.get(id_, 0) + 1
        if id_ == "furia":
            self.dano_mult *= 1.2
        elif id_ == "frenesi":
            self.ataque_mult *= 0.88
        elif id_ == "botas":
            self.vel_mult *= 1.1
        elif id_ == "coracao":
            self.vida_max += 2
            self.vida = min(self.vida_max, self.vida + 2)
        elif id_ == "olho":
            self.crit = min(0.8, self.crit + 0.2)
        elif id_ == "vampiro":
            self.vamp += 0.08
        elif id_ == "brasa":
            self.fx_perk["fogo"] = 200
        elif id_ == "peste":
            self.fx_perk["veneno"] = 280
        elif id_ == "sangria":
            self.fx_perk["sangue"] = 280
        elif id_ == "geada":
            self.fx_perk["gelo"] = 45
        elif id_ == "duplo":
            self.tiros_extra += 1
        elif id_ == "explosao":
            self.explosao += 1

    def set_arma(self, id_):
        from dados import achar_arma
        a = achar_arma(self.personagem, id_)
        if a:
            self.arma, self.arma_mods = id_, dict(a[4])


def sessao_ng(slug, antiga):
    """Novo Jogo+: recomeça na fase 1 mantendo bênçãos e arma, mas com inimigos mais fortes."""
    s = Sessao(slug)
    s.ng = antiga.ng + 1
    for k in ("perks", "crit", "explosao", "fx_perk", "tiros_extra", "dano_mult", "vel_mult", "ataque_mult",
              "esp_mult", "vamp", "arma", "arma_mods", "vida_max"):
        setattr(s, k, getattr(antiga, k))
    s.vida = s.vida_max
    s.set_arma(s.arma)
    s.pontos = antiga.pontos
    return s
