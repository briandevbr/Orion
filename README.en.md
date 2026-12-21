<div align="center">

# 🎙️ Iris

> 🌐 Leia em [Português](./README.md)

<a href="#-security"><img src="./assets/banner-terminal.svg" width="640" alt="Animated terminal running python iris.py --dry-run, with the program's real output in Portuguese appearing line by line: Iris pronta (20/12 23:08) | modo: dry-run | playlists: treino (Iris ready); comando: desligar (command: shut down); Confirma? Diga sim ou não. (Confirm? Say yes or no.); confirmado (confirmed); [dry-run] aqui eu rodaria: systemctl poweroff (NÃO executado) (dry-run: this is where I would run systemctl poweroff, NOT executed)."/></a>

[![Stack](https://skillicons.dev/icons?i=python,linux)](#️-technologies-used)

[![Status](https://img.shields.io/badge/status-MVP-orange?style=flat-square)](#️-voice-commands)
[![Audio](https://img.shields.io/badge/audio-100%25%20local-2F81F7?style=flat-square)](#-security)
[![License](https://img.shields.io/badge/license-MIT-yellow?style=flat-square)](./LICENSE)

`Python · offline Vosk + Spotify via D-Bus · MIT`

</div>

A voice assistant that runs entirely on your Linux PC: you say "Iris, tocar treino" ("Iris, play workout") and Spotify opens and plays the playlist. Speech recognition is offline, with [Vosk](https://alphacephei.com/vosk/), and your voice can only pick commands from a fixed list: no audio leaves the computer and no sentence ever becomes a terminal command. **MVP:** play a playlist, pause, resume and shut down the PC with voice confirmation, running on the author's PC (Pop!_OS 24.04 with COSMIC).

> [!NOTE]
> Iris understands Brazilian Portuguese only: the commands below are the exact Portuguese phrases, with the English meaning next to them.

---

## 📑 Table of Contents

- [🗂️ Project Structure](#️-project-structure)
- [🗂️ Project Structure - tree](#️-project-structure---tree)
- [🗣️ Voice commands](#️-voice-commands)
- [🧠 How Iris understands](#-how-iris-understands)
- [🔒 Security](#-security)
- [🩺 When Iris doesn't hear you](#-when-iris-doesnt-hear-you)
- [⚙️ Technologies used](#️-technologies-used)
- [🚀 How to run](#-how-to-run)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)

---

## 🗂️ Project Structure

| Path | Description |
|---|---|
| `iris.py` | The whole assistant (481 lines): reads the microphone, recognizes speech with Vosk, checks the fixed command list and controls Spotify and shutdown. The tuning options sit at the top of the file |
| `playlists.json` | Spoken name → Spotify playlist map (`{"treino": "spotify:playlist:ID"}`). Each name becomes a "tocar {name}" command |
| `nivel.py` | Measures the microphone for 5 s (peak and average) to check whether audio is arriving before blaming Iris |
| `assets/` | Header banner (`banner-terminal.svg`): a terminal with the real output of `iris.py --dry-run` appearing line by line, animated with CSS only |
| `.gitignore` | Keeps the Python environment (`.venv/`), the voice model (`modelo/`) and the log (`iris.log`) out of the repository; they are created during setup |
| `LICENSE` | The project's MIT license text |
| `README.en.md` | This documentation in English |
| `README.md` | This documentation in Portuguese |

---

## 🗂️ Project Structure - tree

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

## 🗣️ Voice commands

| You say | What Iris does |
|---|---|
| "Iris, tocar treino" (play workout) | Opens Spotify if it is closed (waits up to 20 s for it to start) and plays the `treino` playlist from `playlists.json` |
| "Iris, pausar" (pause) | Pauses the music |
| "Iris, continuar" (resume) | Plays again; if Spotify is closed, it says so instead of opening it |
| "Iris, desligar o computador" (shut down the computer) | Asks "Confirma? Diga sim ou não." (Confirm? Say yes or no.) and only shuts down on "sim" (yes) said within 10 s |
| "Iris" (alone) | Beeps and waits 5 s for the command |
| "Iris" + something not on the list | Runs nothing: answers "Não entendi." (I didn't understand) or, if it only recognized "Iris", beeps and waits for the command |

**Exact phrase:** Iris only recognizes these phrases. "Toca treino", "pausa" and "continua" (casual variants) don't count. Each new name in `playlists.json` becomes a "tocar {name}" on its own; if the voice model doesn't know a word in the name (an English name, for example), Iris warns at startup and leaves that command out.

> [!NOTE]
> "Tocar" uses Spotify's `OpenUri` over MPRIS. In some versions of the Linux app, it only opens the playlist page without playing. In that case Iris sends `Play` right after, and Spotify may resume the track that was playing before instead of the playlist.

---

## 🧠 How Iris understands

```mermaid
flowchart LR
  A["Microphone<br/>parec or arecord · 16 kHz"] --> B["Offline Vosk<br/>only the listed phrases"]
  B --> C{"Is Íris the 1st word<br/>with confidence ≥ 0.70?"}
  C -->|yes| D["Fixed list<br/>tocar · pausar · continuar · desligar"]
  C -->|no| F["Silently ignored"]
  D --> E["Spotify via D-Bus<br/>or systemctl poweroff"]
  classDef etapa stroke:#2F81F7,stroke-width:2px
  class A,B,C,D,E etapa
```

<sub>Every utterance follows this path, left to right. Anything that doesn't match the list stops at Vosk (becomes `[unk]`) or at the "Íris" check.</sub>

**Listen:** `iris.py` reads the default microphone in 0.125 s chunks with `parec` (PipeWire or PulseAudio) or, if it's missing, with `arecord`.

**Recognize:** Vosk gets the list of possible phrases ("Íris", the commands with and without "Íris" in front, "sim" and "não") and can only answer with one of them. In free speech, the small Portuguese model gets about 1 in 3 words wrong on the Common Voice test, according to the [Vosk models page](https://alphacephei.com/vosk/models); tied to the list, it only has to choose among a few phrases.

**Wake up:** "Íris" has to be the **first** recognized word of the utterance and have at least `CONFIANCA_MINIMA` confidence: in "pausar, Íris", for example, nothing happens.

**Run:** the rest of the phrase goes to the `interpretar()` function, which compares it with the fixed list and returns an action or nothing. Spotify gets `OpenUri`, `Play` and `Pause` over [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/), and the app is launched the way it was installed: Flatpak, Snap or .deb, detected automatically.

---

## 🔒 Security

| Rule | How the code enforces it |
|---|---|
| Your voice never becomes a terminal command | The text only goes through `interpretar()`, which compares the phrase with the fixed list. No command is built from what was said and nothing runs with `shell=True` |
| Shutdown asks for confirmation | Only "sim" said within 10 s shuts down; "não", any other phrase or silence cancel |
| Only plays playlists from the file | The URI is checked (`spotify:playlist:` + 22 characters); an ID still set to `ID_AQUI` is refused with a warning |
| Audio stays on the PC | Vosk runs locally and Iris opens no network connection: it talks to Spotify over the session's own D-Bus |
| Safe to test | `--dry-run` only shows `systemctl poweroff`; `--ouvir` shows what it heard and runs nothing |
| One Iris at a time | A lock at `$XDG_RUNTIME_DIR/iris.lock` makes a second copy exit with "A Iris já está rodando." (Iris is already running) |

```mermaid
stateDiagram-v2
  direction LR
  Idle --> Confirming: "Iris, desligar o computador"
  Confirming --> ShuttingDown: "sim" within 10 s
  Confirming --> Idle: "não", another phrase or 10 s of silence
  classDef estado stroke:#2F81F7,stroke-width:2px
  class Idle, Confirming, ShuttingDown estado
```

<sub>Blue border = Iris state during shutdown. With `--dry-run`, "ShuttingDown" only shows the command, without running it. The 10 s count from the end of the question.</sub>

---

## 🩺 When Iris doesn't hear you

**1. Is the microphone arriving?** Run `python3 nivel.py` and talk for 5 s. When Iris "went deaf" during development, `nivel.py` showed peak 0 the whole time: the microphone was sending silence, not Iris failing.

| `nivel.py` while you talk | What it means | What to do |
|---|---|---|
| `pico` (peak) near 0 the whole time | Audio isn't arriving: muted microphone or wrong input | Microphone mute key, switch the input in Settings → Sound, or `pactl set-source-mute @DEFAULT_SOURCE@ 0` |
| `pico` = 32767 | The sound is clipping | Lower the input volume and turn off amplification |
| `pico` in the thousands | Microphone is fine | Go to step 2 |

**2. Does it understand you?** Run `.venv/bin/python iris.py --ouvir`. Each utterance shows up with the confidence of each word and whether it would wake Iris, plus a wake counter; nothing is executed.

| What `--ouvir` shows | What it means | What to do |
|---|---|---|
| Nothing | Audio isn't arriving | Go back to step 1 |
| `[unk]` | It heard sound, but the phrase doesn't match the list | Say the exact phrase ("tocar", not "toca") |
| `iris(0.55) ...` without `→ ATIVARIA` | It understood "Íris", but confidence was below the minimum | Lower `CONFIANCA_MINIMA` |
| `→ ATIVARIA` when you said another word ("Eris", "ir") | False wake-up | Raise `CONFIANCA_MINIMA` |

**The settings** sit at the top of `iris.py`:

| Setting | Default | What it's for |
|---|---|---|
| `USAR_GRAMATICA` | `True` | `True` = only the listed phrases. `False` = free speech, heavier and less accurate |
| `CONFIANCA_MINIMA` | `0.70` | Minimum confidence for "Íris" (0 to 1) |
| `ESPERA_COMANDO` | `5.0` | Seconds waiting for the command after a lone "Iris" |
| `ESPERA_CONFIRMA` | `10.0` | Seconds to answer "sim" or "não" on shutdown |
| `SPOTIFY_CMD` | `None` | Forces the command that opens Spotify, e.g. `["flatpak", "run", "com.spotify.Client"]`; `None` detects it automatically |

---

## ⚙️ Technologies used

- [Python 3](https://docs.python.org/3/): the assistant (`iris.py`) and the microphone meter (`nivel.py`), using only the standard library besides Vosk
- [Vosk](https://alphacephei.com/vosk/): offline speech recognition, tied to the listed phrases
- [vosk-model-small-pt-0.3](https://alphacephei.com/vosk/models): 31 MB Portuguese model, downloaded separately (kept out of the repository)
- [MPRIS](https://specifications.freedesktop.org/mpris-spec/latest/) via [`dbus-send`](https://dbus.freedesktop.org/doc/dbus-send.1.html): the Linux standard for controlling music players, already part of the system
- [`parec`](https://manpages.ubuntu.com/manpages/noble/man1/pacat.1.html) or `arecord`: read the default microphone at 16 kHz, mono
- [espeak-ng](https://github.com/espeak-ng/espeak-ng) (optional, or `spd-say`): Iris's voice ("Confirma?", "Não entendi."); without it, just a beep and terminal text
- [`systemctl`](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html): shuts the PC down with `systemctl poweroff`
- [XDG Autostart](https://specifications.freedesktop.org/autostart-spec/latest/): starts Iris on login

---

## 🚀 How to run

Prerequisites: Linux with PipeWire or PulseAudio (tested on Pop!_OS 24.04 with COSMIC), [Python 3](https://www.python.org/downloads/) with `venv`, [Spotify for Linux](https://www.spotify.com/us/download/linux/) (deb, Snap or Flatpak) and a microphone.

```bash
git clone https://github.com/briandevbr/Iris.git ~/iris
cd ~/iris
python3 -m venv .venv
.venv/bin/pip install vosk
curl -LO https://alphacephei.com/vosk/models/vosk-model-small-pt-0.3.zip
python3 -m zipfile -e vosk-model-small-pt-0.3.zip . && mv vosk-model-small-pt-0.3 modelo && rm vosk-model-small-pt-0.3.zip
```

**Your playlist:** in Spotify, open the playlist → **···** → **Share** → **Copy link to playlist**. The ID is the part between `/playlist/` and the `?`. Put it in `playlists.json` like this: `"treino": "spotify:playlist:YOUR_ID"`.

**Running, from the safest test to the full thing:**

```bash
python3 nivel.py                     # is the microphone arriving?
.venv/bin/python iris.py --ouvir     # does it understand you? (runs nothing)
.venv/bin/python iris.py --dry-run   # everything live, but shutdown is only simulated
.venv/bin/python iris.py             # for real
```

At startup you'll see `Iris pronta (date time) | modo: ... | playlists: treino`. From there, just say "Iris, ...". To quit, **Ctrl + C**.

**Gotchas:**
- `python3 -m venv` complaining about `ensurepip`: a system package is missing, `sudo apt install python3-venv`.
- Without `espeak-ng`, Iris doesn't speak and "Confirma?" becomes just a beep. For a voice: `sudo apt install espeak-ng`.
- `nivel.py` showing peak 0: see [When Iris doesn't hear you](#-when-iris-doesnt-hear-you).

**Start on login:**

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

When started by login, with no terminal, Iris writes everything to `iris.log`. To stop it: `pkill -f iris.py`. To remove it from login: `rm ~/.config/autostart/iris.desktop`.

---

## 🤝 Contributing

Personal project, with no external contribution process for now. Ideas and bug reports are welcome via [issues](https://github.com/briandevbr/Iris/issues).

---

## 📄 License

Distributed under the [MIT](./LICENSE) license: use, study and adapt it freely, keeping the copyright notice. The Vosk voice model is not included in the repository: it's downloaded separately and follows its authors' Apache 2.0 license. The header banner was made for the project and follows the same MIT license.

---

<div align="center">
  <sub>Made by <a href="https://github.com/briandevbr">David Brian</a> · local voice assistant on Pop!_OS</sub>
</div>
