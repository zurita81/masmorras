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
        ("gelido", "Cajado Gélido", "Congela inimigos por 1 segundo.", 14, dict(gelo=60, recarga=1.15)),
        ("trovao", "Cajado do Trovão", "Dispara 2 raios.", 12, dict(tiros=2, dano=0.8)),
    ],
    "druida": [
        ("base", "Cajado de Mata", "Espinho teleguiado.", 0, {}),
        ("leque", "Cajado de Espinhos", "3 espinhos em leque.", 14, dict(tiros=3, dano=0.7, recarga=1.15)),
        ("veneno", "Cajado Venenoso", "Rouba vida ao acertar (15%).", 12, dict(vamp=0.15)),
    ],
    "arqueiro": [
        ("base", "Arco Curto", "Flecha veloz.", 0, {}),
        ("longo", "Arco Longo", "Flechas atravessam inimigos.", 14, dict(perfura=True, recarga=1.2, alcance=1.2)),
        ("besta", "Besta Pesada", "Dano +80%, bem mais lenta.", 12, dict(dano=1.8, recarga=1.6)),
    ],
    "metamorfo": [
        ("base", "Garras de Fera", "Garras rápidas.", 0, {}),
        ("sangue", "Garras Sangrentas", "Rouba vida ao acertar (12%).", 14, dict(vamp=0.12)),
        ("presas", "Presas Gélidas", "Congela inimigos por 1 segundo.", 12, dict(gelo=60, dano=0.9)),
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
