<div align="center">

# 🎙️ Orion

> 🌐 Read this in [English](./README.en.md)

<a href="#-segurança"><img src="./assets/banner-terminal.svg" width="640" alt="Terminal animado rodando python orion.py --dry-run. As linhas aparecem uma a uma: Orion pronto (20/12 23:08) | modo: dry-run | playlists: treino; comando: desligar; Confirma? Diga sim ou não.; confirmado; [dry-run] aqui eu rodaria: systemctl poweroff (NÃO executado)."/></a>

[![Stack](https://skillicons.dev/icons?i=python,linux)](#️-tecnologias-usadas)

[![Status](https://img.shields.io/badge/status-em%20evolu%C3%A7%C3%A3o-orange?style=flat-square)](#️-comandos-de-voz)
[![Áudio](https://img.shields.io/badge/%C3%A1udio-100%25%20local-2F81F7?style=flat-square)](#-segurança)
[![Testes](https://img.shields.io/badge/testes-464%20passando-3FB950?style=flat-square)](#-testes)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-yellow?style=flat-square)](./LICENSE)

`Python · Vosk offline + voz Kokoro + Spotify via D-Bus · MIT`

</div>

Assistente de voz no estilo Jarvis que roda inteiro no seu PC Linux. Você fala "Orion, modo estudo" e ele estende as telas e abre o Notion, o freeCodeCamp e um lo-fi. Fala "Orion, pausa a música e abre o YouTube" e ele faz as duas coisas. Fala "Orion, me acorda às seis" e às seis ele toca a sua playlist. Fala "Orion, conta vinte minutos" e uma janela com a cara da barra de desligar conta o tempo. Se a resposta ficar longa, um "chega" cala a voz dele. O reconhecimento é offline, com o [Vosk](https://alphacephei.com/vosk/), e a voz é a [Kokoro](https://github.com/thewh1teagle/kokoro-onnx), neural e também local. A fala só escolhe ações de uma lista fixa de mais de 4 mil frases: nenhum áudio sai do computador e nenhuma frase vira comando de terminal. Feito e testado no PC do autor (Pop!_OS 24.04 com COSMIC), e ele sempre te chama de "Senhor".

> O projeto nasceu como **Iris**. O nome mudou pra Orion porque o reconhecedor confundia "Íris" com "isso" e "e" (detalhes em [Ativar](#-como-o-orion-entende)).

---

## 📑 Sumário

- [🗂️ Estrutura do Projeto](#️-estrutura-do-projeto)
- [🗂️ Estrutura do Projeto - tree](#️-estrutura-do-projeto---tree)
- [🗣️ Comandos de voz](#️-comandos-de-voz)
- [🧠 Como o Orion entende](#-como-o-orion-entende)
- [🔒 Segurança](#-segurança)
- [🩺 Quando o Orion não te ouve](#-quando-o-orion-não-te-ouve)
- [⚙️ Tecnologias usadas](#️-tecnologias-usadas)
- [🚀 Como rodar](#-como-rodar)
- [🧪 Testes](#-testes)
- [🤝 Contribuindo](#-contribuindo)
- [📄 Licença](#-licença)

---

## 🗂️ Estrutura do Projeto

| Caminho | Descrição |
|---|---|
| `orion.py` | O cérebro: ouve o microfone, reconhece a fala com o Vosk, confere o "Orion", pede confirmação nas ações perigosas e chama o módulo certo. Também tem os modos `--ouvir` e `--dry-run` |
| `ajustes.py` | Tudo o que dá pra mudar sem mexer no resto do código: confiança do "Orion", voz, cidade do clima, tempos do pomodoro, projetos, brilho do modo noite e outros |
| `frases.py` | A lista fixa de frases → ação (com todas as variações), a divisão de comandos emendados ("pausa e abre o YouTube") e as três gramáticas do Vosk: a dos comandos, a da confirmação e a de calar a voz |
| `musica.py` | Spotify pelo MPRIS (tocar, pausar, próxima, "que música é essa?") e volume pelo `pactl`, inclusive abaixar a música enquanto o Orion te ouve |
| `voz.py` | A voz: Kokoro (`pm_alex` em português, `af_heart` em inglês), com espeak-ng, spd-say e bipe de reserva. Fala frase por frase (a próxima é gerada enquanto a anterior toca) e guarda as falas já geradas em `~/.cache/orion/falas`. Junta as respostas dos comandos emendados numa fala só, para quando você diz "chega" e guarda a última resposta pro "repete" |
| `relogio.py` | Despertador, soneca e avisos com hora marcada; fala horas e datas por extenso |
| `estudo.py` | Modo estudo (também por trilha: "modo estudo java"), pomodoro com janela, pausar e continuar, abrir projeto com servidor local, status do git, "onde eu parei?", leitura em inglês e palavra do dia |
| `pc.py` | Saúde do PC (CPU, memória, temperatura, disco, bateria), print, faxina, brilho do monitor, teste da internet, atualizar o sistema e gravar a tela |
| `sistema.py` | Desligar e reiniciar com a barra do dotfiles, bloquear, suspender, telas (Super+P), os sites e apps da lista fixa e o "digitar" do ditado |
| `rotina.py` | Modo jogo, modo cinema, "fecha tudo", "fecha o X" (um app), "já volto" (pausa, tranca e suspende) e "voltei", data, clima e agenda |
| `contador.py` | O contador ("conta vinte minutos", até 3 ao mesmo tempo) e o `Temporizador` que o pomodoro também usa: pausar, continuar, "passou enquanto o computador dormia" e a janela do zenity com a cara da barra DESLIGANDO (números grandes, Pausar/Continuar e Cancelar) |
| `abas.py` | O lado do Orion no "fecha o YouTube": manda pra ponte da extensão só o host e o caminho do `SITES` e lê quantas abas fecharam |
| `extensao-chrome/` | A extensão do Chrome (`extensao/`: `manifest.json`, `fundo.js` e `combina.js`, a regra de qual aba fecha), a ponte de Native Messaging (`ponte.py`) e o `instalar.sh`, que registra a ponte no Chrome |
| `conferir.py` | Confere os ajustes na largada: um valor errado vira um aviso claro e o Orion segue com o padrão |
| `tempos.py` | Mede o tempo de cada comando (fim da fala → efeito → fala) e escreve no `orion.log`; liga com `ORION_TEMPOS=1` |
| `traducao.py` | O "como se diz… em inglês?": tradução offline com o modelo do Argos Translate, rodando no CTranslate2 |
| `conversa.py` | Obrigado, repete, ajuda, "tudo bem?", "quem é você?" e "esquece" |
| `playlists.json` | Mapa nome falado → playlist do Spotify (`{"treino": "spotify:playlist:ID"}`). Cada nome vira um comando "tocar {nome}" |
| `palavras.json` | As 40 palavras em inglês da "palavra do dia" (palavra, significado e exemplo). Dá pra editar à vontade |
| `agenda.exemplo.json` | Modelo da agenda: copie pra `agenda.json` (que fica fora do git) e escreva do jeito que o Orion deve falar |
| `nivel.py` | Mede o microfone por 5 s (pico e média) pra saber se o áudio está chegando antes de culpar o Orion |
| `testes/` | Os testes automáticos (`testar-orion.py`) e os programas falsos (`falsos/`) que entram no lugar do Spotify, do som, do `systemctl`, do zenity e do resto |
| `assets/` | Banner do cabeçalho (`banner-terminal.svg`): terminal com a saída real do `orion.py --dry-run` aparecendo linha por linha, animado só com CSS |
| `.gitignore` | Deixa fora do repositório o ambiente Python (`.venv/`), os modelos de voz e de tradução (`modelo/`, `kokoro/` e `traducao/`), o log, o despertador salvo (`orion-estado.json`) e a sua agenda (`agenda.json`) |
| `LICENSE` | Texto da licença MIT do projeto |
| `README.en.md` | Esta documentação em inglês |
| `README.md` | Esta documentação em português |

---

## 🗂️ Estrutura do Projeto - tree

```
🗂️
├── 📁 assets
│  └── 🖼️ banner-terminal.svg
├── 📁 extensao-chrome
│  ├── 📁 extensao
│  │  ├── ⚙️ combina.js
│  │  ├── ⚙️ fundo.js
│  │  └── 🔧 manifest.json
│  ├── ⚙️ instalar.sh
│  └── ⚙️ ponte.py
├── 📁 testes
│  ├── 📁 dados
│  │  └── 🔧 clima.json
│  ├── 📁 falsos
│  │  ├── 📁 bin
│  │  │  └── ⚙️ code, cosmic-files, cosmic-screenshot, cosmic-settings, cosmic-term, dbus-send, ddcutil, flatpak, gpu-screen-recorder, loginctl, obs, pactl, paplay, pkill, python3, speedtest-cli, systemctl, wl-paste, wtype, xdg-open, xdg-user-dir, zenity
│  │  └── 📁 dotfiles
│  │     └── 📁 atalhos-do-sistema
│  │        ├── 📁 tema
│  │        │  └── 📁 gtk-4.0
│  │        │     └── 🎨 gtk.css
│  │        ├── ⚙️ desligar-hacker.sh
│  │        └── ⚙️ escolher-telas.sh
│  ├── ⚙️ rodar-testes.sh
│  └── ⚙️ testar-orion.py
├── 🔧 .gitignore
├── ⚙️ abas.py
├── 🔧 agenda.exemplo.json
├── ⚙️ ajustes.py
├── ⚙️ conferir.py
├── ⚙️ contador.py
├── ⚙️ conversa.py
├── ⚙️ estudo.py
├── ⚙️ frases.py
├── ⚙️ orion.py
├── 🗒️ LICENSE
├── ⚙️ musica.py
├── ⚙️ nivel.py
├── 🔧 palavras.json
├── ⚙️ pc.py
├── 🔧 playlists.json
├── 🇺🇸 README.en.md
├── 🇧🇷 README.md
├── ⚙️ relogio.py
├── ⚙️ rotina.py
├── ⚙️ sistema.py
├── ⚙️ tempos.py
├── ⚙️ traducao.py
└── ⚙️ voz.py
```

---

## 🗣️ Comandos de voz

Toda frase começa com "Orion" ("Orion, pausar"). Entre aspas está a frase principal e, depois da barra, outras formas que também valem. ⚠️ = pede confirmação antes. ⚡ = perigoso, mas roda sem o "sim" (`SEM_CONFIRMAR`): só com o "Orion" e cada palavra do comando bem ouvidos (senão ele responde "Não tenho certeza, Senhor. Repete?"), um por fala e sempre o último a rodar.

Os comandos rápidos (pausar, continuar, próxima, voltar, volume, mudo e brilho, a lista `SEM_FEEDBACK`) ficam calados quando dão certo: o efeito já é a resposta. Se der erro, ele fala.

Quase todo comando aceita o jeito de mandar ("pausa", "abre", "toca"), o infinitivo ("pausar") e o "pode…" ("pode pausar"), com e sem artigo.

### 🔗 Vários comandos numa fala e calar a voz

| Você fala | O que o Orion faz |
|---|---|
| "pausa a música e abre o YouTube" / "…e depois…", "…em seguida…", "…também…", "…aí…", "…além disso…", "…e logo depois…", "…depois disso…", "…na sequência…", "…por fim…", "…por último…", "…ah, e…" | Roda os comandos na ordem em que você falou (até 8, o `MAX_EMENDADOS`) e responde uma vez só: "Abrindo o YouTube, Senhor." (o pausar, que é rápido, fica calado) |
| "Orion, abre o YouTube" … (pausa) … "abre o GitHub" … "e pausa a música" | Até 2,5 s depois de um comando (`JANELA_CONTINUACAO`), o próximo vale sem o "Orion", se for um comando inteiro e bem ouvido. Perguntas e conversa ("que horas são", "obrigado") e os ⚡ nunca valem sem o "Orion" |
| "abre o Claude e o zape" / "abre o YouTube, o Instagram e o email" | O verbo do primeiro comando vale pros outros. Funciona até quando o reconhecedor engole o "e" ("abrir claude o zape") |
| "me acorda às cinco e meia e pausa" | O "e" de dentro do horário não separa nada: marca 05:30 e pausa |
| "pausa e fecha tudo" | Os comandos normais rodam primeiro e a ação perigosa fica pro fim (só uma por fala: com duas, vale a primeira e a outra fica de fora, com aviso) |
| "pausa e lá sei o quê" | Roda o que entendeu e avisa: "Não entendi a parte: lá sei o quê." |
| Enquanto ele fala: "chega", "já deu", "tá bom", "pode parar", "beleza", "ok", "entendi", "já entendi" | Cala a voz na hora, sem precisar do "Orion". A ação continua (o modo estudo abre tudo do mesmo jeito) |

### 🎵 Música e volume

| Você fala | O que o Orion faz |
|---|---|
| "tocar treino" / "toca a treino", "solta a treino", "bota minha treino", "coloca a playlist treino" | Abre o Spotify se estiver fechado e toca a playlist `treino` do `playlists.json` (vale pra toda playlist) |
| "pausar" · "continuar" | Pausa ou volta a tocar (sozinhos, são sempre a música; o contador e o pomodoro têm frase própria) |
| "próxima" / "pular", "pular essa", "próxima música" | Pula pra próxima faixa |
| "voltar" / "música anterior", "voltar a música" | Volta pra faixa anterior |
| "que música é essa?" / "o que está tocando?", "nome da música" | Fala o nome da música e o artista |
| "volume cinquenta" / "volume em trinta", "volume máximo", "volume mínimo" | Muda o volume do PC (de dez em dez) |
| "aumentar o volume" / "mais alto" · "abaixa o volume" / "mais baixo" | Sobe ou desce 10% |
| "qual é o volume?" | Fala o volume atual |
| "mudo" / "silêncio" · "tirar do mudo" / "voltar o som" | Liga ou desliga o mudo |

Quando você fala "Orion", a música e os vídeos abaixam pra 30% do volume deles e voltam ao normal quando a conversa termina.

### ⏰ Despertador, hora e data

| Você fala | O que o Orion faz |
|---|---|
| "me acorda às seis" / "despertador às sete e meia da manhã", "despertador para as dez da noite" | Marca o despertador. Vale "e quinze", "e meia" e "da manhã", "da tarde", "da noite", "da madrugada". Sem o período, ele escolhe o próximo horário que ainda não passou |
| "soneca" / "mais cinco minutos", "mais dez minutos" | Adia o despertador que está tocando |
| "quando é o despertador?" | Fala pra quando está marcado |
| "cancelar despertador" / "já acordei" | Desmarca |
| "que horas são?" · "que dia é hoje?" | Fala a hora ou a data por extenso |

Na hora marcada, ele toca a playlist (`PLAYLIST_DESPERTADOR`, ou a primeira do `playlists.json`) e sobe o volume pra pelo menos 40%. O despertador fica salvo no `orion-estado.json` e continua marcado se o Orion reiniciar.

### 📚 Estudo e código

| Você fala | O que o Orion faz |
|---|---|
| "modo estudo" / "bora estudar", "hora de estudar", "quero estudar" | Estende as telas, toca o lo-fi do `PLAYLIST_ESTUDO` e abre o Notion (`SITE_NOTION`) e o freeCodeCamp (não abre o VS Code). As telas e os sites abrem enquanto ele fala |
| "modo estudo java" / "estudar java", "bora estudar design" | O mesmo modo estudo, com o freeCodeCamp aberto direto na trilha (`TRILHAS`: JavaScript e design responsivo) |
| "pomodoro" / "modo foco" | 25 min de foco e 5 de pausa (15 depois de 4 focos), falando cada troca, com a janela "FOCO 2 de 4" |
| "pausar o pomodoro" · "continuar o pomodoro" / "voltar pro pomodoro" | Pausa e continua (também pelo botão da janela) |
| "quanto falta?" · "parar pomodoro" | Fala o tempo que falta (do pomodoro e dos contadores) ou encerra |
| "abrir organize me" / "abrir o projeto organize me" | Abre o projeto no VS Code e sobe o servidor local em `http://127.0.0.1:5500` (ou `npm run dev`, se tiver `package.json`) |
| "parar o servidor" | Desliga o servidor que ele subiu |
| "abrir o seu código" | Abre o código do próprio Orion no VS Code |
| "status dos projetos" / "status do organize me", "status do orion" | Lê o git em voz alta: branch, arquivos mudados e commits por enviar ou baixar. Só lê, nunca muda nada |
| "lê em inglês" / "lê em inglês devagar", "lê o texto" | Lê o texto que você copiou (Ctrl + C), com a voz em inglês ou em português |
| "palavra do dia" · "outra palavra" · "repete devagar" | Ensina uma palavra em inglês com significado e exemplo |
| "onde eu parei?" / "onde é que eu parei", "no que eu estava trabalhando" | Acha o projeto mexido por último na `PASTA_PROJETOS` (ou o último aberto com "abrir"), abre no VS Code e lê a mensagem do último commit. Só lê o git |
| "modo ditado" / "ativa o ditado" · "parar ditado" | O que você fala é digitado onde está o cursor (precisa do `wtype`). Nada vira comando no ditado; nunca aperta Enter. Desliga sozinho depois de 2 min sem fala |
| "como se diz bom dia em inglês?" / "traduz eu estou cansado", "como se diz" | Traduz offline e fala as duas: "Bom dia, em inglês, é:" e "good morning" na voz em inglês. Só "como se diz"? Ele pergunta "Qual frase?" |

Os projetos ficam no `PROJETOS` do `ajustes.py`: cada nome novo vira um "abrir {nome}" e um "status do {nome}".

### ⏱️ Contador

| Você fala | O que o Orion faz |
|---|---|
| "conta vinte" / "conta vinte aí", "cronometra quinze", "me avisa em dez minutos" | Conta o tempo. Número sem unidade = minutos (`UNIDADE_SEM_NOME`) |
| "conta trinta segundos" · "conta duas horas" · "conta uma hora e meia" · "me avisa em meia hora" | Segundos (até 59), minutos (até 60) e horas (até 12), com "e meia" nas horas |
| "pausar o contador" · "continuar o contador" · "cancelar o contador" | Pausa, continua ou cancela. Com mais de um: "pausar o contador dois" |
| "quanto falta no contador?" | Fala quanto falta (e se está pausado) |

Até 3 contadores ao mesmo tempo (`MAX_CONTADORES`), além do pomodoro. Cada um abre uma janela com a cara da barra DESLIGANDO do dotfiles (tema escuro, números grandes) e os botões **Pausar/Continuar** e **Cancelar** (Esc também cancela). Fechou a janela na mão = contador cancelado, com aviso. No fim, ele apita e fala "Acabou o tempo, Senhor.". Se o PC dormiu no meio, ele avisa: "Passou enquanto o computador dormia.". Sem o zenity, o contador funciona só na voz (ele avisa uma vez).

### 💻 PC

| Você fala | O que o Orion faz |
|---|---|
| "como tá o pê cê?" / "temperatura do computador", "status do computador" | Fala CPU, memória, temperatura, disco livre, há quanto tempo está ligado e a bateria |
| "print" / "tira um print", "captura de tela" | Salva a tela na pasta Imagens |
| "bloquear" / "travar a tela" | Tranca a tela |
| "suspender" ⚡ | Suspende o PC |
| "reiniciar" ⚡ | Reinicia com a mesma barra do desligar, que dá pra cancelar |
| "desligar o computador" ⚡ | Desliga com a barra do dotfiles, que dá pra cancelar |
| "faxina" / "limpar o computador" ⚠️ | Roda o `clean` do dotfiles num terminal (a senha é pedida lá) e fala quanto espaço liberou |
| "atualiza o sistema" / "atualiza o computador" ⚠️ | Roda o `upgrade` do dotfiles num terminal (apt, Flatpak e o resto; a senha é pedida lá) e, quando você fecha, fala quantos pacotes do apt foram atualizados |
| "fecha tudo" / "fecha todos os programas" ⚡ | Fecha com calma (SIGTERM) os apps do `FECHAR_TUDO`. Nunca fecha o terminal, o Orion nem a sessão |
| "testa a internet" / "teste de velocidade", "como tá a internet" | Mede e fala download, upload e ping (speedtest-cli, uns 30 s) |
| "grava a tela" / "começa a gravar" · "para de gravar" | Grava a tela com o GPU Screen Recorder e salva na pasta Vídeos, com a data e a hora no nome |
| "modo noite" · "modo dia" | Brilho do monitor em 30% e volume em 20% · brilho em 80% |
| "brilho cinquenta" · "mais brilho" · "menos brilho" | Muda o brilho do monitor externo |
| "espelhar tela" · "estender tela" · "só monitor" · "só notebook" | Muda as telas, igual ao Super+P |

### 🎮 Lazer e rotina

| Você fala | O que o Orion faz |
|---|---|
| "modo jogo" / "bora jogar" ⚠️ | Fecha o VS Code e o Chrome e abre o Minecraft |
| "modo cinema" / "hora do filme" | Pausa a música, deixa só o monitor ligado e abre o Gocine |
| "abrir filmes" · "abrir maine craft" / "entra no maine craft" | Abre o Gocine ou o Minecraft |
| "já volto" / "tô saindo", "volto já", "vou ali e já volto", "fui" ⚡ | Nesta ordem: pausa a música, **tranca** a tela e suspende (`SAIR_SUSPENDE`; `False` = só tranca). Com o despertador marcado, gravando a tela ou atualizando o sistema, ele só tranca e diz por quê. Pra voltar: uma tecla ou o mouse, e "Orion, voltei" |
| "voltei" / "cheguei" | Diz quanto tempo você ficou fora e solta a música, se ela estava tocando |
| "bom dia" · "boa tarde" | Saudação, hora, data, clima e agenda do dia |
| "boa noite" | De noite: o clima e a agenda de amanhã e o horário do despertador |
| "clima" / "previsão de amanhã", "vai chover?" | Fala o tempo agora ou amanhã |
| "agenda" / "o que tenho amanhã?" | Lê os compromissos do `agenda.json` |

### 🌐 Sites e apps

"Abre o X", "abrir o X", "entra no X", "vai no X" e "pode abrir o X". O endereço e o programa ficam fixos no `SITES` e no `APPS` do `ajustes.py`; a fala só escolhe um item da lista. O modelo de voz não conhece a maioria dos nomes em inglês, então alguns são falados do jeito que ele escreve (medido com as vozes de teste).

| Você fala | Abre |
|---|---|
| "abre o instagram" · "abre o youtube" · "abre o gemini" · "abre o claude" | Instagram · YouTube · Gemini · Claude |
| "abre o email" / "abre o gmail" | Gmail ("email" é o mais garantido: "gmail" às vezes vira "gemini") |
| "abre o chat" / "abre o chat dê pê tê" | ChatGPT |
| "abre o free code camp" | freeCodeCamp |
| "entra no zape" | WhatsApp Web (o mais fraco da lista: 3 a 4 em 10 nas medições) |
| "abre o no chão" | Notion |
| "abre o go cine" | Gocine |
| "abre o quite rabi" · "abre o link" / "abre o link dine" | O seu GitHub · o seu LinkedIn |
| "abre o meu diário" | O seu diário (um artefato do Claude) |
| "abre o vê esse code" · "abre o suporte" | VS Code · Spotify |
| "abre o terminal" · "abre as configurações" · "abre os arquivos" | Os apps do COSMIC |
| "abre o gravador" | OBS (pelo nome "OBS" ele quase nunca entendeu) |

**Fechar:** "fecha o X" / "fechar o X", "pode fechar o X". Num app, fecha o processo pelo nome exato (`processo` no `APPS`, `pkill -x`), nunca o terminal. Num site, fecha só as abas do Chrome daquele endereço do `SITES` ("fecha o YouTube" fecha as abas do youtube.com, não as do YouTube Music), pela extensão do passo 7 do [Como rodar](#-como-rodar); também vale "fecha a guia do X". "Fecha tudo" continua sendo o fecha tudo.

### 💬 Conversa

| Você fala | O que o Orion faz |
|---|---|
| "obrigado" / "valeu" | "Às ordens, Senhor." (e variações) |
| "repete" / "fala de novo" | Repete a última resposta |
| "ajuda" / "o que você sabe fazer?" | Fala um resumo e mostra a lista completa no terminal |
| "tudo bem?" · "quem é você?" · "esquece" | Responde ou deixa pra lá |
| "Orion" (sozinho) | Se você não continuar falando em 0,8 s, responde "Pode falar, Senhor." e espera o comando por 5 s |
| "Orion" + algo fora da lista | Não executa nada: responde "Não entendi." |

**Confirmação:** depois do "Confirma, Senhor?", diga **"pode"**, **"confirmo"** ou **"sim"** em até 10 s. "Não", "cancela", qualquer outra coisa ou silêncio cancelam. O "sim" é curto e às vezes não é reconhecido: "pode" e "confirmo" são os mais garantidos.

**Frase exata:** o Orion só reconhece as frases da lista, com as variações acima. "Volume cem" não existe, porque soa igual a "sim"; use "volume máximo". Se o modelo de voz não conhecer alguma palavra de um nome do `playlists.json` ou do `PROJETOS` (um nome em inglês, por exemplo), o Orion avisa ao iniciar e deixa esse comando de fora.

---

## 🧠 Como o Orion entende

```mermaid
flowchart LR
  A["Microfone<br/>parec ou arecord · 16 kHz"] --> B["Vosk offline<br/>só as frases da lista"]
  B --> C{"Orion é a 1ª palavra?<br/>confiança ≥ 0,70, ou ≥ 0,40<br/>com um comando claro"}
  C -->|sim| D["Lista fixa<br/>~4.250 frases → 74 ações"]
  C -->|não| F["Ignora em silêncio"]
  D --> G{"Ação perigosa<br/>que pede o sim?"}
  G -->|sim| H["Confirma, Senhor?<br/>gramática só de sim e não"]
  G -->|não| E["Executa<br/>Spotify, pactl, apps, systemctl"]
  H -->|pode, confirmo, sim| E
  classDef etapa stroke:#2F81F7,stroke-width:2px
  class A,B,C,D,E,G,H etapa
```

<sub>Toda fala percorre esse caminho, da esquerda pra direita. O que não bate com a lista para no Vosk (vira `[unk]`) ou na checagem do "Orion".</sub>

**Ouvir:** o `orion.py` lê o microfone padrão em pedaços de 0,125 s com o `parec` (PipeWire ou PulseAudio) ou, se ele não existir, com o `arecord`. Se existir a entrada `orion-microfone`, um filtro opcional do PipeWire que tira ruído e eco, o `parec` lê dela e avisa com "🎤 usando o Microfone limpo".

**Abaixar a música:** no meio da fala, assim que o "Orion" aparece no resultado parcial do Vosk, ele abaixa os outros sons (Spotify, vídeos) pelo `pactl` e devolve o volume no fim da conversa. O PipeWire lembra o último volume de cada programa: se a aba do vídeo fecha enquanto está abaixada, ele guarda os 30% pro Chrome e o próximo vídeo já nasce baixo. Por isso o Orion fica de olho por 30 dias, mesmo depois de religar (fica guardado no `orion-estado.json`): um som novo daquele programa que nasce exatamente no volume abaixado volta ao normal, e um "Orion" em cima de um som preso não abaixa mais (de 30% pra 9%). Se o navegador ficou baixo de antes desta correção, veja as Pegadinhas. E tem a rede de segurança: ao ligar e de minuto em minuto (parado e sem nada abaixado), ele lê a memória de volumes do PipeWire (`~/.local/state/wireplumber/stream-properties`) e conserta qualquer programa guardado **exatamente** no volume que ele abaixa (o navegador, um jogo, a própria voz), venha de onde vier: o som que estiver tocando volta pra 100% na hora, e a memória é consertada com 1 segundo de silêncio com a mesma chave. Um volume que você escolheu fica como está; só um programa que você deixou em exatamente 30% pelo `pactl` é confundido com preso.

**Reconhecer:** o Vosk recebe a lista de frases possíveis (os comandos com e sem "Orion" na frente) e só pode responder uma delas. Falando livre, o modelo pequeno de português erra cerca de 1 em cada 3 palavras no teste do Common Voice, segundo a [página de modelos do Vosk](https://alphacephei.com/vosk/models); presa à lista, ele só precisa escolher entre frases conhecidas. Enquanto espera um "sim", ele troca pra uma gramática pequena, só de sim, não e algumas "iscas" (palavras parecidas com "sim", como "assim" e "cinco", que só cancelam). Com a lista grande, um "sim" curto virava "cinco" ou "saindo".

**Ativar:** "Orion" precisa ser a **primeira** palavra reconhecida da fala: em "pausar, Orion", por exemplo, nada acontece. Com confiança de pelo menos `CONFIANCA_MINIMA` (0,70), ele ativa direto. Um "Orion" mais fraco (a partir de 0,40) também vale quando o resto é um comando completo da lista, com cada palavra bem ouvida (0,80), na mesma fala ou na fala seguinte, até 3 s depois (quando você dá uma pausa depois do "Orion"). Medido com 960 falas sintéticas em 5 vozes, isso subiu os acertos de 61% pra 83% sem ruído e de 35% pra 80% com ruído leve, sem nenhum disparo falso a mais em 150 frases comuns. Depois, o nome mudou de "Íris" pra "Orion": "Íris" começa com vogal e soa como "isso" e "e", e dito sozinho saía forte só em 15 de 30 vezes. Num teste com 19 nomes (8 comandos, 5 vozes e 3 níveis de ruído), "Orion" ativou em 87% das vezes (a "Íris", 82%), saiu forte sozinho 29 de 30 vezes e não deu nenhum comando falso nas 150 frases comuns. Frases que começam parecido ("Oriente…", "Horário…") ainda podem acordar ele.

**Não atropelar:** depois de um "Orion" sozinho, ele espera 0,8 s antes do "Pode falar, Senhor.". Se você já está falando o comando, ele não interrompe e não joga fora o que você disse.

**Fim rápido:** o Vosk só entrega a fala quando decide que ela acabou, e com as frases do contador ("vinte minutos", "pausar o contador") ele passou a esperar até 1,6 s depois de "volume trinta" ou "pausar", achando que ainda vinha mais. Agora, se o resultado parcial já é "Orion" + um comando do `SEM_FEEDBACK` inteiro, parado e com o microfone quieto por 0,5 s (`FIM_RAPIDO`), o Orion fecha a fala na hora. Medido com as vozes de teste: "volume trinta" fecha em 0,75 s (era 1,62) e "pausar" em 0,81 s (era 1,44). Ele agiu em 62 falas e acertou as 62; em 1.280 falas de conversa, não agiu nenhuma vez. Com barulho no microfone, fica tudo como antes.

**Janela de continuação:** até 2,5 s depois de um comando que rodou, a próxima fala vale sem o "Orion", se for uma lista de comandos inteiros com cada palavra bem ouvida. Não valem os ⚡, as perguntas e a conversa (`FORA_DA_JANELA`), nem fala que começa com "o" ou "a" (conversa normal).

**Executar:** o resto da frase vai pra função `interpretar()`, que compara com a lista fixa e devolve uma ação ou nada. Cada ação chama o seu módulo: o Spotify recebe `OpenUri`, `Play`, `Pause`, `Next` e `Previous` pelo [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/), o volume vai pelo `pactl` e os programas abrem com uma lista fixa de argumentos.

**Emendar:** "pausa a música e abre o YouTube" vira dois comandos. A fala é dividida procurando os pedaços que são frases da lista, sempre preferindo a divisão com menos palavras sobrando, e os conectores ("e", "depois", "em seguida", "também"...) só contam entre dois comandos. Por isso o "e" de "cinco e meia" não separa nada. Pedaço sem verbo depois de um comando ("…e o zape") usa o verbo do comando anterior, só se o resultado for uma frase da lista. Como o "e" curtinho às vezes some no reconhecimento, um pedaço que começa com "o" ou "a" logo depois de um comando também vale. Pedaço que sobra sem conector do lado vira "Não entendi" pra fala inteira: sem essa regra, "Orion, que filme a gente vai ver hoje?" virava agenda + "vai chover". O Vosk aceita frases emendadas sem mudar nada, porque monta a gramática como pares de palavras que voltam pro começo depois de cada frase (conferido no código do vosk-api).

**Calar a voz:** enquanto ele fala, um terceiro reconhecedor, bem pequeno, só procura as frases de parar ("chega", "já entendi"...) no microfone. Ele tem "iscas" com as palavras que o próprio Orion fala ("achei", "abrindo", "Senhor"...): sem elas, o "achei" da voz dele virava "chega" e ele se calava sozinho. Medido sem o filtro de eco, no volume máximo: a voz do Orion se interrompeu 0 vezes em 178 respostas, e outra voz falando a frase de parar calou ele em 52 de 64 (46 de 48 sem a voz mais robótica). Com o filtro `orion-microfone`, a voz dele nem chega no reconhecedor.

**Falar livre (ditado e tradução):** no ditado e na frase da tradução, quem ouve é um reconhecedor sem lista, criado só nessa hora. Ele acerta bem menos (ver [Testes](#-testes)), por isso nada do que ele ouve vira comando: no ditado vira texto digitado e na tradução vira a frase traduzida. Pra sair do ditado, uma gramática pequena só com o "parar ditado" ouve junto, e o texto digitado é cortado onde o pedido começou. No "como se diz bom dia em inglês?" numa fala só, a gramática reconhece o "como se diz" e o áudio da mesma fala é ouvido de novo pelo reconhecedor livre, pra pegar o "bom dia".

**Falar:** a resposta sai pela Kokoro, que gera o áudio no próprio PC, só com o processador. Ela fala frase por frase: enquanto uma toca, a próxima já está sendo gerada (o "Modo estudo, Senhor." começa em 0,4 s, antes 1,4 s). Cada frase curta gerada fica guardada em `~/.cache/orion/falas` (até 300, as mais antigas saem), e da segunda vez em diante sai na hora. A Kokoro carrega junto com o Vosk na largada. Uma fala de cada vez: se o contador acaba enquanto ele fala, o aviso espera. Os comandos agem antes de falar (o navegador abre enquanto ele diz "Abrindo o YouTube") e o modo estudo arruma as telas e os sites durante a fala. Sem a pasta `kokoro/`, ele usa o espeak-ng; sem nada, só bipe e texto no terminal.

---

## 🔒 Segurança

| Regra | Como o código garante |
|---|---|
| A voz nunca vira comando de terminal | O texto só passa pela `interpretar()`, que compara a frase com a lista fixa. Nenhum comando é montado a partir do que foi dito e nada roda com `shell=True` |
| Endereços fixos | Os sites e apps (`SITES` e `APPS`) e o endereço do clima ficam no `ajustes.py`. A fala só escolhe *qual* abrir; um teste confere que toda frase de "abrir" aponta pra uma chave dessa lista, com `https://` |
| Ação perigosa com freio | Modo jogo, faxina e atualizar o sistema só rodam com "pode", "confirmo" ou "sim" em até 10 s. Desligar, reiniciar, suspender, fecha tudo e "já volto" (`SEM_CONFIRMAR`) rodam sem o "sim", mas só com o "Orion" bem ouvido (0,70) e cada palavra do comando com 0,80; nunca pelo "Orion" fraco nem pela janela de continuação; um por fala, sempre o último; e pedir de novo nos 10 s seguintes é ignorado. Desligar e reiniciar ainda passam pela barra que dá pra cancelar. Medido em 1.280 falas de conversa: 1 disparo (uma voz de teste com ruído ouviu "Orion, bom dia a todos, sejam bem-vindos ao programa" como "Orion, fecha todos os programas", com 0,87 de confiança, a mesma de um "fecha tudo" de verdade). Quem quiser o "sim" de volta no fecha tudo tira o `"fechar_tudo"` do `SEM_CONFIRMAR` |
| "Fecha o X" só fecha o que está na lista | App: `pkill -x` com o nome exato do `processo` no `APPS` (nunca `-f`, nunca o terminal nem os protegidos). Aba: a extensão só fecha aba `http`/`https` com o mesmo host do `SITES` (sem o `www.`) e o caminho dele; o resto ("chrome://", outro site) nunca |
| A extensão não roda comando | O `abas.py` manda pra ponte só `{"host", "caminho"}` tirados do `ajustes.py`, conferidos de novo na ponte e na extensão. A ponte só escuta num socket `0600` em `$XDG_RUNTIME_DIR` (só o seu usuário), e o Chrome só deixa a extensão de ID fixo abrir a ponte |
| "Já volto" tranca antes de suspender | Pausa, tranca (`loginctl lock-session`) e só suspende se o trancar deu certo. O COSMIC também tranca antes de dormir |
| O ditado só digita | No ditado, o texto vai pro `wtype` como texto: nunca vira comando e caracteres de controle (Enter, Tab) são tirados antes. Só "parar ditado" sai, e 2 min sem fala desligam |
| Fechar com calma | O "fecha tudo" manda SIGTERM (nunca `kill -9`), um app por vez. Terminal, Python, shell e sessão estão numa lista de protegidos e nunca fecham, mesmo se forem postos no `FECHAR_TUDO` |
| Desligar e reiniciar com saída | Os dois passam pela barra do `desligar-hacker.sh` do dotfiles, que dá pra cancelar antes do fim |
| O git é só leitura | O "status dos projetos" e o "onde eu parei?" só rodam `git status` e `git log` (com `GIT_OPTIONAL_LOCKS=0`, que nem a trava do git cria); nunca fazem commit, pull ou push |
| A senha não passa pelo Orion | A faxina e a atualização abrem o `clean` e o `upgrade` num terminal visível e o `sudo` pede a senha lá, pra você |
| Só toca playlist do arquivo | A URI é conferida (`spotify:playlist:` + 22 caracteres); um ID que ainda é `ID_AQUI` é recusado com aviso |
| O áudio fica no PC | O Vosk, a Kokoro e o tradutor rodam local. O Orion só usa a rede no clima, no [wttr.in](https://wttr.in) (leva só o nome da cidade do `ajustes.py`), e no teste de internet, quando você pede |
| Servidor só no seu PC | O servidor do "abrir organize me" escuta em `127.0.0.1`, não aparece pra rede |
| Dá pra testar sem medo | `--dry-run` simula desligar, reiniciar, suspender, bloquear, telas, brilho, modo jogo e fecha tudo (não fecham nada), faxina (`clean -n`) e atualização (só lista o que tem); `--ouvir` mostra o que ouviu e não executa nada |
| Um Orion por vez | Uma trava em `$XDG_RUNTIME_DIR/orion.lock` faz a segunda cópia sair com "O Orion já está rodando." |
| Seus dados fora do git | `agenda.json`, `orion-estado.json` e `orion.log` estão no `.gitignore` |

```mermaid
stateDiagram-v2
  direction LR
  Parado --> Confirmando: modo jogo, faxina ou atualizar
  Confirmando --> Executando: "pode", "confirmo" ou "sim" em até 10 s
  Confirmando --> Parado: "não", outra frase ou 10 s de silêncio
  classDef estado stroke:#2F81F7,stroke-width:2px
  class Parado, Confirmando, Executando estado
```

<sub>Borda azul = estado do Orion numa ação perigosa que pede o "sim". Com `--dry-run`, o "Executando" só mostra o que faria, sem executar. Os 10 s contam a partir do fim da pergunta. Os ⚡ vão direto pro "Executando", só com o "Orion" e o comando bem ouvidos.</sub>

---

## 🩺 Quando o Orion não te ouve

**1. O microfone está chegando?** Rode `python3 nivel.py` e fale por 5 s. Quando o assistente "ficou surdo" durante o desenvolvimento, o `nivel.py` mostrou pico 0 o tempo todo: era o microfone mandando silêncio, não o assistente.

| `nivel.py` enquanto você fala | O que quer dizer | O que fazer |
|---|---|---|
| `pico` perto de 0 o tempo todo | O áudio não chega: microfone mudo ou entrada errada | Tecla de mutar o microfone, trocar a entrada em Configurações → Som, ou `pactl set-source-mute @DEFAULT_SOURCE@ 0` |
| `pico` = 32767 | O som está estourando | Baixar o volume de entrada e desligar a amplificação |
| `pico` na casa dos milhares | Microfone ok | Seguir pro passo 2 |

**2. Ele entende você?** Rode `.venv/bin/python orion.py --ouvir`. Cada fala aparece com a confiança de cada palavra e se ativaria o Orion, com um contador de ativações; nada é executado.

| O que aparece no `--ouvir` | O que quer dizer | O que fazer |
|---|---|---|
| Nada | O áudio não chega | Voltar pro passo 1 |
| `[unk]` | Ouviu som, mas a frase não bate com a lista | Falar uma frase da lista ("tocar", não "toca") |
| `orion(0.55) ...` sem `→ ATIVARIA` | Entendeu "Orion", mas fraco, e o resto não foi um comando claro | Falar o comando inteiro de uma vez ou baixar o `CONFIANCA_MINIMA` |
| `→ ATIVARIA` quando você falou outra palavra ("Eris", "ir") | Falso disparo | Subir o `CONFIANCA_MINIMA` |
| A confirmação cancela mesmo dizendo "sim" | O "sim" curto não foi reconhecido | Responder "pode" ou "confirmo" |

**Os ajustes** ficam no `ajustes.py`. Os principais:

| Ajuste | Padrão | Pra que serve |
|---|---|---|
| `NOME` | `"Orion"` | O nome e a palavra que ativa. Precisa existir no modelo do Vosk; as falas são no masculino |
| `CONFIANCA_MINIMA` | `0.70` | Confiança mínima do "Orion" (0 a 1) |
| `CONFIANCA_COM_COMANDO` · `CONFIANCA_DO_COMANDO` | `0.40` · `0.80` | "Orion" mais fraco que ainda vale, se o comando vier claro (cada palavra com pelo menos 0,80) |
| `JANELA_NOME_FRACO` · `ESPERA_CONTINUAR` | `3.0` · `0.8` | Até quando o comando pode vir depois de um "Orion" fraco · quanto ele espera antes do "Pode falar" |
| `ESPERA_COMANDO` | `5.0` | Segundos esperando o comando depois de um "Orion" sozinho |
| `ESPERA_CONFIRMA` | `10.0` | Segundos pra responder na confirmação |
| `SEM_CONFIRMAR` · `TRAVA_SEM_CONFIRMAR` | desligar, reiniciar, suspender, fecha tudo, já volto · `10.0` | Os ⚡, que rodam sem o "sim" (tirar um da lista = ele volta a perguntar) · segundos em que pedir de novo é ignorado |
| `SEM_FEEDBACK` · `FIM_RAPIDO` | pausar, continuar, próxima, voltar, volume, mudo, brilho · `0.5` | Comandos que ficam calados quando dão certo · segundos de parcial parado e microfone quieto pra fechar a fala deles sem esperar o Vosk (`0` desliga) |
| `JANELA_CONTINUACAO` · `FORA_DA_JANELA` | `2.5` · perguntas e conversa | Segundos em que o próximo comando vale sem o "Orion" (`0` desliga) · o que nunca vale sem ele |
| `MAX_EMENDADOS` | `8` | Comandos numa fala só; acima disso, faz os primeiros e avisa |
| `CACHE_FALAS` · `CACHE_ATE` | `300` · `120` | Quantas falas guardar em `~/.cache/orion/falas` (`0` desliga) · só frases até tantas letras |
| `TEMPOS` | `False` | Mede o tempo de cada comando no `orion.log` (o mesmo que `ORION_TEMPOS=1`) |
| `MICROFONE_LIMPO` | `"orion-microfone"` | Entrada do filtro de ruído e eco do PipeWire; se ela não existir, o Orion usa o microfone padrão |
| `ABAIXAR_MUSICA` · `FATOR_ABAIXAR` | `True` · `0.3` | Abaixa a música pra 30% enquanto o Orion te ouve |
| `INTERROMPER` · `CONFIANCA_PARAR` | `True` · `0.60` | Calar a voz com "chega", "já entendi"... e a confiança mínima da frase de parar (0,75 perdia mais "ok" e "tá bom") |
| `SITES` · `APPS` | 12 sites · 7 apps | O que o "abre o X" abre: endereço ou programa fixo, nome falado e como o Orion fala. No app, `processo` é o nome exato que o "fecha o X" fecha (sem ele, o app não fecha) |
| `FECHAR_TUDO` | VS Code, Chrome, Firefox, Spotify, OBS, Discord, Arquivos, Configurações | Os apps do "fecha tudo" (nome falado → processo) |
| `DITADO_SILENCIO` | `120` | Segundos sem fala até o ditado desligar sozinho |
| `TRADUCAO` | `traducao/translate-pt_en-1_9` | Pasta do modelo de tradução pt → en |
| `GRAVAR_OPCOES` | `-w portal -restore-portal-session yes -f 30` | Opções do GPU Screen Recorder (tela pelo portal do COSMIC, 30 quadros por segundo, sem áudio) |
| `VOZ_KOKORO` | `"pm_alex"` | Voz da Kokoro (masculina; `"pf_dora"` é a feminina); `None` usa o espeak-ng |
| `CIDADE` | `""` | Cidade do clima, ex. `"Recife"`; vazio = o wttr.in descobre pela sua internet |
| `PROJETOS` · `PASTA_PROJETOS` | `organize me` · `~/Documents/projetos` | Projetos do "abrir", do "status" e do "onde eu parei?" |
| `POMODORO_FOCO` · `POMODORO_PAUSA` | `25` · `5` | Minutos do pomodoro |
| `FRASES_CONTADOR` · `UNIDADES_DE_TEMPO` · `UNIDADE_SEM_NOME` | "conta {}", "cronometra {}"... · segundo, minuto, hora · `"minuto"` | Como pedir o contador, as unidades (como se fala, quanto vale, até que número) e o que vale o número sozinho. Jeito novo de pedir ou unidade nova = uma linha |
| `MAX_CONTADORES` · `JANELA_CONTADOR` | `3` · `True` | Contadores ao mesmo tempo · a janela do zenity (`False` = só a voz) |
| `SAIR_SUSPENDE` | `True` | O "já volto" suspende depois de trancar (`False` = só tranca) |
| `PLAYLIST_ESTUDO` · `SITE_NOTION` · `SITE_ESTUDO` | lo-fi · a sua página do Notion · freeCodeCamp | O que o modo estudo toca e abre (o "abre o Notion" abre a mesma página) |
| `TRILHAS` | java (JavaScript) · design (design responsivo) | O "modo estudo java": nome falado → curso do freeCodeCamp. Trilha nova = uma linha |
| `BRILHO_NOITE` · `VOLUME_NOITE` | `30` · `20` | O que o "modo noite" faz |
| `PLAYLIST_DESPERTADOR` | `None` | Playlist do despertador; `None` = a primeira do `playlists.json` |
| `MINECRAFT_CMD` · `CODE_CMD` · `SPOTIFY_CMD` | `None` | Força o comando que abre cada app; `None` descobre sozinho (deb, Flatpak ou Snap) |
| `DOTFILES` | `~/dotfiles` | Onde estão a barra de desligar, o `escolher-telas.sh`, o `clean` e o `upgrade` |

---

## ⚙️ Tecnologias usadas

- [Python 3](https://docs.python.org/pt-br/3/): o Orion inteiro, só com a biblioteca padrão além do Vosk e da Kokoro
- [Vosk](https://alphacephei.com/vosk/): reconhecimento de voz offline, preso às frases da lista
- [vosk-model-small-pt-0.3](https://alphacephei.com/vosk/models): modelo de português de 31 MB, baixado à parte (fica fora do repositório)
- [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx): a voz neural do Orion, rodando local no processador; o modelo (cerca de 120 MB) também é baixado à parte
- [espeak-ng](https://github.com/espeak-ng/espeak-ng) (opcional): voz de reserva quando a Kokoro não está instalada
- [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/) via [`dbus-send`](https://dbus.freedesktop.org/doc/dbus-send.1.html): o padrão do Linux pra controlar players de música
- [`pactl`](https://manpages.ubuntu.com/manpages/noble/man1/pactl.1.html): volume, mudo e abaixar a música (PipeWire ou PulseAudio)
- [`parec`](https://manpages.ubuntu.com/manpages/noble/man1/pacat.1.html) ou `arecord`: leem o microfone padrão em 16 kHz, mono
- [`ddcutil`](https://www.ddcutil.com/) (opcional): brilho do monitor externo pelo DDC/CI
- `cosmic-screenshot` e `cosmic-term`: o print e o terminal da faxina, que já vêm no COSMIC
- [`wl-paste`](https://github.com/bugaevc/wl-clipboard) (opcional): lê o texto copiado pro "lê em inglês"
- [`wtype`](https://github.com/atx/wtype) (opcional): digita o ditado no Wayland (o COSMIC tem o protocolo de teclado virtual que ele usa)
- [GPU Screen Recorder](https://git.dec05eba.com/gpu-screen-recorder/about/) (opcional): grava a tela pelo portal do COSMIC
- [speedtest-cli](https://github.com/sivel/speedtest-cli) (opcional): o teste de internet
- [CTranslate2](https://github.com/OpenNMT/CTranslate2) e [SentencePiece](https://github.com/google/sentencepiece) com o modelo pt → en do [Argos Translate](https://github.com/argosopentech/argos-translate) (opcional): tradução offline, sem o PyTorch
- [`loginctl` e `systemctl`](https://www.freedesktop.org/software/systemd/man/latest/): bloquear, suspender, reiniciar e desligar
- [wttr.in](https://github.com/chubin/wttr.in): previsão do tempo em JSON, sem cadastro nem chave
- [zenity](https://gitlab.gnome.org/GNOME/zenity) (opcional, já vem no Pop!_OS): a janela do contador e do pomodoro, com o tema escuro da barra do dotfiles
- [Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) do Chrome (opcional): a extensão local que fecha as abas do "fecha o YouTube"
- [XDG Autostart](https://specifications.freedesktop.org/autostart-spec/latest/): liga o Orion sozinho no login

---

## 🚀 Como rodar

Pré-requisitos: Linux com PipeWire ou PulseAudio (testado no Pop!_OS 24.04 com COSMIC), [Python 3](https://www.python.org/downloads/) com `venv`, o [Spotify pra Linux](https://www.spotify.com/br-pt/download/linux/) (deb, Snap ou Flatpak) e um microfone.

**1. Instalar o Orion e o reconhecimento de voz:**

```bash
git clone https://github.com/briandevbr/Orion.git ~/orion
cd ~/orion
python3 -m venv .venv
.venv/bin/pip install vosk kokoro-onnx
curl -LO https://alphacephei.com/vosk/models/vosk-model-small-pt-0.3.zip
python3 -m zipfile -e vosk-model-small-pt-0.3.zip . && mv vosk-model-small-pt-0.3 modelo && rm vosk-model-small-pt-0.3.zip
```

**2. Baixar a voz Kokoro** (cerca de 120 MB, fica na pasta `kokoro/`):

```bash
mkdir -p kokoro
curl -L -o kokoro/kokoro-v1.0.int8.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
curl -L -o kokoro/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

**3. Sua playlist:** no Spotify, abra a playlist → **···** → **Compartilhar** → **Copiar link da playlist**. O ID é o trecho entre `/playlist/` e o `?`. Coloque no `playlists.json` assim: `"treino": "spotify:playlist:SEU_ID"`.

**4. Sua agenda e sua cidade (opcional):**

```bash
cp agenda.exemplo.json agenda.json
```

Edite o `agenda.json` com os seus compromissos e, se quiser, ponha a sua cidade no `CIDADE` do `ajustes.py`.

**5. Rodando, do teste mais seguro pro mais completo:**

```bash
python3 nivel.py                     # o microfone está chegando?
.venv/bin/python orion.py --ouvir     # ele entende você? (não executa nada)
.venv/bin/python orion.py --dry-run   # tudo valendo, mas o que mexe no PC só é simulado
.venv/bin/python orion.py             # pra valer
```

Ao iniciar aparece `Orion pronto (data hora) | modo: ... | playlists: treino` e ele fala "Orion pronto, Senhor.". A partir daí é só falar "Orion, ...". Pra sair, **Ctrl + C**.

**Programas que algumas funções usam** (o Orion avisa por voz quando falta um):

| Função | Programa | Como conferir |
|---|---|---|
| Volume, mudo, abaixar a música | `pactl` | Já vem com o PipeWire |
| Print e terminal da faxina | `cosmic-screenshot`, `cosmic-term` | Já vêm no COSMIC |
| "Lê em inglês" | `wl-paste` | `sudo apt install wl-clipboard` |
| Brilho e modo noite | `ddcutil` | `sudo apt install ddcutil` e DDC/CI ligado no menu do monitor |
| Abrir projeto, "onde eu parei?" | VS Code (`code`) | deb, Flatpak ou Snap |
| Modo ditado | `wtype` | `sudo apt install wtype` |
| Testa a internet | `speedtest-cli` | `.venv/bin/pip install speedtest-cli` |
| Como se diz… em inglês? | `ctranslate2`, `sentencepiece` e o modelo pt → en | Passo 6 abaixo |
| Grava a tela | GPU Screen Recorder | `flatpak install flathub com.dec05eba.gpu_screen_recorder` |
| "Abre o gravador" | OBS | `sudo apt install obs-studio` ou o Flatpak `com.obsproject.Studio` |
| Desligar, reiniciar, telas e faxina | dotfiles em `~/dotfiles` | Muda o caminho no `DOTFILES` do `ajustes.py` |
| Janela do contador e do pomodoro | `zenity` | Já vem no Pop!_OS (`zenity --version`) |
| "Fecha o YouTube" (abas) | Google Chrome + a extensão do Orion | Passo 7 abaixo |

```bash
which pactl wl-paste ddcutil cosmic-screenshot cosmic-term code loginctl wtype zenity
```

**6. Tradução offline (opcional):** o modelo pt → en do Argos Translate (70 MB pra baixar, 80 MB na pasta) vai pra pasta `traducao/`, que fica fora do git.

```bash
.venv/bin/pip install ctranslate2 sentencepiece
mkdir -p traducao
curl -L -o traducao/pt_en.zip https://argos-net.com/v1/translate-pt_en-1_9.argosmodel
python3 -m zipfile -e traducao/pt_en.zip traducao/ && rm traducao/pt_en.zip
ls traducao/translate-pt_en-1_9   # tem que aparecer: model  sentencepiece.model ...
```

**7. Fechar abas pela voz (opcional):** o "Orion, fecha o YouTube" fecha as abas do Chrome por uma extensão que fica no próprio repositório. Uma vez só:

```bash
bash extensao-chrome/instalar.sh
```

Ele registra a ponte no Chrome e mostra o caminho da extensão. Depois, no Chrome: abra `chrome://extensions`, ligue o **Modo do desenvolvedor** (canto de cima, à direita), clique em **Carregar sem compactação** e escolha a pasta `extensao-chrome/extensao`. O ID tem que ser `jcghicacjacfbcoejihcabgnfkbakgaa`. Sem a extensão (ou com o Chrome fechado), o Orion avisa e não fecha nada.

**Pegadinhas:**
- `python3 -m venv` reclamando de `ensurepip`: falta um pacote do sistema, `sudo apt install python3-venv`.
- Sem a pasta `kokoro/`, a voz cai pro espeak-ng (mais robótica). Sem ele também, o Orion só apita.
- `nivel.py` com pico 0: veja [Quando o Orion não te ouve](#-quando-o-orion-não-te-ouve).
- O despertador só toca com o PC ligado e o Orion rodando: com o PC suspenso, ele não acorda sozinho. Por isso o "já volto" não suspende com o despertador marcado.
- Suspenso, o PC não ouve a voz: acorda com uma tecla ou o mouse, e aí é "Orion, voltei".
- Um programa baixo e o resto normal (o navegador, um jogo, a voz do Orion): o Orion conserta sozinho em até 1 minuto, se o volume ficou preso no nível que ele abaixa ("o PipeWire tinha guardado o volume abaixado; voltou ao normal" no terminal). `grep -E '"channelVolumes":\[0\.(02[67]|0007)' ~/.local/state/wireplumber/stream-properties` mostra quem está preso. Pra consertar na mão, com o programa tocando som: `pactl -f json list sink-inputs | python3 -c 'import json,sys; [print(s["index"]) for s in json.load(sys.stdin) if (v := [c["value"] for c in s["volume"].values()]) and all(abs(x - 19660) <= 700 or abs(x - 5898) <= 700 for x in v)]' | xargs -r -I{} pactl set-sink-input-volume {} 100%`. Se o programa aparece com outro volume (ex.: 50%), não foi o Orion: confira o volume dentro do próprio programa (o player do YouTube, por exemplo).
- O clima precisa de internet. Sem ela, o "bom dia" pula o clima e o "Orion, clima" avisa.
- Ditado: o reconhecedor livre do modelo pequeno erra bastante (veja os números em [Testes](#-testes)). Serve pra rascunho, não pra texto final.
- Gravar a tela: na primeira vez, o COSMIC abre uma janela pra você escolher a tela. Depois o gravador lembra.

**Ligar sozinho no login:**

```bash
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/orion.desktop <<EOF
[Desktop Entry]
Type=Application
Name=Orion
Comment=Assistente de voz local
Exec=$HOME/orion/.venv/bin/python $HOME/orion/orion.py
Terminal=false
X-GNOME-Autostart-enabled=true
EOF
```

Iniciado pelo login, sem terminal, o Orion escreve tudo no `orion.log`. Pra parar: `pkill -f orion.py`. Pra tirar do login: `rm ~/.config/autostart/orion.desktop`.

---

## 🧪 Testes

```bash
bash testes/rodar-testes.sh
```

São 464 testes que rodam em um minuto e pouco e não mexem no PC. O `rodar-testes.sh` fecha o `PATH` dos testes: só entram os programas falsos de `testes/falsos/bin` e alguns básicos (`bash`, `git`, `cat`...). O `systemctl`, o `pactl`, o `dbus-send` (Spotify), o `ddcutil` e os outros falsos só anotam o que receberam, e nada instalado no seu PC (Minecraft, Spotify, `wl-paste`) é chamado. Um relógio falso testa o despertador e o pomodoro sem esperar, e um servidor local falso responde no lugar do wttr.in. No fim, o teste confere se o modelo do Vosk conhece todas as palavras das frases e se a voz gera áudio.

Os falsos seguem a mesma ideia: o `wtype` anota o texto que seria digitado, o `speedtest-cli` devolve uma medição pronta, o `gpu-screen-recorder` só cria o arquivo quando recebe o sinal de parar e o `obs`, o `cosmic-files` e o `cosmic-settings` só anotam que foram abertos. No ditado e na tradução, o reconhecedor livre é trocado por um falso que devolve textos prontos, com o tempo de cada palavra. O `zenity` falso guarda o texto e a barra da janela do contador e sabe "clicar" em Pausar ou Cancelar; o relógio falso pula horas (e simula o PC dormindo) sem esperar. No "fecha o YouTube", a ponte de verdade (`ponte.py`) conversa com um Chrome falso, e a regra da extensão (`combina.js`) roda no Node, se ele estiver instalado. Nada suspende, desliga ou fecha de verdade.

**Medido com vozes sintéticas** (3 vozes naturais da Kokoro e 2 robóticas do espeak, sem ruído e com ruído leve). Não é a sua voz, então trate como estimativa. O Vosk sorteia um ruído mínimo no cálculo do áudio (o *dither* do Kaldi), então a mesma fala pode mudar de uma rodada pra outra; por isso alguns números são uma faixa de 3 rodadas. "Anterior" = a versão de antes do contador, do "já volto" e do "fecha o X", medida do mesmo jeito:

| O que | Resultado |
|---|---|
| Conversa sem "Orion" virando comando | 0 de 600 (anterior: 0 de 600) |
| "Orion" + frase que não é comando virando comando | 1 de 80 (anterior: 1 de 80) |
| Pior caso: "Orion" + conversa ("Orion, vai chover hoje?") | 55 de 600 (anterior: 55 de 600) |
| Conversa logo depois de um comando, sem "Orion" (janela de continuação) | 8 de 600: 5 são "vamos jogar bola…" virando modo jogo, que ainda pede o "sim" |
| Comando ⚡ (sem "sim") disparado por conversa | 1 de 1.280 (veja [Segurança](#-segurança)) |
| Comandos que já existiam (740 falas: música, PC, sites, emendados) | 564 a 571 certos (anterior: 577 a 579). O 1% a menos veio das frases novas do contador e do "fecha o X" |
| Contador ("conta vinte", "conta trinta segundos", "me avisa em dez minutos"…) | Vozes naturais: 42 de 42 sem ruído, 41 de 42 com ruído. Robóticas: 30 de 56 |
| "Já volto" e variações | Vozes naturais: 18 de 18 sem ruído, 15 de 18 com ruído |
| Ditado: palavras certas | Vozes naturais: 89% a 100%. Robóticas: 13% a 90% |
| "parar ditado" sozinho, com "Orion" antes ou colado no fim do texto | 23 de 30 (vozes naturais: 18 de 18) |
| Ditado ou conversa parando o ditado sem ninguém pedir | 0 de 380 |
| "Como se diz… em inglês?" numa fala só, com a frase certa | Vozes naturais: 15 de 15 sem ruído, 5 de 15 com ruído. Robóticas: 1 de 20 |
| Comandos novos (onde eu parei, ditado, internet, atualizar, fecha tudo, gravar, tradução) | 68 de 90 (vozes naturais: 53 de 54) |

**Tempo de resposta**, do fim da sua fala até cada coisa acontecer. Medido com o `orion.py --dry-run` ouvindo um WAV no lugar do microfone, programas falsos, um `paplay` que espera o tempo real do áudio e a Kokoro de verdade presa em 2 núcleos; mediana de 3. "1ª vez" = frase que ainda não estava no cache de falas:

| Comando | Anterior | Agora | O que mudou |
|---|---|---|---|
| "pausar" | 3,22 s | **0,80 s** | Calado quando dá certo e fim rápido (o Vosk fecha a fala em 0,77 s) |
| "próxima" | 3,27 s | **0,97 s** | Calado quando dá certo |
| "volume trinta" | 4,02 s | **0,62 s** | Calado quando dá certo e fim rápido |
| "abre o YouTube" | 3,43 s (navegador abre em 2,37 s) | **2,83 s**, 1ª vez 3,28 s (navegador em 0,00 s) | Abre antes de falar; a fala sai do cache |
| "modo estudo" | 18,03 s (1ª ação em 6,37 s) | **15,35 s**, 1ª vez 17,01 s (1ª ação em 0,00 s) | Telas e sites durante a fala; fala frase por frase (começa em 0,40 s, antes 1,44 s); cache |
| "tocar principal" | 3,96 s (música em 2,91 s) | **3,24 s** (música em 2,23 s), 1ª vez 4,06 s | A fala sai do cache |
| Largada, até o "Orion pronto" | 1,48 a 1,68 s | **1,25 a 1,30 s** | A Kokoro carrega junto com o Vosk |

Testado e deixado de fora: repetir as frases rápidas na gramática também fazia o Vosk fechar a fala mais cedo, mas custou 18 acertos em 740 e 3 falsos disparos a mais. E o "fechar a aba do X" saiu da lista porque o "aba do" roubava o "abre o" (os acertos do "abre o X" caíram de 166 pra 156 em 200).

---

## 🤝 Contribuindo

Projeto pessoal, sem processo de contribuição externa no momento. Ideias e bugs são bem-vindos via [issues](https://github.com/briandevbr/Orion/issues).

---

## 📄 Licença

Distribuído sob a licença [MIT](./LICENSE): use, estude e adapte à vontade, mantendo o aviso de copyright. Os modelos de voz não vêm no repositório: o do Vosk e o da Kokoro são baixados à parte e seguem a licença Apache 2.0 dos autores deles. O modelo de tradução (OPUS-MT, empacotado pelo Argos Translate) também é baixado à parte e segue a licença CC-BY 4.0. O banner do cabeçalho foi feito pro projeto e segue a mesma licença MIT.

---

<div align="center">
  <sub>Feito por <a href="https://github.com/briandevbr">David Brian</a> · assistente de voz local no Pop!_OS</sub>
</div>
