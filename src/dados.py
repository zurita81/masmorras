"""Armas, skins e itens de compra."""

# mods: dano (multiplicador), recarga (multiplicador; maior = mais lento), alcance (mult), tiros (qtd),
#       perfura, gelo (quadros de congelamento), vamp (chance de curar ao acertar), arco (mult)
ARMAS = {
    "cavaleiro": [
        ("base", "Espada de Ferro", "Equilibrada.", 0, {}),
        ("machado", "Machado de Guerra", "Dano +60%, golpes mais lentos.", 14, dict(dano=1.6, recarga=1.35, arco=1.2)),
        ("lanca", "Lança Sagrada", "Alcance +45%, atinge em linha.", 12, dict(alcance=1.45, arco=0.5, dano=1.1)),
    ],
    "mago": [
        ("base", "Cajado Arcano", "Raio arcano.", 0, {}),
        ("gelido", "Cajado Gélido", "Congela inimigos por 1 segundo.", 14, dict(gelo=60, dano=1.15, recarga=1.1)),
        ("trovao", "Cajado do Trovão", "Dispara 2 raios.", 12, dict(tiros=2, dano=0.75, recarga=1.1)),
    ],
    "druida": [
        ("base", "Cajado de Mata", "Espinho teleguiado.", 0, {}),
        ("leque", "Cajado de Espinhos", "3 espinhos em leque.", 14, dict(tiros=3, dano=0.6, recarga=1.15)),
        ("veneno", "Cajado Venenoso", "Envenena e rouba vida (8%).", 12, dict(veneno=300, vamp=0.06, dano=1.0)),
    ],
    "arqueiro": [
        ("base", "Arco Curto", "Flecha veloz.", 0, {}),
        ("longo", "Arco Longo", "Flechas atravessam inimigos.", 14, dict(perfura=True, dano=1.25, recarga=1.2, alcance=1.2)),
        ("besta", "Besta Pesada", "Dano +100%, bem mais lenta.", 12, dict(dano=2.0, recarga=1.6)),
    ],
    "metamorfo": [
        ("base", "Garras de Fera", "Garras rápidas.", 0, {}),
        ("sangue", "Garras Sangrentas", "Rouba vida ao acertar (12%).", 14, dict(vamp=0.12, dano=1.05)),
        ("presas", "Presas Gélidas", "Congela inimigos por 1 segundo.", 12, dict(gelo=60, dano=1.1)),
    ],
}

# skins: (nome, custo, permutação dos canais RGB, brilho)
SKINS = {
    "cavaleiro": [("Padrão", 0, (0, 1, 2)), ("Cavaleiro Real", 8, (2, 1, 0)), ("Cavaleiro das Sombras", 10, (1, 2, 0))],
    "mago": [("Padrão", 0, (0, 1, 2)), ("Mago Rubro", 8, (2, 0, 1)), ("Mago Dourado", 10, (0, 2, 1))],
    "druida": [("Padrão", 0, (0, 1, 2)), ("Druida do Outono", 8, (1, 0, 2)), ("Druida Glacial", 10, (2, 1, 0))],
    "arqueiro": [("Padrão", 0, (0, 1, 2)), ("Arqueiro Sombrio", 8, (2, 1, 0)), ("Arqueiro Escarlate", 10, (0, 2, 1))],
    "metamorfo": [("Padrão", 0, (0, 1, 2)), ("Metamorfo Rubro", 8, (0, 2, 1)), ("Metamorfo Etéreo", 10, (1, 0, 2))],
}

# melhorias permanentes (compradas com gemas): id -> (nome, descrição, custos por nível)
MELHORIAS = {
    "vida": ("Coração Antigo", "+1 coração no início", [10, 20, 35]),
    "dano": ("Lâmina Afiada", "+10% de dano", [12, 24, 40]),
    "ouro": ("Bolsa Cheia", "Começa com moedas", [8, 16, 30]),
}

# itens do mercador (comprados com moedas): id -> (nome, descrição, preço)
ITENS_LOJA = {
    "pocao": ("Poção", "Cura 2 corações", 14),
    "vida": ("Coração Extra", "+1 coração máximo e cura", 38),
    "dano": ("Pedra de Fúria", "+20% de dano", 34),
    "vel": ("Botas Leves", "+10% de velocidade", 28),
    "recarga": ("Amuleto Arcano", "Poder recarrega 25% mais rápido", 32),
    "vamp": ("Presa de Vampiro", "10% de chance de curar ao matar", 45),
    "ataque": ("Luva Veloz", "Ataques 15% mais rápidos", 36),
}

