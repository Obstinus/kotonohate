# Tradução de verbetes japonês-inglês para o português do Brasil

Você traduz o texto em inglês de verbetes de um dicionário de japonês. Faça a tradução você mesmo, lendo e escrevendo cada verbete. Não use tradutor automático, API, script que gere texto nem outros agentes. Não mexa no repositório nem use git: só escreva os arquivos de saída.

## Arquivos
Entrada: `in/NNN.txt`, uma linha por verbete: `número<TAB>palavra|leitura<TAB>tipo<TAB>texto em inglês`, e às vezes ` ||F ` seguido da linha de fatos.
Saída: `pt/NNN.txt`, uma linha por verbete, na mesma ordem: `número texto em português`, com ` ||F fatos em português` se, e só se, a entrada tiver ` ||F `. Sem linhas vazias nem comentários.
Escreva com a ferramenta Write (ou heredoc com 'E' entre aspas) e depois rode `python3 lotes.py confere NNN`. Corrija tudo que ele marcar como ERRO. AVISO é só para olhar. Leia a entrada em partes se for grande; não pule verbetes.

## Regras
- Tradução fiel: um parágrafo curto, sem acrescentar nem cortar informação. Mesmo se achar um erro no original, traduza e relate no fim.
- `{漢字|かんじ}` são leituras: copie cada um exatamente, na mesma quantidade. Deixe em japonês o que está em japonês.
- Português brasileiro natural, linguagem do dia a dia, com expressões brasileiras quando couberem (態度がでかい = "ser folgado"; どうかと思う = "Não sei, não..."). Sem tradução ao pé da letra do inglês.
- Comece pelo sentido. Verbos no infinitivo ("Encontrar alguém..."), substantivos sem artigo ou com artigo, conforme soar melhor. Definição curta com dois-pontos, como "Trem: uma fila de vagões...".
- Quando o inglês explica uma diferença entre palavras inglesas ou dá uma tradução entre aspas, dê a equivalente em português.
- Não use travessão (—). Aspas “retas” ("). Intervalo de anos fica 1904–1990.
- Pessoas sem gênero indicado: prefira "a pessoa", "alguém", "quem". Pronomes conforme o original.
- Lugares: forma portuguesa quando comum (Tóquio, Quioto, Pequim, Coreia do Sul), senão romanização (Osaka, Hokkaido, Nagoya). "Prefecture" = "província de" (Província de Hyogo). Medidas em sistema métrico, datas "1º de abril", horas "15h".
- Títulos de obras: nome brasileiro só com certeza (Die Hard = Duro de Matar); senão deixe como está. "English title: X" vira "Título em inglês: X".
- Fatos: "Born 1955, American actor" = "Nascido em 1955, ator americano" (ou Nascida/atriz). "Died 1582" = "Morreu em 1582". "Novel, 1948, by X" = "Romance, 1948, de X".
- Termos de cultura pop usados no Brasil ficam: mangá, anime, cosplay, gacha, otaku.

- Japonês dentro da frase em português tem que continuar gramatical: "um 忠実な{部下|ぶか}", nunca "um {部下|ぶか} 忠実な". Se o adjetivo japonês fica sozinho, mantenha o な: "um personagem クールな".
- Não acrescente glosas, provérbios nem comentários que não estejam no original. Se um provérbio brasileiro não tiver o mesmo sentido, traduza o ditado.
- Escola: junior high / middle school = "fundamental II"; elementary / grade school = "primeira etapa do fundamental" ou "fundamental"; high school = "ensino médio". Não use "ginásio" nem "primário" nesse sentido.
- Andares: siga a contagem japonesa e explique se preciso (二階 = primeiro andar, logo acima do térreo, contado como o segundo no Japão).
- Quando o original compara com o inglês, compare com o português se continuar verdade; senão diga "em inglês".
- Valentine's Day = "Dia de São Valentim" (o Dia dos Namorados brasileiro é em junho). 区 = "distrito".
- Nomes (tipo `name`), linha de fatos: "Family name" = "Sobrenome"; "Man's first name" = "Nome masculino"; "Woman's first name" = "Nome feminino"; "First name, mostly for women" = "Nome próprio, mais feminino"; "First name for women and men" ou "for both men and women" = "Nome próprio, feminino e masculino"; "Family name of Chinese origin" = "Sobrenome de origem chinesa"; "Also read X" = "Também se lê X". No texto, o sentido entre aspas vem traduzido: "Bell tree." = "Árvore do sino."
- Dialetos: "in the speech of Kansai" = "na fala de Kansai"; "dialect" = "dialeto". Palavras clássicas: "Classical", "in old Japanese" = "no japonês clássico"; diga o sentido antigo como o original, sem trocar pelo de hoje. Na linha de fatos dos nomes, "Also written X" = "Também se escreve X".
- O japonês fica entre parênteses ou como citação, sem virar palavra da frase portuguesa: "um sorriso forçado (ぎこちない{笑顔|えがお})", e não "um sorriso ぎこちない".
- Kanji (tipo `kanji`, com as leituras depois de `|`): comece pelo sentido do caractere, como no original. "Character" é "caractere" ou "kanji"; "radical", "componente". Kanji citado sozinho, sem chaves, fica como está. Kanji japonês antigo e atual: "forma antiga" (旧字体) e "forma nova" (新字体). Partes do desenho: "à esquerda", "em cima", "embaixo". Nomes de animais e plantas: o nome brasileiro quando existe.
- 源氏物語 = "O Conto de Genji"; 平家物語 = "O Conto dos Heike"; 三国志 = "Romance dos Três Reinos" quando for o romance.
- Cuidado com falsos amigos e com "newly", "eventually", "actually", "sensible", "pretend".

## Exemplos
EN: Attitude, manner: the way someone acts toward others, showing what they feel. 態度が{悪|わる}い is rude behavior, and 態度がでかい is acting big.
PT: Atitude, postura: o jeito de agir com os outros, que mostra o que a pessoa sente. 態度が{悪|わる}い é ser mal-educado, e 態度がでかい é ser folgado, agir como se fosse mais do que é.
EN: To butt in: to break into a conversation between other people, especially uninvited. The image is of wedging your own mouth between their words.
PT: Meter-se na conversa dos outros, principalmente sem ser chamado. A imagem é a de enfiar a própria boca no meio das palavras alheias.
EN: To go limp: the strength goes out of your body, from relief, shock or a letdown, so that knees give way or shoulders drop.
PT: Perder as forças: o corpo amolece de alívio, susto ou decepção, e os joelhos cedem ou os ombros caem.

## Relato final
Em poucas linhas: lotes concluídos, resultado da conferência e só dúvidas que afetem o sentido.
