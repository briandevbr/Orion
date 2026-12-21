<div align="center">

# 🎙️ Orion

> 🌐 Leia em [Português](./README.md)

<a href="#-security"><img src="./assets/banner-terminal.svg" width="640" alt="Animated terminal running python orion.py --dry-run. The lines appear one by one: Orion pronto (20/12 23:08) | modo: dry-run | playlists: treino; comando: desligar; Confirma? Diga sim ou não.; confirmado; [dry-run] aqui eu rodaria: systemctl poweroff (NÃO executado)."/></a>

[![Stack](https://skillicons.dev/icons?i=python,linux)](#️-technologies-used)

[![Status](https://img.shields.io/badge/status-evolving-orange?style=flat-square)](#️-voice-commands)
[![Audio](https://img.shields.io/badge/audio-100%25%20local-2F81F7?style=flat-square)](#-security)
[![Tests](https://img.shields.io/badge/tests-330%20passing-3FB950?style=flat-square)](#-tests)
[![License](https://img.shields.io/badge/license-MIT-yellow?style=flat-square)](./LICENSE)

`Python · offline Vosk + Kokoro voice + Spotify via D-Bus · MIT`

</div>

A Jarvis-style voice assistant that runs entirely on your Linux PC. Say "Orion, modo estudo" ("study mode") and it extends the displays and opens Notion, freeCodeCamp and a lo-fi playlist. Say "Orion, pausa a música e abre o YouTube" ("pause the music and open YouTube") and it does both. Say "Orion, me acorda às seis" ("wake me up at six") and at six it plays your playlist. If an answer runs long, a "chega" ("enough") silences it. Speech recognition is offline, with [Vosk](https://alphacephei.com/vosk/), and the voice is [Kokoro](https://github.com/thewh1teagle/kokoro-onnx), a neural voice that also runs locally. Your speech can only pick actions from a fixed list of almost 3,000 phrases: no audio leaves the computer and no sentence ever becomes a terminal command. Built and tested on the author's PC (Pop!_OS 24.04 with COSMIC), and it always calls you "Senhor" ("Sir").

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
| `voz.py` | The voice: Kokoro (`pm_alex` for Portuguese, `af_heart` for English), with espeak-ng, spd-say and a beep as fallbacks. Merges the answers of chained commands into one, stops when you say "chega" ("enough") and keeps the last answer for "repete" ("say it again") |
| `relogio.py` | Alarm, snooze and timed reminders; says times and dates in words |
| `estudo.py` | Study mode, pomodoro, opening a project with a local server, git status, "onde eu parei?" ("where did I stop?"), reading in English and word of the day |
| `pc.py` | PC health (CPU, memory, temperature, disk, battery), screenshot, cleanup, monitor brightness, internet speed test, system update and screen recording |
| `sistema.py` | Shutdown and reboot through the dotfiles bar, lock, suspend, displays (Super+P), the fixed list of websites and apps, and the typing for dictation |
| `rotina.py` | Game mode, movie mode, "fecha tudo" ("close everything"), "I'm leaving" and "I'm back", date, weather and agenda |
| `traducao.py` | "Como se diz… em inglês?" ("how do you say… in English?"): offline translation with the Argos Translate model, running on CTranslate2 |
| `conversa.py` | Thank you, say it again, help, "how are you?", "who are you?" and "never mind" |
| `playlists.json` | Map of spoken name → Spotify playlist (`{"treino": "spotify:playlist:ID"}`). Each name becomes a "tocar {name}" command |
| `palavras.json` | The 40 English words for "palavra do dia" (word of the day), with meaning and example. Edit it freely |
| `agenda.exemplo.json` | Agenda template: copy it to `agenda.json` (kept out of git) and write it the way Orion should say it |
| `nivel.py` | Measures the microphone for 5 s (peak and average) so you know the audio is arriving before blaming Orion |
| `testes/` | The automated tests (`testar-orion.py`) and the fake programs (`falsos/`) that stand in for Spotify, sound, `systemctl` and the rest |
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
├── 📁 testes
│  ├── 📁 dados
│  │  └── 🔧 clima.json
│  ├── 📁 falsos
│  │  ├── 📁 bin
│  │  │  └── ⚙️ code, cosmic-files, cosmic-screenshot, cosmic-settings, cosmic-term, dbus-send, ddcutil, flatpak, gpu-screen-recorder, loginctl, obs, pactl, paplay, pkill, python3, speedtest-cli, systemctl, wl-paste, wtype, xdg-open, xdg-user-dir
│  │  └── 📁 dotfiles
│  │     └── 📁 atalhos-do-sistema
│  │        ├── ⚙️ desligar-hacker.sh
│  │        └── ⚙️ escolher-telas.sh
│  ├── ⚙️ rodar-testes.sh
│  └── ⚙️ testar-orion.py
├── 🔧 .gitignore
├── 🔧 agenda.exemplo.json
├── ⚙️ ajustes.py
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
├── ⚙️ traducao.py
└── ⚙️ voz.py
```

---

## 🗣️ Voice commands

Every phrase starts with "Orion" ("Orion, pausar"). The main phrase comes first and, after the slash, other forms that also work. ⚠️ = asks for confirmation first.

Almost every command accepts the imperative ("pausa", "abre", "toca"), the infinitive ("pausar") and "pode…" ("pode pausar", "you may pause"), with or without an article.

### 🔗 Several commands at once and silencing the voice

| You say | What Orion does |
|---|---|
| "pausa a música e abre o YouTube" (pause the music and open YouTube) / "…e depois…" (and then), "…em seguida…", "…também…" (also), "…aí…", "…além disso…" | Runs the commands in the order you said them and answers once: "Música pausada e abrindo o YouTube, Senhor." |
| "abre o Claude e o zape" (open Claude and WhatsApp) / "abre o YouTube, o Instagram e o email" | The first command's verb carries over to the others. Works even when the recognizer swallows the "e" ("abrir claude o zape") |
| "me acorda às cinco e meia e pausa" (wake me at half past five and pause) | The "e" (and) inside the time doesn't split anything: it sets 05:30 and pauses |
| "pausa e fecha tudo" (pause and close everything) | The normal commands run and the risky one asks for the "sim" at the end (only one per utterance) |
| "pausa e lá sei o quê" (pause and whatever) | Runs what it understood and says: "Não entendi a parte: lá sei o quê." ("I didn't get the part: …") |
| While it talks: "chega", "já deu", "tá bom", "pode parar", "beleza", "ok", "entendi", "já entendi" (enough, OK, got it) | Silences the voice at once, no "Orion" needed. The action goes on (study mode still opens everything) |

### 🎵 Music and volume

| You say | What Orion does |
|---|---|
| "tocar treino" (play workout) / "toca a treino", "solta a treino", "bota minha treino", "coloca a playlist treino" | Opens Spotify if it's closed and plays the `treino` playlist from `playlists.json` (works for every playlist) |
| "pausar" (pause) · "continuar" (resume) | Pauses or resumes |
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
| "modo estudo" (study mode) / "bora estudar", "hora de estudar", "quero estudar" | Extends the displays, plays the lo-fi from `PLAYLIST_ESTUDO` and opens Notion and freeCodeCamp (not VS Code) |
| "pomodoro" / "modo foco" (focus mode) | 25 min of focus and 5 of break (15 after 4 focus blocks), announcing each switch |
| "quanto falta?" (how long left?) · "parar pomodoro" (stop pomodoro) | Says the time left or stops it |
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

### 💻 PC

| You say | What Orion does |
|---|---|
| "como tá o pê cê?" (how's the PC?) / "temperatura do computador", "status do computador" | Says CPU, memory, temperature, free disk, uptime and battery |
| "print" (screenshot) / "tira um print", "captura de tela" | Saves the screen to the Pictures folder |
| "bloquear" (lock) / "travar a tela" | Locks the screen |
| "suspender" (suspend) ⚠️ | Suspends the PC |
| "reiniciar" (reboot) ⚠️ | Reboots through the same bar as shutdown, which can be cancelled |
| "desligar o computador" (shut down the computer) ⚠️ | Shuts down through the dotfiles bar |
| "faxina" (cleanup) / "limpar o computador" ⚠️ | Runs the dotfiles `clean` in a terminal (the password is asked there) and says how much space it freed |
| "atualiza o sistema" (update the system) / "atualiza o computador" ⚠️ | Runs the dotfiles `upgrade` in a terminal (apt, Flatpak and the rest; the password is asked there) and, when you close it, says how many apt packages were upgraded |
| "fecha tudo" (close everything) / "fecha todos os programas" ⚠️ | Gently closes (SIGTERM) the apps in `FECHAR_TUDO`. Never the terminal, Orion or the session |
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
| "tô saindo" (I'm leaving) / "já volto", "fui" | Pauses the music and locks the screen; the monitor turns off by itself through power saving |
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
  C -->|yes| D["Fixed list<br/>~2,800 phrases → 67 actions"]
  C -->|no| F["Silently ignored"]
  D --> G{"Risky action?"}
  G -->|yes| H["Confirma, Senhor?<br/>yes/no-only grammar"]
  G -->|no| E["Runs it<br/>Spotify, pactl, apps, systemctl"]
  H -->|pode, confirmo, sim| E
  classDef etapa stroke:#2F81F7,stroke-width:2px
  class A,B,C,D,E,G,H etapa
```

<sub>Every utterance takes this path, left to right. Anything that doesn't match the list stops at Vosk (it becomes `[unk]`) or at the "Orion" check.</sub>

**Listening:** `orion.py` reads the default microphone in 0.125 s chunks with `parec` (PipeWire or PulseAudio) or, if it's missing, with `arecord`. If there's an `orion-microfone` input, an optional PipeWire filter that removes noise and echo, `parec` reads from it and says "🎤 usando o Microfone limpo" ("using the clean microphone").

**Lowering the music:** mid-sentence, as soon as "Orion" shows up in Vosk's partial result, it lowers the other sounds (Spotify, videos) through `pactl` and restores the volume when the conversation ends.

**Recognizing:** Vosk gets the list of possible phrases (the commands with and without "Orion" in front) and can only answer with one of them. In free speech, the small Portuguese model gets about 1 in 3 words wrong on the Common Voice test, according to the [Vosk models page](https://alphacephei.com/vosk/models); tied to the list, it only has to pick among known phrases. While waiting for a "sim", it switches to a small grammar with only yes, no and a few "decoys" (words that sound like "sim", such as "assim" and "cinco", which only cancel). With the big list, a short "sim" used to come out as "cinco" (five) or "saindo" (leaving).

**Waking up:** "Orion" must be the **first** recognized word of the utterance: in "pausar, Orion", for example, nothing happens. With at least `CONFIANCA_MINIMA` (0.70) confidence, it wakes right away. A weaker "Orion" (from 0.40) also counts when the rest is a complete command from the list, with every word clearly heard (0.80), in the same utterance or in the next one, up to 3 s later (when you pause after "Orion"). Measured on 960 synthetic utterances in 5 voices, this raised the hit rate from 61% to 83% without noise and from 35% to 80% with light noise, with no extra false wake-up on 150 ordinary sentences. Later, the name changed from "Íris" to "Orion": "Íris" starts with a vowel and sounds like "isso" and "e", and said on its own it only came out strong 15 times out of 30. In a test of 19 names (8 commands, 5 voices and 3 noise levels), "Orion" woke up 87% of the time ("Íris": 82%), came out strong on its own 29 times out of 30 and gave no false command on the 150 ordinary sentences. Sentences that start alike ("Oriente…", "Horário…") can still wake it.

**Not talking over you:** after a lone "Orion", it waits 0.8 s before "Pode falar, Senhor.". If you're already saying the command, it doesn't interrupt and doesn't throw away what you said.

**Running:** the rest of the sentence goes to the `interpretar()` function, which compares it against the fixed list and returns an action or nothing. Each action calls its module: Spotify gets `OpenUri`, `Play`, `Pause`, `Next` and `Previous` over [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/), volume goes through `pactl` and programs open with a fixed list of arguments.

**Chaining:** "pausa a música e abre o YouTube" becomes two commands. The utterance is split by looking for pieces that are phrases on the list, always preferring the split with the fewest leftover words, and the connectors ("e", "depois", "em seguida", "também"...) only count between two commands. That's why the "e" in "cinco e meia" (half past five) splits nothing. A piece with no verb after a command ("…e o zape") uses the previous command's verb, but only if the result is a phrase on the list. Since the short "e" sometimes disappears in recognition, a piece starting with "o" or "a" right after a command also counts. A leftover piece with no connector next to it turns the whole utterance into "Não entendi": without that rule, "Orion, que filme a gente vai ver hoje?" ("what movie are we watching today?") became agenda + "vai chover". Vosk accepts chained phrases without any change, because it builds the grammar as word pairs that go back to the start after each phrase (checked in the vosk-api code).

**Silencing the voice:** while it talks, a third, very small recognizer listens to the microphone only for the stop phrases ("chega", "já entendi"...). It has "decoys" with the words Orion itself says ("achei", "abrindo", "Senhor"...): without them, the "achei" in its own voice became "chega" and it silenced itself. Measured without the echo filter, at full volume: Orion's voice interrupted itself 0 times in 178 answers, and another voice saying the stop phrase silenced it 52 times out of 64 (46 out of 48 without the most robotic voice). With the `orion-microfone` filter, its voice doesn't even reach the recognizer.

**Free speech (dictation and translation):** in dictation and for the sentence to translate, a recognizer with no list does the listening, created only for that moment. It gets a lot fewer words right (see [Tests](#-tests)), so nothing it hears becomes a command: in dictation it becomes typed text, and in translation it becomes the sentence to translate. To leave dictation, a small grammar with only "parar ditado" listens alongside, and the typed text is cut where the request started. In "como se diz bom dia em inglês?" said in one go, the grammar recognizes the "como se diz" and the same audio is heard again by the free recognizer to get the "bom dia".

**Speaking:** the answer comes from Kokoro, which generates the audio on the PC itself, using only the CPU. Long texts (reading and "bom dia") come out in chunks, so it starts talking right away. Without the `kokoro/` folder it uses espeak-ng; with nothing, just a beep and terminal text.

---

## 🔒 Security

| Rule | How the code enforces it |
|---|---|
| Voice never becomes a terminal command | The text only goes through `interpretar()`, which compares the phrase against the fixed list. No command is built from what was said and nothing runs with `shell=True` |
| Fixed addresses | The websites and apps (`SITES` and `APPS`) and the weather address live in `ajustes.py`. Your speech only picks *which* one to open; a test checks that every "abrir" phrase points to a key in that list, with `https://` |
| Risky actions ask for confirmation | Shutdown, reboot, suspend, game mode, cleanup, system update and "fecha tudo" only run with "pode", "confirmo" or "sim" within 10 s; "não", any other phrase or silence cancels. In chained commands, only one per utterance |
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
  Idle --> Confirming: shutdown, reboot, suspend, game mode, cleanup, update or close everything
  Confirming --> Running: "pode", "confirmo" or "sim" within 10 s
  Confirming --> Idle: "não", another phrase or 10 s of silence
  classDef estado stroke:#2F81F7,stroke-width:2px
  class Idle, Confirming, Running estado
```

<sub>Blue border = Orion's state during a risky action. With `--dry-run`, "Running" only shows what it would do, without doing it. The 10 s count from the end of the question.</sub>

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
| `MICROFONE_LIMPO` | `"orion-microfone"` | PipeWire noise and echo filter input; if it doesn't exist, Orion uses the default microphone |
| `ABAIXAR_MUSICA` · `FATOR_ABAIXAR` | `True` · `0.3` | Lowers the music to 30% while Orion listens |
| `INTERROMPER` · `CONFIANCA_PARAR` | `True` · `0.60` | Silencing the voice with "chega", "já entendi"... and the minimum confidence for the stop phrase (0.75 missed more "ok" and "tá bom") |
| `SITES` · `APPS` | 12 websites · 7 apps | What "abre o X" opens: fixed address or program, spoken name and how Orion says it |
| `FECHAR_TUDO` | VS Code, Chrome, Firefox, Spotify, OBS, Discord, Files, Settings | The apps for "fecha tudo" (spoken name → process) |
| `DITADO_SILENCIO` | `120` | Seconds of silence before dictation turns itself off |
| `TRADUCAO` | `traducao/translate-pt_en-1_9` | Folder of the pt → en translation model |
| `GRAVAR_OPCOES` | `-w portal -restore-portal-session yes -f 30` | GPU Screen Recorder options (screen through the COSMIC portal, 30 frames per second, no audio) |
| `VOZ_KOKORO` | `"pm_alex"` | Kokoro voice (male; `"pf_dora"` is the female one); `None` uses espeak-ng |
| `CIDADE` | `""` | Weather city, e.g. `"Recife"`; empty = wttr.in figures it out from your connection |
| `PROJETOS` · `PASTA_PROJETOS` | `organize me` · `~/Documents/projetos` | Projects for "abrir", "status" and "onde eu parei?" |
| `POMODORO_FOCO` · `POMODORO_PAUSA` | `25` · `5` | Pomodoro minutes |
| `PLAYLIST_ESTUDO` · `SITE_NOTION` · `SITE_ESTUDO` | lo-fi · Notion · freeCodeCamp | What study mode plays and opens |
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

```bash
which pactl wl-paste ddcutil cosmic-screenshot cosmic-term code loginctl wtype
```

**6. Offline translation (optional):** the Argos Translate pt → en model (70 MB to download, 80 MB in the folder) goes in the `traducao/` folder, which is kept out of git.

```bash
.venv/bin/pip install ctranslate2 sentencepiece
mkdir -p traducao
curl -L -o traducao/pt_en.zip https://argos-net.com/v1/translate-pt_en-1_9.argosmodel
python3 -m zipfile -e traducao/pt_en.zip traducao/ && rm traducao/pt_en.zip
ls traducao/translate-pt_en-1_9   # you should see: model  sentencepiece.model ...
```

**Gotchas:**
- `python3 -m venv` complaining about `ensurepip`: a system package is missing, `sudo apt install python3-venv`.
- Without the `kokoro/` folder, the voice falls back to espeak-ng (more robotic). Without that too, Orion only beeps.
- `nivel.py` showing peak 0: see [When Orion doesn't hear you](#-when-orion-doesnt-hear-you).
- The alarm only rings with the PC on and Orion running: a suspended PC won't wake up by itself.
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

330 tests that run in a minute and a bit and don't touch the PC. `rodar-testes.sh` closes the tests' `PATH`: only the fake programs from `testes/falsos/bin` and a few basics (`bash`, `git`, `cat`...) get in. The fake `systemctl`, `pactl`, `dbus-send` (Spotify), `ddcutil` and the others only record what they received, and nothing installed on your PC (Minecraft, Spotify, `wl-paste`) is ever called. A fake clock tests the alarm and the pomodoro without waiting, and a fake local server answers in place of wttr.in. At the end, the test checks that the Vosk model knows every word in the phrases and that the voice produces audio.

The Phase 3 fakes follow the same idea: `wtype` records the text that would be typed, `speedtest-cli` returns a ready-made measurement, `gpu-screen-recorder` only creates the file when it gets the stop signal, and `obs`, `cosmic-files` and `cosmic-settings` only record that they were opened. In dictation and translation, the free recognizer is replaced by a fake that returns ready-made text, with the timing of each word.

**Measured with synthetic voices** (3 natural Kokoro voices and 2 robotic espeak ones, clean and with light noise). It's not your voice, so treat it as an estimate:

| What | Result |
|---|---|
| Conversation without "Orion" becoming a command | 0 of 600 (before the changes: 0 of 600) |
| "Orion" + a sentence that isn't a command becoming a command | 1 of 80 (before: 2 of 80) |
| Worst case: "Orion" + conversation ("Orion, vai chover hoje?") | 54 of 600 (before: 59 of 600) |
| Dictation: words right | Natural voices: 89% to 100%. Robotic: 13% to 90% |
| "parar ditado" on its own, with "Orion" before it or glued to the end of the text | 23 of 30 (natural voices: 18 of 18) |
| Dictation or conversation stopping dictation without anyone asking | 0 of 380 |
| "Como se diz… em inglês?" in one go, with the right sentence | Natural voices: 15 of 15 clean, 5 of 15 with noise. Robotic: 1 of 20 |
| New commands (onde eu parei, dictation, internet, update, close everything, recording, translation) | 68 of 90 (natural voices: 53 of 54) |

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
