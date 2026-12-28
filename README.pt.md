# <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup1-4.png" width="50" height="50"/> SAH Unpacker Tool + <img src="https://github.com/Lahrenheit/sah-unpacker/blob/main/IconGroup2-4.png" width="50" height="50"/> Shaiya Updater

![Stars](https://img.shields.io/github/stars/Lahrenheit/sah-unpacker?style=flat&label=Stars&color=ff69b4) ![Forks](https://img.shields.io/github/forks/Lahrenheit/sah-unpacker?style=flat&label=Forks&color=orange) ![Watchers](https://img.shields.io/github/watchers/Lahrenheit/sah-unpacker?style=flat&label=Watchers&color=blue)
![Tamaño del repo](https://img.shields.io/github/repo-size/Lahrenheit/sah-unpacker?style=flat) ![Última versión](https://img.shields.io/github/v/release/Lahrenheit/sah-unpacker?style=flat&color=success)
![Descargas totales](https://img.shields.io/github/downloads/Lahrenheit/sah-unpacker/total?style=flat&color=blue) 
[![License](https://img.shields.io/github/license/Lahrenheit/sah-unpacker?color=6b34db)](LICENSE)
[![Donate](https://tinyurl.com/2fjj49ru)](http://tinyurl.com/lahrenheit)


[Español](README.md) · [English](README.en.md) · **Português**

Versão atual: **v1.0.77** · Lahrenheit · https://github.com/Lahrenheit/sah-unpacker

Ferramenta tudo em um para servidores privados de **Shaiya**: editor de `data.sah` + `data.saf` (cliente clássico,
`.saf` com mais de 4 GB), editor de SData, visualizador 3D, editores de mapas (`.wld` e `.svmap`), banco de dados
`PS_GameDefs`, criador de patches e um **updater** próprio para os jogadores. Em espanhol, português e inglês.

**O que traz**
- Abrir, extrair, adicionar, substituir, excluir, empacotar e compactar `data.sah`/`data.saf` (também clientes CN com o índice criptografado), e converter o `data.spk` do cliente Fawkes para `data.sah`/`data.saf`.
- Editor de SData (Item, Skill, Monster, NpcQuest, Cash, SetItem...) com abas por categoria, janelas de edição, CSV,
  JSON, SQL, conversão de episódio e comparação cliente / servidor.
- Visualizador 3D por software: monstros, armas, armaduras, personagens completos, animações, efeitos, efeitos de skills,
  masmorras, capas e objetos do mapa.
- Editor de mapas `.wld` do cliente e `.svmap` do servidor (desenhar áreas, vista 3D da zona).
- Banco de dados: navegar, editar células, executar SQL e importar o `PS_GameDefs` para os SData do cliente.
- Patches `psNNNN.patch` (criar, aplicar, reverter eventos, reparar os de outras ferramentas) e **Shaiya Updater**
  (atualiza o jogo, os arquivos soltos e a si mesmo).

As versões sobem de uma em uma (v1.0.1, v1.0.2...). O número fica em `sahtool\__init__.py` (`APP_VER`).

## Usar
- **Sem compilar:** clique duas vezes em `run_sah_tool.bat` (ou `python run_sah_tool.py`). Precisa de Python 3.10+ com tkinter.
- **Criar os .exe:** clique duas vezes em `build_exe.bat` → `dist\SAH_Unpacker_Tool.exe` e `dist\ShaiyaUpdater.exe` (não
  precisam de Python). Procura Python 3.13 → 3.10 (`py -3.13`... depois `python3` / `python`), instala o PyInstaller e compila.
  Os dois `.exe` têm os mesmos **detalhes** (botão direito > Propriedades > Detalhes): versão, "Lahrenheit"
  e o link do repositório; vêm de `sahtool\__init__.py` (`python -m sahtool.version_info`).
  **Ícones:** já vêm incluídos: `icon\sah_tool.ico` (SAH Tool) e `updater_skin\icon.ico` (updater). Para trocá-los,
  substitua esses arquivos; para gerá-los de novo: `python tools\make_icons.py` (precisa do Pillow).

## Botões
| Botão | O que faz |
|---|---|
| Ler | abre um `data.sah` (o `.saf` tem que estar ao lado, com o mesmo nome); também um `.patch` ou um `data.spk` (Fawkes) |
| Desempacotar | extrai tudo para uma pasta (igual à raiz do data.sah: `Item\`, `Character\`...) |
| Extrair Arquivo(s)/Pasta(s) | extrai a seleção (vários com Ctrl/Shift) |
| Adicionar | adiciona arquivos ou uma pasta dentro da pasta selecionada |
| Substituir | substitui o arquivo selecionado (qualquer tamanho) |
| Excluir | tira do índice |
| Empacotar | cria um `.sah`/`.saf` novo a partir de uma pasta (o conteúdo vira a raiz) |
| Compactar | remove o espaço sobrando (restos de mudanças e excluídos): no mesmo lugar ou em outro arquivo |
| Restaurar | volta ao estado anterior à primeira mudança |
| Criar patch | monta `psNNNN.patch` para o updater (veja abaixo) |
| Aplicar patch | faz no seu cliente o mesmo que o updater, para testar um patch |
| Editar SData | abre o `.SData` escolhido no editor de tabelas (também com duplo clique). O duplo clique funciona igual na lista e na árvore da esquerda: `.SData` e tabelas → editor, `.ITM` / `.MON` / `.MLT`... → Ver 3D, `.wld` → editor de mapa, som → tocar |
| Reparar formato | deixa o `.sah` no formato padrão (veja abaixo) |

**Como se edita:** Adicionar/Substituir gravam o arquivo novo no **final do .saf** e o `.sah` aponta para ele (como os
patches oficiais). Antes da primeira mudança são salvos `data.sah.bak` e `data.sah.safsize` (tamanho original do `.saf`):
Restaurar copia o `.bak` e corta o `.saf`, sem duplicar os GB. Enquanto o backup existir, a barra de título diz PATCHEADO.

**Visualizador:** `.dds` (DXT1/3/5 e sem compressão), `.tga`, `.bmp`, `.png`, `.gif`, `.jpg` (com Pillow), textos (`.ini`,
`.txt`, `.csv`...) e a forma de onda dos `.wav`.

**Reprodutor** (abaixo do visualizador): escolha um `.wav` (ou duplo clique para tocar). Play/pausa, stop, barra de posição
(arraste para pular), volume, *Repetir* e *Tocar ao escolher*. Usa o áudio do Windows (MCI), sem instalar nada: toca PCM,
ADPCM e MP3 dentro de WAV.

## Ferramentas ▾
Botão **Ferramentas ▾** (ao lado de *Efeitos de skills*):

As ferramentas ficam agrupadas por tarefa: **Itens e modelos**, **Monstros e NPCs**, **Mapas**, **Missões e textos**,
**Revisar e procurar**, **Patches, eventos e updater**, **Jogadores e base de dados** e **Servidor**. No topo,
**Usadas recentemente** tem as últimas 8 que você abriu. **Procurar função** (`Ctrl+Shift+P`, de qualquer janela): digite parte do nome («drops»,
«monitor», «ranking»...) e Enter abre a função. **Procurar atualizações** verifica se há uma versão nova nas releases
do GitHub (também verifica sozinho uma vez por dia ao abrir o programa e só avisa se houver).

**Painel inicial** (Servidor ▸, e ao abrir o programa se faltar o cliente ou a pasta do servidor): mostra se está
pronto o que as funções usam (data.sah, pasta do servidor, banco conectado, pasta de patches, diagnóstico do banco,
cópia diária, avisos no Discord) com um botão para arrumar cada coisa.

**Manual do usuário:** em `manual\` (ao lado do `.exe`) estão `Manual_ES.pdf`, `Manual_PT.pdf` e `Manual_EN.pdf`, com capturas do programa; abre no idioma do programa em **Ferramentas ▾ → Manual do usuário (PDF)**, em **Procurar função** ou com o botão da ajuda (F1). O `build_exe.bat` o copia para `dist\manual\`.

**Ajuda (F1):** em qualquer janela, F1 abre este README na parte dessa janela (no idioma do programa), com a lista
de seções e uma busca. **Autoteste do programa** (Ferramentas, ou `SAH_Unpacker_Tool.exe selftest data.sah`): verifica
Python / Tk / ODBC, se dá para gravar a configuração, se o data.sah e o .saf são lidos, se cada SData e tabela de
modelos é remontada idêntica, e abre e fecha as janelas principais sem salvar nada (também as de NPC, missão, monstro,
skill com as descrições, modelos de ícones e nomes de mapas, e testa a melhor seleção de lapisias); com o banco
conectado acrescenta o diagnóstico e abre as tabelas de início do servidor. O relatório fica em `selftest_DATA.txt` ao lado do `.exe` para enviar se algo falhar. **Exportar /
importar configuração:** toda a pasta `config` num `.zip` (sem a chave para assinar patches); ao importar, a anterior
fica em `config_anterior_DATA.zip`. Os SData do cliente são lidos uma só vez enquanto o data.sah não muda (economia,
buscar em tudo, a web, a revisão... abrem muito mais rápido).

**Configuração portátil:** preferências, modelos, comentários, eventos programados, a conexão salva (sem senha) e o
resto ficam na pasta `config` ao lado do `.exe`, então dá para copiar a pasta do programa para outro PC com tudo. Na
primeira vez são trazidas as que havia na pasta do usuário. A chave para assinar patches continua na pasta do usuário
(é secreta: assim não é copiada sem querer com o programa).

| Ferramenta | O que faz |
|---|---|
| Texturas: exportar para PNG | as texturas escolhidas (ou todas as de uma pasta) para `.png`, com a mesma estrutura de pastas |
| Texturas: substituir por uma imagem | escolha um `.png` / `.tga` / `.bmp` (ou um `.dds`) e ele substitui a textura escolhida. É comprimida igual à original: mesmo formato (DXT1 / DXT3 / DXT5 / sem compressão) e com mipmaps se tinha. Avisa se o tamanho muda ou se a imagem tem semitransparência e a original é DXT1 |
| Texturas: importar pasta de PNG | a pasta exportada, já editada: substitui cada textura que tiver um PNG com o mesmo nome e pasta |
| Modelos: exportar malha para OBJ / importar OBJ | um `.3DO` (armas, itens) ou `.3DC` (personagens, armaduras, monstros) para `.obj` do jeito que está no arquivo (e a textura do `.3DO` em `.png`), para editar no Blender e colocar de volta. Ao importar a malha é substituída: o `.3DO` mantém sua textura (e se o `.mtl` traz uma imagem, oferece trocá-la também); o `.3DC` mantém o esqueleto e cada vértice novo pega os ossos e pesos do vértice mais próximo do original, assim segue a animação. Funciona bem se você não mudar de lugar nem de pose; avisa quantos vértices ficam longe do original. Não faz modelos com esqueleto novo nem `.SMOD` |
| Quem usa este arquivo? | quais modelos, mapas e efeitos (MON, ITM, MLT, MLX, ALT, SMOD, VANI, WLD, EFT, Seff, DG...) nomeiam o arquivo escolhido. Serve antes de apagar ou mudar algo |
| Verificar cliente | referências quebradas (um modelo nomeia uma textura ou malha que não está), sons que faltam, itens e monstros cujo modelo não existe na tabela, ícones fora da folha ou folhas de ícones que faltam, e arquivos com dados fora do `.saf`. Na lista: **Corrigir referência...** (para o que falta: copia um arquivo de nome parecido com esse nome, ou coloca um neutro: textura cinza ou som em silêncio, na pasta onde estão os outros arquivos desse modelo) e **Escolher modelo...** (para um item com modelo fora da tabela: lista os modelos do `.ITM`, vê em 3D e salva o escolhido no `Item.SData`). As entradas de listas MLX/MLT sem arquivo aparecem à parte, no fim: são normais num cliente reduzido |
| Procurar nos SData | um número (ID, tipo, modelo...) ou um texto em Item, Monster, Skill, NpcSkill, Cash, SetItem, NpcQuest... Com **Buscar também nos SData do servidor** (se escolheu a pasta `PSM_Client`) entram os `.SData` de `Bin\Data` (aparecem como `[servidor] NpcQuest.SData`; abrem sem cifrar e são salvos na pasta deles, nunca se misturam com os do cliente). Duplo clique abre esse SData na linha encontrada |
| Comparar com outro data.sah | o que foi adicionado, alterado ou falta entre dois clientes (por tamanho ou também por conteúdo) e monta um patch que leva o seu até o outro (tudo ou só o escolhido). Duplo clique num `.SData` alterado: quais linhas e campos são diferentes (A e B). **Trazer os escolhidos para o meu**: copia os arquivos adicionados ou alterados escolhidos do outro cliente para o data.sah aberto (fica `data.sah.bak`). Se um `.SData` do outro usa IDs que você já tem com outra coisa, ou trazê-lo inteiro faria perder linhas que só você tem, avisa quais e oferece **Trazer só as linhas novas** (são adicionadas ao seu arquivo sem mexer nas suas; também preenche lugares vazios «???») |
| Histórico de patches | tudo o que cada `psNNNN.patch` publicado traz (arquivos do data.sah, soltos, delete.lst, updater novo) com a data. Procurando um nome dá para ver quais patches mexeram nesse arquivo |
| Pasta de mods → patch | uma pasta com `data\` (como o data.sah), `loose\` (soltos) e opcional `delete.lst` e `notas.txt`. Cada vez que você publica, o patch leva só o novo ou alterado desde a vez anterior (guarda o SHA-256 de cada arquivo em `.sahtool_mods.json`) e as notas |
| Eventos | cada evento (Natal, Halloween...) em `<servidor>\eventos\<nome>\` com seus arquivos (`data\`, `loose\`), novidades e SQL de início e fim. **Começar** guarda os originais do data.sah aberto e publica o patch do evento; **Terminar** publica o que deixa tudo como antes (e apaga o que o evento adicionou). As datas são lembretes: ao abrir o SAH Tool avisa se é preciso começar ou terminar um |
| Jogadores conectados | abre a janela Banco de dados e, ao conectar, o monitor de jogadores |
| Traduzir: exportar / importar textos | todos os textos dos SData (nomes, descrições, mensagens de missões...) para um CSV com uma linha por texto diferente; você completa a coluna `traduccion` e ao importar eles mudam em todos os SData onde aparecem. Avisa se um texto não cabe na codificação do cliente (cp1252: acentos sim). Também inclui os `.SData` do servidor (`PSM_Client\Bin\Data`: `NpcQuest`, `SetItem`... sem cifrar): um só CSV traduz os dois lados; os do servidor levam ` (servidor)` na coluna do arquivo e ao importar são salvos na pasta deles (fica um `.bak` na primeira vez). A coluna `aviso` marca os textos que parecem sem traduzir (coreano, outro alfabeto ou possível inglês). **Exportar só os textos sem traduzir** monta a planilha só com esses (pergunta para qual idioma traduz: se o cliente fica em inglês, só procura coreano), e **Ver onde ficaram textos sem traduzir** lista com arquivo, aba, linha e campo (duplo clique abre a linha) |
| Assinatura de patches | cria sua chave (Ed25519), mostra a `PublicKey=` para o `ShaiyaUpdater.ini` e assina tudo o que já foi publicado |
| Preparar reparo do cliente | monta `repair\` no servidor a partir de um cliente sadio, para o **Reparar cliente** do updater |
| Servidor: economia, experiência, eventos, web ▸ | **Diagnóstico do banco:** quais tabelas e colunas usadas pelo programa existem no seu SQL Server e quais funções funcionam completas, em parte ou não (com o motivo); também a versão do SQL Server e se o usuário pode fazer cópias. Não lê dados de ninguém; **Copiar** copia o relatório. **Avisos no Discord:** com a URL do webhook de um canal, publica lá quando o monitor vê que o servidor cai ou volta, quando um patch é publicado (com as notas) e quando eventos começam e terminam; com botão para enviar uma mensagem de teste. **Abrir o jogo:** abre `game.exe` (com `start game`, dá para mudar) da pasta do cliente sem passar pelo updater; pelo «Testar o patch», também a cópia com o patch. **Itens que não se conseguem:** como se consegue cada item (NPC, recompensa de missão, dado por um NPC ao começar uma missão, loja e, com o banco, quais monstros dropam e com que chance); lista os que não se conseguem de nenhuma forma e os valiosos (dos mais caros, de um set ou nível 60+) que se conseguem fácil demais; duplo clique abre o item. **Monitor do servidor:** se ps_login e ps_game aceitam conexões (portas 30800 / 30810, dá para mudar), se o banco responde e quantos jogadores estão conectados, a cada N segundos, com gráfico e aviso (som, a janela vem para frente) quando algo cai ou volta. **Backup / restaurar personagem:** salva um personagem (Chars, CharItems, skills, barra de atalhos, missões e, se quiser, o banco da conta) em `historial\personajes` e devolve como estava (sem mudar nome nem conta; itens cujo ItemUID já está em outro lugar não são repetidos; com a cópia automática para desfazer; o personagem precisa estar desconectado). A **página web** pode levar também um **Ranking**: os 50 melhores por nível, por mortes PvP e as guildas (sem contas de GM). **Procurar exploits de economia:** itens que um NPC vende mais barato do que compra (lucro sem limite), itens grátis num NPC, pacotes grátis na loja, missões cujos itens pedidos custam num NPC menos do que vale a recompensa, e recompensas de ouro ou experiência muito acima das missões do mesmo nível. Com o banco, também: os preços do servidor (`PS_GameDefs.Items`) e drops de itens valiosos (dos mais caros, de nível muito maior que o monstro ou de um set) com muita chance. **Tabelas de início do servidor (HP/SP/MP, experiência, itens iniciais):** as tabelas do `PS_GameDefs` que o ps_game lê ao iniciar, em abas: `StatusDefs` (HP, SP e MP base de cada classe por nível, com **Fórmula por nível** = início + passo × (nível − 1) para várias classes e uma faixa de níveis, e **Multiplicar**), `ExpDefs` (experiência de cada nível por modo; diz se os valores são acumulados ou por nível, mostra a outra forma ao lado e marca em vermelho os níveis que diminuem) e `BaseItemsDefs` (com quais itens começa cada raça e classe: adicionar por ItemID, tirar, mudar Count / Slot / Quality e **Copiar para outras raças / classes**). Duplo clique muda uma célula; salva com o SQL à vista, numa transação e com cópia para desfazer (ideia do GX Studio, adaptada ao SQL Server). **Curva de experiência por mapa:** com `ExpDefs` e a experiência de cada monstro (`Mobs`), quantas mortes são precisas para subir cada nível no mapa com monstros de nível parecido onde se sobe mais rápido (gráfico e tabela); em vermelho os níveis sem onde subir. **Evento de drops / experiência / ouro:** multiplica `MobItems.DropRate` (com o teto de cada casa), `Mobs.Exp` e `Money1/2`, para todos ou uma faixa de níveis; **Terminar** deixa exatamente os valores de antes (também dá para salvar o SQL de início e fim para a ferramenta Eventos; o servidor lê estas tabelas ao iniciar). **Página web do servidor:** uma pasta com `index.html`, `data.js` e ícones para subir no seu site: itens com ícone, stats, classes, descrição, quem vende, sets e missões; monstros com nível, vida, onde aparecem (com a pasta do servidor) e o que dropam (com o banco); sets e missões, com busca. Não precisa de servidor nem banco: é HTML estático. **Calendário de eventos:** o mês com os eventos com patch (Eventos) e os de drops / experiência / ouro; dá para programar eventos de drops / exp / ouro com data e hora de início e fim, e marcar eventos com patch como automáticos: com o programa aberto começam e terminam sozinhos (os do banco com a sessão conectada, o patch de início com o data.sah aberto; se o programa estava fechado, faz ao abrir). **Resumo semanal do servidor:** contas e personagens (novos e ativos da semana), conectados, personagens por nível, classe e raça, ouro em circulação (personagens e bancos), os itens mais comuns e quem subiu muito rápido (desde o resumo anterior e personagens novos com muitos níveis por dia); cada resumo fica em `historial\resumen` para comparar com o próximo. **Cópia completa do banco:** `BACKUP DATABASE` dos bancos escolhidos para uma pasta da máquina do SQL Server mantendo as últimas N, agora ou todos os dias numa hora (com o programa aberto e conectado), ou **Criar tarefa do Windows** (um `.bat` com `sqlcmd -E` e o comando `schtasks` para rodar sozinho na máquina do SQL Server, sem salvar senhas). **Testar um patch (.patch):** como «Testar sem publicar» (ver Patches) para um patch já feito |
| Ficha do item | digite um nome ou número e veja tudo junto: a linha do cliente com o ícone e **Ver 3D**, a linha de `PS_GameDefs.Items` e em que campos não coincide, quantos há em inventários e bancos, que monstros o dropam e com que chance por morte, que NPC o vende, em que quests aparece (inicia, pede, precisa coletar, recompensa), em que pacotes da loja (`Cash.SData` e `ProductList`) e em que sets. O banco é opcional (**Conectar banco de dados...**). Em **Drops de monstros**, clique duplo num item abre a ficha |
| Comparar cliente com servidor | `Item.SData` com `PS_GameDefs.Items`, `Monster.SData` com `Mobs` e `Cash.SData` com `ProductList`, nos campos que significam o mesmo (os de **Gerar SQL**): o que não coincide e o que está só de um lado. Escolha linhas (ou nenhuma = todas) e: **Servidor → cliente** muda o SData e salva no data.sah; **Cliente → servidor...** mostra os `UPDATE` e os executa numa transação; **Salvar .sql** grava num arquivo. Os nomes só se marcar *Comparar nomes* (o cliente pode estar traduzido) |
| Arquivos sem uso | modelos, texturas e animações de `Entity`, `Monster`, `Npc`, `Character`, `Item`, `Effect`... que nenhum arquivo nomeia, com o tamanho, para diminuir o cliente (depois: compactar). São candidatos: o jogo abre alguns por código (shaders, asas e telas de login não são listados). **Remover selecionados** os tira do data.sah (Restaurar os devolve) |
| Revisar portais e teletransportadores | portais dos `world\N.wld` e destinos dos teletransportadores do `NpcQuest` que levam a um mapa que não está no cliente ou a coordenadas fora do mapa (mapas de evento com destino 200 não são revisados) |
| Ver registro de erros | abre `sah_tool.log`, que fica na mesma pasta do `.exe`: cada erro (SQL, salvar, threads) com o detalhe. Se o programa fechar de repente fica também `sah_tool_crash.log`. Envie esses dois arquivos se algo falhar. O Shaiya Updater deixa o dele (`shaiya_updater.log`) ao lado do seu `.exe`, e o registro do painel de GM é `sah_tool_gm.log`. Se essa pasta não deixar escrever, vão para a pasta do usuário |
| Revisão geral antes de publicar | tudo junto, com um botão: referências quebradas do cliente (até 200 por tipo), portais e teleportadores, missões, cliente contra os SData do servidor (se escolheu a pasta `PSM_Client`), cliente contra o banco (se há uma sessão aberta) e textos que não cabem na codificação. Duplo clique vai ao arquivo |
| Provador 3D | escolha o personagem (raça, sexo e classe) e coloque capacete, peitoral, calça, luvas e botas dos `.ITM` / `.MLT`, um por um ou o set inteiro; aparece no visor 3D com as animações. Também pelo editor de Item.SData (menu Mais) com os itens escolhidos |
| Revisar quests | quests do `NpcQuest.SData` que pedem ou dão itens, monstros, NPC ou quests que não existem (contra `Item.SData` e `Monster.SData`). Se escolheu a pasta `PSM_Client` em **Servidor (PSM_Client)...**, revisa também o do servidor |

As listas de resultados podem ser filtradas, ordenadas por coluna e exportadas para CSV. No **visualizador 3D** há
também **Exportar OBJ**: a pose que aparece, com seu `.mtl` e as texturas em `.png`, para abrir no Blender.

## Visualizador 3D (Ver 3D)
Escolha um modelo na lista e clique em **Ver 3D** (ou duplo clique). Como o Asset Viewer e o MON viewer do GX Studio:

| Arquivo | O que mostra |
|---|---|
| `.MON` (`Monster\monster.MON`, `Npc\npc.MON`, `Vehicle\Vehicle_*_01.MON`) | lista de modelos (nome, partes, texturas, altura, efeitos de ossos) e o escolhido em 3D, com suas animações (Walk, Run, Attack, Die, Breath...) e os efeitos de `Effect\Monster.EFT` presos aos ossos |
| `.ITM` (`Item\NN.ITM`) | armas: cada linha = campo **Model** dos itens desse tipo |
| `.MLT` (`Character\<Raça>\<arquétipo>_<parte>.MLT`) | peças dos sets (elmo, peitoral, calça, luvas, botas, cabelo, rosto) |
| `.3DC` / `.3DO` | uma malha solta, com cada textura com que os MON/MLT/ITM da pasta a usam (EP5 e EP6) |
| `.SMOD` / `.VANI` | objetos do mapa (árvores, casas, pedras; os VANI animados) |
| `.3DE` / `.EFT` | malhas de efeitos animadas e efeitos de partículas (sequências e emissores) |
| `.MLX` (`Character\<Raça>\humf.MLX`...) | **personagem completo**: cada conjunto de roupa (torso, pernas, botas, mãos) com rosto e cabelo do primeiro registro de `<prefixo>_face/_hair.MLT`, e as animações de `<prefixo>_action.alt` |
| `.ALT` (`humf_action.alt`...) | as ações do personagem: cada linha toca seu `.ANI` no personagem base dessa raça |
| `.ANI` | a animação nos modelos dos `.MON` da pasta que a usam (ou no personagem, se for de `Character`). Também lê `ANI_V2` (EP6) |
| `.DG` | masmorras completas (octree), e cada textura separada |
| `.WTR` | água: cada quadro da animação num plano, com tamanho, cor e intervalo |
| `.MANI` | rotação de um objeto do mapa (eixo e velocidade), com seu `.SMOD`/`.VANI` se tiver o mesmo nome |
| `.PC` | capas: cada capa do arquivo com seu tecido (`3DC`), ombreira (`3DC\Static`) e textura do `cloak\ClothTexture\CLOTH_TEXTHRE_XX.CTL` (em repouso, sem a simulação de tecido) |

**Arrastar** = girar, **roda** = zoom, **duplo clique** = vista inicial. **Girar sozinho**, **Pausa/Animar**, **Salvar PNG**.
Também pelo **editor de SData**: em `Item.SData` o botão **Ver 3D** abre a arma/peça/montaria do item escolhido (nas
armaduras deixa escolher raça e sexo), em `Monster.SData` o modelo do monstro (`ModelId`) e em `NpcQuest.SData` o do NPC
(`Model`). É render por software (numpy): não precisa de placa de vídeo nem drivers. Sem as texturas no data.sah o modelo
fica cinza (as texturas `.jpg` da água também: não há decodificador JPG). Os `.EF2` / `.EF3` soltos abrem como `.EFT`.

**Efeitos de skills** (botão *Efeitos de skills...*, ou *Efeitos 3D* no editor de `Skill.SData` com a linha escolhida),
como a aba *Skill Effects* do effect-renderer (github.com/cupsocino/effect-renderer): filtrar por classe, procurar a
skill, escolher o nível e ver em 3D: uma linha por momento (início do cast, cast, lançamento / projétil, secundário,
área, impacto) com seu `.EFT` e a sequência desse nível. Os nomes vêm do `Skill.SData` do cliente. Qual efeito cada skill
usa está dentro do `game.exe`, por isso é lido do catálogo do effect-renderer (`skill_effect_catalogue.json`, de
cupsocino), que **vem incluído** (`sahtool\model3d\data\`, e dentro do .exe). Com **Escolher catálogo...** dá para usar
outro (por exemplo, um mais novo) e fica lembrado.

**Arquivos soltos (como o SMOD Viewer):** sem data.sah aberto (ou sem nada escolhido), **Ver 3D** pede um arquivo do disco
(`.smod`, `.mon`, `.3dc`, `.wld`...). Procura as texturas subindo até a pasta que tem `Entity`, `Monster`, `Item`...
(um `data\` descompactado). Também dá para abrir direto: `SAH_Unpacker_Tool.exe arquivo.smod`.

Não associa nenhuma extensão no Windows: os arquivos abrem pelo SAH Tool ou arrastando-os sobre `SAH_Unpacker_Tool.exe`.

## Tabelas de modelos e outros arquivos do cliente (editor de tabelas)
Com **Editar SData** (ou duplo clique nos que não têm 3D) abrem no mesmo editor dos SData: procurar, editar células,
duplicar/apagar linhas, CSV, salvar no data.sah ou como arquivo. Sem mudanças ficam idênticos byte a byte (testado com
todos os exemplos do Parsec).

| Arquivo | Abas |
|---|---|
| `.MON` (MO2/MO4) | **Records** (nome, 9 animações, 4 sons, 4-5 efeitos, altura) · **Objects** (malha + textura de cada parte, com o registro ao qual pertence) |
| `.ITM` / `.IT2` | **Records** (malha, textura, mistura, formato estendido: cor, rotação, escala; mostra o nome da malha e da textura) · **Meshes** · **Textures** |
| `.MLT` | **Records** · **Meshes** · **Textures** |
| `.MLX` (MLX1 / MLX2 UTF-16) | conjuntos de roupa: torso, pernas, botas, mãos (textura, malha, número) |
| `.ALT` | ações: arquivo `.ANI`, modo e valores |
| `.Seff` | **Records** · **Effects** (partículas: quantidade, velocidade, textura, cor, tamanho...) |
| `.zon` | zonas (`TacticsZone.zon`): posições, mapa, descrição |
| `.ENV` | ambiente por hora: cores, céus, luz, clima |
| `.CTL`, `Emblem*.dat` | texturas de capas e emblemas |
| `.WTR` (água / clima, o "Weather" do shStudio) | **General** (tamanho, cor ARGB, ms por quadro) · **Frames** (texturas da animação) |
| `.PC` | física das capas: malhas flexíveis e rígidas |
| `DB*.SData` (BinarySData) | `DBItemData`, `DBMonsterText_USA`, `DBTransformModelData`, `DBTransformWeaponModelData`, `DBSetItemData`... As colunas vêm do arquivo; criptografados ou não |

Em `.MON`, `.ITM` e `.MLT` o botão **Ver 3D** abre o registro escolhido (a versão salva no data.sah). Do disco: **Ver 3D**
sem data.sah aberto também abre essas tabelas (`.MLX`, `.ALT`, `.Seff`, `.SData`...).

**Adicionar nos `.ITM` (como o shStudio):** abertos do data.sah, o visualizador tem **Adicionar · Duplicar · Editar... ·
Remover**. A janela do registro tem a malha e a textura (lista das do arquivo ou um nome novo, que entra em **Meshes** /
**Textures**) e o brilho (`-1` nenhum, `0` azul, `1` vermelho, `2` verde, `3` branco). Salva no data.sah e reabre.

**Adicionar partes nos `.MLT` (armaduras por raça e sexo):** os mesmos botões **Adicionar · Duplicar · Editar... ·
Remover** dos `.ITM`, com malha `.3DC`, textura e Alpha (0 opaco, 1 com transparência). O número do registro é o `Model`
da armadura, e é o mesmo nos 16 `.MLT` dessa parte (`huwf_upper`, `humm_upper`, `elwf_upper`, `demr_upper`...): ao
adicionar um novo, por padrão ele também é adicionado nos outros (com uma cópia da peça deles) para que esse Model exista
em todas as raças. Avisa se a malha ou a textura não estão no data.sah. Em cima aparece quantas armaduras usam o arquivo
e para quais classes, e ao escolher um registro, quais itens o usam.

**Para quais classes é cada arma:** ao abrir um `.ITM` o `Item.SData` do cliente é lido e aparece quem o usa: em cima,
quantos itens e de que tipo, com as classes Light e Fury (por exemplo `09.ITM` · Light: Ranger · Fury: Assassino); na
tabela, as colunas **Classes** e **Itens que usam** de cada registro; e ao escolher um registro, a lista completa dos itens
(ou «registro sem uso»). Vem da ordem real do cliente, não de uma lista fixa.

**Filtro (como o shStudio)** nas tabelas de SData e em `.MON` / `.ITM` / `.MLT`: coluna + condição (`=`, `≠`, `>`, `≥`,
`<`, `≤`, contém, começa com, entre) + valor; no SData até duas condições ao mesmo tempo (por exemplo `MinLevel` entre 60
e 70 **e** `ItemType` = 1). **Ocultar nomes com ?** tira as linhas sem tradução (`???`); fica lembrado. Embaixo à esquerda, em preto, aparece quantas linhas ficaram (por exemplo *Linhas encontradas: 381 de 3.423*, sobre o total da aba) e as alterações não salvas.

## Editor de mapas WLD (como o WLD Editor)
Duplo clique num `world\NN.wld` (ou **Ver 3D** com o `.wld` escolhido). Formato tirado do Parsec; abre e salva os 6 mapas
de teste do Parsec (campos e dungeons) idênticos byte a byte.
- **Mapa** à esquerda: o minimapa do cliente (`interface\minimap\NN.tga`) ou, se não estiver, o relevo tirado das alturas.
  Por cima, os objetos de cada camada com sua cor: construções, shapes, árvores, grama, VAni, NPC (com seu percurso),
  portais (com seta para o destino se for o mesmo mapa), spawns, áreas com nome, sons, música, efeitos, MAni e zonas sem
  monstros. Cada camada liga e desliga em cima (grama e VAni vêm desligados: são milhares).
  Roda = zoom, botão direito e arrastar = mover a vista, clique = escolher, **arrastar = mover** o escolhido, duplo clique =
  mapa inteiro. Embaixo aparece X / Y / Z do mouse (Y = altura do terreno).
- **Listas** à direita: Objetos (por tipo, com o nome do modelo e a rotação), NPC (com o nome do NpcQuest.SData), Portais
  (textos, mapa, facção, destino), Spawns, Áreas, Sons, Música, Efeitos, MAni, Sem monstros e Modelos (os .smod que o mapa
  usa: renomear ou adicionar). Duplo clique numa célula = editá-la. **Adicionar** copia a linha escolhida para o centro da
  vista; **Apagar linha(s)**.
- **Exportar / importar alturas:** RAW 16 bits do tamanho exato (`(MapSize/2+1)²`; avisa se não bater). Altura = valor / 50 − 200.
- **Exportar / importar texturas:** o mapa de camadas do terreno como TGA cinza 8 bits.
- **Dados do mapa:** layout, arquivo de efeitos, céu, nuvens, neblina (cor e distâncias) e camadas do terreno.
- **Ver 3D:** abre no visualizador o modelo do objeto escolhido.
- **Vista 3D da zona:** o terreno (alturas, com o minimapa como textura) e os objetos colocados (SMOD / VANI) da parte do
  mapa que aparece na janela (até 600 x 600 unidades em volta do centro e os 350 objetos mais próximos). Aproxime o mapa
  da parte que quer ver antes de clicar.
- **Desenhar caixa:** marque a caixa, escolha a camada (Spawns, Áreas, Música, Sem monstros, Portais) e arraste um
  retângulo no mapa: é criado um elemento novo com essa caixa (copia o escolhido ou o último da camada; a altura se
  ajusta ao terreno).
- Salvar no data.sah (como Substituir) ou como arquivo.
- **Ferramentas** (ideias do GX Studio), nas duas linhas acima do mapa:
  - **Desfazer / refazer** (↶ ↷, Ctrl+Z / Ctrl+Y) de tudo que muda o mapa, inclusive pincéis e máscaras.
  - **Pincéis de terreno:** subir, baixar, suavizar e aplanar (na altura onde começa o traço), com raio, força e dureza;
    o círculo amarelo mostra o pincel.
  - **Pintar camada:** escolhe uma das camadas de textura do mapa e pinta; muda as máscaras de mistura
    `world\Field\N\N_<setor>_A<camada>.dds` (e a camada dominante de cada ponto dentro do `.wld`). Se falta a
    máscara dessa camada num setor, ela é criada.
  - **Pintar luz:** pinta a luz do terreno (`N_<setor>_l.dds`) com a cor escolhida. **Luz do setor...**: brilho /
    contraste, importar uma imagem ou exportar em PNG.
  - **Ver embaixo:** minimapa, relevo, a máscara da camada escolhida ou a luz (atualiza enquanto pinta).
  - **Colocar objeto / efeito (clique):** copia o objeto ou efeito escolhido no ponto do clique, na altura do terreno.
    **⟲ ⟳ 15°** gira o escolhido e **Ao terreno** o põe no chão.
  - **Percurso do NPC (clique):** com um NPC escolhido, cada clique adiciona um ponto ao percurso; tirar o último ou
    apagar.
  - Ao **Salvar no data.sah** vão juntos o `.wld` e as máscaras / luz alteradas.
- **Zonas de som:** aba nova com as caixas e quais sons tocam em cada uma (índices da lista de sons).
- **Efeitos:** coluna com o nome de cada efeito (do `.EFT` do mapa, em coreano como vêm).
- **Dados do mapa:** botão de cor para a névoa.
- **Minimapa...:** o minimapa do jogo ao lado da vista do terreno atual (alturas, camadas pintadas e prédios), com uma
  barra para comparar. Os minimapas do jogo são desenhos, então não se «regeneram» sozinhos: se mudou o terreno,
  **Salvar vista do terreno (PNG)**, redesenhe por cima e **Importar imagem como minimapa** (salvo como
  `interface\minimap\N.tga` igual ao original). Um mapa sem minimapa pode usar a vista como está.
- **Ferramentas > Mapa WLD novo...:** campo plano (256 a 2048) ou dungeon vazio; com número e o data.sah aberto é salvo
  como `world\N.wld`.

## Servidor (PSM_Client) e mapas .svmap (como o shStudio)
**Arquivos .ini do servidor** (Servidor ▸ Arquivos .ini do servidor..., ou clique duplo no arquivo na janela
Servidor): janelas próprias com nomes e ícones em vez de números. Só mudam os valores que você tocar (o resto do
arquivo, com os comentários em coreano, fica igual; sem mudanças fica idêntico byte a byte), com `.bak` da primeira vez
e versão em `historial\servidor`; **Abrir como texto** para o resto. O ps_game os lê ao iniciar.
- **`Map.ini`:** onde começa cada raça (`[BASE]`) e, por mapa, se é campo ou masmorra, o clima (chuva / neve, chance,
  força, duração) e onde cada facção reaparece ao morrer; **Ver no mapa...** mostra o ponto no minimapa e um clique o
  move (a altura vem do chão).
- **`ChaoticSquare.ini`:** receitas de síntese: materiais (até 24) e resultado com ícone e nome, chance e o item da
  receita; nova, duplicar e apagar (renumera `ItemSynthesis_N`).
- **`RewardItem.ini`:** prêmios por tempo conectado (a cada quantos minutos, item com ícone, quantidade).
- **`ItemEnchant.ini`:** chance de encantar com lapisianas de +0 a +20 (arma e armadura, também em %) e o que soma cada
  nível, com gráfico e quantas lapisianas são precisas em média para chegar a cada nível.
- **`Obelisk.ini` / `ObeliskWar.ini`:** as relíquias de cada mapa sobre o minimapa: escolha uma relíquia ou uma guarda
  e um clique a move (altura do chão); mudam-se os monstros (neutro / Luz / Fúria, com nome), de quem começa, raio e
  quantidade, e adicionam-se ou tiram-se guardas. Em **Portais** mudam-se os portais de invasão: mapa, id e a quais relíquias
  leva cada facção (com os nomes dos mapas).
- **`GuildHouse.ini`:** cada valor da casa da guilda explicado (preço, manutenção e melhoria por nível, descontos,
  lugares do armazém, ranking necessário) e os NPCs de cada nível com o nome.
- **`ItemRemake4.ini` / `ItemRemake5.ini`:** as receitas de 3 itens iguais → 1 item novo, com ícone e nome.
- **`MobCreate.ini`:** os grupos de monstros com a chance e em quais mapas se usam ou não, com o nome do mapa (só
  ver). `ItemCreate.ini` e `SequenceItemCreate.ini` continuam abrindo como texto.

**Mapa novo (assistente)** (Ferramentas ▾ → Mundo e personagens): cria de uma vez tudo o que um mapa precisa (de 87 a
99): o `.wld` (campo vazio ou cópia de outro mapa) e o minimapa no cliente, o `.svmap` no servidor (vazio ou cópia, com
ou sem os monstros e NPCs), `[SET_ZONE_N]` no `Map.ini` (tipo e reaparição no centro), sobe o `MapCount` se precisar
(com `.svmap` de preenchimento para os números do meio), o nome na lista de mapas e, se quiser, um portal de ida de
outro mapa (lugar escolhido no minimapa, níveis e facção), um de volta e um destino num Gate-Keeper (no NpcQuest do
cliente e do servidor). Antes de mudar algo mostra a lista do que vai
fazer.

**Battle Zones** (Servidor ▸ Battle Zones..., ou da janela do `Map.ini`): as Battle Zones (100-109) vêm desligadas no
Essentials porque o `MapCount` é 87. A janela diz o que têm e o que falta; **Ativar** põe `MapCount` = 110 e um
`.svmap` de preenchimento (cópia do 40, como o Essentials faz com os mapas sem uso) em cada número que falta, e
**Voltar como estava** devolve o `MapCount` e tira esses preenchimentos (ficam como `.removed`). Para os jogadores
chegarem é preciso um NPC ou um portal que leve ali. Antes de mudar algo, o assistente e as Battle Zones oferecem fazer
uma cópia da pasta do servidor.

**Mais ferramentas do mundo** (Servidor ▸):
- **Conexões entre mapas:** todos os mapas em colunas segundo quantos saltos há desde onde se começa (`Map.ini`), com
  setas para os portais dos `.svmap`, os destinos dos Gate-Keepers (segundo onde o NPC está posto) e, se quiser, a
  reaparição. Clique num mapa mostra para onde vai e de onde chega; clique duplo abre o `.svmap`. Embaixo, os
  problemas: mapas aos quais não se chega, portais ou destinos para mapas que não existem no servidor ou no cliente,
  Gate-Keepers com destinos que não estão postos em nenhum mapa e Battle Zones desligadas.
- **Revisar mapas do servidor:** todos os `.svmap` (em segundo plano): monstros que não existem no `Monster.SData`,
  NPCs que não existem no `NpcQuest.SData`, coisas fora do mapa, NPCs e destinos de portais embaixo da terra (com o
  `.wld` do cliente), portais para mapas que não existem ou fora do mapa de destino e áreas de monstros vazias. Clique
  duplo abre o mapa nesse lugar.
- **Níveis por mapa:** nível mínimo, máximo e médio dos monstros de cada mapa (contando quantos há de cada um), os que
  mais há, um gráfico de todos os mapas ordenados por nível e os níveis que nenhum mapa tem.
- **NpcQuest: cliente contra servidor:** os NPCs e missões que estão só num dos dois `NpcQuest.SData` ou que são
  diferentes (com os campos que mudam); copiam-se as linhas escolhidas de um lado para o outro (o do cliente é salvo
  no data.sah cifrado como estava; o do servidor com `.bak`).
- **Cópias da pasta do servidor:** um `.zip` com data de todo o `Bin\Data` em `historial\servidor_copias`;
  **Restaurar** primeiro copia o que há agora.
- **Correções com um clique** em Revisar mapas do servidor: **Tirar NPCs que não existem**, **Subir ao chão** (NPCs e
  destinos embaixo da terra), **Apagar áreas vazias** e **Marcar números especiais...** (os mapas 117/118/200 ou
  outros que os portais usam com outro sentido, para não serem mais avisados). Pergunta antes e oferece cópia da pasta.
- **Teleportes:** todos os destinos de todos os Gate-Keepers numa tabela (NPC, mapa onde está posto, destino com
  nome, X/Z, custo e se o ponto cai bem). Escolha linhas e ponha um custo, multiplique ou deixe grátis; **Salvar**
  grava os dois `NpcQuest.SData` (cliente e servidor).
- **Quantidade de monstros:** multiplica quantos monstros aparecem em cada área, nos mapas escolhidos e só para
  monstros de uma faixa de níveis, com prévia antes/depois; salva os `.svmap` com `.bak` e versão.

**Lugares com nome** (Ferramentas ▸): os nomes de zona que o jogo mostra ao passar por um lugar (os pontos e regiões
do `.wld` do cliente e seu texto em `world\N.txt`). Aparecem sobre o minimapa; clique move o escolhido, **Adicionar com
um clique** põe um novo, muda-se o nome ou apaga-se. Salva o `.wld` e o `.txt` no data.sah. Útil para dar nomes aos
mapas novos 87–99.

**Patch com o que mudou** (Ferramentas ▸): lista os arquivos do data.sah novos ou mudados desde o último patch feito
com o programa (ou desde o `data.sah.bak` se ainda não fez nenhum). **Criar patch com estes** os copia para
`historial\parche_pendiente\data` e abre Criar patch com essa pasta carregada; **Marcar como já publicado** começa a
contar de novo a partir de agora.

**Página web do servidor:** nova aba **Mapas** com a faixa de níveis de cada mapa, para quais mapas se vai e os
teleportes com seu custo (precisa da pasta do servidor).

**Revisar mapas do servidor** agora também avisa (regras do servidor, como o Data Studio revisa): áreas de monstros
que são toda parede ou estão fora do mapa (não aparece nada), mais de 50 do mesmo monstro numa área (mais de 10.000 é
erro: o servidor cria todos ao iniciar), guardas que começam numa parede (não se movem) e zonas de reaparição sem
caixa ou com uma caixa de menos de 1 de largura (o servidor falha quando alguém morre ali). **Quantidade de monstros**
nunca passa de 10.000 por lugar e avisa quando ficam mais de 50.

**Pôr monstro no mapa** (Servidor ▸, ou **Pôr no mapa...** na janela de um monstro): escolha o monstro, o mapa, o
tamanho e a quantidade e clique no minimapa; a área é adicionada ao `.svmap`. Ao lado são revisados os passos: que
esteja no `Monster.SData` do cliente e em `PS_GameDefs.Mobs` com o mesmo MobID (**Revisar na base...**), que tenha
drops em `MobItems`, que o lugar seja pisável, que não sejam demais e o nível comparado com o do mapa. **Monstro novo
copiando este...** adiciona-o no final do `Monster.SData` do cliente com outro nome e abre o SQL que o copia em `Mobs` e
`MobItems` com o MobID novo (todas as colunas e drops do original).

**Arma nova a partir de um modelo** (Ferramentas ▸ Itens e modelos, ou **Arma nova com esta linha...** no visor 3D de um
`.ITM`): escolha uma linha do `.ITM` (com **Só linhas sem uso**), o tipo, de qual arma copiar as estatísticas, o nome,
a descrição, o nível, os números, a facção e as classes. O ícone é montado sozinho a partir do visor 3D (na diagonal,
com giro, inclinação, rotação e luz) sobre o **fundo vazio da folha** desse tipo (ou uma moldura, ou transparente) e
vai para uma célula livre da folha do jogo; também é salvo num **modelo próprio** (`plantillas_iconos\NN tipo.png` ao
lado do `.exe`, por exemplo `09 Hoja corta.png`) que cresce com cada arma desse tipo e aparece na lista de modelos da
janela de ícones, sem mexer nas folhas nem nos modelos originais. A linha vai para o `Item.SData` do cliente (próximo
ItemTypeId livre) e abre-se o SQL para `PS_GameDefs.dbo.Items`.

**Modelos sem uso (.ITM / .MLT)** (Ferramentas ▸ Itens e modelos): as linhas dos `.ITM` de armas e dos `.MLT` de armaduras
(agrupadas por parte e lado: Luz = Human/Elf, Fúria = DeathEater/Vile; os trajes contam como usados) que nenhum item
usa, para fazer peças novas sem mexer nas existentes, e os itens que apontam para uma linha que não existe (não
aparecem). Clique duplo = ver em 3D. **Importar linhas de outro...** (no visor 3D de um `.ITM` / `.MLT`) adiciona no
final as linhas de outro arquivo (de uma pasta ou de outro data.sah) que faltam (mesma malha, textura e brilho = mesma
linha), sem mudar nem renumerar as que já estão, e soma as malhas e texturas que faltam.

**Presentes: AP e itens** (Base de dados ▸, ou **Presentes...** no painel de GM): AP (`Users_Master.Point`, soma ou
subtrai sem ficar abaixo de 0) ou um item para uma conta, um personagem, uma guilda, todas as contas, os conectados,
uma facção ou as contas com um personagem a partir de certo nível (opção **Sem GMs nem banidos**). Os itens vão para o
banco da conta divididos em pilhas do que cabe num lugar (`Items.Count`); para um só personagem desconectado, também
para o inventário. Antes aparece o SQL; fica no registro de GM com sua cópia para desfazer.

**Limpar registros da base** (Base de dados ▸): `PS_ChatLog.dbo.ChatLog` e `PS_GameLog.dbo.ActionLog` com quantas
linhas, quanto ocupam e as datas; apaga o anterior a N dias em lotes (cada um confirmado sozinho, com **Parar**) ou
esvazia a tabela, e depois encolhe os arquivos da base (`DBCC SHRINKDATABASE`).

**Com a base:** ao passar do cliente para o servidor, os nomes mais longos que a coluna (`MobName` 40 letras...) são
cortados com aviso; o `Weaponvalue` das skills (o cliente guarda um byte e a base até 900) não pisa mais o valor grande
da base. Ao apagar um NPC do meio do `NpcQuest.SData` avisa que o servidor os numera pela posição, e o NPC avisa se
uma lista tem mais de 100 missões.

**Arma, escudo ou armadura nova a partir de um modelo:** além dos `.ITM` de armas, agora os escudos (`19.ITM`) e as
armaduras: escolha a parte e a facção (por exemplo «Peitoral · Luz», os 8 `.MLT` dessa parte) e a linha; avisa se a
linha não está em todos os `.MLT` e quais os trajes usam. **Sugerir números para o nível** propõe ataque, defesa,
vida, requisitos e preços para o nível posto, numa linha entre os itens desse tipo de nível mais baixo e mais alto.
**Direção** (↗ ou ↘) e **Inverter** ajeitam a arma no ícone. **Ícones de vários itens...** monta ícones novos a partir
do modelo para os itens escolhidos desse tipo, de uma vez (em células livres ou na sua).

**Modelos sem uso:** **Atribuir outro modelo...** conserta os itens que apontam para uma linha que não existe: escolha
a linha (vendo-a em 3D) e o `Item.SData` é salvo.

**Revisar mapas do servidor ▸ Revisar contra a base...:** os monstros postos nos `.svmap` que não estão em
`PS_GameDefs.Mobs` (o servidor não os cria) e os que não têm drops; clique duplo abre o mapa nessa área.

**Importar itens / monstros de outro cliente** (Ferramentas ▸ Itens e modelos / Monstros e NPCs): escolha outro data.sah e são listados os itens
(ou monstros) que você não tem. São importados sem substituir nada: os itens no mesmo número se estiver livre, com seu
modelo (`.ITM`: mesma linha se você a tem, senão é adicionada com suas malhas e texturas), seu ícone (o mesmo desenho
se você já o tem, senão numa célula livre) e o SQL para `PS_GameDefs.Items`; os monstros no final do `Monster.SData`
com seu modelo do `monster.MON` (com malhas, texturas e animações) e um SQL que os cria em `Mobs` copiando um seu de
nível parecido e pondo os números do cliente (sem drops).

**Apagar um NPC sem quebrar a numeração:** ao apagar um NPC do meio do `NpcQuest.SData`, **Sim** move o último NPC
desse tipo para esse lugar e atualiza tudo o que aponta para ele: as missões, o outro `NpcQuest.SData` (cliente ↔
servidor), os `.svmap` do servidor (tirando o NPC apagado) e o `GuildHouse.ini`.

**Limpar registros ▸ Automático:** todos os dias numa hora deixa só os últimos N dias (com o programa aberto e a base
conectada), ou **Criar tarefa do Windows...** monta `limpiar_registros.bat` e `instalar_tarea_limpieza.bat` para a
máquina do SQL Server (com `sqlcmd -E`, sem guardar senhas).

**Editor de .svmap:** a caixa escolhida tem cantos para aumentá-la ou diminuí-la com o mouse, mostra seus monstros em
cima e clique duplo sobre uma área de monstros abre a lista para pôr vários.

**Presentes ▸ Histórico de presentes...:** cada presente dado (data, o quê, quantas contas) e **Desfazer o presente**,
que volta atrás um inteiro (todas as contas de uma vez).

**Diagnóstico da base:** além de revisar tabelas e colunas, agora **testa de verdade** as consultas de cada função
(presentes, guildas, conectados, banco, chat, registros, duplicados, mapas contra a base) só lendo e com valores que não
existem; se uma falha, mostra a mensagem do SQL Server (qual coluna ou tabela falta). O relatório também é salvo
sozinho como `diagnostico_<data>.txt` ao lado do `.exe` (como o do Autoteste, `selftest_<data>.txt`): se algo falhar
no seu servidor, envie esses dois arquivos.

**Histórico de mudanças** (Ferramentas ▸ Revisar e procurar): tudo o que o programa mudou, o mais novo primeiro, num
só lugar: arquivos do data.sah (cada salvamento guarda como estavam antes), arquivos do servidor (.svmap, .ini,
NpcQuest), mudanças da base (com o SQL para desfazer) e exclusões de NPC. **Voltar atrás** desfaz essa mudança (os
arquivos que ela adicionou não são apagados: avisa). Fica em `historial\cambios` (os últimos 300).

**Missões importadas com seu NPC:** ao importar missões de outro cliente dá para escolher o NPC que as dá e o que as
recebe: entram nas listas dele (InQuests / OutQuests) e ganham NPC de início e fim, no cliente e no servidor.

**Montar o patch ao terminar:** depois de importar itens / monstros / missões, criar uma arma ou armadura, consertar
modelos, importar linhas de `.ITM` / `.MLT` ou fazer muitos ícones, pergunta se já monta o patch com o que mudou
(Patch com o que mudou).

**Depósito da loja: por que um item não aparece** (Painel de GM ▸ aba do banco ▸ «Verificar por que não
aparece...»): mostra qual tabela é usada (`PS_GameData` ou `PS_UserData`, e se a outra também tem linhas da conta), se
a conta está em uso, e cada item com o que faria o jogo não mostrá-lo: ItemID que não existe em
`PS_GameDefs.dbo.Items`, lugar repetido ou fora de 0–239, ou quantidade maior do que cabe num lugar. Também executa o mesmo procedimento que o jogo usa
(`usp_Read_User_StoredPointItems`) e avisa se não lê o mesmo. **Consertar
lugares e quantidades** corrige (com cópia para desfazer). Importante: o servidor (ps_dbAgent) mantém o depósito da
conta na memória enquanto ela está em uso e um tempo depois; o que é adicionado na base nesse momento não aparece até
sair do jogo por completo e entrar de novo (ou reiniciar o ps_dbAgent). Ao dar itens agora eles são divididos em pilhas
de `Items.Count` (os que não empilham vão um por lugar), é verificado se o ItemID existe e há aviso se a conta está em
uso. Os itens do depósito da loja são retirados no NPC do banco da loja, não no armazém comum.

**Pacote de conteúdo** (Ferramentas ▸ Itens e modelos): exportar itens, monstros, sets, produtos da loja ou missões
para um `.zip` com tudo o que usam (modelo `.ITM` / `.MLT` / `.MON`, malhas, texturas, animações, folha de ícones) e
importar em outro cliente sem substituir nada (passa por «Importar de outro cliente» com essas linhas já escolhidas,
em números livres e com o SQL para a base). Serve para levar conteúdo do servidor de teste para o real.

**Histórico de um item** (Ferramentas ▸ Jogadores e base de dados, ou a partir de Itens duplicados): por quais mãos um
item passou segundo `PS_GameLog.dbo.ActionLog`, por ItemUID (esse item) ou ItemID (todos desse tipo), com busca pelo
nome. Em negrito cada mudança de personagem. **Nomes das ações** lista os ActionType da última semana com um exemplo
de cada coluna para dar nomes (114 = venda a NPC e 116 = troca já vêm nomeados).

**O que entra e sai da economia** (Ferramentas ▸ Jogadores e base de dados): quantas vezes cada tipo de ação
aconteceu por dia, com gráfico e aviso quando um dia dispara (mais de 3 vezes o normal da semana anterior), os itens
que mais se moveram em cada tipo (clique duplo: o histórico) e o ouro total de personagens + bancos ao longo do tempo
(no máximo uma foto por hora ao abrir a janela, mais as do Resumo semanal), com aviso se salta mais de 20 %.

**Mudanças em massa com fórmula** (Ferramentas ▸ Itens e modelos): filtrar itens por tipos, nível, facção, classe, set
ou nome e aplicar a um campo `+10%`, `-10%`, `x2`, `+5`, `-3` ou `=100`, com arredondamento e pré-visualização; é
salvo no data.sah (fica no Histórico de mudanças) com o SQL para a base. (A edição em massa do editor de SData
continua igual.)

**Mapa das cadeias de missões** (Ferramentas ▸ Missões e textos, ou botão em «Cadeia de missões»): cada cadeia
desenhada da esquerda para a direita; em vermelho as cortadas, as que nenhum NPC dá e as voltas, em laranja os saltos
de mais de 10 níveis. Missões sem tradução (`????`) e `PreviousQuestId` 9999 / 65535 não contam como erro.

**Revisão rápida** (Painel inicial): em segundo plano verifica se o NpcQuest do cliente e o do servidor coincidem, se
há mudanças do data.sah sem patch e há quantos dias foi feita a última cópia da base (lê `msdb`); ao abrir o programa
deixa um aviso na barra de status se algo falta.

**Autoteste:** agora também abre o Histórico de mudanças, Mudanças em massa, Pacote de conteúdo, Importar de outro
cliente, Presentes programados e o Mapa das cadeias de missões; com a base, Presentes, Histórico de presentes, Ver o
chat, Itens duplicados, Limpar registros, Histórico de um item e Economia (tudo só lendo).

**Presentes em espera** (Ferramentas ▸ Jogadores e base de dados, ou «Em espera» em Presentes): se a conta está em uso
ao dar AP ou itens, o servidor (ps_dbAgent) não veria; agora fica em espera e é entregue sozinho quando a conta está há
20 minutos fora do jogo (o programa verifica a cada minuto com a base conectada). Vale para Presentes, presentes
programados e «Dar item» do Painel de GM (pergunta: em espera ou agora mesmo). Dá para cancelar ou entregar já.

**Sanções** (Painel de GM ▸ Banir, ou Ferramentas ▸ Jogadores e base de dados ▸ Sanções): ban com motivo e duração (1
hora, 1, 3, 7 ou 30 dias, ou para sempre). Fica em `historial\sanciones.json` com quem, quando, por quê e o Status
anterior; ao vencer é levantado sozinho. Mostra as contas com o mesmo IP (`Users_Master.UserIp`) e o Painel de GM
avisa se a conta está banida ou compartilha IP com uma banida.

**Jogadores estranhos** (Ferramentas ▸ Jogadores e base de dados): com `ActionLog`, personagens que fazem um tipo de
ação mais de 5 vezes o normal, com ações em 18 horas ou mais de um dia, ou que ganharam muito ouro desde a foto do dia
anterior. Ordenados por estranheza; clique duplo abre o Painel de GM. Só lê.

**Simular o mapa** (Drops por monstro): quais itens saem em N horas num mapa ou área, dividindo as mortes segundo
quantos há de cada monstro no `.svmap`, com multiplicador para simular um evento de drops.

**Evento montado num passo** (Ferramentas ▸ Patches, eventos e updater): x experiência / x drops / x ouro durante N
horas + presente para os conectados ao começar, programado junto (com aviso no Discord); em «Eventos montados» é
cancelado ou repetido na semana seguinte.

**Logs do servidor** (Ferramentas ▸ Servidor): os registros do `ps_dbAgent`, `ps_game`, `ps_login` e dos outros (pasta
`Log` ao lado da `Data` do servidor, ou a que você escolher). Erros em vermelho, filtro por texto (conta,
procedimento) e explicação dos erros conhecidos (tabela ou coluna que falta, data mal escrita, linha repetida,
permissão, conexão...). A Revisão rápida avisa se houve erros nas últimas 24 horas.

**Revisão do item** (Ficha de item): no topo da ficha, se o item está no Item.SData do cliente, em
`PS_GameDefs.dbo.Items` com os mesmos valores (e no Item.SData do servidor se existir), se tem modelo e ícone: o
típico de um item que está na base mas o jogo não mostra.

**Nova conta** (Painel de GM, ao lado de Procurar): cria uma conta comum ou GM em `Users_Master` (a senha não fica
guardada no programa); serve para testar como jogador.

**Mudar de mapa** (Painel de GM, com um personagem escolhido): muda `Chars.Map` e a posição; ao escolher o mapa usa o
ponto de aparição da facção do personagem (do `.svmap` do servidor). O personagem tem que estar fora do jogo.

**Ficha de jogador** (Ferramentas ▸ Jogadores e base de dados, ou no Painel de GM): uma conta e seus personagens numa
só janela: AP, facção, Status, sanções, mesmo IP, inventário, depósito da loja, presentes (dados e em espera), últimas
ações e chat.

**Testar as cópias da base** (Ferramentas ▸ Jogadores e base de dados): `RESTORE VERIFYONLY` da última cópia de cada
base e, se pedido, restaurá-la como `<base>_prueba`, contar tabelas e linhas e apagá-la. A Revisão rápida mostra há
quanto tempo foram testadas.

**Bot do Discord** (Discord ▸ Bot de comandos, opcional): num canal, `!conectados`, `!top`, `!evento` e, para os IDs
autorizados, `!regalo <conta> <n> AP` ou `!regalo <conta> <ItemID> [quantidade]` (contas em uso ficam em espera). Pede
as mensagens por HTTPS a cada 5 segundos enquanto o programa está aberto; o token fica na sua pasta de usuário
(`.sah_tool_discord_bot_token.txt`), não na configuração.

**Ajustes:** minutos de espera dos presentes (Presentes em espera), "vezes o normal" de Jogadores estranhos, e em
Sanções «Banidas sem anotação» para dar motivo e data de fim às contas com `Status = -5` de antes.

**Linhas de armadura em todos os .MLT:** «Importar linhas de outro...» num `.MLT` pergunta se fazer nos 8 `.MLT` dessa
parte e facção: adiciona as linhas que faltam em todos com o **mesmo número** (emparelhando antes os mais curtos) e soma
as malhas e texturas. «Importar itens de outro cliente» usa isso para as armaduras que você não tem.

**Ícones:** **Contorno** (para as armas finas serem lidas) e **Zoom %** na montagem do ícone.

**Monstros importados:** opção de copiar os drops do seu monstro de nível parecido.

**Desfazer exclusões de NPC** (Servidor ▸): cada exclusão com «mover o último para o seu lugar» guarda cópia de tudo o
que mexe (os dois `NpcQuest.SData`, os `.svmap` e o `GuildHouse.ini`) e daqui tudo volta como estava.

**Ver o chat** (Base de dados ▸, ou a partir de Limpar registros): buscar no `ChatLog` por texto, personagem, mapa, tipo e
datas, o mais novo primeiro, e **Exportar .csv**. Só lê.

**Itens duplicados** (Base de dados ▸): o mesmo ItemUID em mais de um lugar (inventários, bancos, depósitos de guilda),
com o item, onde está, o dono e a conta; clique duplo abre o painel de GM. Só lê.

**Presentes programados:** **Programar...** em Presentes salva o presente (para quem e o quê) para ser dado sozinho uma
vez, todos os dias ou um dia por semana numa hora (com o programa aberto e a base conectada); fica no histórico e pode ser
desfeito. Novo destino: **Os N melhores por nível** (sem GMs).

**Importar sets, produtos da loja e missões de outro cliente** (Ferramentas ▸ Itens e modelos / Missões e textos): o que você não tem, sem
substituir nada; avisa se usam itens, monstros ou NPCs que não estão. Os produtos trazem o SQL para `ProductList`; as
missões vão para o `NpcQuest.SData` do cliente e do servidor, e as encadeadas continuam apontando entre si.

**Copiar e colar entre mapas:** no editor de `.svmap`, **Copiar** (Ctrl+C) o escolhido (área de monstros, NPC, portal,
zona de reaparição...) e **Colar** (Ctrl+V) nesse ou em outro mapa aberto, onde está o mouse.

**Versões dos arquivos do servidor:** cada vez que o programa salva um arquivo do `PSM_Client` (SData, `.svmap`,
`.ini`, textos traduzidos...) fica uma versão com data em `historial\servidor` (as últimas 60; na primeira vez também a
original). Botão **Versões...** na janela Servidor: o que mudou desde uma versão (SData) e **Voltar a esta versão** (o
atual também fica salvo).

**Densidade de monstros** (caixa acima do mapa do `.svmap`): mancha de calor com quantos monstros há em cada zona
(verde = poucos, vermelho = muitos). **Resumo do mapa**: áreas com monstros, total, tipos diferentes, faixa de níveis
(do `Monster.SData`), zonas vazias e os monstros mais comuns.

1. Abra o cliente com **Ler** (data.sah): de lá saem o minimapa, o relevo do `.wld` e os nomes.
2. **Servidor (PSM_Client)...** → escolha a pasta `PSM_Client`. A árvore é como a do shStudio:
   - **Cliente > Shortcuts:** Cash, Skill, Item, DualLayerClothes, SetItem, Monster, NpcSkill e NpcQuest `.SData`, mais
     `monster.MON` e `npc.MON` do data.sah aberto (duplo clique: editor de SData, que salva no data.sah, ou visualizador 3D).
   - **Servidor:** `PSM_Client\Bin\Data` (AI, Lua, Map, os `.ini` e os `.SData` do servidor).
   - **Bancos de dados > PS_GameDefs:** duplo clique abre a janela Banco de dados.
3. Duplo clique:
   - `Map\NN.svmap` → editor do mapa do servidor: o mapa com monstros (áreas), NPC (com seus pontos), portais (com seta
     para o destino), spawns, áreas com nome e escadas; listas para editar como no editor WLD; arrastar para mover. Em
     **Monstros**, duplo clique na coluna Monstros abre a lista da área (MobId + quantidade) com todos os monstros do
     `Monster.SData` do cliente para adicionar. **Ver 3D** mostra o monstro ou NPC escolhido.
     Sem cliente aberto aparece a máscara de passagem do próprio `.svmap` e sem nomes.
     **Escadas vs .wld:** as escadas do `.svmap` têm que ser as do grupo Objects do `.wld` do cliente, na mesma ordem
     (nos mapas oficiais o ponto é a posição do objeto); se não batem (uma escada foi adicionada ou movida no `.wld`), no
     jogo pode não dar para subir. Compara e oferece copiá-las do `.wld` (ideia do GX Studio).
     **Desenhar caixa** (como no shStudio): marque a caixa, escolha Monstros, Spawns, Áreas ou Zonas seguras e arraste um
     retângulo no mapa. Uma área de monstros nova abre na hora a lista para escolher os monstros.
     **Vista 3D da zona:** terreno e objetos do `World\NN.wld` do cliente na parte visível.
     **Zonas seguras:** se junto ao `.svmap` (ou nas pastas acima) existir um `SafeZones.INI` (alguns servidores usam,
     como o GX World; o do Shaiya original não tem), as zonas desse mapa aparecem e se editam (nome, facção protegida
     Light/Fury/Both, 4 vértices; arrastar para mover) e **Salvar zonas seguras** reescreve só as seções alteradas (fica
     `.bak` na primeira vez).
   - `.SData` do servidor (`NpcQuest.SData`, `KillStatus.SData`, `SetItem.SData`...) → o editor de SData.
   - `.ini`, `.txt`, `.lua` → editor de texto (mantém a codificação e as quebras de linha).
4. Salva no arquivo do servidor; na primeira vez fica `arquivo.bak`. Reinicie o `ps_game` para ele pegar as mudanças.

**SData de cliente e de servidor não se misturam.** Os do cliente (dentro do data.sah) são criptografados com SEED, menos
`GuildHouse`, `KillStatus` e `PriestTalk`; os do servidor (`PSM_Client`) ficam sem criptografia.
- O editor mostra em cima **CLIENTE** ou **SERVIDOR** e sempre salva com a mesma criptografia que o arquivo tinha: um do
  servidor é salvo no servidor sem criptografia (**Salvar no servidor**), um do cliente no data.sah criptografado.
- Se com **Adicionar**, **Substituir** ou **Converter SData > Colocar no data.sah** você colocar no cliente um `.SData` com
  a criptografia trocada (por exemplo, um copiado do servidor), avisa e oferece deixá-lo como o do cliente.

**Comparar cliente e servidor** (botão na janela Servidor, como o "Rules in sync" do GX Studio): escolha um `.SData` do
servidor (ou dos Shortcuts do cliente) e ele compara o conteúdo descriptografado com o do outro lado, linha por linha:
- em cima diz se estão **em sincronia** (mesmo conteúdo, só muda a criptografia) ou quantas linhas diferem;
- uma aba por tabela (Merchants, Gate-Keepers, Quests...) com as linhas diferentes (amarelo), só no servidor (azul
  claro) ou só no cliente (rosa); embaixo, campo por campo o que cada lado tem (também os itens de um mercador);
- dados gerais diferentes (p.ex. `QuestLinks` do NpcQuest) aparecem à parte;
- copiar **linhas escolhidas** ou **tudo** de um lado para o outro: o servidor fica sem criptografia (com `.bak` na
  primeira vez) e o cliente criptografado dentro do data.sah (volta com Restaurar).
O que existe nos dois lados: `NpcQuest`, `SetItem`, `KillStatus`, `GuildHouse`. `Item`, `Monster`, `Skill`, `NpcSkill` e
`Cash` são só do cliente: o servidor usa as tabelas do `PS_GameDefs` (por isso o editor gera o SQL). Os `.MON` e modelos
também são só do cliente. Os 10 `.svmap` de teste do Parsec abrem e salvam idênticos byte a byte.

## Banco de dados
**Cópia automática antes de mudar o banco:** antes de cada `UPDATE` / `DELETE` / `INSERT` do painel de GM (e ao subir
linhas pelo editor de SData) são lidas as linhas que vão mudar e o script que as deixa como estavam é salvo em
`historial\base\` ao lado do `.exe` (as últimas 200). A janela do resultado tem **Desfazer** (executa, e isso também
deixa a sua cópia) e **Abrir pasta de cópias**. O que não dá para copiar (instruções raras) fica anotado no `.sql` como
AVISO.

**Banco de dados...** (ou o botão na janela Servidor): IP do SQL Server, usuário e senha (ou autenticação do Windows) →
**Conectar**. Lista os bancos (escolha `PS_GameDefs`) e suas tabelas com a quantidade de linhas; duplo clique numa tabela
mostra as linhas (as primeiras 100 / 1000 / 10000...). Embaixo da consulta dá para escrever qualquer SQL e **Executar**
(se não for SELECT pede confirmação), procurar no resultado e **Exportar CSV**. Precisa do pyodbc (`build_exe.bat` inclui),
TCP/IP habilitado no SQL Server e a porta 1433 aberta na VM. A senha não é salva em disco.

**Sessão (como o shStudio):** depois de conectar uma vez, a conexão fica aberta enquanto o programa estiver aberto: o editor de SData, o painel de GM, a ficha do item, **Executar no servidor** e **Importar da base** a usam sem pedir a senha de novo (ela fica só na memória). Embaixo na janela principal aparece `data.sah: ... · Base: ...` com **Conectar base / Desconectar**. A base é SQL Server (como a do Shaiya), não SQLite.

**Editar células:** com uma tabela aberta pela lista, marque **Editar células** e dê duplo clique numa célula: Enter faz o
`UPDATE` no banco na hora (Esc cancela; `NULL` deixa a célula vazia). A linha é procurada pela chave primária (ou pela
coluna identity); se a tabela não tiver chave, por todos os valores, e só muda se houver exatamente uma linha assim. As
colunas da chave não se editam. O resultado de uma consulta escrita à mão não se edita.

**Importar do banco para um SData do cliente** (como o GX Studio): no editor de `Item`, `Monster`, `Skill`, `NpcSkill` ou
`Cash` → **Importar do banco...**. Lê `PS_GameDefs.dbo.Items / Mobs / Skills / ProductList` (ou um CSV exportado pela
janela Banco de dados com **De CSV...**) e mostra a lista de mudanças (linha, campo, valor no SData → valor no banco)
antes de aplicar:
- Só mudam as linhas que já existem no SData (Item por Type + TypeID, Monster por MobID, Skill por SkillID + SkillLevel,
  Cash por ProductCode). As do banco que não existem são contadas e ignoradas.
- Usa as mesmas colunas do **Gerar SQL**, ao contrário. Em Monster só as que significam o mesmo no cliente e no servidor
  (nível, HP, IA, tamanho, elemento, movimento, item de quest).
- Os nomes só se você marcar **Incluir nomes** (o cliente pode estar traduzido).
- Um valor que não cabe no campo do cliente (p.ex. `NormalStep = 300` num byte) é avisado e não muda.
- Depois salve o SData como sempre: é criptografado igual ao original. Só para SData do cliente.

**Painel de GM, drops e backup** (botões da janela Banco de dados, ou **Ferramentas ▾**, que abre a janela e os
mostra ao conectar). Toda mudança aparece como SQL antes de ser executada e vai numa transação (ao terminar aparece o resultado, ✓ com
quantas linhas mudaram ou ✗ com o erro, e o SQL executado, com **Salvar .sql...** e **Copiar**): se algo falhar,
nada muda. Antes de usar uma coluna ele verifica se ela existe no seu banco.
- **Painel de GM:** procurar contas por usuário, personagem ou UserUID; ver os personagens (raça e classe pelo
  nome), o inventário de cada um e o banco da conta, com os nomes dos itens. Ações:
  - **Dar item:** escolha o destino.
    - **Inventário do personagem escolhido:** adiciona em `CharItems` no primeiro lugar livre (bolsas 1 a 5), com a
      durabilidade máxima do item e o `ItemUID` da função `dbo.ItemUID()` do banco (se não existir, o maior + 1). O
      personagem tem que estar **desconectado**: o jogo não vê um item adicionado assim até entrar de novo.
    - **Banco da conta:** `UserStoredPointItems` (no `PS_GameData`, ou no `PS_UserData` conforme o servidor). Não
      aparece no inventário: o jogador o retira com o **NPC banqueiro**, mas só em servidores que usam esse depósito. Onde a
      loja entrega direto no inventário (como o Essentials) não aparece no jogo: use *Inventário*. Clique duplo num item
      da aba **Banco da conta**: mudar a quantidade, **passar para o inventário** do personagem escolhido (desconectado)
      ou **remover**.
  - **Mudar nível** (avisa se o personagem aparece conectado), **facção** (avisa se a conta já tem personagens),
    **pontos (AP)**, **banir** (`Status = -5`) e **desbanir**.
  - **Editar um item** (clique duplo no inventário): as **lapisias** `Gem1` a `Gem6` (lista com os nomes de `Items`
    Type 30; as casas que o item não tem, segundo `Items.Slot`, ficam desativadas), os **stats extras** (STR, DEX,
    REC, INT, WIS, LUC, HP, MP, SP) e o **encantamento** do `CraftName` (armas 00-20, armaduras e escudos 50-70), a
    **quantidade** e a **durabilidade** (`Quality`, com o máximo do item). Mostra o `UPDATE` antes e avisa se o
    personagem está conectado (o jogo sobrescreveria a mudança ao sair). No banco, clique duplo muda a quantidade.
    **Salvar .sql...** grava a configuração completa do item como `UPDATE` (ou adiciona no fim de um `.sql` existente)
    para rodar depois. **Modelos ▾** salva lapisias, stats e encantamento com um nome e os coloca em outro item com um
    clique: primeiro os do mesmo item (★), depois os do mesmo tipo e os demais; se o item novo tem menos casas, avisa
    quantas lapisias não couberam. Ficam em `config\sah_tool_item_presets.json` e podem ser exportados / importados.
    **Melhor seleção de lapisias...** coloca nas casas as lapisias que mais sobem o stat da classe: Lutador / Guerreiro
    STR, Defensor / Guardião REC, Patrulheiro / Assassino DEX, Arqueiro / Caçador LUC, Mago / Pagão INT, Sacerdote /
    Oráculo WIS (a classe sai do item se for de uma só; se não, do personagem escolhido; o stat pode ser mudado e é
    lembrado por classe). Só usa lapisias que vão nesse tipo de item: em armas as que o jogo marca para armas
    (`Reqlevel` = 1 nas lapisias), em armaduras e escudos as que não são só de armas, as de elmo só em elmos, as de
    acessórios só em acessórios (a descrição do cliente diz isso: abra o data.sah na janela principal) e respeita o
    nível mínimo do item («só itens de nível 31 ou mais» = `ReqInt` da lapisia). Em armaduras e escudos que não são
    pré-elementais (`Attrib` = 0) dá para escolher **Fogo, Água, Terra ou Vento**: vai primeiro a lapisia de elemento
    de defesa de nível II (se não existir, a de nível I). Mostra como fica e o total (+250 WIS...) antes de colocar;
    depois salva como sempre.
- **Drops de monstros:** as 9 casas do `PS_GameDefs.dbo.MobItems` de cada monstro (Grade e chance; casas 1-6 em
  porcentagem, 7-9 por milhão) e a lista de itens de cada Grade. Reinicie o `ps_game` para usá-los.
- **Drops por mapa** (como o GX Studio): na janela de drops, **Mapa** + área de monstros do `.svmap` do servidor lista
  esses monstros; escolha vários (Ctrl / Shift + clique) e **Aplicar aos escolhidos** coloca neles as 9 casas da grade
  (só muda o que é diferente, com o SQL para revisar antes).
- **Simulador de drops** (na janela de drops; também mostra o ouro de vender tudo ao NPC, com os preços de `Items.Sell`, e a ficha do item mostra quantas mortes dão 50 % e 90 % de chance de sair): *Simular mortes* com o que está nas casas, mesmo sem salvar. Mostra para cada casa e item quantos eram esperados e quantos saíram (cada casa sorteia com sua chance e o item sai ao acaso entre os do Grade).
- **Backup:** `BACKUP DATABASE` de um banco (ou de todos os `PS_*`) para um `.bak` numa pasta **do servidor** (por
  padrão a de backups do SQL Server). Também é oferecido antes de executar um SQL no modo *substituir*.
- **Jogadores conectados:** quem está conectado (conta, personagem, nível, raça, classe, mapa), quantos por mapa e um gráfico das últimas 24 h / 7 dias. Atualiza a cada 30 s; o gráfico é feito com o que é visto enquanto a janela está aberta.
- **Registro de GM:** cada mudança do painel de GM e dos drops fica anotada (data, servidor, o quê e o SQL) em `sah_tool_gm.log` (ao lado do .exe); botão **Registro de GM** no painel.
- **Backups diários** (na janela de backup): monta `backup_shaiya.bat` (backup com `sqlcmd`, apaga os de mais de N dias) e `instalar_tarea_backup.bat` (cria a tarefa agendada do Windows). Copie-os para a VM e execute o segundo uma vez como administrador. O SQL Express não tem o Agente do SQL Server: esta é a forma de tê-los.

## Cliente CN (data.sah com o índice criptografado)
Como o **CN_Client_Decryptor**: alguns clientes chineses trazem o índice do `data.sah` criptografado (XOR em tamanhos,
quantidades, offsets e nomes; o `.saf` não é criptografado). O SAH Tool detecta sozinho ao **Ler**: abre, extrai,
adiciona, substitui, aplica patches e salva **mantendo-o criptografado**, para que esse cliente continue lendo. Ao abrir
avisa e oferece **Reparar formato**, que o deixa descriptografado no formato normal (o mesmo que o CN_Client_Decryptor faz
com `decrypted.sah`; fica `data.sah.fmtbak`). O updater também atualiza um cliente CN sem descriptografá-lo.
Linha de comando: `cndecrypt data.sah [decrypted.sah]` e `cnencrypt data.sah [saida.sah]` (o `.saf` é o mesmo).

## Cliente Fawkes (data.spk)
O cliente Fawkes traz tudo num só `data.spk`: índice e dados criptografados com AES-128-GCM e comprimidos com zstd.
Diferente do `data.sah` normal, ali não estão os nomes dos arquivos, só um hash de cada um. As chaves saem de uma chave
fixa que está no cliente, então dá para ler sem conexão e em qualquer PC.

**Ler** → escolha o `data.spk` e abre a janela **data.spk**:
- **Converter para data.sah:** cria um `data.sah` + `data.saf` normais (por padrão em `data_spk\` ao lado do `.spk`) e
  os abre aqui. A partir daí tudo funciona como com qualquer cliente: ver, extrair, 3D, editor de SData, mapas, patches.
- **Extrair para pasta...:** o mesmo que o `spk.py` faz: cada arquivo na sua pasta.

**Nomes:** o `.spk` só guarda `HMAC(caminho)`, então o nome é recuperado testando caminhos:
- a **lista incluída** (51.152 nomes: a de Freeyia mais a da build 53127 de josettttt), que segundo Freeyia nomeia ~98,5% dos
  arquivos do cliente atual;
- **listas suas** (texto, um caminho por linha, como `names.txt`);
- os caminhos que aparecem dentro do **game12.exe** (se estiver ao lado do `.spk` é escolhido sozinho);
- **referências dentro dos arquivos** já nomeados (um `.MLT` nomeia seus `.3DC` e `.dds`...);
- **completar números** (`set_001.dds` → `set_002.dds`...), opcional porque demora mais.

Os que ficam sem nome vão para `raw\NNNNN_hash.ext` (a extensão sai do conteúdo) e ficam listados em
`data_sin_nombre.csv` com tipo, tamanho e formato (`DDS 256x256 DXT5 mips=9`, `TGA 108x42 24bpp`...), com as notas da
lista de pendentes do Discord e as de um CSV seu (**Notas**, colunas `hash` e `nota`).

É só leitura: o SAH Tool não monta um `.spk` de volta. Precisa dos módulos `cryptography` e `zstandard`
(`build_exe.bat` os instala e coloca no `.exe`; sem compilar: `pip install cryptography zstandard`).
Linha de comando: `spkinfo`, `spk2sah` e `spkunpack` (veja abaixo).

## Formato padrão do data.sah (por que o shStudio / SAH-Editor não abriam os SData)
O `data.sah` original tem a **pasta raiz sem nome** e o 4º campo de cada arquivo (versão) em **0**. As versões anteriores
desta ferramenta, ao **Empacotar**, davam à raiz o nome da pasta escolhida (`Data`) e gravavam um CRC nesse campo. Para o
jogo tanto faz, mas o shStudio, o SAH-Editor e os conversores montam os caminhos com o nome da raiz: procuram
`Item\Item.SData` e acham `Data\Item\Item.SData`, então "não abrem os SData". Os `.SData` em si nunca mudaram.

Desde a v1.0.1 tudo é salvo no formato padrão (também o updater e os patches). Para arrumar um `data.sah` existente: ao
abri-lo o programa avisa e oferece **Reparar formato** (ou `run_sah_tool.py fixformat data.sah`). Só reescreve o `.sah`
(alguns MB): o `.saf` não é tocado e fica uma cópia em `data.sah.fmtbak`. O updater dos jogadores arruma sozinho.

## Editor de SData (estilo shStudio)
As tabelas muito grandes (por exemplo Item.SData) mostram 2000 linhas por página, com **◀ ▶** embaixo à direita: a
busca, os filtros, o contador e a edição em massa continuam usando todas as linhas encontradas, e ir a uma linha
(Ctrl+G, buscar em tudo, duplo clique numa lista) mostra a página dela sozinho. Assim a tabela abre mais rápido e o Tk
não precisa criar dezenas de milhares de linhas de uma vez (isso podia fechar o programa).

Selecione um `.SData` e clique em **Editar SData** (ou duplo clique). Descriptografa o SEED, detecta o formato e o
episódio e mostra as tabelas:

| Arquivo | Tabela |
|---|---|
| `Item\Item.SData` | itens (EP5 / EP6 / EP6.4), com o ícone de `interface\icon\` |
| `Monster\Monster.SData` | monstros |
| `Skill.SData`, `Skill4`, `Skill5`, `NpcSkill.SData` | skills por Id e nível, com ícone |
| `SetItem`, `Cash`, `KillStatus`, `DualLayerClothes`, `GuildHouse` | seus registros |

- **Duplo clique numa linha** abre a janela de edição (como o shStudio). **Ctrl + duplo clique**, **Shift + duplo
  clique** ou **F2** editam só a célula (Enter salva, Esc cancela). Valida o intervalo de cada número. As linhas
  alteradas ficam amarelas. Colunas `#`, `SkillId`, `Nível`: só leitura.
- **Item.SData:** a janela é a do shStudio / GX Studio conforme o tipo: **arma** (ataque «até», elemento, alcance,
  velocidade, absorção), **armadura / escudo / capa** (defesa, resistência, elemento e ajuste de capa nos peitorais),
  **acessório**, **montaria** (assentos, espera) e **consumível** (item de missão, chance de drop, skill que usa e o nome,
  efeito, grupo de espera com os segundos). Em todas: cor do nome (paleta do jogo), classes com o nome da facção, bônus,
  # stats e máximo de OJ, item de melhoria, grupo de drop, empilhável, durabilidade, preço e restrição (conta /
  personagem). **Material de melhoria (Enhancement)** (armas, armaduras, escudos, capas e acessórios: é `ReqLuc` = ID do item, tipo × 1000 + TypeID): lista com os materiais que o cliente já usa, **Buscar item...** para qualquer outro, e avisa se o ID não existe; se a descrição cita o material antigo («Enhancement : Natura Feeler») troca pelo novo. Lembre de enviar a mudança para a base (`Items.Reqluc`). **Todos os campos...** abre a lista completa.
- **Skill.SData / NpcSkill.SData** (Toon e Noss Skills): a janela mostra a skill com **todos os níveis**: em cima o comum
  (facção, modo, aba, tipo, estado, ícone, classes), que vale para todos os níveis; embaixo uma tabela com um nível por
  linha e só as colunas que essa família usa (como o GX Studio). Duplo clique numa célula para mudar. **Todos os campos do
  nível...** abre a lista completa desse nível.
  **Pode ser usada com:** as armas com que a skill funciona (`NeedWeapon1`-`15` e escudo, com **Todas / Nenhuma**) e
  **Requer: … ou …** (`Weapon1` / `Weapon2`). **Descrições por nível...** mostra o texto de cada nível com os números
  que não batem com o valor em vermelho (por exemplo «aumenta o ataque em 276» com Bônus arma = 20): para cada número
  que muda entre os níveis procura a coluna que mais vezes bate com ele. Dá para escrever ali, **colocar os valores no
  texto**, **colocar os números do texto nos valores** ou **copiar o texto do primeiro nível para todos** com seus
  números. O botão mostra ⚠ e quantos níveis não batem. **Mais ▾ → Descrições que não batem com os valores** revisa
  todo o Skill.SData (duplo clique abre a skill). Ideia do GX Studio.
- **No canto superior direito** aparece se há data.sah e base conectados (como o shStudio). Ao **Salvar no data.sah** um
  Item, Skill, NpcSkill ou Cash sem base conectada, avisa que o servidor continua com os dados antigos e oferece conectar
  e enviar as mudanças; com a base conectada pergunta se envia também as linhas alteradas para `PS_GameDefs`.
- **Procurar** filtra por qualquer coluna. À direita: ícone, nome, descrição e valores do escolhido.
- **↶ / ↷ (Ctrl+Z / Ctrl+Y):** desfazer e refazer as últimas mudanças (células, Editar linha, produto, mercador, duplicar, apagar, CSV, JSON, importar do banco).
- **Item novo...** (Item.SData): parte-se de um item parecido, coloca-se nome, descrição, ícone (**Escolher ícone...** mostra todos os ícones desse tipo, com os livres marcados e quem usa cada um; **Importar imagem...** monta um novo) e modelo (com Ver 3D), e ele é criado com o próximo ItemTypeId livre. Se o tipo já tem seus 255 lugares, usa um sem uso (nome vazio, «???», «Bug»). Depois abre o SQL para o PS_GameDefs com esse item.
- **Set de itens** (SetItem.SData, clique duplo): as 13 peças com ícone e nome, escolhidas com o buscador de itens
  (em vermelho se não existem), e o texto do bônus por quantidade de peças vestidas.
- **Janela de monstro** (Monster.SData, clique duplo, como no GX Studio): nome, **modelo por nome** do `monster.MON`
  com **>>** (vista 3D), nível, vida, AI, elemento, escala, tamanho, movimento e os **3 ataques com o nome da
  habilidade** do `NpcSkill.SData` (0 = ataque normal) e sua animação. À direita, com a sessão do banco aberta (ou
  **Conectar...**), o que o servidor tem em `Mobs` (nível, HP, experiência, ouro, ataques com nome; avisa se o nível
  não coincide com o do cliente), que se podem mudar ali mesmo com **Salvar no banco...** (SQL à vista e cópia para
  desfazer; **Nível e vida do cliente →** os copia), e os **drops** de `MobItems` com os itens de cada grau. **Onde aparece?** (as áreas
  dos `.svmap` do servidor com esse MobID; clique duplo abre o mapa nessa área) e **Editar drops...** (a janela de
  drops com esse monstro). O resto, em **Todos os campos...**.
- **Revisar todas as missões** (NpcQuest.SData, menu Mais): o mesmo que **Revisar missão...** para todas de uma vez
  (em segundo plano), com os erros primeiro; clique duplo vai à missão. Não conta as sem nome ou só «???». Monstros que
  saem numa relíquia contam como aparecendo.
- **Cadeia de missões** (NpcQuest.SData, menu Mais): qual missão abre qual (missão anterior e a seguinte de cada
  resultado), com NPC de início e fim, níveis, monstros a matar e recompensas com nome; em vermelho o que aponta para
  algo que não existe. Clique duplo = ir à missão na tabela.
- **Cartão do item como no jogo** (Item.SData, Ctrl+T ou menu Mais): nome com sua cor, nível, classes, ataque /
  defesa, bônus, slots, preço e a descrição com as cores `{cN}` e as quebras aplicadas. Segue a linha escolhida.
- **Criar linha de itens** (Item.SData, menu Mais): escolha os itens base (por exemplo as peças de um set para todas as
  classes) e é criada uma cópia de cada um com o próximo ItemTypeId livre do tipo: substituir parte do nome (e na
  descrição), prefixo / sufixo, nível + N, stats + %, preço + %, model + N, cor do nome e material de melhoria. Prévia
  antes de criar; Ctrl+Z desfaz tudo. Opcional: abrir o SQL para `PS_GameDefs`.
- **Balanço de stats** (Item.SData, menu Mais): gráfico de ataque / defesa / HP / stats por nível, por tipo de item, com
  a curva dos demais e em vermelho os que saem da curva (tolerância ajustável). Duplo clique = ir à linha.
- **Comentários por linha** (Ctrl+K ou menu Mais): uma nota sua em qualquer item, NPC, missão... («mudei pelo evento
  de Natal», «falta testar»). Não vai para o jogo: fica em `config\sah_tool_row_notes.json` (por arquivo, cliente e
  servidor separados, e pelo ID da linha, então continua na linha mesmo se adicionar outras). As linhas com comentário
  aparecem em verde, o comentário aparece acima do detalhe e a busca também o encontra. **Ver comentários** lista
  todos os do arquivo.
- **Balanço entre classes** (Item.SData, menu Mais): o melhor ataque de arma e a melhor defesa (capacete + peitoral +
  calça + luvas + botas + escudo) que cada classe pode ter em cada nível, por facção e modo, num mesmo gráfico (também
  relativo à média das classes) e uma tabela a cada 10 níveis com ▼ onde uma classe fica abaixo de 85 % da média.
- **Modelos de linhas** (menu Mais, nas tabelas que crescem: NPC e missões do NpcQuest, itens, monstros...): **Salvar
  linha como modelo** com um nome e **Nova linha a partir de modelo** (entra depois da escolhida; se o ID já está em uso
  recebe o próximo livre). Cada aba tem os seus (`config\sah_tool_row_templates.json`) e não se usa um modelo de outro
  formato ou episódio.
- **Histórico de versões** (menu Mais): cada vez que você salva um `.SData` fica uma cópia com data na pasta
  `historial` ao lado do `.exe` (cliente e servidor separados, até 60). Dá para comparar uma versão com o aberto (quais
  linhas e campos mudaram) ou voltar a ela (Ctrl+Z desfaz).
- **Linhas marcadas:** Ctrl+M marca / desmarca as linhas escolhidas (ficam em azul e são lembradas); F4 / Shift+F4 vai
  para a próxima / anterior.
- **Teclas rápidas** (menu Mais): Ctrl+S salvar, Ctrl+F buscar, Ctrl+E janela de edição, Ctrl+D duplicar,
  Ctrl+B editar em bloco, Ctrl+T cartão, Ctrl+G ir para uma linha (# ou ItemID), Ctrl+M / F4 marcas.
- **Ícones (Escolher ícone...)**, também pela janela do item (clique no ícone): todos os ícones do tipo, como o shStudio.
  Verde pontilhado = livre (o fundo vazio da folha, sem itens), cinza = desenhado mas sem item; embaixo diz quais itens
  usam o escolhido. **Ícone novo a partir de uma imagem** (PNG, TGA, BMP, DDS, JPG): cortam-se as bordas vazias, reduz a
  32x32 pela média (sem pixelar nem deformar), centraliza com a margem escolhida e cola sobre uma base: o **fundo vazio da
  folha** (a moldura das células livres, como os ícones do jogo), uma moldura gerada (escura, azul, vermelha, verde),
  transparente ou **qualquer ícone da lista** (clique direito → usar como base). Prévia grande e em tamanho real; é salvo
  na célula livre escolhida (ou a primeira livre) da folha no data.sah.
  - **Modelo de ícones ▾ → Importar modelo de ícones...**: uma imagem com muitos ícones (um pack baixado, a folha de
    outro cliente, uma feita por você). É dividida em células (32 px como o jogo; outros tamanhos, 64, 48..., são detectados pelas
    bordas entre os ícones, ou mudados no mesmo menu, e reduzidos a 32x32), e em **Ver:** se passa da **Folha do jogo** para o modelo. Clique
    escolhe, Ctrl/Shift + clique escolhe vários. **Usar este ícone** copia para um lugar livre da folha e coloca no
    item; **Adicionar os escolhidos à folha** copia vários de uma vez para os lugares livres (a partir do livre
    escolhido). Os últimos modelos ficam no mesmo menu.
  - **Folha ▾ → Exportar a folha como PNG** / **Trocar a folha inteira por uma imagem** / **pelo modelo**: para editar a
    folha completa fora e carregar de novo, ou passar para outro conjunto de ícones de uma vez. Se o tipo tem duas
    folhas (por exemplo `01` e `101` nas espadas) pergunta qual. Avisa quantos itens usam essa folha; o original
    continua no `data.sah.bak` (Restaurar).
- **Duplicar linha / Apagar linha(s)** nas tabelas que permitem. Em Item, se você mudar o `ItemType`, ao salvar o item
  passa para o grupo desse tipo.
- **Exportar CSV / Importar CSV** (UTF-8, abre no Excel). Ao importar, as colunas são comparadas pelo nome; se o CSV tiver
  mais ou menos linhas, elas são adicionadas ou removidas (nas tabelas que permitem).
- **Texto:** codificação dos nomes (cp1252 por padrão; cp949 coreano, cp1251 russo, etc.).
- **Salvar no data.sah** (como Substituir: vai para o final do `.saf`, fica `.bak` para Restaurar) ou **Salvar como
  arquivo...**. É criptografado igual ao original. Sem mudanças, o arquivo fica idêntico byte a byte.
- `NpcQuest.SData`, `PriestTalk.SData` e outros sem tabela: **Exportar descriptografado...** para usá-los em outra
  ferramenta e **Substituir com arquivo** para colocá-los de volta (criptografados como o original).

Precisa do numpy para descriptografar rápido (`build_exe.bat` inclui). Sem numpy funciona igual, mas `Item.SData` leva ~7 s.

**Abas como no GX Studio:**
- `Item.SData`: **Todos · Light Gears · Dark Gears · Light Weapons · Dark Weapons · Accessories · Lapis · Capes · Mounts ·
  Consumables · Pets · Wings · Costumes · Others**, com o ícone de cada item na linha. As abas são vistas da mesma tabela:
  editar em qualquer uma muda o mesmo item. CSV e SQL sempre usam a tabela completa.
  **Clique direito numa aba** filtra por **classe** (em Light: Lutador, Defensor, Patrulheiro, Arqueiro, Mago, Sacerdote;
  em Dark: Guerreiro, Guardião, Assassino, Caçador, Pagão, Oráculo), com *que nenhuma outra classe use* ou *só esta
  classe*, por **raça** (Humano / Elfo, Deatheater / Vail), por **parte** (elmo, armadura, calça, luvas, botas; nas abas
  Gears), por **tipo de arma** (em Light / Dark Weapons: espada de uma ou duas mãos, machado, armas duplas, lança, maça,
  martelo, adaga, espada curta, dardo, cajado, arco, besta, garra, escudo; só os que existem nessa aba) e por **modo exigido** (Fácil, Normal, Difícil, Ultimate). Serve para achar um item sem saber o nome; combina
  com *Buscar*. A aba filtrada mostra ▼ e embaixo aparece o filtro.
- **Ordenar:** clique no cabeçalho de qualquer coluna (ItemTypeId, MinLevel, Name...) ordena do menor ao maior (▲), outro
  clique do maior ao menor (▼) e o terceiro volta à ordem original. Números são ordenados como números (2 antes de 10) e
  combina com os filtros e *Buscar*. Funciona em todos os SData.
- `Skill.SData`: **Todos · Toon Skills · Noss Skills**, com ícone e o nome do tipo (`21 · Unique Hit Attack`).
- `Cash.SData`: abas por bolsa (**EXP & More · Buffs · Character & Fun · Gear & Upgrades · Hidden**). Duplo clique ou
  **Editar produto...** abre a janela do produto: nome, código, descrição, bolsa, preço, ícone e os 24 itens do pacote com
  o nome de cada um; **Procurar itens...** procura no `Item.SData` e coloca na casa escolhida.
- `NpcQuest.SData` (EP5 e EP6): **Merchants · Gate-Keepers · Blacksmiths · ... · Quests**. Duplo clique num mercador (ou
  **Editar mercador...**) abre a janela do mercador: tipo, para quem vende, mensagem de boas-vindas, itens que vende e a
  lista de itens para adicionar (filtro por tipo, nível, facção e busca). Os itens são **arrastados** da lista da
  direita para a da esquerda (ou dentro da lista para ordenar; arrastar para fora remove), com nível, preço e facção à
  vista. Em vermelho os da outra facção, em laranja os repetidos e em amarelo os de preço 0 ou que o NPC compra mais caro
  do que vende. **Ordenar por tipo e nível**. Fica idêntico byte a byte se você não mudar nada.
  Em cima também estão o **rosto** e o **modelo** do NPC por nome, com **>>** para ver em 3D.
- **Janela de NPC** (NpcQuest.SData, duplo clique em qualquer NPC que não seja mercador, como no GX Studio): o **rosto**
  (`interface\NpcFace\<modelo>.tga`; o ▾ abre todos os rostos e escolher um muda o modelo), nome, facção, o **modelo
  por nome** do `npc.MON` com **>>** (vista 3D), quanto e com que velocidade anda e a mensagem de boas-vindas. Nos
  Gate-Keepers, a **tabela de destinos** (nome, mapa, X, Y, Z, custo) com avisos se um cai fora do mapa, embaixo da terra
  ou num mapa que o cliente não tem, e **Ver e marcar no minimapa...**. Embaixo, as **missões que dá** (`InQuests`,
  começam neste NPC) e **as que recebe** (`OutQuests`, entregam-se aqui) com o nome: **Adicionar...** (lista de
  missões com busca), **Tirar** e clique duplo abre a missão; avisa se uma missão diz que começa ou é entregue em outro
  NPC. **Onde está?...** diz em quais mapas do servidor ele está posto (clique duplo abre o `.svmap` nesse NPC) e
  **Pôr no mapa...** o adiciona a um `.svmap` (ou o move se já estiver) com um clique no minimapa. O resto dos campos
  continua em **Todos os campos...**.
- **Janela de missão** (NpcQuest.SData, aba Quests, clique duplo): em abas. **Geral:** nome, níveis, facção,
  dificuldade, classes e sexo, grupo, missão anterior (com nome e busca), tempo limite e **quem a dá e quem a recebe**
  com o rosto do NPC, como começa / termina e **Escolher NPC...**. **Objetivos:** itens a juntar (com ícone e nome),
  monstros a matar (com nome), mortes PvP e itens de início; **...** busca o item ou o monstro. **Recompensas:** como
  se dá (sempre a primeira, o jogador escolhe 1 de N, ou a que cumpre a condição) e cada opção (★ = usada) com
  experiência, ouro, até 3 itens com ícone, missão seguinte, condição e mensagem ao terminar. **Textos:** resumo, o
  que o NPC diz ao oferecê-la, lembrete e resposta alternativa. O resto, em **Todos os campos...**. **Revisar
  missão...** avisa se o NPC que a dá ou recebe não existe, não a tem na lista ou não está posto em nenhum mapa do
  servidor; se um monstro a matar não aparece em nenhum `.svmap`; se ninguém derruba um item a juntar (por
  `QuestItemId` ou, com o banco, pelo grau); se nenhuma classe da missão pode usar uma recompensa, e se a missão
  anterior ou seguinte não existe.
- **Nomes de mapas** (Ferramentas ▾ → Mundo e personagens): nem o cliente nem o servidor trazem uma lista número →
  nome, então vem carregada a **lista de mapas do Shaiya Essentials** (EP6.4: 0 Raigo/Karis, 1 Erina, ..., 64
  Oblivion Island, 70 Kanos Illium, 100-109 Battle Zones). Se o `Map.ini` tiver um comentário em `[SET_ZONE_N]` ou o
  `world\N.txt` nomear um só lugar, também se usa. Clique duplo em Nome põe o seu (em azul, salvo em `config`) e
  **Importar lista (.txt)** carrega uma lista sua (linhas `0= Raigo`, `75 - Pantanassa`, `100 to 109 - Battle Zones`).
  Mostra se cada mapa é campo ou masmorra (`Map.ini`), os destinos dos Gate-Keepers e os lugares de cada mapa, e marca
  os números livres para mapas novos (87-99: a partir do 110 o jogo não mostra minimapa nem nome; **Mapa WLD
  novo...** propõe um livre e avisa se você escolher 110 ou mais). Os nomes aparecem nos destinos dos NPCs, no mapa de
  destinos, na lista de `.svmap` do servidor, nos drops por mapa, em Onde aparece?, nos conectados por mapa, em
  Revisar missão e nos editores de `.ini` do servidor.
- **Destinos no mapa** (NpcQuest.SData, aba Gate-Keepers, menu Mais): os destinos do teleportador escolhido sobre o
  minimapa de cada mapa (ou o relevo do `.wld` se não tiver); clique no mapa = mover o destino para lá com a altura do
  terreno. Avisa se um destino fica fora do mapa, debaixo da terra, muito no ar ou num mapa que o cliente não tem.
- **Criar missão** (NpcQuest.SData, menu Mais): nome, níveis, facção, modo, NPC que dá e que recebe, o que fazer (matar
  até 2 monstros, juntar ou entregar até 3 itens, ou falar com um NPC), recompensa (experiência, ouro e até 3 itens) com
  **Sugerir pelo nível** (mediana das missões do mesmo tipo de nível parecido, ajustada por quantos é preciso matar ou
  juntar) e os textos. O resto é copiado da missão mais comum desse tipo, a nova fica ligada aos NPC (InQuests /
  OutQuests) e, se indicar uma anterior, segue a ela. Com **Adicionar também** é adicionada com o mesmo Id ao outro
  NpcQuest (o do servidor se abriu o do cliente, ou o contrário); esse arquivo é salvo junto com o aberto quando você o
  salva (se desfizer a missão antes, não é adicionada).
- Códigos com nome: facção (`2 · Light`), bolsa do Cash, tipos de skill.
- `Item.SData` também tem a aba **Grades**: os itens com grau de drop (Grade > 0), ordenados por grau.
- Na lista principal, ao escolher um `.SData` aparece se está criptografado (SEED) ou não.

**Janelas de edição (Editar linha...)** — como os editores do shStudio e do GX Studio. Escolha uma linha e clique em
**Editar linha...** ou Enter; no `NpcQuest` também com duplo clique (Gate-Keepers, NPCs e Quests; os mercadores têm a
própria janela). A linha aparece por seções:

| SData | Seções |
|---|---|
| Item | Identidade · Requisitos · Combate · Bônus · Loja e outros |
| Skill / NpcSkill | Identidade · Requisitos · Tipo · Custo e tempos · Dano · Habilidades · Cura e defesa |
| Monster | janela própria (acima); **Todos os campos...**: Identidade · Movimento · Ataques |
| NpcQuest: Gate-Keepers | NPC · Destino 1-3 (mapa, X/Y/Z, nome, custo) · Quests que dá / recebe |
| NpcQuest: NPCs | NPC · Quests que dá / recebe (`InQuests` / `OutQuests` como `1, 2, 3`) |
| NpcQuest: Quests | janela própria (acima); **Todos os campos...**: Quest · Classes · Grupo e tempo · Início · Objetivo · Textos · Recompensa 1-6 (EP5: 3) |
| SetItem | Set · Peças (13) · Bônus |
| DualLayerClothes, Cash | seus campos (Cash também com os 24 itens) |

- Os códigos são listas com nome (elemento, velocidade de ataque, tipo de NPC, facção, tipo de quest, stats das
  habilidades, armas, etc.); dá para digitar outro número igual.
- Ao lado de cada ID aparece o nome do item / monstro / NPC / quest e atualiza ao digitar.
- Os textos longos (descrição, mensagens) vão em caixas grandes. Os campos que não entram em nenhuma seção vão para **Outros**.
- **OK** valida todos os valores antes de mudar algo; se um estiver fora do intervalo, nada muda. **Ver 3D** abre o modelo
  do item / monstro / NPC.

**Mais ▾** (no editor):
- **Edição em massa:** escolha linhas (as visíveis, com a busca aplicada, ou as escolhidas) e até 3 condições (`ItemType = 1`, `MinLevel ≥ 40`, o nome contém...), e mude uma coluna em todas: `= valor`, `+ − × ÷` (se ajusta ao intervalo do campo) ou substituir / adicionar texto. Prévia de cada mudança; desfaz com Ctrl+Z.
- **Exportar JSON / Importar JSON** (como o Parsec): o arquivo inteiro em JSON (também o que não são linhas, como
  `QuestLinks`; os blocos binários vão como `{"$hex": ...}`). Ao importar, tudo é validado antes de mudar algo; os textos
  que não mudaram mantêm seus bytes, então exportar e importar sem mexer deixa o arquivo idêntico (testado com todos os
  SData, MON, ITM, MLX, Seff e DB*.SData). Serve para qualquer tabela do editor.
- **Converter episódio** (Item EP5 / EP6 / EP6.4, Skill e NpcSkill EP5 / EP6, NpcQuest EP5 / EP6): os campos que o outro
  episódio não tem se perdem e os novos ficam em 0; os que mudam de tamanho (p.ex. `Range`) se ajustam. Skill de EP6 para
  EP5 mantém 9 níveis de 15. No NpcQuest as mensagens de conclusão passam de um formato para o outro. Subir de episódio e
  voltar deixa o arquivo idêntico. O resultado fica aberto sem salvar.
- **Exportar descriptografado...**

## Tema claro / escuro / sistema
**Tema** (ao lado de Idioma, à direita de Procurar): **Claro**, **Escuro** ou **Sistema** (segue o modo do Windows,
Configurações ▸ Personalização ▸ Cores, verificado a cada minuto). Muda todas as janelas abertas e as que abrirem
depois, incluindo textos coloridos, listas e desenhos (mapa de missões, gráficos); fica lembrado para a próxima vez.

## Converter SData (criptografar / descriptografar / CSV / SQL)
Botão **Converter SData**: adicione um ou vários `.SData` (do disco ou os selecionados no data.sah) e escolha:

| Ação | Resultado |
|---|---|
| Descriptografar | `.SData` sem o SEED (para ferramentas que pedem sem criptografia) |
| Criptografar | criptografa igual ao cliente (se já estava criptografado, fica igual) |
| SData → CSV | um `.csv` por tabela (UTF-8, Excel) |
| CSV → SData | usa o SData original como molde e aplica o CSV; sai criptografado ou não, como o original |
| SData → SQL | gera o `.sql` para o banco do servidor (veja abaixo) |

Com **Colocar no data.sah** o resultado volta direto para o cliente. `GuildHouse`, `KillStatus` e `PriestTalk` ficam sem
criptografia no cliente: o conversor avisa e não os criptografa.

## Gerar SQL (atualizar o banco PS_GameDefs)
No editor: **SQL…**. Gera as consultas para que o servidor use os mesmos valores do cliente:

| SData | Tabela | Chave |
|---|---|---|
| Item | `PS_GameDefs.dbo.Items` | `ItemID = Type*1000 + TypeID` |
| Skill / NpcSkill | `PS_GameDefs.dbo.Skills` | `SkillID` + `SkillLevel` |
| Cash | `PS_GameDefs.dbo.ProductList` | `ProductCode` |

- **Linhas:** só as alteradas, as selecionadas ou todas.
- **Modo:** *atualizar/inserir* (UPDATE se existir, INSERT se não) ou *substituir* (DELETE + INSERT).
- Vai em lotes de 200 com `BEGIN TRAN` / `COMMIT` e `SET XACT_ABORT ON`: se algo falhar, o lote não fica pela metade.
- **Salvar .sql** (para abrir no SQL Server Management Studio) ou **Executar** direto com pyodbc: servidor (p.ex.
  `192.168.x.x\SQLEXPRESS` ou `192.168.x.x,1433`), usuário e driver ODBC. A senha não é salva.
  Para executar do seu PC contra a VM: SQL Server com TCP/IP habilitado (SQL Server Configuration Manager), a porta 1433
  aberta no firewall da VM e autenticação SQL (usuário `sa` ou outro).
- Faça uma cópia do banco antes de um *substituir*, principalmente.
- Depois de atualizar, reinicie o `ps_game` para ele ler as mudanças.

## Patches para o updater (Criar patch)
**Testar sem publicar** (na janela Criar patch): monta o patch numa pasta temporária e abre como o updater, sem
publicar nada: zip íntegro, cada arquivo do `update.sah` legível, SData sem cifrar ou com IDs repetidos, arquivos que o
cliente não vai ter, linhas do `delete.lst` que não existem, `.exe` / `.dll` soltos quebrados e o número do patch
seguindo a versão do cliente. **Aplicar numa cópia do cliente** aplica de verdade numa cópia de `data.sah`, `data.saf`
e `Version.ini` em outra pasta e confere byte a byte que cada arquivo ficou certo.
**Gerar notas com o que mudou** (na janela Criar patch): monta o texto de novidades a partir do que o patch leva: itens,
NPC, missões, monstros e sets novos, alterados (valor antigo → novo, p.ex. «Silver Sword: Attack 32 → 47») ou removidos,
e um resumo dos outros arquivos por pasta (mapas, interface, efeitos...). Você corrige e vai para as novidades do
updater. **Revisar antes de criar** (ativado): um `.SData` sem cifrar (do servidor) no cliente, IDs repetidos dentro de
um `.SData` e modelos ou mapas do patch que citam arquivos que o cliente não tem; se há algo grave pergunta antes.

Estrutura usada pelo Updater.exe clássico do Shaiya:
```
servidor web (pasta Shaiya)            cliente
  UpdateVersion.ini  PatchFileVersion=N    Version.ini  CurrentVersion=N
  patch\ps0001.patch ... psNNNN.patch
```
O updater baixa e instala os patches cujo número é maior que `CurrentVersion`. Cada `psNNNN.patch` é um `.zip` (deflate)
com `update.sah` + `update.saf` (misturados em `data.sah`/`data.saf`) e arquivos soltos copiados para a pasta do cliente.

Em **Criar patch** você escolhe a pasta do servidor web, o número (sugere o próximo) e o conteúdo, combinável:
- **Mudanças feitas no data.sah aberto**: tudo o que você adicionou ou substituiu com esta ferramenta desde o `.bak`.
  O excluído não viaja: o updater só adiciona ou substitui.
- **Pasta para data\\**: com a mesma estrutura (`item\item.sdata`, `world\...`).
- **Arquivos soltos**: `game.exe`, `.dll`, etc. (com suas subpastas).

Cria `patch\psNNNN.patch` e põe `PatchFileVersion=N` no `UpdateVersion.ini` (mantém o resto do arquivo).
**Aplicar patch** serve para testá-lo num cliente: mistura o patch, copia os soltos e põe `CurrentVersion=N` no `Version.ini`.

### Patches temporários (eventos) e como revertê-los
Ao **Aplicar patch** pergunta se deve salvar uma cópia do que vai ser substituído. Ela fica em `backup_parches\psNNNN\`
junto ao `data.sah`:
```
backup_parches\ps0005\
   data\...      versões anteriores dos arquivos do data.sah que o patch substitui
   sueltos\...   versões anteriores dos arquivos soltos (game.exe, dll...)
   LEEME.txt     lista de substituídos e de novos
```
Para voltar atrás (p.ex. ao terminar o evento de Natal): **Criar patch → ↶ De um backup (reverter)** → escolher essa
pasta → Criar. Sai um patch novo (ps0006) que devolve os arquivos originais a todos os jogadores.

Os arquivos que o patch adicionou **novos** ficam no `delete.lst` da cópia, e o patch de reversão os apaga. Os que o patch
apagava também são salvos na cópia, então voltam. Resultado: o cliente fica igual a antes. Os soltos novos (um `.dll` que
não existia) não podem ser apagados; ficam anotados no `LEEME.txt`.

### Apagar arquivos com um patch (delete.lst)
Em **Criar patch → Arquivos para apagar** escolha um `.lst` (texto, um caminho por linha, como o SAH Tool mostra):
```
Item\evento_velho.dds
world\natal\arvore.dds
```
Vai dentro do patch como `delete.lst` e o updater apaga essas entradas do `data.sah`. Com **A partir das mudanças** as
entradas que você apagou do data.sah também entram sozinhas. É o mesmo formato do updater do kurtekat.

Recomendado: aplique o patch do evento com cópia **num cliente igual ao dos jogadores** (com todos os patches anteriores),
assim a cópia tem exatamente as versões que eles têm.

### Como organizar as pastas (de agora em diante)
**Servidor web** (a pasta que você escolhe em *Criar patch*; é a `Url=` do `ShaiyaUpdater.ini`):
```
web\
   UpdateVersion.ini        PatchFileVersion=5      (último patch)
                            UpdaterVersion=2        (só se você publicou um updater novo)
   patch\ps0001.patch ... ps0005.patch
   updater\ShaiyaUpdater.exe                        (updater novo, opcional)
   notice.txt  notice_pt.txt  notice_en.txt          (notícias, opcional)
```
**O que você coloca em Criar patch:**
```
minhas_mudancas\data\        mesma estrutura do data.sah:  Item\Item.SData, world\..., interface\...
minhas_mudancas\soltos\      mesma estrutura da pasta do jogo: game.exe, *.dll, ShaiyaUpdater.exe...
minhas_mudancas\apagar.lst   (opcional) um caminho do data.sah por linha: Item\velho.dds
```
**Dentro de cada psNNNN.patch** (montado pelo SAH Tool): `update.sah` + `update.saf`, `delete.lst` e os soltos no seu
caminho (`game.exe`, `data\algo.dll`...).
**Cliente do jogador:**
```
Shaiya\  game.exe  data.sah  data.saf  ShaiyaUpdater.exe  ShaiyaUpdater.ini
         Version.ini   CurrentVersion=5   UpdaterVersion=2
```

### Patches de outras ferramentas
**Ler** também aceita um `.patch`: mostra seu `update.sah`/`.saf`, os soltos e o `delete.lst` (só leitura, dá para extrair
e ver em 3D). Se o patch tiver um formato diferente (tudo dentro de uma pasta do zip, `Update.SAH`, caminhos com `\`, raiz
`Data`, versões, tudo dentro de uma pasta `data`, pastas repetidas, `delete.lst` com `data\` na frente...) oferece
**repará-lo** (o original fica como `.orig`). Mesmo sem reparar, o SAH Tool e o Shaiya Updater o aplicam bem: normalizam ao
ler. Se o patch estiver danificado (zip quebrado, dados fora do `.saf`) avisa e não aplica nada.
Linha de comando: `fixpatch psNNNN.patch [saida.patch]`.

## Shaiya Updater (ShaiyaUpdater.exe)
Updater próprio para os jogadores: vai na **pasta do cliente**, junto ao `data.sah`.
Ao abrir lê o `Version.ini`, consulta o `UpdateVersion.ini` no servidor, baixa e instala os patches que faltam
(`patch/psNNNN.patch`; se um arquivo substituído couber no lugar do antigo, é gravado lá e o `.saf` não cresce),
mostrando o baixado, a **velocidade** (média dos últimos 3 s) e o **tempo restante**
(`Baixando ps0005.patch (1 de 2) 14.8 MB / 28.6 MB · 3.5 MB/s · faltam 0:04`), e habilita **Jogar**, que abre o
`game.exe`. Sem conexão, avisa e deixa jogar igual.

**Configuração** (`ShaiyaUpdater.ini`, criado sozinho na primeira vez; pode ser salvo em UTF-8, como o Bloco de notas do Windows 11 faz, ou em ANSI: os acentos aparecem certos nos dois):
```
[Updater]
Title=Shaiya              nome mostrado
Url=http://127.0.0.1/     pasta do servidor web (com UpdateVersion.ini e patch/)
Game=game.exe
GameArgs=                 argumentos para o game.exe (vazio = nenhum; alguns clientes usam: start game)
Data=data.sah
Lang=es                   es / pt / en
AutoStart=0               1 = abre o jogo sozinho ao terminar
Timeout=10
RunAsAdmin=1              1 = abre o jogo como administrador (como botão direito > Executar como administrador)
auto_compac=1             1 = ao terminar de instalar, compacta o data.saf (libera o espaço do substituído)
auto_compac_mb=50         só compacta se sobrarem pelo menos estes MB (compactar reescreve o .saf inteiro)
; --- janela (o que ficar vazio não aparece)
Description=              texto curto abaixo do título
Tags=Fantasy,MMORPG,PvP / PvE
ServerHost=               IP do servidor do jogo -> ONLINE / OFFLINE em cima (verificado a cada 30 s)
                          auto = o mesmo IP / domínio do Url= (servidor web e jogo na mesma máquina)
ServerPort=30800
Discord= / Website=       botões grandes (JOIN DISCORD / VISIT WEBSITE)
Ranking= Drops= Bosses= Register= Donate= UserPanel=   atalhos da direita / menu do usuário
ConfigIni=CONFIG.INI      a engrenagem grava FULLSCREEN, SIZE_X e SIZE_Y aqui
Resolutions=1280x720,1366x768,1600x900,1920x1080,2560x1080,2560x1440,3840x2160
ApiUrl=                   login opcional (veja abaixo)
LoginRequired=0           1 = JOGAR só depois de entrar na conta
PublicKey=                chave pública da sua assinatura: com ela só são instalados patches assinados por você
Mirrors=                  outras URL com o mesmo do Url=, separadas por vírgula (se o Url= não responder)
MaxSpeedKB=0              limite de download em KB/s (0 = sem limite; também pela engrenagem)
Profile=                  servidor escolhido das seções [Server:Nome] (vazio = o principal)
```
**Vários servidores:** adicione seções `[Server:Nome]` no final do `.ini` com as chaves que mudam (`Title=`,
`Url=`, `ServerHost=`, `GameArgs=`, `Data=`...). Em cima, ao lado do título, aparece **▾ Principal** para escolher;
o updater abre de novo com esse servidor. Se dois servidores usam a mesma pasta do cliente, compartilham os patches
instalados: use outra pasta ou outro `Data=` para cada um.

**Segurança e downloads**
- **SHA-256 e assinatura:** ao publicar, o SAH Tool deixa `psNNNN.patch.sha256` (e `.sig` se você criou uma chave em
  **Ferramentas ▾ → Assinatura de patches**). O updater controla que o patch chegue inteiro; com `PublicKey=` também
  exige a assinatura, assim ninguém consegue colocar um patch ou updater falso mesmo mudando os arquivos do servidor
  web ou a conexão. Assinatura Ed25519 em Python puro (não precisa instalar nada).
- **Retomar:** os downloads ficam em `updater_cache\` e, se forem cortados, continuam de onde estavam (se o servidor
  web aceitar *Range*, como Apache, IIS, Nginx ou `servidor_web.bat` + `servidor_web.py`).
- **Pausar / limite:** **⏸ Pausar** embaixo à esquerda durante o download; o limite de KB/s na engrenagem.
- **Espelhos:** se o `Url=` não responder, tenta os do `Mirrors=` em ordem.
- **Notas por patch:** o que você escrever em *Novidades do patch* ao criá-lo (`patch\psNNNN.txt`, ou
  `psNNNN_pt.txt` / `_en.txt` por idioma) aparece acima das notícias ao instalar.
- **Reparar cliente** (engrenagem): com **Ferramentas ▾ → Preparar reparo do cliente** o servidor tem a lista de
  arquivos de um cliente sadio com seu SHA-256 (`repair\`); o updater verifica o do jogador e baixa só o que falta
  ou está danificado, e depois segue com os patches.
- **Instalar o cliente do zero:** se o updater estiver numa pasta sem `data.sah` e o servidor tiver o reparo montado (`repair\`), oferece **Instalar o cliente (tamanho)**: baixa tudo, verifica o SHA-256 de cada arquivo, monta o `data.sah`/`data.saf` e depois segue com os patches. Se for cortado, continua de onde parou. Para um amigo novo basta passar `ShaiyaUpdater.exe` e `ShaiyaUpdater.ini`.
- **Requisitos:** ao terminar verifica quais DLL do DirectX 9 (`d3dx9_NN.dll`...) e do Visual C++ (`msvcr`, `msvcp`, `vcruntime`) o `game.exe` nomeia e, se faltar alguma no Windows, mostra **⚠ Falta instalar...** com o link de download. Se o `game.exe` estiver comprimido pode não encontrar nenhuma; nesse caso não avisa.
- **Aviso ao terminar:** se a janela estiver minimizada, ao terminar ela pisca na barra de tarefas e mostra um balão
  do Windows.
**Janela estilo "Teos"** (como o updater do Asher): arte em tela cheia (1000x620), barra superior com o estado do
servidor, configurações, idioma, minimizar e fechar; à esquerda título (ou `logo.png`), descrição, etiquetas, botões
Discord / Site e **o nosso painel de notícias** (`notice.txt`); à direita os atalhos (Ranking, Drops, Chefes, Criar
conta, Doar); embaixo o estado com velocidade e tempo restante, as barras e **JOGAR**.
- **⚙ Configurações:** tela cheia e resolução, salvas no `CONFIG.INI` do jogo (só muda essas 3 linhas; não precisa mais do `CONFIG.exe`).
- **Jogo aberto:** se já houver uma janela do jogo, não atualiza (o data.sah está em uso) e avisa.
- **Login (opcional):** com `ApiUrl=` aparece *Entrar na conta*; usa o mesmo contrato do `API/login.php` do updater do
  Asher (POST JSON `{username, password}` → `{success, message, userId, points, factionCountry}`), então esse PHP serve
  como está. Mostra usuário, pontos e facção; **Lembrar neste PC** guarda a sessão criptografada com a conta do Windows
  (DPAPI). Atenção: esse PHP compara a senha em texto puro e ela trafega por HTTP; use HTTPS se o servidor for público.

**Comparação com o updater do Asher** (github.com/ashershaiya/shaiyaupdater): o núcleo dele é o do kurtekat sem
mudanças (ele mesmo avisa); o novo é a interface (fundo, ONLINE/OFFLINE, configurações, login, botões) e isso é o que foi
adicionado aqui. O que o nosso já fazia e aquele não: velocidade e tempo restante, arquivos soltos na pasta do jogo,
substituir o próprio updater sem passar pelo `game.exe "new updater"`, cópia antes de cada patch, patches de outras
ferramentas reparados, compactação só quando sobra espaço (aquele reconstrói **todo** o `data.saf` ao final de cada
atualização, o que demora e precisa do dobro de espaço), cliente CN com o índice criptografado, notícias por idioma e três
idiomas. O painel de notícias dele é um navegador web; aqui fica o nosso `notice.txt`.
**Compactação automática:** cada patch adiciona os arquivos novos no final do `data.saf`; o substituído fica como espaço
sem uso. Com `auto_compac=1` o updater reescreve o `.saf` sem esse espaço depois de instalar. Precisa de espaço livre no
disco para um `.saf` novo (se não houver, não compacta e avisa). Se a luz cair no meio, na próxima vez ele termina ou
desfaz sozinho: nunca fica um `.sah` que não corresponda ao `.saf`.
`ShaiyaUpdater.exe` pede permissão de administrador ao abrir (é compilado com `--uac-admin`).
Se algo falhar ao abrir o jogo, o erro fica em vermelho na janela e no `updater.log` (pasta do cliente).
**Idioma:** os mesmos do SAH Tool (espanhol, português, inglês). Troca-se com **ES · PT · EN** em cima à direita e fica
salvo em `Lang=` do `.ini`.
**Notícias:** coloque um `notice.txt` na pasta do servidor web e ele aparece no painel. Para notícias por idioma adicione
`notice_es.txt`, `notice_pt.txt` e/ou `notice_en.txt`; se faltar o do idioma escolhido, aparece o `notice.txt`.
**Skin:** pasta `updater_skin` junto ao .exe, com `background.png` (1000x620), `logo.png` (opcional, no lugar do título) e
`icon.ico`. A arte do updater do Asher não vem incluída (é do repositório dele); use a sua.
**Atualiza a si mesmo:** em *Criar patch* escolha o `ShaiyaUpdater.exe` novo no último campo (ou
`pubupdater servidor ShaiyaUpdater.exe`). Ele fica em `updater\ShaiyaUpdater.exe` do servidor e sobe o `UpdaterVersion` no
`UpdateVersion.ini`. Ao abrir o updater de um jogador: se o `UpdaterVersion` do servidor for maior que o do `Version.ini`
dele, baixa o novo, coloca no lugar do antigo (o Windows deixa renomear um .exe aberto), abre e fecha; o novo continua
com os patches. Também funciona se um patch traz `ShaiyaUpdater.exe` como arquivo solto: é substituído ao terminar de
instalar. Os demais soltos (`game.exe`, dll...) se atualizam com os patches como sempre.

**Servidor de patches sem instalar nada:** copie o `servidor_web.bat` e o `servidor_web.py` para a pasta do servidor web (a que você escolhe em
*Criar patch*) e abra-o; fica servindo na porta 80 (`servidor_web.bat 8080` para outra porta).
- Servidor web **no seu próprio PC** → `Url=http://127.0.0.1/`
- Servidor web na **máquina virtual** → `Url=http://IP_DA_VM/` (o .bat mostra) e abra a porta no firewall dela.
  A VM tem que estar em rede *Bridged* ou *Host-only* para o seu PC enxergá-la.

### Mudar o launcher pelo servidor (launcher.ini) e jogadores conectados
- **launcher.ini** na pasta do servidor web (ao lado de `UpdateVersion.ini`) muda o que todos os jogadores veem sem
  recompilar nem mexer no `ShaiyaUpdater.ini` deles: `Title`, `Description`, `Tags`, `News` (notícia curta acima das
  notícias), os links (`Discord`, `Website`, `Ranking`, `Drops`, `Bosses`, `Register`, `Donate`, `UserPanel`) e as
  imagens `Background` / `Logo` (um `.png` dessa mesma pasta; baixado uma vez). Exemplo: `launcher.ini.ejemplo`.
  `Url`, `Game`, `PublicKey` e tudo o que decide o que se baixa ou se executa **não** podem ser mudados por ali.
  Vale ao abrir o updater (o último baixado; na primeira vez, se o servidor responder em 2 segundos).
- **Jogadores conectados:** `servidor_web.bat 80 --online` publica `status.json` e o updater mostra
  `ONLINE · 23 jogando`. Conta a cada 60 s com `sqlcmd` (vem com o SQL Server) e a conta do Windows: nenhuma senha é
  salva nem é preciso abrir a porta 1433. Outro SQL: `--online --sql 192.168.0.10`.

## Compilar e publicar no GitHub (automático)
`.github/workflows/release.yml`: ao enviar uma etiqueta de versão (`git tag v1.0.77` e `git push origin v1.0.77`), o
GitHub compila no Windows os dois `.exe` com `build_exe.bat` e os publica em **Releases** com `SHA256SUMS.txt`. A
etiqueta deve ser igual a `APP_VER` de `sahtool/__init__.py` (senão para). Também dá para rodar à mão na aba
**Actions**: ficam como artefato, sem publicar.

## Linha de comando
```
run_sah_tool.py list    data.sah [filtro]
run_sah_tool.py unpack  data.sah pasta
run_sah_tool.py extract data.sah caminho\interno pasta
run_sah_tool.py add     data.sah data\item arquivo_ou_pasta ...
run_sah_tool.py pack    pasta_data novo\data.sah
run_sah_tool.py compact data.sah [novo\data.sah]   (sem novo = no mesmo lugar)
run_sah_tool.py restore data.sah
run_sah_tool.py check   data.sah          (formato e arquivos fora do .saf)
run_sah_tool.py fixformat data.sah        (passa o .sah para o formato padrão)
run_sah_tool.py sdatainfo data.sah Item\Item.SData
run_sah_tool.py mkpatch servidor N [--changes data.sah] [--data pasta] [--loose pasta] [--delete lista.lst] [--no-ini]
run_sah_tool.py applypatch data.sah psNNNN.patch [--backup [pasta]]
run_sah_tool.py backuppatch data.sah psNNNN.patch pasta     (só a cópia, sem aplicar)
run_sah_tool.py patchinfo psNNNN.patch
run_sah_tool.py fixpatch  psNNNN.patch [saida.patch]
run_sah_tool.py pubupdater servidor ShaiyaUpdater.exe
run_sah_tool.py decrypt   arquivo.SData saida.SData
run_sah_tool.py encrypt   arquivo.SData saida.SData
run_sah_tool.py sdata2csv arquivo.SData pasta
run_sah_tool.py csv2sdata original.SData pasta_csv saida.SData
run_sah_tool.py sdata2sql arquivo.SData saida.sql [replace]
run_sah_tool.py sdata2json arquivo.SData saida.json          (também .MON .ITM .MLX .Seff DB*.SData...)
run_sah_tool.py json2sdata original.SData entrada.json saida.SData
run_sah_tool.py sdataep   arquivo.SData EP5|EP6|EP6.4 saida.SData
run_sah_tool.py cndecrypt data.sah [decrypted.sah]
run_sah_tool.py cnencrypt data.sah [saida.sah]
run_sah_tool.py spkinfo   data.spk
run_sah_tool.py spk2sah   data.spk data.sah [opções]     (cliente Fawkes -> data.sah + data.saf)
run_sah_tool.py spkunpack data.spk pasta [opções]
run_sah_tool.py sahdiff   A.sah B.sah [saida.patch] [--fast]   (o que mudou de A para B; com saída: patch A -> B)
run_sah_tool.py verify    data.sah
run_sah_tool.py tex2png   textura.dds saida.png
run_sah_tool.py png2dds   imagem.png saida.dds [original.dds | DXT1 | DXT3 | DXT5 | ARGB]
run_sah_tool.py signkey
run_sah_tool.py signserver servidor
run_sah_tool.py repairbuild cliente_sadio servidor
                opções: --names lista.txt  --exe game12.exe  --no-bundled  --no-refs  --numbers  --notes notas.csv
run_sah_tool.py menu
```
(O `.exe` é de janela: para a linha de comando use `run_sah_tool.py`.)

## Estrutura do código
```
run_sah_tool.py          inicializador do SAH Tool (e entrada do seu .exe)
run_updater.py           inicializador do updater (e entrada do ShaiyaUpdater.exe)
servidor_web.bat / .py   servidor de patches com Python, com Range (copiar para a pasta do servidor web)
updater_skin\           ícone (e fundo opcional) do updater
tools\make_icons.py      desenha os dois ícones (prévia em tools\*_preview.png)
build_exe.bat            compila os dois .exe com PyInstaller
run_sah_tool.bat         abre o programa sem compilar
icon\                    .ico do programa
sahtool\
  __init__.py            nome, versão, autor e link (APP_VER, APP_AUTHOR, REPO_URL)
  version_info.py        detalhes dos dois .exe (versão, autor, link)
  cli.py                 linha de comando
  console.py             menu no console
  i18n.py                idioma ativo, tr()
  language\es.py pt.py en.py   textos (um arquivo por idioma)
  util.py                nomes de arquivo e tamanhos
  progress.py            barra de progresso (console ou janela)
  archive.py             formato .sah/.saf: ler, gravar, índice (também CN)
  spk.py                 data.spk do cliente Fawkes: descriptografar, nomes, converter para .sah/.saf ou pasta
  spkdata\              lista de nomes incluída (names.txt.gz) e notas dos sem nome (notes.csv)
  ops.py                 extrair, adicionar, substituir, excluir, empacotar, compactar, restaurar
  imaging.py             decodificadores .dds .tga .bmp para o visualizador
  audio.py               dados e forma de onda de .wav, reprodutor (MCI do Windows)
  patch.py               patches do updater: criar, publicar, aplicar
  patchfmt.py            leitura tolerante e reparo de patches de outras ferramentas
  wld.py                 mapas .WLD: leitura e gravação exatas, alturas
  svmap.py               mapas do servidor .svmap: leitura e gravação exatas
  safezones.py           SafeZones.INI (zonas seguras por mapa)
  sdata\seed.py          criptografia SEED dos SData
  sdata\schema.py        motor de estruturas (ler/gravar/colunas)
  sdata\formats.py       Item, Monster, Skill, NpcSkill, SetItem, Cash, KillStatus, DualLayerClothes, GuildHouse, NpcQuest
  sdata\binfmt.py        tabelas que não são SData: MON, ITM, MLT, MLX, ALT, Seff, zon, ENV, CTL, PC, WTR, DB*.SData
  sdata\icons.py         ícones de itens e skills
  sdata\views.py         abas por categoria, nomes de códigos e qual modelo 3D cada item usa
  sdata\forms.py         seções, nomes de códigos e referências das janelas de edição
  sdata\convert.py       criptografar/descriptografar, SData <-> CSV
  sdata\jsonio.py        SData e tabelas <-> JSON
  sdata\sql.py           consultas para o PS_GameDefs e execução com pyodbc
  sdata\dbimport.py      importar Items / Mobs / Skills / ProductList do banco para os SData do cliente
  sdata\compare.py       comparar o mesmo SData de cliente e servidor
  model3d\               leitura de MON/3DC/3DO/ITM/MLT/MLX/ALT/ANI/SMOD/VANI/DG/WTR/MANI/PC/3DE/EFT e render por software (port do GX Studio)
  model3d\worldview.py   vista 3D de uma zona do mapa (terreno + objetos)
  model3d\skilleffects.py efeitos de skills (catálogo do effect-renderer)
  updater\core.py        updater: configuração, download e instalação de patches, estado do servidor, login
  updater\window.py      janela do updater
  gui\app.py             janela principal e ações dos botões
  gui\navtree.py         árvore de pastas (carga por partes)
  gui\viewer.py          visualizador de imagens e texto
  gui\player.py          reprodutor de som
  gui\winutil.py         ícone e links
  gui\theme.py           tema claro / escuro / sistema
  gui\patchdlg.py        janela "Criar patch"
  gui\sdata_editor.py    editor de SData
  gui\itemform.py        janela de item como o shStudio (arma, armadura, consumível...)
  gui\skillform.py       janela de skill com todos os níveis (armas, descrições por nível)
  gui\npcform.py         janela de NPC (rosto, modelo, destinos, missões que dá / recebe)
  gui\questform.py       janela de missão (NPC com rosto, objetivos e recompensas com ícone)
  gui\monsterform.py     janela de monstro (modelo, ataques com nome, dados e drops do banco)
  gui\rowform.py         base das janelas de linha feitas à mão
  gui\refs.py            nomes e ícones do cliente (itens, monstros, NPCs, skills de NPC) e lista com busca
  gui\mapnamesdlg.py     janela Nomes de mapas
  mapnames.py            nomes de mapas (lista Essentials, Map.ini, cliente e os seus em config)
  srvini.py              .ini do servidor sem perder nada (muda só os valores tocados)
  gui\mapini.py          janela Map.ini do servidor
  gui\srvini_editors.py  Chaotic Square, prêmios por tempo, encantar, relíquias
  gui\questcheck.py      Revisar missão / todas as missões
  mapsetup.py            o que um mapa precisa no servidor (.svmap, Map.ini, MapCount) e as Battle Zones
  gui\newmap.py          assistente de mapa novo e janela Battle Zones
  gui\worldtools.py      conexões entre mapas, revisar mapas do servidor, níveis por mapa
  gui\npqdiff.py         NpcQuest do cliente contra o do servidor
  gui\srvbackup.py       cópias da pasta do servidor
  gui\places.py          lugares com nome (wld + world\N.txt)
  gui\teleports.py       tabela de teleportes dos Gate-Keepers
  gui\density.py         quantidade de monstros por mapa
  patchsince.py          arquivos mudados desde o último patch
  itmtools.py            linhas de .ITM / .MLT: importar, sem uso, render e ícone de armas
  gui\weaponmaker.py     arma nova a partir de um modelo
  gui\itmtools.py        modelos sem uso e importar linhas
  gui\placemob.py        pôr monstro no mapa e monstro novo
  gui\gifts.py           presentes de AP e itens
  gui\logclean.py        limpar ChatLog / ActionLog
  gui\scriptdlg.py       ver / salvar / executar um script SQL
  gui\clientimport.py    importar itens / monstros de outro cliente
  gui\npcdelete.py       apagar um NPC sem quebrar a numeração
  gui\journal.py         histórico único de mudanças (historial\cambios)
  gui\changelog.py       janela Histórico de mudanças com Voltar atrás
  gui\massedit.py        mudanças em massa com fórmula no Item.SData
  gui\questmap.py        mapa das cadeias de missões
  gui\itemlog.py         histórico de um item (ActionLog) e nomes das ações
  gui\econlog.py         o que entra e sai da economia (ações por dia e ouro)
  gui\contentpack.py     pacote de conteúdo (exportar / importar)
  gui\suspects.py        jogadores estranhos (ActionLog e ouro)
  gui\sanctionsdlg.py    janelas de sanções
  gui\eventwizard.py     evento montado num passo
  sanctions.py           sanções com motivo e duração
  serverlogs.py          logs do servidor (ler e classificar erros)
  discordbot.py          bot de comandos do Discord
  gui\serverlogs.py      visor dos logs do servidor
  gui\playercard.py      ficha de jogador
  gui\backupverify.py    testar as cópias da base
  gui\chatview.py        ver e buscar o chat da base
  gui\dupes.py           itens duplicados (mesmo ItemUID)
  gui\defstables.py      tabelas de início do servidor: StatusDefs, ExpDefs, BaseItemsDefs
  gui\colfilter.py       filtro por coluna (SData e tabelas de modelos)
  dbsession.py           sessão da base (senha só na memória)
  errlog.py              registro de erros (sah_tool.log ao lado do .exe)
  gui\formdlg.py         janela "Editar linha" (por seções)
  gui\itemwizard.py     assistente "Item novo"
  gui\iconpicker.py     escolher ícone e ícone novo a partir de uma imagem
  iconmaker.py           folhas de ícones, reduzir e compor sobre uma base
  gui\convertdlg.py      janela "Converter SData"
  gui\sqldlg.py          janela "Gerar SQL"
  gui\cashdlg.py         janela "Produto" do Cash.SData
  gui\merchantdlg.py     janela "Mercador" do NpcQuest.SData
  gui\model3d_view.py    janela do visualizador 3D
  gui\skilleffects_dlg.py janela "Efeitos de skills"
  gui\wld_editor.py      editor de mapas WLD
  gui\wld_tools.py       ferramentas do editor WLD (pincéis, desfazer, colocar)
  wldterrain.py          terreno: esculpir, máscaras de camadas e luz (Field)
  gui\setform.py         janela de sets
  gui\questchain.py      cadeia de missões
  gui\tooltip.py         cartão do item como no jogo
  gui\history.py         histórico de versões dos SData
  gui\tkqueue.py         fila para as threads em segundo plano avisarem a janela sem mexer no Tk (evita fechamentos aleatórios)
  gui\tryon.py           provador 3D de personagem
  minimap.py             vista do terreno para o minimapa
  gui\review.py          revisão geral antes de publicar
  gui\balance.py         balanço de stats por nível
  gui\itemline.py        criar uma linha de itens
  gui\rowtemplates.py    modelos de linhas
  dbbackup.py            cópia do banco antes de mudar e desfazer
  economy.py             exploits de economia
  expcurve.py            curva de experiência por mapa
  rateevent.py           eventos de drops / experiência / ouro
  webexport.py           página web do servidor
  patchnotes.py          notas do patch e revisão antes de publicar
  sdatamerge.py          trazer linhas de outro cliente sem pisar as suas
  sdata\rowkeys.py       chave estável de cada linha (ItemID, NPC, missão...)
  gui\servertools.py     janelas de economia, experiência, eventos e web
  gui\rownotes.py        comentários por linha
  questdesign.py         criador de missões (lógica)
  serverreport.py        resumo semanal do servidor
  dbfullbackup.py        cópia completa do banco (BACKUP DATABASE, tarefa do Windows)
  patchtest.py           testar um patch antes de publicar
  gui\questwizard.py     janela do criador de missões
  gui\classbalance.py    balanço entre classes
  gui\scheduler.py       o que roda sozinho (cópias, eventos programados)
  gui\patchtestdlg.py    janela de testar o patch
  itemsources.py         como se consegue cada item
  charbackup.py          backup / restaurar um personagem
  gui\launch.py          abrir o jogo
  gui\monitor.py         monitor do servidor
  gui\gatemap.py         destinos dos teleportadores sobre o minimapa
  dbcheck.py             diagnóstico do banco
  discord.py             avisos no Discord (webhook)
  gui\discord.py         janela dos avisos no Discord
  gui\startpanel.py      painel inicial
  gui\selfupdate.py      procurar atualizações no GitHub
  selftest.py            autoteste (dados)
  gui\selftestdlg.py     autoteste (janelas e relatório)
  gui\helpdoc.py         ajuda com F1
  gui\cfgport.py         exportar / importar a configuração
  gui\favorites.py       recentes e favoritos
  gui\monster_extra.py   onde aparece um monstro e seus drops
  gui\svmap_editor.py    editor de .svmap, janela Servidor (PSM_Client) e editor de texto
  gui\dbbrowser.py       janela Banco de dados
  gui\dbimportdlg.py     janela "Importar do banco"
  gui\gmpanel.py         painel de GM, drops de monstros e backup
  gmdb.py                consultas do painel de GM, drops e backup
  gui\bulkedit.py        edição em massa do editor de SData
  translate.py           exportar / importar os textos do cliente para traduzir
  modsdir.py             pasta de mods -> patch com o que mudou
  events.py              eventos: arquivos, volta atrás e patches de início e fim
  gui\eventsdlg.py       janela Eventos
  ed25519.py             assinaturas Ed25519 em Python puro (patches assinados)
  repair.py              reparar cliente: lista de arquivos com SHA-256 e comparação
  gui\spkdlg.py          janela "data.spk"
  gui\tools.py           botão Ferramentas: texturas PNG, quem usa, verificar, procurar, comparar
  texconv.py             texturas: DDS/TGA/BMP <-> PNG, compressão DXT1/3/5 e mipmaps
  clientcheck.py         referências entre arquivos, verificar cliente, busca nos SData
  checks.py              arquivos sem uso, portais, quests e correção de referências quebradas
  itemcard.py            ficha do item (cliente + banco)
  itempresets.py         modelos de itens do painel de GM (lapisias, stats, encantamento)
  lapisbest.py           melhor seleção de lapisias por classe e elemento (painel de GM)
  skilldesc.py           descrições de skills contra seus valores por nível
  wldladders.py          escadas do .svmap contra os objetos do .wld
  syncdiff.py            comparar cliente com servidor (Item / Monster / Cash)
  sahdiff.py             comparar dois data.sah e patch com as diferenças
  model3d\objexport.py   exportar o visualizador 3D para OBJ + MTL + PNG
  model3d\meshio.py      malhas .3DO / .3DC <-> OBJ (importar mantendo esqueleto e pesos)
  gui\comparedlg.py      janela Comparar cliente e servidor
licenses\               licenças e créditos (CREDITOS.txt)
manual\                 manual do usuário em PDF (Manual_ES.pdf, Manual_PT.pdf, Manual_EN.pdf)
```

## Créditos
**Lahrenheit** — https://github.com/Lahrenheit/sah-unpacker

Este programa usa funções, formatos e partes do código de outros projetos da comunidade de Shaiya. Obrigado aos seus autores:

| Autor | Projeto | O que foi usado | Licença |
|---|---|---|---|
| **Spelunkern** | [GX Studio](https://github.com/Spelunkern/GX-Studio) e Shaiya GX | Visualizador 3D portado (leitura de modelos, animações, efeitos e objetos do mundo, render por software), tabelas de modelos MON/ITM/MLT, abas por categoria, janelas de Produto (Cash) e Mercador (NpcQuest), "Rules in sync" (comparar cliente e servidor), "Import from DB", nomes de códigos das janelas de edição, significado dos campos das janelas de item e quais colunas cada família de skill usa, formato `.svmap`, ferramentas do editor WLD (pincéis de terreno, máscaras de camadas, luz, colocar objetos / efeitos, percursos, mapa novo), drops por mapa, ideias dos editores de sets, monstros e missões, adaptação da criptografia SEED | BSD-3-Clause |
| **Matias G Ramirez** (matigramirez) | [Parsec](https://github.com/matigramirez/Parsec) | Formatos dos SData (Item, Skill, Monster, NpcQuest, SetItem, Cash...), constantes SEED, formatos WLD, svmap, MON, ITM, MLT, MLX, ALT, Seff, zon, ENV, CTL, WTR, PC, DB*.SData e `.EFT` EF3, exportar / importar JSON, arquivos de exemplo para os testes | MIT |
| **ilya** (1ly4337) | [shStudio](https://github.com/1ly4337/shStudio) | Lógica dos ícones de itens e skills, estilo do editor de SData, árvore Servidor (PSM_Client), janela Banco de dados, editor de `.svmap` e "desenhar caixa" | MIT |
| **cupsocino** | [effect-renderer](https://github.com/cupsocino/effect-renderer) | Catálogo de efeitos de skills (`skill_effect_catalogue.json`, incluído sem mudanças) e a ideia da aba "Skill Effects" | sem licença publicada; incluído com crédito, os direitos são do autor |
| **Freeyia** | spk.py (Discord) | Formato do `data.spk` do Fawkes (chaves, manifesto, blocos, hash dos nomes), lista de nomes (`names.txt`); a busca de nomes pelo exe, referências e números | — |
| **josettttt** | (Discord) | Lista de pendentes do `data.spk` (`notes.csv`) e os nomes que faltavam (a lista da build 53127, somada à incluída) | — |
| **Papi Shaco** | CN_Client_Decryptor | Tabela de chaves e método para descriptografar / criptografar o índice dos clientes CN | — |
| **Asher** (ashershaiya) | [shaiyaupdater](https://github.com/ashershaiya/shaiyaupdater) | Estilo da janela do updater, estado do servidor, configuração do `CONFIG.INI` e o contrato do `API/login.php` (sem a arte dele) | — |
| **kurtekat** | Shaiya Updater | Formato do `delete.lst` e estrutura dos patches do updater (base do de Asher) | — |
| **Velocity.** (Data Studio contributors) | [Data Studio](https://github.com/gonbrandonj-boop/Data-Studio) | Regras do servidor para os `.svmap` (áreas em parede, monstros demais por área, guardas em parede, zonas de reaparição sem caixa ou pequenas demais), o `Weaponvalue` das skills que o cliente guarda num byte, o tamanho de `MobName`, as listas de 100 lugares e o aviso de números de NPC ao apagar | MIT |
| **Vicsind** | WLD Editor e SMOD Viewer | Ideias para o editor de mapas WLD e para abrir modelos soltos no visualizador 3D (o código é novo) | — |
| KISA | Algoritmo SEED (RFC 4269) | Criptografia dos `.SData` | — |

Os textos completos das licenças estão em `licenses\` (e um resumo em `licenses\CREDITOS.txt`). Se você é autor de um
desses projetos e quer que algo neste crédito mude, abra uma issue no repositório.

**Adicionar um idioma:** copie `sahtool\language\en.py`, traduza os textos e inclua-o em `LANGS` em `sahtool\i18n.py`.