# armas que só aparecem em baús e no chão (efeitos: fogo, veneno, sangue = duração em quadros)
ARMAS_BAU = {
    "cavaleiro": [
        ("chama", "Espada Flamejante", "Queima os inimigos.", 0, dict(fogo=200, dano=1.25)),
        ("peconha", "Lâmina Peçonhenta", "Envenena por 5 segundos.", 0, dict(veneno=300, dano=1.1, recarga=0.95)),
        ("cutelo", "Cutelo Sangrento", "Causa sangramento, golpes largos.", 0, dict(sangue=260, dano=1.35, arco=1.3, recarga=1.15)),
        ("real", "Espada do Rei Caído", "Dano +45%, mais rápida, rouba vida e queima.", 0, dict(dano=1.45, recarga=0.9, vamp=0.1, fogo=140)),
    ],
    "mago": [
        ("inferno", "Cajado Infernal", "Raios incendiários.", 0, dict(fogo=240, dano=1.25)),
        ("peste", "Cajado da Peste", "Veneno e disparo rápido.", 0, dict(veneno=320, recarga=0.9, dano=1.05)),
        ("tormenta", "Cajado da Tormenta", "3 raios que congelam.", 0, dict(tiros=3, gelo=40, dano=0.68, recarga=1.2)),
        ("sangrento", "Cajado Carmesim", "Sangramento + rouba vida.", 0, dict(sangue=260, vamp=0.12, dano=1.45, recarga=0.95)),
    ],
    "druida": [
        ("brasa", "Cajado de Brasas", "2 espinhos de fogo.", 0, dict(fogo=200, tiros=2, dano=0.72, recarga=1.0)),
        ("geada", "Cajado da Geada", "Espinhos que congelam.", 0, dict(gelo=70, dano=1.3, recarga=1.1)),
        ("espinheiro", "Cajado do Espinheiro", "5 espinhos em leque venenosos.", 0, dict(veneno=240, tiros=5, dano=0.6, recarga=1.25)),
        ("sangue_v", "Cajado Rubro", "Sangramento prolongado.", 0, dict(sangue=330, dano=1.5, vamp=0.1, recarga=1.0)),
    ],
    "arqueiro": [
        ("flamas", "Arco Flamejante", "Flechas em chamas atravessam.", 0, dict(fogo=200, perfura=True, dano=1.2, recarga=1.1)),
        ("serpente", "Arco da Serpente", "Flechas venenosas, rápido.", 0, dict(veneno=300, recarga=0.85, dano=1.1)),
        ("cacador", "Arco do Caçador", "Sangramento, alcance +30%.", 0, dict(sangue=280, alcance=1.3, dano=1.2)),
        ("tripla", "Arco Triplo", "3 flechas em leque que atravessam.", 0, dict(tiros=3, dano=0.72, recarga=1.0, perfura=True, vamp=0.05)),
    ],
    "metamorfo": [
        ("ignea", "Garras Ígneas", "Queimam ao rasgar.", 0, dict(fogo=200, dano=1.2)),
        ("toxina", "Garras Tóxicas", "Veneno e golpes rápidos.", 0, dict(veneno=300, dano=1.1, recarga=0.9)),
        ("rasgo", "Garras Dilaceradoras", "Sangramento e dano +20%.", 0, dict(sangue=280, dano=1.2, recarga=0.98)),
        ("alfa", "Garras do Alfa", "Dano +45%, gelo e sangue.", 0, dict(dano=1.45, gelo=40, sangue=200, vamp=0.08, recarga=1.05)),
    ],
}

# raridade (0 comum, 1 rara, 2 épica, 3 lendária) – define cor e brilho no chão
RARIDADE = {"base": 0, "machado": 1, "lanca": 1, "gelido": 1, "trovao": 1, "leque": 1, "veneno": 1, "longo": 1,
            "besta": 1, "sangue": 1, "presas": 1,
            "chama": 2, "peconha": 2, "cutelo": 2, "real": 3, "inferno": 2, "peste": 2, "tormenta": 2, "sangrento": 3,
            "brasa": 2, "geada": 2, "espinheiro": 2, "sangue_v": 3, "flamas": 2, "serpente": 2, "cacador": 2,
            "tripla": 3, "ignea": 2, "toxina": 2, "rasgo": 2, "alfa": 3}
RARIDADE_NOME = ["Comum", "Rara", "Épica", "Lendária"]
RARIDADE_COR = [(200, 200, 205), (90, 160, 255), (190, 100, 255), (255, 190, 60)]


def todas_armas(slug):
    return ARMAS[slug] + ARMAS_BAU.get(slug, [])


def achar_arma(slug, id_):
    return next((a for a in todas_armas(slug) if a[0] == id_), None)


def estatisticas(slug, mods, sessao=None):
    """Números mostrados na comparação de armas: dano, ataques por segundo, alcance, projéteis, efeitos."""
    from classes import CLASSES
    c = CLASSES[slug]
    dm = sessao.dano_mult if sessao else 1.0
    am = sessao.ataque_mult if sessao else 1.0
    efeitos = [n for n, k in (("Fogo", "fogo"), ("Veneno", "veneno"), ("Sangue", "sangue"), ("Gelo", "gelo"),
                              ("Vampirismo", "vamp"), ("Perfura", "perfura")) if mods.get(k)]
    return dict(dano=round(c["dano"] * mods.get("dano", 1.0) * dm * int(mods.get("tiros", 1)), 1),
                vel=round(60 / max(4, c["recarga"] * mods.get("recarga", 1.0) * am), 1),
                alcance=int(c["alcance"] * mods.get("alcance", 1.0)),
                tiros=int(mods.get("tiros", 1)), efeitos=efeitos)


# Bênçãos do altar (estilo Hades): escolha 1 de 3 durante a partida; somam e combinam entre si.
# id: (nome, descrição, raridade 0-2, máximo de vezes)
BENCAOS = {
    "furia": ("Fúria", "Dano +20%", 0, 5),
    "frenesi": ("Frenesi", "Ataca 12% mais rápido", 0, 5),
    "botas": ("Pés Alados", "Velocidade +10%", 0, 3),
    "coracao": ("Coração de Pedra", "+1 coração e cura", 0, 5),
    "olho": ("Olho de Águia", "20% de golpe crítico (dano x2)", 1, 4),
    "vampiro": ("Sede de Sangue", "Cura ao derrotar inimigos", 1, 3),
    "brasa": ("Toque de Brasa", "Seus ataques queimam", 1, 1),
    "peste": ("Toque Peçonhento", "Seus ataques envenenam", 1, 1),
    "sangria": ("Lâmina Rubra", "Seus ataques causam sangramento", 1, 1),
    "geada": ("Sopro Glacial", "Seus ataques congelam", 1, 1),
    "duplo": ("Ataque Duplo", "+1 projétil / golpe mais largo", 2, 2),
    "explosao": ("Última Explosão", "Inimigos explodem ao morrer", 2, 3),
}
