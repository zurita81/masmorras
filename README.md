# Cripta dos Esquecidos — Desafio de Jogos em Python

RPG de ação em masmorras, visto de cima e em pixel art, feito com **Pygame** para o
Desafio de Jogos do Colégio Estadual André Andreatta (categoria RPG).

Inspiração: salas que trancam até derrotar todos os inimigos (estilo Soul Knight),
visual gótico e sombrio (estilo Blasphemous) e um chefe no fim do mundo.

## Fases

| Fase | Nome | Conteúdo |
|------|------|----------|
| 1-1 | Portão da Cripta | Esqueletos e morcegos |
| 1-2 | Catacumbas | Fantasmas (atravessam paredes) e cultistas (atiram orbes) |
| 1-3 | Salão das Armaduras | Armaduras Malditas, resistentes e fortes |
| 1-4 | Trono do Rei Esquecido | Chefe em 3 fases: pancada, orbes, invocação e investida |

As salas **trancam** quando você entra e só abrem depois de derrotar todos os inimigos.

## História

Há mil anos o Rei Aldric selou um pacto com as trevas e o reino de Valdoria foi esquecido.
Cinco heróis descem à cripta para quebrar a maldição. Os textos ficam em `src/historia.py`
(introdução, epílogo, frases de cada fase e créditos).

## Progressão

* **Moedas** (na partida): caem dos inimigos e gastam-se com o **Mercador** (melhorias, poções).
* **Gemas** (permanentes, salvas): vêm de chefe, baús, ondas e fases. Gastam-se na **Loja de Gemas**
  do menu: skins de cada herói, armas alternativas e melhorias que valem para todas as partidas.
* **Baús** aparecem após salas difíceis: dão armas do seu herói, tesouro ou cura.
* Salas têm 2 ondas, há combo de pontos e um minimapa que revela o mapa conforme você explora.

## Personagens

| Herói | Ataque | Poder especial |
|-------|--------|----------------|
| Cavaleiro | Espada em arco | Escudo Sagrado (reflete projéteis) |
| Mago | Raio arcano | Nova Arcana (explosão em todas as direções) |
| Druida | Espinho teleguiado | Bênção da Mata (cura e prende inimigos) |
| Arqueiro | Flecha veloz | Chuva de Flechas |
| Metamorfo | Garras | Forma de Lobo (mais rápido, mordida forte) |

## Como rodar

```bash
pip install -r requirements.txt
python main.py
```

### Jogar no navegador / celular (sem instalar nada)

A cada atualização na branch `main`, o GitHub compila o jogo para web e publica em
**https://zurita81.github.io/masmorras/** (em *Settings > Pages > Source* escolha
**GitHub Actions**). No celular, **vire o aparelho para a horizontal**: aparecem
o joystick (esquerda), o botão vermelho de ataque e o azul de poder.

## Controles

| Ação | Teclado | Celular |
|------|---------|---------|
| Mover | WASD / setas | joystick à esquerda |
| Atacar (mira sozinho; no PC mira no mouse se não houver inimigo perto) | J, Espaço, Z ou clique esquerdo | botão vermelho |
| Poder especial | E, K, X, R ou clique direito | botão azul |
| Esquiva (dash, invulnerável por um instante) | Shift, Ctrl, C ou L | botão verde |
| Pausa | Esc ou P | botão no canto |
| Som / Tela cheia | M / F11 | Opções |

## Estrutura

```
main.py     ponto de entrada do jogo
src/        código do jogo
.github/    publicação automática da versão web
assets/     sprites, sons e fases (assets/niveis/*.txt são os mapas em texto)
tools/      gerador de sprites e testes automáticos
```

Os textos ficam em `src/idiomas.py`; para adicionar um idioma basta copiar o bloco `pt`.

Mapas (gerados por `python tools/gerar_mapas.py`): `#` parede, `t` tocha, `o` pilar, `D` porta,
`P` início, `X` portal e letras para inimigos (`s b g c a R`).

## Sprites, sons e testes

```bash
python tools/gerar_sprites_topo.py   # redesenha os 6 personagens em assets/sprites
python tools/gerar_sons.py           # recria os efeitos sonoros em assets/sons (precisa de ffmpeg)
python tools/gerar_musica.py         # recompõe as músicas em assets/musica
python tools/gerar_inimigos.py       # redesenha os inimigos e o chefe
python tools/teste_jogo.py           # um robô joga as 4 fases
python tools/teste_toque.py          # simula os dedos no celular
```

Os efeitos sonoros (passo, espada, flecha, magia, uivo, moeda, porta da sala, chefe etc.)
são sintetizados por código, no estilo retrô de 8 bits, então não têm direitos autorais.

