"""Textos da história de Cripta dos Esquecidos (em português; traduzir depois)."""

# Troque pelo seu nome/estúdio. Se existir o arquivo assets/logo.png, ele aparece como logotipo na abertura.
CRIADOR = "Zurita (ZCARFACE9170)"
ESTUDIO = "Desafio de Jogos em Python"
FEITO_COM = ["Python", "Pygame", "Claude Code", "GitHub"]

INTRO = [
    ("Há mil anos, o reino de Valdoria prosperava sob a luz do Rei Aldric, o Justo.", "castelo"),
    ("Mas Aldric temia a morte. Em segredo, selou um pacto com as trevas para viver para sempre.", "pacto"),
    ("O pacto cobrou seu preço: o reino inteiro foi esquecido. E o rei virou o Rei Esquecido, "
     "preso ao trono, devorando as almas de quem se perdeu em sua cripta.", "pacto"),
    ("Agora a Cripta voltou a se abrir. Cinco heróis ouviram o chamado...", "cripta"),
]
HEROIS = {
    "cavaleiro": "Sir Gael, último guardião do Portão, jurou proteger quem não pode se defender.",
    "mago": "Mirela, arquimaga exilada, busca o grimório que selou o pacto maldito.",
    "druida": "Thorne ouve a floresta chorar: a maldição apodrece as raízes do mundo.",
    "arqueiro": "Kael, caçador sem pátria, persegue a sombra que levou a sua aldeia.",
    "metamorfo": "Lyra, de sangue amaldiçoado, carrega a fera que o rei criou. E quer dominá-la.",
}
FINAL_INTRO = "Desça. Liberte as almas. Quebre a maldição."

EPILOGO = [
    ("O Rei Esquecido tomba. A maldição se parte como vidro.", "luz"),
    ("As almas presas por mil anos finalmente se libertam, e o nome de Valdoria volta a ser lembrado.", "luz"),
    ("Mas, no fundo da cripta, uma nova porta se abre... e algo ainda maior desperta.", "cripta"),
    ("Fim do Capítulo 1.   Continua em breve...", "cripta"),
]

FASE_TEXTO = {
    "1-1": "Os portões rangem. Algo antigo desperta nos corredores.",
    "1-2": "Ossos cobrem o chão. Sussurros vêm das paredes.",
    "1-3": "Armaduras vazias guardam o salão... e elas se movem.",
    "1-4": "O trono te espera. O Rei Esquecido ergue a espada.",
}

# Texto por herói em cada fase (substitui a frase genérica da fase)
FASE_HEROI = {
    "cavaleiro": {"1-1": "Gael ergue o escudo. \"Nenhum nome será esquecido sob minha guarda.\"",
                  "1-2": "Cada osso aqui teve um nome. Gael promete devolvê-los.",
                  "1-3": "As armaduras se movem como a velha guarda de Gael. Ele reconhece o brasão.",
                  "1-4": "Gael encara o rei. Já serviu a um trono como esse."},
    "mago": {"1-1": "Mirela sente o pacto pulsar no ar, frio como tinta velha.",
             "1-2": "Sussurros em língua morta. Mirela entende cada palavra.",
             "1-3": "As armaduras guardam runas do grimório que Mirela procura.",
             "1-4": "O grimório está no trono. E o selo só quebra com sangue real."},
    "druida": {"1-1": "As raízes tremem sob o portão. Thorne sente a dor da terra.",
               "1-2": "Nada cresce aqui há mil anos. Thorne promete mudar isso.",
               "1-3": "O aço está vazio, mas a madeira dos escudos ainda lembra da floresta.",
               "1-4": "A raiz da maldição é o trono. Thorne a segue até o fim."},
    "arqueiro": {"1-1": "Kael reconhece rastros: algo levou a sua aldeia por este portão.",
                 "1-2": "As marcas na parede são de uma flecha. Alguém passou por aqui antes.",
                 "1-3": "Kael sente olhos vazios o seguindo. Ele não erra o alvo.",
                 "1-4": "A sombra que Kael perseguia estava no trono desde sempre."},
    "metamorfo": {"1-1": "A fera de Lyra desperta. Aqui ela sente cheiro de casa.",
                  "1-2": "A fera sussurra: \"esses ossos são da nossa espécie\".",
                  "1-3": "Lyra reconhece as marcas: foi este rei quem criou sua maldição.",
                  "1-4": "O rei encara a fera. Lyra, pela primeira vez, não teme."},
}

# Fala do Rei Esquecido antes da luta (por herói) e resposta
FALA_REI = {
    "cavaleiro": ("Mais um guardião que jura proteger... e falha. Eu também jurei, jovem.",
                  "Sir Gael: Eu não falharei, Majestade. Liberte-os."),
    "mago": ("Você carrega o cheiro do meu grimório, feiticeira. Ele me custou tudo.",
             "Mirela: Eu vim desfazer o seu erro, Aldric."),
    "druida": ("A floresta chora por mim? Ela chorará mais quando eu terminar.",
               "Thorne: A terra não esquece, rei. Ela perdoa, mas não esquece."),
    "arqueiro": ("Caçador... a sua aldeia está aqui dentro, comigo. Todos eles. Vivos.",
                 "Kael: Então eu os trarei de volta. Um por um."),
    "metamorfo": ("Eu a conheço, criança. Foi a minha primeira tentativa de vencer a morte.",
                  "Lyra: E eu sou o seu último erro."),
}
FALA_REI_FIM = "Não entendem?! O Silêncio levará a minha Lis se eu parar de devorar! VENHAM, então!"

