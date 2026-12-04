# Guardiões da Gardunha: ponto de situação da campanha (4 dez 2026)

## Como o Tiago quer trabalhar (importante)
- Fazer exatamente o que pede, sem criar versões extra, sem mais imagens do que as pedidas, sem perguntas desnecessárias. Poupar tokens.
- Mostrar as imagens diretamente no chat (uma a uma ou folha com todas), não só em zip.
- Quando corrige ("não se lê"), ajustar só isso e manter o resto igual.
- Português europeu. Sem "Desafio" e sem "Serra da Gardunha" nas imagens. Sem "continua" e sem números de capítulo nos reels.

## Estrutura da campanha
Fase atual (4 a 15 dez): criar interesse com um gancho (hook). Só o mistério da Lenda, sem regras nem preços.
Lema: **Quem será o Guardião?**
16 dez: abertura das inscrições (aí sim entram as regras, o carrossel dos 4 passos, os 50 caminhos). Época: 1 jan a 15 dez 2027.

## Calendário de gancho
4 dez Reel 1 | 5 dez Post 1 | 6 Reel 2 | 7 Post 2 | 8 Reel 3 | 9 Post 3 | 10 Reel 4 | 11 Post 4 | 12 Reel 5 | 13 Post 5 | 14 teaser dos 50 caminhos | 16 abertura.
Hoje (4 dez): Reel 1 "A serra que nunca dorme" + carrossel de 7 slides.

## Entregas finais de hoje (aprovadas pelo conteúdo)
Reel 1: lenda-1-a-serra-que-nunca-dorme-upload.mp4 (14 MB, gerado por lenda.py).
Carrossel (1080x1350, 7 slides): linha pequena em cima (58 px, branca) + frase grande por baixo.
1. DIZ-SE NO SOPÉ DA SERRA / QUE A GARDUNHA *NUNCA DORME.*
2. DIZEM OS MAIS VELHOS / Quem sobe à noite *nunca sobe sozinho.*
3. O SINO DA CAPELA / Toca sem ninguém lá. *O sacristão jura que não é ele.*
4. NO SOPÉ DA SERRA / Os cães ladram para o cume. *Os donos fingem que não ouvem.*
5. QUEM LÁ VIVE / Já não pergunta. *Dorme com um olho aberto.*
6. A serra guarda tudo. *Falta quem a guarde.*
7. Escudo + Quem será *o Guardião?* + GUARDIÕES DA GARDUNHA + INSCRIÇÕES A 16 DE DEZEMBRO
Os slides 2 a 5 têm cenas inventadas pelo Claude no tom humorístico do Reel (Ti Zé, taberna). O Tiago não se opôs.

5 posts (1 por Reel da Lenda, mesma linha pequena + frase grande + "Quem será o Guardião?" no fundo):
1 Diz-se no sopé da serra que a Gardunha nunca dorme | 2 Os primeiros guardiões: A inveja na Beira não grita. Espera. | 3 O pacto das aldeias: Cada caminho tem um guardião. Quem o quiser ser, bate-o. | 4 Os registos perdidos: A Gardunha não pode ficar sem guarda. | 5 Quem será o Guardião: 50 caminhos. Nenhum tem dono.

## Lenda (sem guardiões históricos; os registos perderam-se; novos guardiões em 2027)
Texto dos 5 Reels em lenda.py (dicionário REELS). Cada Reel termina em "Quem será o Guardião?" + INSCRIÇÕES A 16 DE DEZEMBRO.

## Marca "Granito e musgo"
Fundo #141816 / #1B1F1D, musgo #8FB573, texto #E8EDE6, apoio #A7B2AA. Curvas de nível, grão, cantos. Letra: Barlow Condensed (no ambiente usa-se TeX Gyre Heros Condensed como substituta). Símbolo: bordões cruzados + escudo + montanha.

## Como regenerar as imagens (ficheiros neste projeto)
Copiar para uma pasta com reel.py, lenda.py. Correr: python3 post_misterio.py; python3 carrossel_reel1.py; python3 posts_lenda.py. Saem 1080x1350 PNG. As fontes têm de estar instaladas (ver reel.py).
Nota: carrossel_reel1.py escreve em ../carrossel_reel1 e posts_lenda.py em ../posts_lenda.

## Em aberto
- Falta no board do Design o "Desafio 2027" em peças antigas.
- Ativar "Aplicar período oficial" na config do site público.
- Handle do Instagram/Facebook, preço e confirmação da data 16 dez.
- Dados dos 50 caminhos e fotos para os posts V2.
- Link público da app: https://guardioes-da-gardunha.github.io/guardioesgardunha2027/

## Onde estão as imagens e o vídeo
O projeto só aceita texto, por isso as imagens e o Reel 1 estão no repositório GitHub Guardioes-da-Gardunha/guardioesgardunha2027, pasta `campanha/imagens/` (carrossel-01 a 07, 5 posts, capa do Facebook, 3 capas do Instagram, foto de perfil, Reel 1 em mp4). Qualquer chat acede com add_repo e clona.
Link: https://github.com/Guardioes-da-Gardunha/guardioesgardunha2027/tree/main/campanha/imagens
