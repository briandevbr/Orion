<div align="center">

# 🎙️ Orion

> 🌐 Read this in [English](./README.en.md)

<a href="#-segurança"><img src="./assets/banner-terminal.svg" width="640" alt="Terminal animado rodando python iris.py --dry-run. As linhas aparecem uma a uma: Orion pronto (20/12 23:08) | modo: dry-run | playlists: treino; comando: desligar; Confirma? Diga sim ou não.; confirmado; [dry-run] aqui eu rodaria: systemctl poweroff (NÃO executado)."/></a>

[![Stack](https://skillicons.dev/icons?i=python,linux)](#️-tecnologias-usadas)

[![Status](https://img.shields.io/badge/status-em%20evolu%C3%A7%C3%A3o-orange?style=flat-square)](#️-comandos-de-voz)
[![Áudio](https://img.shields.io/badge/%C3%A1udio-100%25%20local-2F81F7?style=flat-square)](#-segurança)
[![Testes](https://img.shields.io/badge/testes-206%20passando-3FB950?style=flat-square)](#-testes)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-yellow?style=flat-square)](./LICENSE)

`Python · Vosk offline + voz Kokoro + Spotify via D-Bus · MIT`

</div>

Assistente de voz no estilo Jarvis que roda inteiro no seu PC Linux. Você fala "Orion, modo estudo" e ele abre o VS Code, o freeCodeCamp e um lo-fi. Fala "Orion, que música é essa?" e ele diz o nome e o artista. Fala "Orion, me acorda às seis" e às seis ele toca a sua playlist. O reconhecimento é offline, com o [Vosk](https://alphacephei.com/vosk/), e a voz é a [Kokoro](https://github.com/thewh1teagle/kokoro-onnx), neural e também local. A fala só escolhe ações de uma lista fixa de quase 900 frases: nenhum áudio sai do computador e nenhuma frase vira comando de terminal. Feito e testado no PC do autor (Pop!_OS 24.04 com COSMIC), e ele sempre te chama de "Senhor".

> O projeto nasceu como **Iris**. O nome mudou pra Orion porque o reconhecedor confundia "Íris" com "isso" e "e" (detalhes em [Ativar](#-como-o-orion-entende)). O repositório, a pasta e os arquivos continuam com `iris` no nome.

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
| `iris.py` | O cérebro: ouve o microfone, reconhece a fala com o Vosk, confere o "Orion", pede confirmação nas ações perigosas e chama o módulo certo. Também tem os modos `--ouvir` e `--dry-run` |
| `ajustes.py` | Tudo o que dá pra mudar sem mexer no resto do código: confiança do "Orion", voz, cidade do clima, tempos do pomodoro, projetos, brilho do modo noite e outros |
| `frases.py` | A lista fixa de frases → ação (com todas as variações) e as duas gramáticas do Vosk: a dos comandos e a da confirmação |
| `musica.py` | Spotify pelo MPRIS (tocar, pausar, próxima, "que música é essa?") e volume pelo `pactl`, inclusive abaixar a música enquanto o Orion te ouve |
| `voz.py` | A voz: Kokoro (`pm_alex` em português, `af_heart` em inglês), com espeak-ng, spd-say e bipe de reserva. Guarda a última resposta pro "repete" |
| `relogio.py` | Despertador, soneca e avisos com hora marcada; fala horas e datas por extenso |
| `estudo.py` | Modo estudo, pomodoro, abrir projeto com servidor local, status do git, leitura em inglês e palavra do dia |
| `pc.py` | Saúde do PC (CPU, memória, temperatura, disco, bateria), print, faxina e brilho do monitor |
| `sistema.py` | Desligar e reiniciar com a barra do dotfiles, bloquear, suspender, telas (Super+P) e sites fixos |
| `rotina.py` | Modo jogo, modo cinema, "tô saindo" e "voltei", data, clima e agenda |
| `conversa.py` | Obrigado, repete, ajuda, "tudo bem?", "quem é você?" e "esquece" |
| `playlists.json` | Mapa nome falado → playlist do Spotify (`{"treino": "spotify:playlist:ID"}`). Cada nome vira um comando "tocar {nome}" |
| `palavras.json` | As 40 palavras em inglês da "palavra do dia" (palavra, significado e exemplo). Dá pra editar à vontade |
| `agenda.exemplo.json` | Modelo da agenda: copie pra `agenda.json` (que fica fora do git) e escreva do jeito que o Orion deve falar |
| `nivel.py` | Mede o microfone por 5 s (pico e média) pra saber se o áudio está chegando antes de culpar o Orion |
| `testes/` | Os testes automáticos (`testar-iris.py`) e os programas falsos (`falsos/`) que entram no lugar do Spotify, do som, do `systemctl` e do resto |
| `assets/` | Banner do cabeçalho (`banner-terminal.svg`): terminal com a saída real do `iris.py --dry-run` aparecendo linha por linha, animado só com CSS |
| `.gitignore` | Deixa fora do repositório o ambiente Python (`.venv/`), os modelos de voz (`modelo/` e `kokoro/`), o log, o despertador salvo (`iris-estado.json`) e a sua agenda (`agenda.json`) |
| `LICENSE` | Texto da licença MIT do projeto |
| `README.en.md` | Esta documentação em inglês |
| `README.md` | Esta documentação em português |

---

## 🗂️ Estrutura do Projeto - tree

```
🗂️
├── 📁 assets
│  └── 🖼️ banner-terminal.svg
├── 📁 testes
│  ├── 📁 dados
│  │  └── 🔧 clima.json
│  ├── 📁 falsos
│  │  ├── 📁 bin
│  │  │  └── ⚙️ code, cosmic-screenshot, cosmic-term, dbus-send, ddcutil, flatpak, loginctl, pactl, paplay, pkill, python3, systemctl, wl-paste, xdg-open, xdg-user-dir
│  │  └── 📁 dotfiles
│  │     └── 📁 atalhos-do-sistema
│  │        ├── ⚙️ desligar-hacker.sh
│  │        └── ⚙️ escolher-telas.sh
│  ├── ⚙️ rodar-testes.sh
│  └── ⚙️ testar-iris.py
├── 🔧 .gitignore
├── 🔧 agenda.exemplo.json
├── ⚙️ ajustes.py
├── ⚙️ conversa.py
├── ⚙️ estudo.py
├── ⚙️ frases.py
├── ⚙️ iris.py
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
└── ⚙️ voz.py
```

---

## 🗣️ Comandos de voz

Toda frase começa com "Orion" ("Orion, pausar"). Entre aspas está a frase principal e, depois da barra, outras formas que também valem. ⚠️ = pede confirmação antes.

### 🎵 Música e volume

| Você fala | O que o Orion faz |
|---|---|
| "tocar treino" | Abre o Spotify se estiver fechado e toca a playlist `treino` do `playlists.json` |
| "pausar" · "continuar" | Pausa ou volta a tocar |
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

Na hora marcada, ele toca a playlist (`PLAYLIST_DESPERTADOR`, ou a primeira do `playlists.json`) e sobe o volume pra pelo menos 40%. O despertador fica salvo no `iris-estado.json` e continua marcado se o Orion reiniciar.

### 📚 Estudo e código

| Você fala | O que o Orion faz |
|---|---|
| "modo estudo" / "bora estudar", "hora de estudar" | Abre o VS Code, o freeCodeCamp e uma playlist lo-fi (ou a sua playlist `estudo`) |
| "pomodoro" / "modo foco" | 25 min de foco e 5 de pausa (15 depois de 4 focos), falando cada troca |
| "quanto falta?" · "parar pomodoro" | Fala o tempo que falta ou encerra |
| "abrir organize me" / "abrir o projeto organize me" | Abre o projeto no VS Code e sobe o servidor local em `http://127.0.0.1:5500` (ou `npm run dev`, se tiver `package.json`) |
| "parar o servidor" | Desliga o servidor que ele subiu |
| "abrir o seu código" | Abre o código do próprio Orion no VS Code |
| "status dos projetos" / "status do organize me", "status do orion" | Lê o git em voz alta: branch, arquivos mudados e commits por enviar ou baixar. Só lê, nunca muda nada |
| "lê em inglês" / "lê em inglês devagar", "lê o texto" | Lê o texto que você copiou (Ctrl + C), com a voz em inglês ou em português |
| "palavra do dia" · "outra palavra" · "repete devagar" | Ensina uma palavra em inglês com significado e exemplo |

Os projetos ficam no `PROJETOS` do `ajustes.py`: cada nome novo vira um "abrir {nome}" e um "status do {nome}".

### 💻 PC

| Você fala | O que o Orion faz |
|---|---|
| "como tá o pê cê?" / "temperatura do computador", "status do computador" | Fala CPU, memória, temperatura, disco livre, há quanto tempo está ligado e a bateria |
| "print" / "tira um print", "captura de tela" | Salva a tela na pasta Imagens |
| "bloquear" / "travar a tela" | Tranca a tela |
| "suspender" ⚠️ | Suspende o PC |
| "reiniciar" ⚠️ | Reinicia com a mesma barra do desligar, que dá pra cancelar |
| "desligar o computador" ⚠️ | Desliga com a barra do dotfiles |
| "faxina" / "limpar o computador" ⚠️ | Roda o `clean` do dotfiles num terminal (a senha é pedida lá) e fala quanto espaço liberou |
| "modo noite" · "modo dia" | Brilho do monitor em 30% e volume em 20% · brilho em 80% |
| "brilho cinquenta" · "mais brilho" · "menos brilho" | Muda o brilho do monitor externo |
| "espelhar tela" · "estender tela" · "só monitor" · "só notebook" | Muda as telas, igual ao Super+P |

### 🎮 Lazer e rotina

| Você fala | O que o Orion faz |
|---|---|
| "modo jogo" / "bora jogar" ⚠️ | Fecha o VS Code e o Chrome e abre o Minecraft |
| "modo cinema" / "hora do filme" | Pausa a música, deixa só o monitor ligado e abre o Gocine |
| "abrir filmes" · "abrir maine craft" | Abre o Gocine ou o Minecraft |
| "tô saindo" / "já volto", "fui" | Pausa a música e tranca a tela; o monitor apaga sozinho pela economia de energia |
| "voltei" / "cheguei" | Diz quanto tempo você ficou fora e solta a música, se ela estava tocando |
| "bom dia" · "boa tarde" | Saudação, hora, data, clima e agenda do dia |
| "boa noite" | De noite: o clima e a agenda de amanhã e o horário do despertador |
| "clima" / "previsão de amanhã", "vai chover?" | Fala o tempo agora ou amanhã |
| "agenda" / "o que tenho amanhã?" | Lê os compromissos do `agenda.json` |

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
  C -->|sim| D["Lista fixa<br/>~900 frases → 56 ações"]
  C -->|não| F["Ignora em silêncio"]
  D --> G{"Ação perigosa?"}
  G -->|sim| H["Confirma, Senhor?<br/>gramática só de sim e não"]
  G -->|não| E["Executa<br/>Spotify, pactl, apps, systemctl"]
  H -->|pode, confirmo, sim| E
  classDef etapa stroke:#2F81F7,stroke-width:2px
  class A,B,C,D,E,G,H etapa
```

<sub>Toda fala percorre esse caminho, da esquerda pra direita. O que não bate com a lista para no Vosk (vira `[unk]`) ou na checagem do "Orion".</sub>

**Ouvir:** o `iris.py` lê o microfone padrão em pedaços de 0,125 s com o `parec` (PipeWire ou PulseAudio) ou, se ele não existir, com o `arecord`. Se existir a entrada `iris-microfone`, um filtro opcional do PipeWire que tira ruído e eco, o `parec` lê dela e avisa com "🎤 usando o Microfone limpo".

**Abaixar a música:** no meio da fala, assim que o "Orion" aparece no resultado parcial do Vosk, ele abaixa os outros sons (Spotify, vídeos) pelo `pactl` e devolve o volume no fim da conversa.

**Reconhecer:** o Vosk recebe a lista de frases possíveis (os comandos com e sem "Orion" na frente) e só pode responder uma delas. Falando livre, o modelo pequeno de português erra cerca de 1 em cada 3 palavras no teste do Common Voice, segundo a [página de modelos do Vosk](https://alphacephei.com/vosk/models); presa à lista, ele só precisa escolher entre frases conhecidas. Enquanto espera um "sim", ele troca pra uma gramática pequena, só de sim, não e algumas "iscas" (palavras parecidas com "sim", como "assim" e "cinco", que só cancelam). Com a lista grande, um "sim" curto virava "cinco" ou "saindo".

**Ativar:** "Orion" precisa ser a **primeira** palavra reconhecida da fala: em "pausar, Orion", por exemplo, nada acontece. Com confiança de pelo menos `CONFIANCA_MINIMA` (0,70), ele ativa direto. Um "Orion" mais fraco (a partir de 0,40) também vale quando o resto é um comando completo da lista, com cada palavra bem ouvida (0,80), na mesma fala ou na fala seguinte, até 3 s depois (quando você dá uma pausa depois do "Orion"). Medido com 960 falas sintéticas em 5 vozes, isso subiu os acertos de 61% pra 83% sem ruído e de 35% pra 80% com ruído leve, sem nenhum disparo falso a mais em 150 frases comuns. Depois, o nome mudou de "Íris" pra "Orion": "Íris" começa com vogal e soa como "isso" e "e", e dito sozinho saía forte só em 15 de 30 vezes. Num teste com 19 nomes (8 comandos, 5 vozes e 3 níveis de ruído), "Orion" ativou em 87% das vezes (a "Íris", 82%), saiu forte sozinho 29 de 30 vezes e não deu nenhum comando falso nas 150 frases comuns. Frases que começam parecido ("Oriente…", "Horário…") ainda podem acordar ele.

**Não atropelar:** depois de um "Orion" sozinho, ele espera 0,8 s antes do "Pode falar, Senhor.". Se você já está falando o comando, ele não interrompe e não joga fora o que você disse.

**Executar:** o resto da frase vai pra função `interpretar()`, que compara com a lista fixa e devolve uma ação ou nada. Cada ação chama o seu módulo: o Spotify recebe `OpenUri`, `Play`, `Pause`, `Next` e `Previous` pelo [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/), o volume vai pelo `pactl` e os programas abrem com uma lista fixa de argumentos.

**Falar:** a resposta sai pela Kokoro, que gera o áudio no próprio PC, só com o processador. Textos longos (a leitura e o "bom dia") saem em pedaços, pra ele começar a falar logo. Sem a pasta `kokoro/`, ele usa o espeak-ng; sem nada, só bipe e texto no terminal.

---

## 🔒 Segurança

| Regra | Como o código garante |
|---|---|
| A voz nunca vira comando de terminal | O texto só passa pela `interpretar()`, que compara a frase com a lista fixa. Nenhum comando é montado a partir do que foi dito e nada roda com `shell=True` |
| Endereços fixos | Os sites (freeCodeCamp, Gocine) e o endereço do clima ficam no `ajustes.py`. A fala só escolhe *qual* abrir |
| Ação perigosa pede confirmação | Desligar, reiniciar, suspender, modo jogo e faxina só rodam com "pode", "confirmo" ou "sim" em até 10 s; "não", qualquer outra frase ou silêncio cancelam |
| Desligar e reiniciar com saída | Os dois passam pela barra do `desligar-hacker.sh` do dotfiles, que dá pra cancelar antes do fim |
| O git é só leitura | O "status dos projetos" só roda `git status` (com `GIT_OPTIONAL_LOCKS=0`, que nem a trava do git cria); nunca faz commit, pull ou push |
| A senha não passa pelo Orion | A faxina abre o `clean` num terminal visível e o `sudo` pede a senha lá, pra você |
| Só toca playlist do arquivo | A URI é conferida (`spotify:playlist:` + 22 caracteres); um ID que ainda é `ID_AQUI` é recusado com aviso |
| O áudio fica no PC | O Vosk e a Kokoro rodam local. A única conexão de rede do Orion é o clima, no [wttr.in](https://wttr.in), e só leva o nome da cidade do `ajustes.py` |
| Servidor só no seu PC | O servidor do "abrir organize me" escuta em `127.0.0.1`, não aparece pra rede |
| Dá pra testar sem medo | `--dry-run` simula desligar, reiniciar, suspender, bloquear, telas, brilho, modo jogo (não fecha nada) e faxina (`clean -n`); `--ouvir` mostra o que ouviu e não executa nada |
| Um Orion por vez | Uma trava em `$XDG_RUNTIME_DIR/iris.lock` faz a segunda cópia sair com "O Orion já está rodando." |
| Seus dados fora do git | `agenda.json`, `iris-estado.json` e `iris.log` estão no `.gitignore` |

```mermaid
stateDiagram-v2
  direction LR
  Parado --> Confirmando: desligar, reiniciar, suspender, modo jogo ou faxina
  Confirmando --> Executando: "pode", "confirmo" ou "sim" em até 10 s
  Confirmando --> Parado: "não", outra frase ou 10 s de silêncio
  classDef estado stroke:#2F81F7,stroke-width:2px
  class Parado, Confirmando, Executando estado
```

<sub>Borda azul = estado do Orion numa ação perigosa. Com `--dry-run`, o "Executando" só mostra o que faria, sem executar. Os 10 s contam a partir do fim da pergunta.</sub>

---

## 🩺 Quando o Orion não te ouve

**1. O microfone está chegando?** Rode `python3 nivel.py` e fale por 5 s. Quando o assistente "ficou surdo" durante o desenvolvimento, o `nivel.py` mostrou pico 0 o tempo todo: era o microfone mandando silêncio, não o assistente.

| `nivel.py` enquanto você fala | O que quer dizer | O que fazer |
|---|---|---|
| `pico` perto de 0 o tempo todo | O áudio não chega: microfone mudo ou entrada errada | Tecla de mutar o microfone, trocar a entrada em Configurações → Som, ou `pactl set-source-mute @DEFAULT_SOURCE@ 0` |
| `pico` = 32767 | O som está estourando | Baixar o volume de entrada e desligar a amplificação |
| `pico` na casa dos milhares | Microfone ok | Seguir pro passo 2 |

**2. Ele entende você?** Rode `.venv/bin/python iris.py --ouvir`. Cada fala aparece com a confiança de cada palavra e se ativaria o Orion, com um contador de ativações; nada é executado.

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
| `MICROFONE_LIMPO` | `"iris-microfone"` | Entrada do filtro de ruído e eco do PipeWire; se ela não existir, o Orion usa o microfone padrão |
| `ABAIXAR_MUSICA` · `FATOR_ABAIXAR` | `True` · `0.3` | Abaixa a música pra 30% enquanto o Orion te ouve |
| `VOZ_KOKORO` | `"pm_alex"` | Voz da Kokoro (masculina; `"pf_dora"` é a feminina); `None` usa o espeak-ng |
| `CIDADE` | `""` | Cidade do clima, ex. `"Recife"`; vazio = o wttr.in descobre pela sua internet |
| `PROJETOS` · `PASTA_PROJETOS` | `organize me` · `~/Documents/projetos` | Projetos do "abrir" e do "status" |
| `POMODORO_FOCO` · `POMODORO_PAUSA` | `25` · `5` | Minutos do pomodoro |
| `BRILHO_NOITE` · `VOLUME_NOITE` | `30` · `20` | O que o "modo noite" faz |
| `PLAYLIST_DESPERTADOR` | `None` | Playlist do despertador; `None` = a primeira do `playlists.json` |
| `MINECRAFT_CMD` · `CODE_CMD` · `SPOTIFY_CMD` | `None` | Força o comando que abre cada app; `None` descobre sozinho (deb, Flatpak ou Snap) |
| `DOTFILES` | `~/dotfiles` | Onde estão a barra de desligar, o `escolher-telas.sh` e o `clean` |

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
- [`loginctl` e `systemctl`](https://www.freedesktop.org/software/systemd/man/latest/): bloquear, suspender, reiniciar e desligar
- [wttr.in](https://github.com/chubin/wttr.in): previsão do tempo em JSON, sem cadastro nem chave
- [XDG Autostart](https://specifications.freedesktop.org/autostart-spec/latest/): liga o Orion sozinho no login

---

## 🚀 Como rodar

Pré-requisitos: Linux com PipeWire ou PulseAudio (testado no Pop!_OS 24.04 com COSMIC), [Python 3](https://www.python.org/downloads/) com `venv`, o [Spotify pra Linux](https://www.spotify.com/br-pt/download/linux/) (deb, Snap ou Flatpak) e um microfone.

**1. Instalar o Orion e o reconhecimento de voz:**

```bash
git clone https://github.com/briandevbr/Iris.git ~/iris
cd ~/iris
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
.venv/bin/python iris.py --ouvir     # ele entende você? (não executa nada)
.venv/bin/python iris.py --dry-run   # tudo valendo, mas o que mexe no PC só é simulado
.venv/bin/python iris.py             # pra valer
```

Ao iniciar aparece `Orion pronto (data hora) | modo: ... | playlists: treino` e ele fala "Orion pronto, Senhor.". A partir daí é só falar "Orion, ...". Pra sair, **Ctrl + C**.

**Programas que algumas funções usam** (o Orion avisa por voz quando falta um):

| Função | Programa | Como conferir |
|---|---|---|
| Volume, mudo, abaixar a música | `pactl` | Já vem com o PipeWire |
| Print e terminal da faxina | `cosmic-screenshot`, `cosmic-term` | Já vêm no COSMIC |
| "Lê em inglês" | `wl-paste` | `sudo apt install wl-clipboard` |
| Brilho e modo noite | `ddcutil` | `sudo apt install ddcutil` e DDC/CI ligado no menu do monitor |
| Modo estudo, abrir projeto | VS Code (`code`) | deb, Flatpak ou Snap |
| Desligar, reiniciar, telas e faxina | dotfiles em `~/dotfiles` | Muda o caminho no `DOTFILES` do `ajustes.py` |

```bash
which pactl wl-paste ddcutil cosmic-screenshot cosmic-term code loginctl
```

**Pegadinhas:**
- `python3 -m venv` reclamando de `ensurepip`: falta um pacote do sistema, `sudo apt install python3-venv`.
- Sem a pasta `kokoro/`, a voz cai pro espeak-ng (mais robótica). Sem ele também, o Orion só apita.
- `nivel.py` com pico 0: veja [Quando o Orion não te ouve](#-quando-o-orion-não-te-ouve).
- O despertador só toca com o PC ligado e o Orion rodando: com o PC suspenso, ele não acorda sozinho.
- O clima precisa de internet. Sem ela, o "bom dia" pula o clima e o "Orion, clima" avisa.

**Ligar sozinho no login:**

```bash
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/iris.desktop <<EOF
[Desktop Entry]
Type=Application
Name=Orion
Comment=Assistente de voz local
Exec=$HOME/iris/.venv/bin/python $HOME/iris/iris.py
Terminal=false
X-GNOME-Autostart-enabled=true
EOF
```

Iniciado pelo login, sem terminal, o Orion escreve tudo no `iris.log`. Pra parar: `pkill -f iris.py`. Pra tirar do login: `rm ~/.config/autostart/iris.desktop`.

---

## 🧪 Testes

```bash
bash testes/rodar-testes.sh
```

São 206 testes que rodam em menos de um minuto e não mexem no PC. O `rodar-testes.sh` fecha o `PATH` dos testes: só entram os programas falsos de `testes/falsos/bin` e alguns básicos (`bash`, `git`, `cat`...). O `systemctl`, o `pactl`, o `dbus-send` (Spotify), o `ddcutil` e os outros falsos só anotam o que receberam, e nada instalado no seu PC (Minecraft, Spotify, `wl-paste`) é chamado. Um relógio falso testa o despertador e o pomodoro sem esperar, e um servidor local falso responde no lugar do wttr.in. No fim, o teste confere se o modelo do Vosk conhece todas as palavras das frases e se a voz gera áudio.

---

## 🤝 Contribuindo

Projeto pessoal, sem processo de contribuição externa no momento. Ideias e bugs são bem-vindos via [issues](https://github.com/briandevbr/Iris/issues).

---

## 📄 Licença

Distribuído sob a licença [MIT](./LICENSE): use, estude e adapte à vontade, mantendo o aviso de copyright. Os modelos de voz não vêm no repositório: o do Vosk e o da Kokoro são baixados à parte e seguem a licença Apache 2.0 dos autores deles. O banner do cabeçalho foi feito pro projeto e segue a mesma licença MIT.

---

<div align="center">
  <sub>Feito por <a href="https://github.com/briandevbr">David Brian</a> · assistente de voz local no Pop!_OS</sub>
</div>