# Mercador: Ossian, um esquecido que ainda se lembra do próprio nome
MERCADOR_FALAS = {
    "1-2": [("Ossian", "Ah, um rosto novo! Eu sou Ossian. Imagine: sou o único aqui que ainda lembra do próprio nome."),
            ("Ossian", "Aceito moedas. Elas me lembram que um dia existiu um reino com lojas.")],
    "1-3": [("Ossian", "Você é teimoso, hein? Gosto disso. Os últimos que passaram viraram armaduras."),
            ("Ossian", "Compre algo. Eu me lembro melhor de quem me paga.")],
    "1-4": [("Ossian", "O trono está logo ali. O rei não é o que parece... mas isso você descobre sozinho."),
            ("Ossian", "Leve o que precisar. Se voltar vivo, me conte o final.")],
}

# Pergaminhos espalhados (diário do Chanceler Maren e outros)
LORE = {
    "1-1": [("Diário do Chanceler — Dia 1", "A peste levou a Rainha Elara. O rei não dorme mais. Ouço-o falar sozinho no trono, como se alguém respondesse."),
            ("Aviso no Portão", "Quem cruzar este portão será esquecido. Se você lê isto, volte. Se não pode voltar, lembre-se do seu nome.")],
    "1-2": [("Diário do Chanceler — Dia 40", "A princesa Lis arde em febre. Os médicos desistiram. O rei ouviu uma voz nos subterrâneos: 'Eu posso curá-la. Basta um preço.'"),
            ("Rabisco na parede", "Os mortos daqui não descansam. Esperam alguém que diga seus nomes em voz alta.")],
    "1-3": [("Diário do Chanceler — Dia 61", "O rei aceitou. O Silêncio pediu o reino inteiro: nomes, memórias, rostos. Lis acordou curada... e ninguém mais se lembra de mim."),
            ("Ordem da Guarda", "As armaduras do salão não são soldados. São os nomes que o reino perdeu, vestidos de aço.")],
    "1-4": [("Última página do Diário", "Aldric não é um monstro. Ele prendeu a alma de Lis no trono para que o Silêncio não a leve. Cada alma que devora a mantém viva."),
            ("Carta de Lis", "Pai, eu já não sinto medo. Deixe-os ir. Eu espero por você do outro lado.")],
}

FINAL_HEROI = {
    "cavaleiro": "Sir Gael ajoelha diante do trono vazio e, pela primeira vez em anos, diz os nomes de todos que perdeu. Eles ouvem.",
    "mago": "Mirela fecha o grimório. O pacto se desfaz em letras de luz. Ela sorri: era o último feitiço que faltava.",
    "druida": "Thorne planta uma semente no trono quebrado. Em segundos, uma raiz verde rompe a pedra. A cripta respira.",
    "arqueiro": "Kael reencontra rostos conhecidos entre as almas livres. Ele guarda o arco e, pela primeira vez, descansa.",
    "metamorfo": "A fera de Lyra se acalma. Pela primeira vez, os dois são um só, e ninguém manda em ninguém.",
}

CREDITOS = [
    ("CRIPTA DOS ESQUECIDOS", "t"),
    ("Capítulo 1", "s"),
    ("", ""),
    ("Desafio de Jogos em Python", "h"),
    ("Colégio Estadual André Andreatta", "n"),
    ("", ""),
    ("Idealização e direção", "h"),
    ("Zurita (ZCARFACE9170)", "n"),
    ("", ""),
    ("Programação, arte em pixel art,", "h"),
    ("sons, músicas e fases", "h"),
    ("Criados por código, originais,", "n"),
    ("com ajuda do Claude (Anthropic)", "n"),
    ("", ""),
    ("Tecnologia", "h"),
    ("Python  •  Pygame  •  Pygbag  •  GitHub Pages", "n"),
    ("", ""),
    ("Personagens", "h"),
    ("Sir Gael, o Cavaleiro", "n"),
    ("Mirela, a Maga", "n"),
    ("Thorne, o Druida", "n"),
    ("Kael, o Arqueiro", "n"),
    ("Lyra, a Metamorfa", "n"),
    ("", ""),
    ("Inimigos", "h"),
    ("Esqueleto  •  Morcego  •  Fantasma  •  Cultista", "n"),
    ("Armadura Maldita  •  Rei Esquecido", "n"),
    ("", ""),
    ("Agradecimentos", "h"),
    ("Ao professor e à turma do Desafio de Jogos", "n"),
    ("À família e aos amigos que testaram o jogo", "n"),
    ("", ""),
    ("Obrigado por jogar!", "t"),
]