## Roteiro

1. ✅ Base, personagens, sons, versão web
2. ✅ Inimigos, chefe, combate, salas que trancam, fases 1-1 a 1-4
3. ✅ Menu, escolha de herói, opções, créditos, game over e vitória
4. ✅ Controles de toque para celular
5. Próximos: música, mais inimigos e fases (mundo 2), mais idiomas, ranking

## Músicas

As músicas (`assets/musica/menu.ogg`, `masmorra.ogg`, `chefe.ogg`) são compostas por código.
Para usar uma música sua, troque o arquivo pelo seu, com o **mesmo nome** (`.ogg` ou `.mp3`),
e use só músicas livres de direitos autorais.

Fonte: VT323 (SIL Open Font License) em assets/fontes.

## Salas especiais
- **Sala do Mercador**: sala tranquila (sem inimigos) com loja e corações.
- **Sala do Tesouro**: vários baús; alguns são **Mímicos** (baús traiçoeiros que mordem). Baús depois das lutas também podem ser Mímicos.
- Sons gerados por `tools/gerar_sons.py` (síntese suave com reverb; precisa de numpy, scipy e ffmpeg).

## Bênçãos (estilo Hades)
Depois de limpar uma sala pode surgir um **Altar de Bênçãos**: escolha 1 de 3 (dano, velocidade, crítico, fogo/veneno/sangramento/gelo nos ataques, explosão ao matar, ataque duplo...). As bênçãos somam e combinam durante a partida.

## História e ambientação
- **Pergaminhos** (diário do Chanceler Maren, avisos e a carta de Lis) revelam o verdadeiro motivo do rei. Dois por fase.
- **Ossian**, o mercador, tem falas próprias; o **Rei Esquecido** conversa com cada herói antes da luta; cada herói tem textos e final próprios.
- Salas com tapetes, estandartes, correntes, grades, teias, ossos, sangue, poças, entulho e o círculo de runas do chefe (tudo desenhado por código).

## Mini-chefes, salas secretas e Novo Jogo+
- **Mini-chefes**: o Capitão Ossário (1-2) e o General Ferrugem (1-3) usam os ataques do Rei com menos vida e dão 2 armas, gemas e coração ao cair.
- **Salas secretas**: cada fase tem uma parede rachada (letra `W` no mapa). Ataque perto dela para quebrar e achar baús e um coração. O gerador (`tools/gerar_mapas.py`, chave `segredo`) cava a sala sozinho.
- **Novo Jogo+**: depois de vencer, o botão "Novo Jogo+ N" recomeça mantendo bênçãos e arma, com inimigos mais fortes a cada ciclo.

## Armas: elementos e balanceamento
- Armas com efeito têm visual próprio: fogo (laranja, rastro que sobe), gelo (azul, brilhos), veneno (verde, pinga), sangue (vermelho, gotas), trovão (amarelo, estalos) — projéteis, golpes e impactos.
- Raridade = poder: comum ≈ 1,0 · rara ≈ 1,2 · épica ≈ 1,4 · lendária ≈ 1,9 (índice de dano/s com bônus de efeitos).
- Metamorfo: garras agora riscam três cortes cruzados; o lobo deixa rastro de sombra.

## História (Capítulo 1)
- Intro nova, o **Silêncio** sussurra ao começar cada fase, os mini-chefes (Capitão Ossário e General Ferrugem) têm suas falas e o mercador Ossian esconde um segredo (o nome dele).
- **Final Verdadeiro**: cada fase tem uma *página secreta* dentro da sala atrás da parede rachada. Com 3 das 4 páginas, o epílogo revela a verdade sobre Lis e o Chanceler e abre o gancho do Capítulo 2.

## Capítulo 2 — A Cidade Afogada (fases 2-1 a 2-4)
Depois do Rei Esquecido o jogo segue direto para Lethar, mantendo bênçãos e arma.
- **Fases:** Cais Afogado, Canais Congelados, Catedral Submersa e Coração do Abismo (paleta azul gelada, tochas de chama azul, escuridão azulada).
- **Inimigos novos:** Afogado (enfurece com pouca vida), Medusa Fantasma (atravessa paredes e atira em leque), Cultista Gélido (rajada dupla), Sentinela de Gelo (pesada).
- **Mini-chefes:** Marinheiro Sem Nome (2-2) e Dama das Marés (2-3). **Chefe:** O Silêncio (2-4), com diálogo próprio para cada herói.
- **História:** novo mercador (Brina), pergaminhos, páginas secretas e dois finais (com 6 das 8 páginas secretas vem o final verdadeiro, em que você diz o nome do Silêncio).
- Para recriar os mapas: `python tools/gerar_mapas.py`.
