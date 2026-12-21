<div align="center">

# 🎙️ Iris

> 🌐 Read this in [English](./README.en.md)

<a href="#-segurança"><img src="./assets/banner-terminal.svg" width="640" alt="Terminal animado rodando python iris.py --dry-run. As linhas aparecem uma a uma: Iris pronta (20/12 23:08) | modo: dry-run | playlists: treino; comando: desligar; Confirma? Diga sim ou não.; confirmado; [dry-run] aqui eu rodaria: systemctl poweroff (NÃO executado)."/></a>

[![Stack](https://skillicons.dev/icons?i=python,linux)](#️-tecnologias-usadas)

[![Status](https://img.shields.io/badge/status-MVP-orange?style=flat-square)](#️-comandos-de-voz)
[![Áudio](https://img.shields.io/badge/%C3%A1udio-100%25%20local-2F81F7?style=flat-square)](#-segurança)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-yellow?style=flat-square)](./LICENSE)

`Python · Vosk offline + Spotify via D-Bus · MIT`

</div>

Assistente de voz que roda inteiro no seu PC Linux: você fala "Iris, tocar treino" e o Spotify abre e toca a playlist. O reconhecimento é offline, com o [Vosk](https://alphacephei.com/vosk/), e a voz só escolhe comandos de uma lista fixa: nenhum áudio sai do computador e nenhuma frase vira comando de terminal. **MVP:** tocar playlist, pausar, continuar e desligar o PC com confirmação por voz, rodando no PC do autor (Pop!_OS 24.04 com COSMIC).

---

## 📑 Sumário

- [🗂️ Estrutura do Projeto](#️-estrutura-do-projeto)
- [🗂️ Estrutura do Projeto - tree](#️-estrutura-do-projeto---tree)
- [🗣️ Comandos de voz](#️-comandos-de-voz)
- [🧠 Como a Iris entende](#-como-a-iris-entende)
- [🔒 Segurança](#-segurança)
- [🩺 Quando a Iris não te ouve](#-quando-a-iris-não-te-ouve)
- [⚙️ Tecnologias usadas](#️-tecnologias-usadas)
- [🚀 Como rodar](#-como-rodar)
- [🤝 Contribuindo](#-contribuindo)
- [📄 Licença](#-licença)

---

## 🗂️ Estrutura do Projeto

| Caminho | Descrição |
|---|---|
| `iris.py` | O assistente inteiro (481 linhas): lê o microfone, reconhece a fala com o Vosk, confere a lista fixa de comandos e controla o Spotify e o desligamento. As opções de ajuste ficam no topo do arquivo |
| `playlists.json` | Mapa nome falado → playlist do Spotify (`{"treino": "spotify:playlist:ID"}`). Cada nome vira um comando "tocar {nome}" |
| `nivel.py` | Mede o microfone por 5 s (pico e média) pra saber se o áudio está chegando antes de culpar a Iris |
| `assets/` | Banner do cabeçalho (`banner-terminal.svg`): terminal com a saída real do `iris.py --dry-run` aparecendo linha por linha, animado só com CSS |
| `.gitignore` | Deixa fora do repositório o ambiente Python (`.venv/`), o modelo de voz (`modelo/`) e o log (`iris.log`), que são criados na instalação |
| `LICENSE` | Texto da licença MIT do projeto |
| `README.en.md` | Esta documentação em inglês |
| `README.md` | Esta documentação em português |

---

## 🗂️ Estrutura do Projeto - tree

```
🗂️
├── 📁 assets
│  └── 🖼️ banner-terminal.svg
├── 🔧 .gitignore
├── ⚙️ iris.py
├── 🗒️ LICENSE
├── ⚙️ nivel.py
├── 🔧 playlists.json
├── 🇺🇸 README.en.md
└── 🇧🇷 README.md
```

---

## 🗣️ Comandos de voz

| Você fala | O que a Iris faz |
|---|---|
| "Iris, tocar treino" | Abre o Spotify se estiver fechado (espera até 20 s ele subir) e toca a playlist `treino` do `playlists.json` |
| "Iris, pausar" | Pausa a música |
| "Iris, continuar" | Volta a tocar; se o Spotify estiver fechado, avisa em vez de abrir |
| "Iris, desligar o computador" | Pergunta "Confirma? Diga sim ou não." e só desliga com "sim" dito em até 10 s |
| "Iris" (sozinho) | Dá um bipe e espera o comando por 5 s |
| "Iris" + algo fora da lista | Não executa nada: responde "Não entendi." ou, se só reconheceu o "Iris", dá o bipe e espera o comando |

**Frase exata:** a Iris só reconhece essas frases. "Toca treino", "pausa" e "continua" não valem. Cada nome novo no `playlists.json` vira um "tocar {nome}" sozinho; se o modelo de voz não conhecer alguma palavra do nome (um nome em inglês, por exemplo), a Iris avisa ao iniciar e deixa esse comando de fora.

> [!NOTE]
> O "tocar" usa o `OpenUri` do Spotify pelo MPRIS. Em algumas versões do app pra Linux, ele só abre a página da playlist sem dar play. Nesse caso a Iris manda `Play` logo em seguida, e o Spotify pode retomar a música que estava tocando antes em vez da playlist.

---

## 🧠 Como a Iris entende

```mermaid
flowchart LR
  A["Microfone<br/>parec ou arecord · 16 kHz"] --> B["Vosk offline<br/>só as frases da lista"]
  B --> C{"Íris é a 1ª palavra<br/>com confiança ≥ 0,70?"}
  C -->|sim| D["Lista fixa<br/>tocar · pausar · continuar · desligar"]
  C -->|não| F["Ignora em silêncio"]
  D --> E["Spotify via D-Bus<br/>ou systemctl poweroff"]
  classDef etapa stroke:#2F81F7,stroke-width:2px
  class A,B,C,D,E etapa
```

<sub>Toda fala percorre esse caminho, da esquerda pra direita. O que não bate com a lista para no Vosk (vira `[unk]`) ou na checagem do "Íris".</sub>

**Ouvir:** o `iris.py` lê o microfone padrão em pedaços de 0,125 s com o `parec` (PipeWire ou PulseAudio) ou, se ele não existir, com o `arecord`.

**Reconhecer:** o Vosk recebe a lista de frases possíveis (o "Íris", os comandos com e sem "Íris" na frente, "sim" e "não") e só pode responder uma delas. Falando livre, o modelo pequeno de português erra cerca de 1 em cada 3 palavras no teste do Common Voice, segundo a [página de modelos do Vosk](https://alphacephei.com/vosk/models); presa à lista, ele só precisa escolher entre poucas frases.

**Ativar:** "Íris" precisa ser a **primeira** palavra reconhecida da fala e ter confiança de pelo menos `CONFIANCA_MINIMA`: em "pausar, Íris", por exemplo, nada acontece.

**Executar:** o resto da frase vai pra função `interpretar()`, que compara com a lista fixa e devolve uma ação ou nada. O Spotify recebe `OpenUri`, `Play` e `Pause` pelo [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/), e o app é aberto pelo jeito que foi instalado: Flatpak, Snap ou .deb, descoberto sozinho.

---

## 🔒 Segurança

| Regra | Como o código garante |
|---|---|
| A voz nunca vira comando de terminal | O texto só passa pela `interpretar()`, que compara a frase com a lista fixa. Nenhum comando é montado a partir do que foi dito e nada roda com `shell=True` |
| Desligar pede confirmação | Só "sim" dito em até 10 s desliga; "não", qualquer outra frase ou silêncio cancelam |
| Só toca playlist do arquivo | A URI é conferida (`spotify:playlist:` + 22 caracteres); um ID que ainda é `ID_AQUI` é recusado com aviso |
| O áudio fica no PC | O Vosk roda local e a Iris não abre conexão de rede: ela fala com o Spotify pelo D-Bus da própria sessão |
| Dá pra testar sem medo | `--dry-run` só mostra o `systemctl poweroff`; `--ouvir` mostra o que ouviu e não executa nada |
| Uma Iris por vez | Uma trava em `$XDG_RUNTIME_DIR/iris.lock` faz a segunda cópia sair com "A Iris já está rodando." |

```mermaid
stateDiagram-v2
  direction LR
  Parado --> Confirmando: "Iris, desligar o computador"
  Confirmando --> Desligando: "sim" em até 10 s
  Confirmando --> Parado: "não", outra frase ou 10 s de silêncio
  classDef estado stroke:#2F81F7,stroke-width:2px
  class Parado, Confirmando, Desligando estado
```

<sub>Borda azul = estado da Iris no desligamento. Com `--dry-run`, o "Desligando" só mostra o comando, sem executar. Os 10 s contam a partir do fim da pergunta.</sub>

---

## 🩺 Quando a Iris não te ouve

**1. O microfone está chegando?** Rode `python3 nivel.py` e fale por 5 s. Quando a Iris "ficou surda" durante o desenvolvimento, o `nivel.py` mostrou pico 0 o tempo todo: era o microfone mandando silêncio, não a Iris.

| `nivel.py` enquanto você fala | O que quer dizer | O que fazer |
|---|---|---|
| `pico` perto de 0 o tempo todo | O áudio não chega: microfone mudo ou entrada errada | Tecla de mutar o microfone, trocar a entrada em Configurações → Som, ou `pactl set-source-mute @DEFAULT_SOURCE@ 0` |
| `pico` = 32767 | O som está estourando | Baixar o volume de entrada e desligar a amplificação |
| `pico` na casa dos milhares | Microfone ok | Seguir pro passo 2 |

**2. Ela entende você?** Rode `.venv/bin/python iris.py --ouvir`. Cada fala aparece com a confiança de cada palavra e se ativaria a Iris, com um contador de ativações; nada é executado.

| O que aparece no `--ouvir` | O que quer dizer | O que fazer |
|---|---|---|
| Nada | O áudio não chega | Voltar pro passo 1 |
| `[unk]` | Ouviu som, mas a frase não bate com a lista | Falar a frase exata ("tocar", não "toca") |
| `iris(0.55) ...` sem `→ ATIVARIA` | Entendeu "Íris", mas a confiança ficou abaixo do mínimo | Baixar o `CONFIANCA_MINIMA` |
| `→ ATIVARIA` quando você falou outra palavra ("Eris", "ir") | Falso disparo | Subir o `CONFIANCA_MINIMA` |

**Os ajustes** ficam no topo do `iris.py`:

| Ajuste | Padrão | Pra que serve |
|---|---|---|
| `USAR_GRAMATICA` | `True` | `True` = só as frases da lista. `False` = fala livre, mais pesado e erra mais |
| `CONFIANCA_MINIMA` | `0.70` | Confiança mínima do "Íris" (0 a 1) |
| `ESPERA_COMANDO` | `5.0` | Segundos esperando o comando depois de um "Iris" sozinho |
| `ESPERA_CONFIRMA` | `10.0` | Segundos pra responder "sim" ou "não" no desligar |
| `SPOTIFY_CMD` | `None` | Força o comando que abre o Spotify, ex. `["flatpak", "run", "com.spotify.Client"]`; `None` descobre sozinho |

---

## ⚙️ Tecnologias usadas

- [Python 3](https://docs.python.org/pt-br/3/): o assistente (`iris.py`) e o medidor de microfone (`nivel.py`), só com a biblioteca padrão além do Vosk
- [Vosk](https://alphacephei.com/vosk/): reconhecimento de voz offline, preso às frases da lista
- [vosk-model-small-pt-0.3](https://alphacephei.com/vosk/models): modelo de português de 31 MB, baixado à parte (fica fora do repositório)
- [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/) via [`dbus-send`](https://dbus.freedesktop.org/doc/dbus-send.1.html): o padrão do Linux pra controlar players de música, que já vem no sistema
- [`parec`](https://manpages.ubuntu.com/manpages/noble/man1/pacat.1.html) ou `arecord`: leem o microfone padrão em 16 kHz, mono
- [espeak-ng](https://github.com/espeak-ng/espeak-ng) (opcional, ou `spd-say`): a voz da Iris ("Confirma?", "Não entendi."); sem ele, só bipe e texto no terminal
- [`systemctl`](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html): desliga o PC com `systemctl poweroff`
- [XDG Autostart](https://specifications.freedesktop.org/autostart-spec/latest/): liga a Iris sozinha no login

---

## 🚀 Como rodar

Pré-requisitos: Linux com PipeWire ou PulseAudio (testado no Pop!_OS 24.04 com COSMIC), [Python 3](https://www.python.org/downloads/) com `venv`, o [Spotify pra Linux](https://www.spotify.com/br-pt/download/linux/) (deb, Snap ou Flatpak) e um microfone.

```bash
git clone https://github.com/briandevbr/Iris.git ~/iris
cd ~/iris
python3 -m venv .venv
.venv/bin/pip install vosk
curl -LO https://alphacephei.com/vosk/models/vosk-model-small-pt-0.3.zip
python3 -m zipfile -e vosk-model-small-pt-0.3.zip . && mv vosk-model-small-pt-0.3 modelo && rm vosk-model-small-pt-0.3.zip
```

**Sua playlist:** no Spotify, abra a playlist → **···** → **Compartilhar** → **Copiar link da playlist**. O ID é o trecho entre `/playlist/` e o `?`. Coloque no `playlists.json` assim: `"treino": "spotify:playlist:SEU_ID"`.

**Rodando, do teste mais seguro pro mais completo:**

```bash
python3 nivel.py                     # o microfone está chegando?
.venv/bin/python iris.py --ouvir     # ela entende você? (não executa nada)
.venv/bin/python iris.py --dry-run   # tudo valendo, mas o desligar só é simulado
.venv/bin/python iris.py             # pra valer
```

Ao iniciar aparece `Iris pronta (data hora) | modo: ... | playlists: treino`. A partir daí é só falar "Iris, ...". Pra sair, **Ctrl + C**.

**Pegadinhas:**
- `python3 -m venv` reclamando de `ensurepip`: falta um pacote do sistema, `sudo apt install python3-venv`.
- Sem o `espeak-ng`, a Iris não fala e o "Confirma?" vira só um bipe. Pra ter voz: `sudo apt install espeak-ng`.
- `nivel.py` com pico 0: veja [Quando a Iris não te ouve](#-quando-a-iris-não-te-ouve).

**Ligar sozinha no login:**

```bash
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/iris.desktop <<EOF
[Desktop Entry]
Type=Application
Name=Iris
Comment=Assistente de voz local
Exec=$HOME/iris/.venv/bin/python $HOME/iris/iris.py
Terminal=false
X-GNOME-Autostart-enabled=true
EOF
```

Iniciada pelo login, sem terminal, a Iris escreve tudo no `iris.log`. Pra parar: `pkill -f iris.py`. Pra tirar do login: `rm ~/.config/autostart/iris.desktop`.

---

## 🤝 Contribuindo

Projeto pessoal, sem processo de contribuição externa no momento. Ideias e bugs são bem-vindos via [issues](https://github.com/briandevbr/Iris/issues).

---

## 📄 Licença

Distribuído sob a licença [MIT](./LICENSE): use, estude e adapte à vontade, mantendo o aviso de copyright. O modelo de voz do Vosk não vem no repositório: ele é baixado à parte e segue a licença Apache 2.0 dos autores dele. O banner do cabeçalho foi feito pro projeto e segue a mesma licença MIT.

---

<div align="center">
  <sub>Feito por <a href="https://github.com/briandevbr">David Brian</a> · assistente de voz local no Pop!_OS</sub>
</div>
