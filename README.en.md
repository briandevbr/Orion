<div align="center">

# 🎙️ Orion

> 🌐 Leia em [Português](./README.md)

<a href="#-security"><img src="./assets/banner-terminal.svg" width="640" alt="Animated terminal running python orion.py --dry-run. The lines appear one by one: Orion pronto (20/12 23:08) | modo: dry-run | playlists: treino; comando: desligar; Confirma? Diga sim ou não.; confirmado; [dry-run] aqui eu rodaria: systemctl poweroff (NÃO executado)."/></a>

[![Stack](https://skillicons.dev/icons?i=python,linux)](#️-technologies-used)

[![Status](https://img.shields.io/badge/status-evolving-orange?style=flat-square)](#️-voice-commands)
[![Audio](https://img.shields.io/badge/audio-100%25%20local-2F81F7?style=flat-square)](#-security)
[![Tests](https://img.shields.io/badge/tests-464%20passing-3FB950?style=flat-square)](#-tests)
[![License](https://img.shields.io/badge/license-MIT-yellow?style=flat-square)](./LICENSE)

`Python · offline Vosk + Kokoro voice + Spotify via D-Bus · MIT`

</div>

A Jarvis-style voice assistant that runs entirely on your Linux PC. Say "Orion, modo estudo" ("study mode") and it extends the displays and opens Notion, freeCodeCamp and a lo-fi playlist. Say "Orion, pausa a música e abre o YouTube" ("pause the music and open YouTube") and it does both. Say "Orion, me acorda às seis" ("wake me up at six") and at six it plays your playlist. Say "Orion, conta vinte minutos" ("count twenty minutes") and a window styled like the shutdown bar counts the time. If an answer runs long, a "chega" ("enough") silences it. Speech recognition is offline, with [Vosk](https://alphacephei.com/vosk/), and the voice is [Kokoro](https://github.com/thewh1teagle/kokoro-onnx), a neural voice that also runs locally. Your speech can only pick actions from a fixed list of over 4,000 phrases: no audio leaves the computer and no sentence ever becomes a terminal command. Built and tested on the author's PC (Pop!_OS 24.04 with COSMIC), and it always calls you "Senhor" ("Sir").

> The project started out as **Iris**. The name changed to Orion because the recognizer mixed up "Íris" with "isso" (this) and "e" (and) (details in [Waking up](#-how-orion-understands)).

> [!NOTE]
> Orion understands Brazilian Portuguese only: the commands below are the exact Portuguese phrases, with the English meaning next to them.

---

## 📑 Table of Contents

- [🗂️ Project Structure](#️-project-structure)
- [🗂️ Project Structure - tree](#️-project-structure---tree)
- [🗣️ Voice commands](#️-voice-commands)
- [🧠 How Orion understands](#-how-orion-understands)
- [🔒 Security](#-security)
- [🩺 When Orion doesn't hear you](#-when-orion-doesnt-hear-you)
- [⚙️ Technologies used](#️-technologies-used)
- [🚀 How to run](#-how-to-run)
- [🧪 Tests](#-tests)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)

---

## 🗂️ Project Structure

| Path | Description |
|---|---|
| `orion.py` | The brain: reads the microphone, recognizes speech with Vosk, checks for "Orion", asks for confirmation on risky actions and calls the right module. Also has the `--ouvir` and `--dry-run` modes |
| `ajustes.py` | Everything you can change without touching the rest of the code: "Orion" confidence, voice, weather city, pomodoro times, projects, night mode brightness and more |
| `frases.py` | The fixed list of phrases → action (with every variation), the splitting of chained commands ("pausa e abre o YouTube") and the three Vosk grammars: commands, confirmation and silencing the voice |
| `musica.py` | Spotify over MPRIS (play, pause, next, "what song is this?") and volume through `pactl`, including lowering the music while Orion listens |
| `voz.py` | The voice: Kokoro (`pm_alex` for Portuguese, `af_heart` for English), with espeak-ng, spd-say and a beep as fallbacks. Speaks sentence by sentence (the next one is generated while the previous one plays) and keeps already generated speech in `~/.cache/orion/falas`. Merges the answers of chained commands into one, stops when you say "chega" ("enough") and keeps the last answer for "repete" ("say it again") |
| `relogio.py` | Alarm, snooze and timed reminders; says times and dates in words |
| `estudo.py` | Study mode (also per track: "modo estudo java"), pomodoro with a window, pause and resume, opening a project with a local server, git status, "onde eu parei?" ("where did I stop?"), reading in English and word of the day |
| `pc.py` | PC health (CPU, memory, temperature, disk, battery), screenshot, cleanup, monitor brightness, internet speed test, system update and screen recording |
| `sistema.py` | Shutdown and reboot through the dotfiles bar, lock, suspend, displays (Super+P), the fixed list of websites and apps, and the typing for dictation |
| `rotina.py` | Game mode, movie mode, "fecha tudo" ("close everything"), "fecha o X" (close one app), "já volto" ("be right back": pause, lock and suspend) and "I'm back", date, weather and agenda |
| `contador.py` | The timer ("conta vinte minutos", up to 3 at once) and the `Temporizador` the pomodoro also uses: pause, resume, "it ran out while the computer was asleep" and the zenity window styled like the DESLIGANDO bar (big digits, Pause/Resume and Cancel) |
| `abas.py` | Orion's side of "fecha o YouTube" (close YouTube): sends the extension's bridge only the host and path from `SITES` and reads how many tabs were closed |
| `extensao-chrome/` | The Chrome extension (`extensao/`: `manifest.json`, `fundo.js` and `combina.js`, the rule for which tab closes), the Native Messaging bridge (`ponte.py`) and `instalar.sh`, which registers the bridge with Chrome |
| `conferir.py` | Checks the settings at startup: a wrong value becomes a clear warning and Orion carries on with the default |
| `tempos.py` | Times each command (end of speech → effect → speech) and writes it to `orion.log`; turn it on with `ORION_TEMPOS=1` |
| `traducao.py` | "Como se diz… em inglês?" ("how do you say… in English?"): offline translation with the Argos Translate model, running on CTranslate2 |
| `conversa.py` | Thank you, say it again, help, "how are you?", "who are you?" and "never mind" |
| `playlists.json` | Map of spoken name → Spotify playlist (`{"treino": "spotify:playlist:ID"}`). Each name becomes a "tocar {name}" command |
| `palavras.json` | The 40 English words for "palavra do dia" (word of the day), with meaning and example. Edit it freely |
| `agenda.exemplo.json` | Agenda template: copy it to `agenda.json` (kept out of git) and write it the way Orion should say it |
| `nivel.py` | Measures the microphone for 5 s (peak and average) so you know the audio is arriving before blaming Orion |
| `testes/` | The automated tests (`testar-orion.py`) and the fake programs (`falsos/`) that stand in for Spotify, sound, `systemctl`, zenity and the rest |
| `assets/` | Header banner (`banner-terminal.svg`): a terminal with the real output of `orion.py --dry-run` appearing line by line, animated with CSS only |
| `.gitignore` | Keeps the Python environment (`.venv/`), the voice and translation models (`modelo/`, `kokoro/` and `traducao/`), the log, the saved alarm (`orion-estado.json`) and your agenda (`agenda.json`) out of the repository |
| `LICENSE` | The project's MIT license text |
| `README.en.md` | This documentation in English |
| `README.md` | This documentation in Portuguese |

---

## 🗂️ Project Structure - tree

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

## 🗣️ Voice commands

Every phrase starts with "Orion" ("Orion, pausar"). The main phrase comes first and, after the slash, other forms that also work. ⚠️ = asks for confirmation first. ⚡ = risky, but runs without the "sim" (`SEM_CONFIRMAR`): only with "Orion" and every word of the command clearly heard (otherwise it answers "Não tenho certeza, Senhor. Repete?", "I'm not sure, say it again?"), one per utterance and always the last to run.

Quick commands (pause, resume, next, previous, volume, mute and brightness, the `SEM_FEEDBACK` list) stay silent when they work: the effect is the answer. If something fails, it speaks.

Almost every command accepts the imperative ("pausa", "abre", "toca"), the infinitive ("pausar") and "pode…" ("pode pausar", "you may pause"), with or without an article.

### 🔗 Several commands at once and silencing the voice

| You say | What Orion does |
|---|---|
| "pausa a música e abre o YouTube" (pause the music and open YouTube) / "…e depois…" (and then), "…em seguida…", "…também…" (also), "…aí…", "…além disso…" | Runs the commands in the order you said them (up to 8, `MAX_EMENDADOS`) and answers once: "Abrindo o YouTube, Senhor." (the pause, a quick command, stays silent). Also "…e logo depois…", "…depois disso…", "…na sequência…", "…por fim…", "…por último…" (finally), "…ah, e…" |
| "Orion, abre o YouTube" … (pause) … "abre o GitHub" … "e pausa a música" | Up to 2.5 s after a command (`JANELA_CONTINUACAO`), the next one counts without "Orion", if it's a whole, clearly heard command. Questions and chat ("que horas são", "obrigado") and the ⚡ ones never count without "Orion" |
| "abre o Claude e o zape" (open Claude and WhatsApp) / "abre o YouTube, o Instagram e o email" | The first command's verb carries over to the others. Works even when the recognizer swallows the "e" ("abrir claude o zape") |
| "me acorda às cinco e meia e pausa" (wake me at half past five and pause) | The "e" (and) inside the time doesn't split anything: it sets 05:30 and pauses |
| "pausa e fecha tudo" (pause and close everything) | The normal commands run first and the risky one goes last (only one per utterance: with two, the first one counts and the other is left out, with a warning) |
| "pausa e lá sei o quê" (pause and whatever) | Runs what it understood and says: "Não entendi a parte: lá sei o quê." ("I didn't get the part: …") |
| While it talks: "chega", "já deu", "tá bom", "pode parar", "beleza", "ok", "entendi", "já entendi" (enough, OK, got it) | Silences the voice at once, no "Orion" needed. The action goes on (study mode still opens everything) |

### 🎵 Music and volume

| You say | What Orion does |
|---|---|
| "tocar treino" (play workout) / "toca a treino", "solta a treino", "bota minha treino", "coloca a playlist treino" | Opens Spotify if it's closed and plays the `treino` playlist from `playlists.json` (works for every playlist) |
| "pausar" (pause) · "continuar" (resume) | Pauses or resumes (on their own they always mean the music; the timer and the pomodoro have their own phrases) |
| "próxima" (next) / "pular", "pular essa", "próxima música" | Skips to the next track |
| "voltar" (back) / "música anterior", "voltar a música" | Goes back to the previous track |
| "que música é essa?" (what song is this?) / "o que está tocando?", "nome da música" | Says the song title and the artist |
| "volume cinquenta" (volume fifty) / "volume em trinta", "volume máximo", "volume mínimo" | Sets the PC volume (in steps of ten) |
| "aumentar o volume" (volume up) / "mais alto" · "abaixa o volume" (volume down) / "mais baixo" | Raises or lowers it by 10% |
| "qual é o volume?" (what's the volume?) | Says the current volume |
| "mudo" (mute) / "silêncio" · "tirar do mudo" (unmute) / "voltar o som" | Mutes or unmutes |

When you say "Orion", music and videos drop to 30% of their volume and come back when the conversation ends.

### ⏰ Alarm, time and date

| You say | What Orion does |
|---|---|
| "me acorda às seis" (wake me up at six) / "despertador às sete e meia da manhã", "despertador para as dez da noite" | Sets the alarm. "E quinze" (quarter past), "e meia" (half past) and "da manhã", "da tarde", "da noite", "da madrugada" (morning, afternoon, night, early morning) all work. Without the period, it picks the next time that hasn't passed yet |
| "soneca" (snooze) / "mais cinco minutos", "mais dez minutos" | Snoozes the ringing alarm |
| "quando é o despertador?" (when is the alarm?) | Says when it's set for |
| "cancelar despertador" (cancel alarm) / "já acordei" (I'm up) | Cancels it |
| "que horas são?" (what time is it?) · "que dia é hoje?" (what day is it?) | Says the time or the date in words |

At the set time, it plays the playlist (`PLAYLIST_DESPERTADOR`, or the first one in `playlists.json`) and raises the volume to at least 40%. The alarm is saved in `orion-estado.json` and stays set if Orion restarts.

### 📚 Study and code

| You say | What Orion does |
|---|---|
| "modo estudo" (study mode) / "bora estudar", "hora de estudar", "quero estudar" | Extends the displays, plays the lo-fi from `PLAYLIST_ESTUDO` and opens Notion (`SITE_NOTION`) and freeCodeCamp (not VS Code). Displays and websites open while it talks |
| "modo estudo java" / "estudar java", "bora estudar design" | The same study mode, with freeCodeCamp opened straight on the track (`TRILHAS`: JavaScript and responsive web design) |
| "pomodoro" / "modo foco" (focus mode) | 25 min of focus and 5 of break (15 after 4 focus blocks), announcing each switch, with a "FOCO 2 de 4" window |
| "pausar o pomodoro" · "continuar o pomodoro" / "voltar pro pomodoro" | Pauses and resumes (also with the window's button) |
| "quanto falta?" (how long left?) · "parar pomodoro" (stop pomodoro) | Says the time left (pomodoro and timers) or stops it |
| "abrir organize me" (open OrganizeMe) / "abrir o projeto organize me" | Opens the project in VS Code and starts the local server at `http://127.0.0.1:5500` (or `npm run dev`, if it has a `package.json`) |
| "parar o servidor" (stop the server) | Stops the server it started |
| "abrir o seu código" (open your code) | Opens Orion's own code in VS Code |
| "status dos projetos" (projects status) / "status do organize me", "status do orion" | Reads git out loud: branch, changed files and commits to push or pull. Read-only, never changes anything |
| "lê em inglês" (read in English) / "lê em inglês devagar" (slowly), "lê o texto" (read the text) | Reads the text you copied (Ctrl + C), with the English or the Portuguese voice |
| "palavra do dia" (word of the day) · "outra palavra" (another word) · "repete devagar" (say it slowly) | Teaches an English word with its meaning and an example |
| "onde eu parei?" (where did I stop?) / "onde é que eu parei", "no que eu estava trabalhando" | Finds the most recently changed project in `PASTA_PROJETOS` (or the last one opened with "abrir"), opens it in VS Code and reads the last commit message. Git is read-only |
| "modo ditado" (dictation mode) / "ativa o ditado" · "parar ditado" (stop dictation) | What you say is typed at the cursor (needs `wtype`). Nothing becomes a command in dictation and it never presses Enter. Turns itself off after 2 min of silence |
| "como se diz bom dia em inglês?" (how do you say "bom dia" in English?) / "traduz eu estou cansado", "como se diz" | Translates offline and says both: "Bom dia, em inglês, é:" and "good morning" in the English voice. Just "como se diz"? It asks "Qual frase?" ("Which sentence?") |

Projects live in `PROJETOS` in `ajustes.py`: each new name becomes an "abrir {name}" and a "status do {name}".

### ⏱️ Timer

| You say | What Orion does |
|---|---|
| "conta vinte" (count twenty) / "conta vinte aí", "cronometra quinze", "me avisa em dez minutos" (tell me in ten minutes) | Counts the time. A number without a unit = minutes (`UNIDADE_SEM_NOME`) |
| "conta trinta segundos" · "conta duas horas" · "conta uma hora e meia" · "me avisa em meia hora" | Seconds (up to 59), minutes (up to 60) and hours (up to 12), with "e meia" (and a half) for hours |
| "pausar o contador" · "continuar o contador" · "cancelar o contador" | Pauses, resumes or cancels. With more than one: "pausar o contador dois" |
| "quanto falta no contador?" | Says how long is left (and whether it's paused) |

Up to 3 timers at once (`MAX_CONTADORES`), besides the pomodoro. Each one opens a window styled like the dotfiles DESLIGANDO bar (dark theme, big digits) with **Pausar/Continuar** and **Cancelar** buttons (Esc also cancels). Closing the window by hand cancels the timer, with a warning. At the end it beeps and says "Acabou o tempo, Senhor." (time's up). If the PC slept meanwhile, it says so: "Passou enquanto o computador dormia.". Without zenity, the timer works by voice only (it warns once).

### 💻 PC

| You say | What Orion does |
|---|---|
| "como tá o pê cê?" (how's the PC?) / "temperatura do computador", "status do computador" | Says CPU, memory, temperature, free disk, uptime and battery |
| "print" (screenshot) / "tira um print", "captura de tela" | Saves the screen to the Pictures folder |
| "bloquear" (lock) / "travar a tela" | Locks the screen |
| "suspender" (suspend) ⚡ | Suspends the PC |
| "reiniciar" (reboot) ⚡ | Reboots through the same bar as shutdown, which can be cancelled |
| "desligar o computador" (shut down the computer) ⚡ | Shuts down through the dotfiles bar, which can be cancelled |
| "faxina" (cleanup) / "limpar o computador" ⚠️ | Runs the dotfiles `clean` in a terminal (the password is asked there) and says how much space it freed |
| "atualiza o sistema" (update the system) / "atualiza o computador" ⚠️ | Runs the dotfiles `upgrade` in a terminal (apt, Flatpak and the rest; the password is asked there) and, when you close it, says how many apt packages were upgraded |
| "fecha tudo" (close everything) / "fecha todos os programas" ⚡ | Gently closes (SIGTERM) the apps in `FECHAR_TUDO`. Never the terminal, Orion or the session |
| "testa a internet" (test the internet) / "teste de velocidade", "como tá a internet" | Measures and says download, upload and ping (speedtest-cli, about 30 s) |
| "grava a tela" (record the screen) / "começa a gravar" · "para de gravar" (stop recording) | Records the screen with GPU Screen Recorder and saves it in the Videos folder, with the date and time in the name |
| "modo noite" (night mode) · "modo dia" (day mode) | Monitor brightness at 30% and volume at 20% · brightness at 80% |
| "brilho cinquenta" (brightness fifty) · "mais brilho" · "menos brilho" | Changes the external monitor brightness |
| "espelhar tela" (mirror) · "estender tela" (extend) · "só monitor" · "só notebook" | Changes the displays, like Super+P |

### 🎮 Leisure and routine

| You say | What Orion does |
|---|---|
| "modo jogo" (game mode) / "bora jogar" ⚠️ | Closes VS Code and Chrome and opens Minecraft |
| "modo cinema" (movie mode) / "hora do filme" | Pauses the music, leaves only the monitor on and opens Gocine |
| "abrir filmes" (open movies) · "abrir maine craft" (open Minecraft) / "entra no maine craft" | Opens Gocine or Minecraft |
| "já volto" (be right back) / "tô saindo", "volto já", "vou ali e já volto", "fui" ⚡ | In this order: pauses the music, **locks** the screen and suspends (`SAIR_SUSPENDE`; `False` = lock only). With an alarm set, a screen recording or a system update running, it only locks and says why. To come back: a key or the mouse, then "Orion, voltei" |
| "voltei" (I'm back) / "cheguei" | Says how long you were away and resumes the music, if it was playing |
| "bom dia" (good morning) · "boa tarde" (good afternoon) | Greeting, time, date, weather and today's agenda |
| "boa noite" (good night) | At night: tomorrow's weather and agenda and the alarm time |
| "clima" (weather) / "previsão de amanhã", "vai chover?" (will it rain?) | Says the weather now or tomorrow |
| "agenda" / "o que tenho amanhã?" (what do I have tomorrow?) | Reads the appointments in `agenda.json` |

### 🌐 Websites and apps

"Abre o X", "abrir o X", "entra no X", "vai no X" and "pode abrir o X" (open X, go to X). The address and the program are fixed in `SITES` and `APPS` in `ajustes.py`; your speech only picks an item from the list. The voice model doesn't know most English names, so some are said the way it spells them (measured with the test voices).

| You say | Opens |
|---|---|
| "abre o instagram" · "abre o youtube" · "abre o gemini" · "abre o claude" | Instagram · YouTube · Gemini · Claude |
| "abre o email" / "abre o gmail" | Gmail ("email" is the safest: "gmail" sometimes comes out as "gemini") |
| "abre o chat" / "abre o chat dê pê tê" | ChatGPT |
| "abre o free code camp" | freeCodeCamp |
| "entra no zape" | WhatsApp Web (the weakest on the list: 3 to 4 out of 10 in the measurements) |
| "abre o no chão" | Notion |
| "abre o go cine" | Gocine |
| "abre o quite rabi" · "abre o link" / "abre o link dine" | Your GitHub · your LinkedIn |
| "abre o meu diário" (open my diary) | Your diary (a Claude artifact) |
| "abre o vê esse code" · "abre o suporte" | VS Code · Spotify |
| "abre o terminal" · "abre as configurações" · "abre os arquivos" | The COSMIC apps (terminal, settings, files) |
| "abre o gravador" (open the recorder) | OBS (by the name "OBS" it almost never understood) |

**Closing:** "fecha o X" / "fechar o X", "pode fechar o X" (close X). For an app, it closes the process by its exact name (`processo` in `APPS`, `pkill -x`), never the terminal. For a website, it only closes the Chrome tabs of that `SITES` address ("fecha o YouTube" closes youtube.com tabs, not YouTube Music), through the extension from step 7 in [How to run](#-how-to-run); "fecha a guia do X" (close the X tab) also works. "Fecha tudo" is still close everything.

### 💬 Conversation

| You say | What Orion does |
|---|---|
| "obrigado" (thank you) / "valeu" | "Às ordens, Senhor." ("At your service, Sir.") and variations |
| "repete" (say it again) / "fala de novo" | Repeats the last answer |
| "ajuda" (help) / "o que você sabe fazer?" | Says a summary and prints the full list in the terminal |
| "tudo bem?" (how are you?) · "quem é você?" (who are you?) · "esquece" (never mind) | Answers or drops it |
| "Orion" (on its own) | If you don't keep talking within 0.8 s, answers "Pode falar, Senhor." ("Go ahead, Sir.") and waits 5 s for the command |
| "Orion" + something not on the list | Runs nothing: answers "Não entendi." ("I didn't understand.") |

**Confirmation:** after "Confirma, Senhor?" ("Confirm, Sir?"), say **"pode"** (go ahead), **"confirmo"** (I confirm) or **"sim"** (yes) within 10 s. "Não" (no), "cancela" (cancel), anything else or silence cancels. "Sim" is short and sometimes isn't recognized: "pode" and "confirmo" are the most reliable.

**Exact phrase:** Orion only recognizes the listed phrases, with the variations above. "Volume cem" (volume one hundred) doesn't exist, because "cem" sounds just like "sim"; use "volume máximo". If the voice model doesn't know a word in a `playlists.json` or `PROJETOS` name (an English name, for example), Orion warns at startup and leaves that command out.

---

## 🧠 How Orion understands

```mermaid
flowchart LR
  A["Microphone<br/>parec or arecord · 16 kHz"] --> B["Offline Vosk<br/>only the listed phrases"]
  B --> C{"Is Orion the 1st word?<br/>confidence ≥ 0.70, or ≥ 0.40<br/>with a clear command"}
  C -->|yes| D["Fixed list<br/>~4,250 phrases → 74 actions"]
  C -->|no| F["Silently ignored"]
  D --> G{"Risky action<br/>that asks for sim?"}
  G -->|yes| H["Confirma, Senhor?<br/>yes/no-only grammar"]
  G -->|no| E["Runs it<br/>Spotify, pactl, apps, systemctl"]
  H -->|pode, confirmo, sim| E
  classDef etapa stroke:#2F81F7,stroke-width:2px
  class A,B,C,D,E,G,H etapa
```

<sub>Every utterance takes this path, left to right. Anything that doesn't match the list stops at Vosk (it becomes `[unk]`) or at the "Orion" check.</sub>

**Listening:** `orion.py` reads the default microphone in 0.125 s chunks with `parec` (PipeWire or PulseAudio) or, if it's missing, with `arecord`. If there's an `orion-microfone` input, an optional PipeWire filter that removes noise and echo, `parec` reads from it and says "🎤 usando o Microfone limpo" ("using the clean microphone").

**Lowering the music:** mid-sentence, as soon as "Orion" shows up in Vosk's partial result, it lowers the other sounds (Spotify, videos) through `pactl` and restores the volume when the conversation ends. PipeWire remembers each program's last volume: if the video tab closes while lowered, it keeps 30% for Chrome and the next video starts low. That's why Orion keeps watching for 30 days, even after a restart (it's saved in `orion-estado.json`): a new sound from that program that starts at exactly the lowered volume goes back to normal, and an "Orion" on top of a stuck sound doesn't lower it further (from 30% to 9%). If the browser got stuck low before this fix, see the Gotchas. And there's a safety net: on startup and every minute (idle, with nothing lowered), it reads PipeWire's volume memory (`~/.local/state/wireplumber/stream-properties`) and fixes any program saved at **exactly** the volume it lowers to (the browser, a game, its own voice), whatever the cause: the sound playing right now goes back to 100% at once, and the memory is fixed with 1 second of silence under the same key. A volume you picked stays as it is; only a program you set to exactly 30% through `pactl` is mistaken for stuck.

**Recognizing:** Vosk gets the list of possible phrases (the commands with and without "Orion" in front) and can only answer with one of them. In free speech, the small Portuguese model gets about 1 in 3 words wrong on the Common Voice test, according to the [Vosk models page](https://alphacephei.com/vosk/models); tied to the list, it only has to pick among known phrases. While waiting for a "sim", it switches to a small grammar with only yes, no and a few "decoys" (words that sound like "sim", such as "assim" and "cinco", which only cancel). With the big list, a short "sim" used to come out as "cinco" (five) or "saindo" (leaving).

**Waking up:** "Orion" must be the **first** recognized word of the utterance: in "pausar, Orion", for example, nothing happens. With at least `CONFIANCA_MINIMA` (0.70) confidence, it wakes right away. A weaker "Orion" (from 0.40) also counts when the rest is a complete command from the list, with every word clearly heard (0.80), in the same utterance or in the next one, up to 3 s later (when you pause after "Orion"). Measured on 960 synthetic utterances in 5 voices, this raised the hit rate from 61% to 83% without noise and from 35% to 80% with light noise, with no extra false wake-up on 150 ordinary sentences. Later, the name changed from "Íris" to "Orion": "Íris" starts with a vowel and sounds like "isso" and "e", and said on its own it only came out strong 15 times out of 30. In a test of 19 names (8 commands, 5 voices and 3 noise levels), "Orion" woke up 87% of the time ("Íris": 82%), came out strong on its own 29 times out of 30 and gave no false command on the 150 ordinary sentences. Sentences that start alike ("Oriente…", "Horário…") can still wake it.

**Not talking over you:** after a lone "Orion", it waits 0.8 s before "Pode falar, Senhor.". If you're already saying the command, it doesn't interrupt and doesn't throw away what you said.

**Quick end:** Vosk only hands over an utterance once it decides it's over, and with the timer phrases ("vinte minutos", "pausar o contador") it started waiting up to 1.6 s after "volume trinta" or "pausar", expecting more. Now, if the partial result is already "Orion" + a whole `SEM_FEEDBACK` command, unchanged and with a quiet microphone for 0.5 s (`FIM_RAPIDO`), Orion closes the utterance right away. Measured with the test voices: "volume trinta" closes in 0.75 s (was 1.62) and "pausar" in 0.81 s (was 1.44). It acted on 62 utterances and got all 62 right; on 1,280 chat utterances it never acted. With a noisy microphone, everything stays as before.

**Continuation window:** up to 2.5 s after a command ran, the next utterance counts without "Orion", if it's a list of whole commands with every word clearly heard. The ⚡ ones, questions and chat (`FORA_DA_JANELA`) and anything starting with "o" or "a" (ordinary chat) never count.

**Running:** the rest of the sentence goes to the `interpretar()` function, which compares it against the fixed list and returns an action or nothing. Each action calls its module: Spotify gets `OpenUri`, `Play`, `Pause`, `Next` and `Previous` over [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/), volume goes through `pactl` and programs open with a fixed list of arguments.

**Chaining:** "pausa a música e abre o YouTube" becomes two commands. The utterance is split by looking for pieces that are phrases on the list, always preferring the split with the fewest leftover words, and the connectors ("e", "depois", "em seguida", "também"...) only count between two commands. That's why the "e" in "cinco e meia" (half past five) splits nothing. A piece with no verb after a command ("…e o zape") uses the previous command's verb, but only if the result is a phrase on the list. Since the short "e" sometimes disappears in recognition, a piece starting with "o" or "a" right after a command also counts. A leftover piece with no connector next to it turns the whole utterance into "Não entendi": without that rule, "Orion, que filme a gente vai ver hoje?" ("what movie are we watching today?") became agenda + "vai chover". Vosk accepts chained phrases without any change, because it builds the grammar as word pairs that go back to the start after each phrase (checked in the vosk-api code).

**Silencing the voice:** while it talks, a third, very small recognizer listens to the microphone only for the stop phrases ("chega", "já entendi"...). It has "decoys" with the words Orion itself says ("achei", "abrindo", "Senhor"...): without them, the "achei" in its own voice became "chega" and it silenced itself. Measured without the echo filter, at full volume: Orion's voice interrupted itself 0 times in 178 answers, and another voice saying the stop phrase silenced it 52 times out of 64 (46 out of 48 without the most robotic voice). With the `orion-microfone` filter, its voice doesn't even reach the recognizer.

**Free speech (dictation and translation):** in dictation and for the sentence to translate, a recognizer with no list does the listening, created only for that moment. It gets a lot fewer words right (see [Tests](#-tests)), so nothing it hears becomes a command: in dictation it becomes typed text, and in translation it becomes the sentence to translate. To leave dictation, a small grammar with only "parar ditado" listens alongside, and the typed text is cut where the request started. In "como se diz bom dia em inglês?" said in one go, the grammar recognizes the "como se diz" and the same audio is heard again by the free recognizer to get the "bom dia".

**Speaking:** the answer comes from Kokoro, which generates the audio on the PC itself, using only the CPU. It speaks sentence by sentence: while one plays, the next is already being generated ("Modo estudo, Senhor." starts in 0.4 s, was 1.4 s). Every short generated sentence is kept in `~/.cache/orion/falas` (up to 300, the oldest go), and from the second time on it plays at once. Kokoro loads alongside Vosk at startup. One speech at a time: if a timer ends while it talks, the warning waits. Commands act before speaking (the browser opens while it says "Abrindo o YouTube") and study mode sets up the displays and websites during the speech. Without the `kokoro/` folder it uses espeak-ng; with nothing, just a beep and terminal text.

---

## 🔒 Security

| Rule | How the code enforces it |
|---|---|
| Voice never becomes a terminal command | The text only goes through `interpretar()`, which compares the phrase against the fixed list. No command is built from what was said and nothing runs with `shell=True` |
| Fixed addresses | The websites and apps (`SITES` and `APPS`) and the weather address live in `ajustes.py`. Your speech only picks *which* one to open; a test checks that every "abrir" phrase points to a key in that list, with `https://` |
| Risky actions have a brake | Game mode, cleanup and system update only run with "pode", "confirmo" or "sim" within 10 s. Shutdown, reboot, suspend, "fecha tudo" and "já volto" (`SEM_CONFIRMAR`) run without the "sim", but only with "Orion" clearly heard (0.70) and every word of the command at 0.80; never from a weak "Orion" or the continuation window; one per utterance, always last; and asking again within the next 10 s is ignored. Shutdown and reboot still go through the cancellable bar. Measured on 1,280 chat utterances: 1 trigger (a noisy test voice heard "Orion, bom dia a todos, sejam bem-vindos ao programa" as "Orion, fecha todos os programas", at 0.87 confidence, the same as a real "fecha tudo"). To get the "sim" back for close everything, remove `"fechar_tudo"` from `SEM_CONFIRMAR` |
| "Fecha o X" only closes what's on the list | App: `pkill -x` with the exact `processo` name in `APPS` (never `-f`, never the terminal or the protected ones). Tab: the extension only closes `http`/`https` tabs with the same host as `SITES` (without `www.`) and its path; nothing else ("chrome://", another site) |
| The extension runs no command | `abas.py` only sends the bridge `{"host", "caminho"}` taken from `ajustes.py`, checked again in the bridge and in the extension. The bridge only listens on a `0600` socket in `$XDG_RUNTIME_DIR` (your user only), and Chrome only lets the extension with the fixed ID open the bridge |
| "Já volto" locks before suspending | Pauses, locks (`loginctl lock-session`) and only suspends if locking worked. COSMIC also locks before sleeping |
| Dictation only types | In dictation, the text goes to `wtype` as text: it never becomes a command, and control characters (Enter, Tab) are removed first. Only "parar ditado" leaves it, and 2 min of silence turns it off |
| Closing gently | "Fecha tudo" sends SIGTERM (never `kill -9`), one app at a time. Terminal, Python, shell and session are on a protected list and never close, even if put in `FECHAR_TUDO` |
| Shutdown and reboot have a way out | Both go through the dotfiles `desligar-hacker.sh` bar, which can be cancelled before it ends |
| Git is read-only | "Status dos projetos" and "onde eu parei?" only run `git status` and `git log` (with `GIT_OPTIONAL_LOCKS=0`, so they don't even create git's lock file); they never commit, pull or push |
| The password never goes through Orion | Cleanup and the update open `clean` and `upgrade` in a visible terminal and `sudo` asks you for the password there |
| Only plays playlists from the file | The URI is checked (`spotify:playlist:` + 22 characters); an ID that is still `ID_AQUI` is rejected with a warning |
| Audio stays on the PC | Vosk, Kokoro and the translator run locally. Orion only uses the network for the weather, at [wttr.in](https://wttr.in) (it only sends the city name from `ajustes.py`), and for the internet test, when you ask |
| Server only on your PC | The "abrir organize me" server listens on `127.0.0.1`, not visible to the network |
| Safe to test | `--dry-run` simulates shutdown, reboot, suspend, lock, displays, brightness, game mode and "fecha tudo" (close nothing), cleanup (`clean -n`) and the update (only lists what's available); `--ouvir` shows what it heard and runs nothing |
| One Orion at a time | A lock at `$XDG_RUNTIME_DIR/orion.lock` makes a second copy exit with "O Orion já está rodando." ("Orion is already running.") |
| Your data stays out of git | `agenda.json`, `orion-estado.json` and `orion.log` are in `.gitignore` |

```mermaid
stateDiagram-v2
  direction LR
  Idle --> Confirming: game mode, cleanup or update
  Confirming --> Running: "pode", "confirmo" or "sim" within 10 s
  Confirming --> Idle: "não", another phrase or 10 s of silence
  classDef estado stroke:#2F81F7,stroke-width:2px
  class Idle, Confirming, Running estado
```

<sub>Blue border = Orion's state during a risky action that asks for the "sim". With `--dry-run`, "Running" only shows what it would do, without doing it. The 10 s count from the end of the question. The ⚡ ones go straight to "Running", only with "Orion" and the command clearly heard.</sub>

---

## 🩺 When Orion doesn't hear you

**1. Is the microphone arriving?** Run `python3 nivel.py` and talk for 5 s. When the assistant "went deaf" during development, `nivel.py` showed peak 0 the whole time: the microphone was sending silence, not the assistant failing.

| `nivel.py` while you talk | What it means | What to do |
|---|---|---|
| `pico` (peak) near 0 the whole time | Audio isn't arriving: muted microphone or wrong input | Microphone mute key, switch the input in Settings → Sound, or `pactl set-source-mute @DEFAULT_SOURCE@ 0` |
| `pico` = 32767 | The sound is clipping | Lower the input volume and turn off amplification |
| `pico` in the thousands | Microphone is fine | Go to step 2 |

**2. Does it understand you?** Run `.venv/bin/python orion.py --ouvir`. Each utterance shows up with the confidence of each word and whether it would wake Orion, plus a wake counter; nothing is executed.

| What `--ouvir` shows | What it means | What to do |
|---|---|---|
| Nothing | Audio isn't arriving | Go back to step 1 |
| `[unk]` | It heard sound, but the phrase doesn't match the list | Say a listed phrase ("tocar", not "toca") |
| `orion(0.55) ...` without `→ ATIVARIA` | It understood "Orion", but weakly, and the rest wasn't a clear command | Say the whole command in one go or lower `CONFIANCA_MINIMA` |
| `→ ATIVARIA` when you said another word ("Eris", "ir") | False wake-up | Raise `CONFIANCA_MINIMA` |
| Confirmation cancels even when you say "sim" | The short "sim" wasn't recognized | Answer "pode" or "confirmo" |

**The settings** live in `ajustes.py`. The main ones:

| Setting | Default | What it's for |
|---|---|---|
| `NOME` | `"Orion"` | The name and the wake word. It must exist in the Vosk model; the replies use the masculine form |
| `CONFIANCA_MINIMA` | `0.70` | Minimum confidence for "Orion" (0 to 1) |
| `CONFIANCA_COM_COMANDO` · `CONFIANCA_DO_COMANDO` | `0.40` · `0.80` | Weaker "Orion" that still counts, if the command comes through clearly (each word at least 0.80) |
| `JANELA_NOME_FRACO` · `ESPERA_CONTINUAR` | `3.0` · `0.8` | How long the command may come after a weak "Orion" · how long it waits before "Pode falar" |
| `ESPERA_COMANDO` | `5.0` | Seconds waiting for the command after a lone "Orion" |
| `ESPERA_CONFIRMA` | `10.0` | Seconds to answer a confirmation |
| `SEM_CONFIRMAR` · `TRAVA_SEM_CONFIRMAR` | shutdown, reboot, suspend, close everything, be right back · `10.0` | The ⚡ ones, which run without the "sim" (remove one = it asks again) · seconds during which asking again is ignored |
| `SEM_FEEDBACK` · `FIM_RAPIDO` | pause, resume, next, previous, volume, mute, brightness · `0.5` | Commands that stay silent when they work · seconds of unchanged partial and quiet microphone to close their utterance without waiting for Vosk (`0` turns it off) |
| `JANELA_CONTINUACAO` · `FORA_DA_JANELA` | `2.5` · questions and chat | Seconds during which the next command counts without "Orion" (`0` turns it off) · what never counts without it |
| `MAX_EMENDADOS` | `8` | Commands in one utterance; above that, it runs the first ones and warns |
| `CACHE_FALAS` · `CACHE_ATE` | `300` · `120` | How many speeches to keep in `~/.cache/orion/falas` (`0` turns it off) · only sentences up to that many characters |
| `TEMPOS` | `False` | Times each command in `orion.log` (same as `ORION_TEMPOS=1`) |
| `MICROFONE_LIMPO` | `"orion-microfone"` | PipeWire noise and echo filter input; if it doesn't exist, Orion uses the default microphone |
| `ABAIXAR_MUSICA` · `FATOR_ABAIXAR` | `True` · `0.3` | Lowers the music to 30% while Orion listens |
| `INTERROMPER` · `CONFIANCA_PARAR` | `True` · `0.60` | Silencing the voice with "chega", "já entendi"... and the minimum confidence for the stop phrase (0.75 missed more "ok" and "tá bom") |
| `SITES` · `APPS` | 12 websites · 7 apps | What "abre o X" opens: fixed address or program, spoken name and how Orion says it. For apps, `processo` is the exact name "fecha o X" closes (without it, the app doesn't close) |
| `FECHAR_TUDO` | VS Code, Chrome, Firefox, Spotify, OBS, Discord, Files, Settings | The apps for "fecha tudo" (spoken name → process) |
| `DITADO_SILENCIO` | `120` | Seconds of silence before dictation turns itself off |
| `TRADUCAO` | `traducao/translate-pt_en-1_9` | Folder of the pt → en translation model |
| `GRAVAR_OPCOES` | `-w portal -restore-portal-session yes -f 30` | GPU Screen Recorder options (screen through the COSMIC portal, 30 frames per second, no audio) |
| `VOZ_KOKORO` | `"pm_alex"` | Kokoro voice (male; `"pf_dora"` is the female one); `None` uses espeak-ng |
| `CIDADE` | `""` | Weather city, e.g. `"Recife"`; empty = wttr.in figures it out from your connection |
| `PROJETOS` · `PASTA_PROJETOS` | `organize me` · `~/Documents/projetos` | Projects for "abrir", "status" and "onde eu parei?" |
| `POMODORO_FOCO` · `POMODORO_PAUSA` | `25` · `5` | Pomodoro minutes |
| `FRASES_CONTADOR` · `UNIDADES_DE_TEMPO` · `UNIDADE_SEM_NOME` | "conta {}", "cronometra {}"... · second, minute, hour · `"minuto"` | How to ask for the timer, the units (how they're said, how much they're worth, up to which number) and what a bare number means. A new way to ask or a new unit = one line |
| `MAX_CONTADORES` · `JANELA_CONTADOR` | `3` · `True` | Timers at once · the zenity window (`False` = voice only) |
| `SAIR_SUSPENDE` | `True` | "Já volto" suspends after locking (`False` = lock only) |
| `PLAYLIST_ESTUDO` · `SITE_NOTION` · `SITE_ESTUDO` | lo-fi · your Notion page · freeCodeCamp | What study mode plays and opens ("abre o Notion" opens the same page) |
| `TRILHAS` | java (JavaScript) · design (responsive web design) | "Modo estudo java": spoken name → freeCodeCamp course. A new track = one line |
| `BRILHO_NOITE` · `VOLUME_NOITE` | `30` · `20` | What "modo noite" does |
| `PLAYLIST_DESPERTADOR` | `None` | Alarm playlist; `None` = the first one in `playlists.json` |
| `MINECRAFT_CMD` · `CODE_CMD` · `SPOTIFY_CMD` | `None` | Forces the command that opens each app; `None` detects it (deb, Flatpak or Snap) |
| `DOTFILES` | `~/dotfiles` | Where the shutdown bar, `escolher-telas.sh`, `clean` and `upgrade` live |

---

## ⚙️ Technologies used

- [Python 3](https://docs.python.org/3/): all of Orion, using only the standard library besides Vosk and Kokoro
- [Vosk](https://alphacephei.com/vosk/): offline speech recognition, tied to the listed phrases
- [vosk-model-small-pt-0.3](https://alphacephei.com/vosk/models): 31 MB Portuguese model, downloaded separately (kept out of the repository)
- [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx): Orion's neural voice, running locally on the CPU; the model (about 120 MB) is also downloaded separately
- [espeak-ng](https://github.com/espeak-ng/espeak-ng) (optional): fallback voice when Kokoro isn't installed
- [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/) via [`dbus-send`](https://dbus.freedesktop.org/doc/dbus-send.1.html): the Linux standard for controlling music players
- [`pactl`](https://manpages.ubuntu.com/manpages/noble/man1/pactl.1.html): volume, mute and lowering the music (PipeWire or PulseAudio)
- [`parec`](https://manpages.ubuntu.com/manpages/noble/man1/pacat.1.html) or `arecord`: read the default microphone at 16 kHz, mono
- [`ddcutil`](https://www.ddcutil.com/) (optional): external monitor brightness over DDC/CI
- `cosmic-screenshot` and `cosmic-term`: the screenshot and the cleanup terminal, both part of COSMIC
- [`wl-paste`](https://github.com/bugaevc/wl-clipboard) (optional): reads the copied text for "lê em inglês"
- [`wtype`](https://github.com/atx/wtype) (optional): types the dictation on Wayland (COSMIC has the virtual keyboard protocol it uses)
- [GPU Screen Recorder](https://git.dec05eba.com/gpu-screen-recorder/about/) (optional): records the screen through the COSMIC portal
- [speedtest-cli](https://github.com/sivel/speedtest-cli) (optional): the internet test
- [CTranslate2](https://github.com/OpenNMT/CTranslate2) and [SentencePiece](https://github.com/google/sentencepiece) with the pt → en model from [Argos Translate](https://github.com/argosopentech/argos-translate) (optional): offline translation, without PyTorch
- [`loginctl` and `systemctl`](https://www.freedesktop.org/software/systemd/man/latest/): lock, suspend, reboot and shut down
- [wttr.in](https://github.com/chubin/wttr.in): weather forecast as JSON, with no sign-up or key
- [zenity](https://gitlab.gnome.org/GNOME/zenity) (optional, ships with Pop!_OS): the timer and pomodoro window, with the dark theme of the dotfiles bar
- Chrome [Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) (optional): the local extension that closes tabs for "fecha o YouTube"
- [XDG Autostart](https://specifications.freedesktop.org/autostart-spec/latest/): starts Orion on login

---

## 🚀 How to run

Prerequisites: Linux with PipeWire or PulseAudio (tested on Pop!_OS 24.04 with COSMIC), [Python 3](https://www.python.org/downloads/) with `venv`, [Spotify for Linux](https://www.spotify.com/us/download/linux/) (deb, Snap or Flatpak) and a microphone.

**1. Install Orion and speech recognition:**

```bash
git clone https://github.com/briandevbr/Orion.git ~/orion
cd ~/orion
python3 -m venv .venv
.venv/bin/pip install vosk kokoro-onnx
curl -LO https://alphacephei.com/vosk/models/vosk-model-small-pt-0.3.zip
python3 -m zipfile -e vosk-model-small-pt-0.3.zip . && mv vosk-model-small-pt-0.3 modelo && rm vosk-model-small-pt-0.3.zip
```

**2. Download the Kokoro voice** (about 120 MB, goes in the `kokoro/` folder):

```bash
mkdir -p kokoro
curl -L -o kokoro/kokoro-v1.0.int8.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
curl -L -o kokoro/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

**3. Your playlist:** in Spotify, open the playlist → **···** → **Share** → **Copy link to playlist**. The ID is the part between `/playlist/` and the `?`. Put it in `playlists.json` like this: `"treino": "spotify:playlist:YOUR_ID"`.

**4. Your agenda and your city (optional):**

```bash
cp agenda.exemplo.json agenda.json
```

Edit `agenda.json` with your appointments and, if you want, put your city in `CIDADE` in `ajustes.py`.

**5. Running, from the safest test to the full thing:**

```bash
python3 nivel.py                     # is the microphone arriving?
.venv/bin/python orion.py --ouvir     # does it understand you? (runs nothing)
.venv/bin/python orion.py --dry-run   # everything live, but whatever touches the PC is only simulated
.venv/bin/python orion.py             # for real
```

At startup you'll see `Orion pronto (date time) | modo: ... | playlists: treino` and it says "Orion pronto, Senhor." ("Orion ready, Sir."). From there, just say "Orion, ...". To quit, **Ctrl + C**.

**Programs some features use** (Orion tells you out loud when one is missing):

| Feature | Program | How to get it |
|---|---|---|
| Volume, mute, lowering the music | `pactl` | Comes with PipeWire |
| Screenshot and cleanup terminal | `cosmic-screenshot`, `cosmic-term` | Come with COSMIC |
| "Lê em inglês" | `wl-paste` | `sudo apt install wl-clipboard` |
| Brightness and night mode | `ddcutil` | `sudo apt install ddcutil` and DDC/CI turned on in the monitor's menu |
| Opening projects, "onde eu parei?" | VS Code (`code`) | deb, Flatpak or Snap |
| Dictation mode | `wtype` | `sudo apt install wtype` |
| Internet test | `speedtest-cli` | `.venv/bin/pip install speedtest-cli` |
| "Como se diz… em inglês?" | `ctranslate2`, `sentencepiece` and the pt → en model | Step 6 below |
| Screen recording | GPU Screen Recorder | `flatpak install flathub com.dec05eba.gpu_screen_recorder` |
| "Abre o gravador" | OBS | `sudo apt install obs-studio` or the `com.obsproject.Studio` Flatpak |
| Shutdown, reboot, displays and cleanup | dotfiles in `~/dotfiles` | Change the path in `DOTFILES` in `ajustes.py` |
| Timer and pomodoro window | `zenity` | Ships with Pop!_OS (`zenity --version`) |
| "Fecha o YouTube" (tabs) | Google Chrome + the Orion extension | Step 7 below |

```bash
which pactl wl-paste ddcutil cosmic-screenshot cosmic-term code loginctl wtype zenity
```

**6. Offline translation (optional):** the Argos Translate pt → en model (70 MB to download, 80 MB in the folder) goes in the `traducao/` folder, which is kept out of git.

```bash
.venv/bin/pip install ctranslate2 sentencepiece
mkdir -p traducao
curl -L -o traducao/pt_en.zip https://argos-net.com/v1/translate-pt_en-1_9.argosmodel
python3 -m zipfile -e traducao/pt_en.zip traducao/ && rm traducao/pt_en.zip
ls traducao/translate-pt_en-1_9   # you should see: model  sentencepiece.model ...
```

**7. Closing tabs by voice (optional):** "Orion, fecha o YouTube" closes Chrome tabs through an extension that lives in the repository itself. Once:

```bash
bash extensao-chrome/instalar.sh
```

It registers the bridge with Chrome and shows the extension's path. Then, in Chrome: open `chrome://extensions`, turn on **Developer mode** (top right), click **Load unpacked** and pick the `extensao-chrome/extensao` folder. The ID must be `jcghicacjacfbcoejihcabgnfkbakgaa`. Without the extension (or with Chrome closed), Orion says so and closes nothing.

**Gotchas:**
- `python3 -m venv` complaining about `ensurepip`: a system package is missing, `sudo apt install python3-venv`.
- Without the `kokoro/` folder, the voice falls back to espeak-ng (more robotic). Without that too, Orion only beeps.
- `nivel.py` showing peak 0: see [When Orion doesn't hear you](#-when-orion-doesnt-hear-you).
- The alarm only rings with the PC on and Orion running: a suspended PC won't wake up by itself. That's why "já volto" doesn't suspend with an alarm set.
- A suspended PC doesn't hear your voice: wake it with a key or the mouse, then say "Orion, voltei".
- One program quiet and everything else normal (the browser, a game, Orion's voice): Orion fixes it by itself within 1 minute if the volume got stuck at the level it lowers to ("o PipeWire tinha guardado o volume abaixado; voltou ao normal" in the terminal). `grep -E '"channelVolumes":\[0\.(02[67]|0007)' ~/.local/state/wireplumber/stream-properties` shows which ones are stuck. To fix it by hand, with the program playing sound: `pactl -f json list sink-inputs | python3 -c 'import json,sys; [print(s["index"]) for s in json.load(sys.stdin) if (v := [c["value"] for c in s["volume"].values()]) and all(abs(x - 19660) <= 700 or abs(x - 5898) <= 700 for x in v)]' | xargs -r -I{} pactl set-sink-input-volume {} 100%`. If the program shows another volume (e.g. 50%), it wasn't Orion: check the volume inside the program itself (the YouTube player, for example).
- Weather needs internet. Without it, "bom dia" skips the weather and "Orion, clima" tells you.
- Dictation: the small model's free recognizer gets a lot wrong (see the numbers in [Tests](#-tests)). It's good for drafts, not final text.
- Screen recording: the first time, COSMIC opens a window for you to pick the screen. After that, the recorder remembers.

**Start on login:**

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

When started by login, with no terminal, Orion writes everything to `orion.log`. To stop it: `pkill -f orion.py`. To remove it from login: `rm ~/.config/autostart/orion.desktop`.

---

## 🧪 Tests

```bash
bash testes/rodar-testes.sh
```

464 tests that run in a minute and a bit and don't touch the PC. `rodar-testes.sh` closes the tests' `PATH`: only the fake programs from `testes/falsos/bin` and a few basics (`bash`, `git`, `cat`...) get in. The fake `systemctl`, `pactl`, `dbus-send` (Spotify), `ddcutil` and the others only record what they received, and nothing installed on your PC (Minecraft, Spotify, `wl-paste`) is ever called. A fake clock tests the alarm and the pomodoro without waiting, and a fake local server answers in place of wttr.in. At the end, the test checks that the Vosk model knows every word in the phrases and that the voice produces audio.

The fakes all follow the same idea: `wtype` records the text that would be typed, `speedtest-cli` returns a ready-made measurement, `gpu-screen-recorder` only creates the file when it gets the stop signal, and `obs`, `cosmic-files` and `cosmic-settings` only record that they were opened. In dictation and translation, the free recognizer is replaced by a fake that returns ready-made text, with the timing of each word. The fake `zenity` keeps the window's text and bar and can "click" Pause or Cancel; the fake clock jumps hours (and simulates the PC sleeping) without waiting. For "fecha o YouTube", the real bridge (`ponte.py`) talks to a fake Chrome, and the extension's rule (`combina.js`) runs in Node, if it's installed. Nothing really suspends, shuts down or closes.

**Measured with synthetic voices** (3 natural Kokoro voices and 2 robotic espeak ones, clean and with light noise). It's not your voice, so treat it as an estimate. Vosk adds a tiny random noise when processing audio (Kaldi's *dither*), so the same utterance can change from one run to the next; that's why some numbers are a range over 3 runs. "Previous" = the version before the timer, "já volto" and "fecha o X", measured the same way:

| What | Result |
|---|---|
| Conversation without "Orion" becoming a command | 0 of 600 (previous: 0 of 600) |
| "Orion" + a sentence that isn't a command becoming a command | 1 of 80 (previous: 1 of 80) |
| Worst case: "Orion" + conversation ("Orion, vai chover hoje?") | 55 of 600 (previous: 55 of 600) |
| Conversation right after a command, without "Orion" (continuation window) | 8 of 600: 5 are "vamos jogar bola…" (let's play ball) becoming game mode, which still asks for the "sim" |
| A ⚡ command (no "sim") triggered by conversation | 1 of 1,280 (see [Security](#-security)) |
| Commands that already existed (740 utterances: music, PC, websites, chained) | 564 to 571 right (previous: 577 to 579). The 1% drop came from the new timer and "fecha o X" phrases |
| Timer ("conta vinte", "conta trinta segundos", "me avisa em dez minutos"…) | Natural voices: 42 of 42 clean, 41 of 42 with noise. Robotic: 30 of 56 |
| "Já volto" and variations | Natural voices: 18 of 18 clean, 15 of 18 with noise |
| Dictation: words right | Natural voices: 89% to 100%. Robotic: 13% to 90% |
| "parar ditado" on its own, with "Orion" before it or glued to the end of the text | 23 of 30 (natural voices: 18 of 18) |
| Dictation or conversation stopping dictation without anyone asking | 0 of 380 |
| "Como se diz… em inglês?" in one go, with the right sentence | Natural voices: 15 of 15 clean, 5 of 15 with noise. Robotic: 1 of 20 |
| New commands (onde eu parei, dictation, internet, update, close everything, recording, translation) | 68 of 90 (natural voices: 53 of 54) |

**Response time**, from the end of your speech until each thing happens. Measured with `orion.py --dry-run` listening to a WAV instead of the microphone, fake programs, a `paplay` that waits for the audio's real length and the real Kokoro pinned to 2 cores; median of 3. "1st time" = a sentence not yet in the speech cache:

| Command | Previous | Now | What changed |
|---|---|---|---|
| "pausar" | 3.22 s | **0.80 s** | Silent when it works, plus quick end (Vosk closes the utterance in 0.77 s) |
| "próxima" | 3.27 s | **0.97 s** | Silent when it works |
| "volume trinta" | 4.02 s | **0.62 s** | Silent when it works, plus quick end |
| "abre o YouTube" | 3.43 s (browser opens at 2.37 s) | **2.83 s**, 1st time 3.28 s (browser at 0.00 s) | Opens before speaking; the speech comes from the cache |
| "modo estudo" | 18.03 s (1st action at 6.37 s) | **15.35 s**, 1st time 17.01 s (1st action at 0.00 s) | Displays and websites during the speech; sentence-by-sentence speech (starts at 0.40 s, was 1.44 s); cache |
| "tocar principal" | 3.96 s (music at 2.91 s) | **3.24 s** (music at 2.23 s), 1st time 4.06 s | The speech comes from the cache |
| Startup, until "Orion pronto" | 1.48 to 1.68 s | **1.25 to 1.30 s** | Kokoro loads alongside Vosk |

Tried and left out: repeating the quick phrases in the grammar also made Vosk close the utterance sooner, but it cost 18 hits out of 740 and 3 more false triggers. And "fechar a aba do X" (close the X tab) was dropped because "aba do" stole "abre o" ("abre o X" hits fell from 166 to 156 out of 200).

---

## 🤝 Contributing

Personal project, with no external contribution process for now. Ideas and bug reports are welcome via [issues](https://github.com/briandevbr/Orion/issues).

---

## 📄 License

Distributed under the [MIT](./LICENSE) license: use, study and adapt it freely, keeping the copyright notice. The voice models are not included in the repository: Vosk's and Kokoro's are downloaded separately and follow their authors' Apache 2.0 license. The translation model (OPUS-MT, packaged by Argos Translate) is also downloaded separately and follows the CC-BY 4.0 license. The header banner was made for the project and follows the same MIT license.

---

<div align="center">
  <sub>Made by <a href="https://github.com/briandevbr">David Brian</a> · local voice assistant on Pop!_OS</sub>
</div>
