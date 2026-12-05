"""Textos do jogo. Para adicionar um idioma, copie o bloco "pt" e traduza.

Uso:
    from idiomas import t
    t("fase", fase="1-1")  ->  "Fase 1-1"
"""

TEXTOS = {
    "pt": {
        "titulo": "Cripta dos Esquecidos",
        "iniciar": "Iniciar",
        "opcoes": "Opções",
        "creditos": "Créditos",
        "sair": "Sair",
        "voltar": "Voltar",
        "comecar": "Começar",
        "escolha": "Escolha seu herói",
        "som": "Som",
        "volume": "Volume",
        "tela_cheia": "Tela cheia",
        "toque": "Toque",
        "sim": "Sim", "nao": "Não", "ligado": "Ligado", "desligado": "Desligado", "auto": "Automático",
        "continuar": "Continuar",
        "pausado": "Pausado",
        "menu_principal": "Menu principal",
        "caiu": "Você caiu...",
        "de_novo": "Tentar de novo",
        "venceu": "A Cripta está livre!",
        "jogar_novamente": "Jogar de novo",
        "pontos": "Pontos",
        "moedas": "Moedas",
        "vida": "Vida", "dano": "Dano", "veloc": "Veloc.",
        "ataque": "Ataque", "especial": "Especial",
        "gire": "Gire o celular para a horizontal",
        "toque_iniciar": "Toque para começar",
        "dica_teclado": "WASD mover  Espaço/clique atacar  Shift esquiva  E poder  P pausa",
        "dica_toque": "Joystick à esquerda  •  vermelho: atacar  •  azul: poder  •  verde: esquiva",
        "chefe": "Rei Esquecido",
        "fase": "Fase {fase}",
        "ajuda": "WASD/setas: mover  1-5: personagem  T: lobo  M: som  F11  Esc",
        "personagem": "Personagem: {nome}",
        "p_cavaleiro": "Cavaleiro",
        "p_mago": "Mago",
        "p_druida": "Druida",
        "p_arqueiro": "Arqueiro",
        "p_metamorfo": "Metamorfo",
        "p_lobo": "Lobo",
    },
    # "es": {...},
    # "en": {...},
}

_idioma = "pt"


def definir_idioma(codigo):
    global _idioma
    if codigo in TEXTOS:
        _idioma = codigo


def t(chave, **dados):
    texto = TEXTOS[_idioma].get(chave) or TEXTOS["pt"].get(chave, chave)
    return texto.format(**dados) if dados else texto
