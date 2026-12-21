#!/usr/bin/env python3
"""
Iris — assistente de voz LOCAL (MVP).

Fale sempre "Iris" antes do comando:
  "Iris, tocar <nome>"            -> toca a playlist <nome> do playlists.json
  "Iris, pausar" / "Iris, continuar"
  "Iris, desligar o computador"   -> pergunta "Confirma?" e espera "sim" ou "não" (10 s).
                                     No "sim", abre a barra DESLIGANDO do Super+End (dotfiles)
  "Iris, espelhar tela"           -> telas, pelo mesmo script do Super+P (dotfiles).
  "Iris, estender tela"              Também vale "espelhar as telas" e "estender as telas"
  "Iris, só notebook"
  "Iris, só monitor"
  "Iris, abrir filmes"            -> abre o Gocine no navegador ("abrir séries" e "abrir cinema" também)

A Iris fala, com voz feminina, tudo o que vai fazer.

Segurança: o texto reconhecido NUNCA vira comando de shell. Ele só escolhe
uma função de uma lista fixa (ver COMANDOS e Iris.executar). Fora da lista = "não entendi".
Tudo roda no PC: o áudio não sai daqui.

Uso:
  python iris.py                         normal (microfone)
  python iris.py --dry-run               desligar e telas só são simulados (a barra aparece, mas não desliga)
  python iris.py --ouvir                 diagnóstico: mostra o que ouviu e se ativaria (não executa nada)
  python iris.py --arquivo teste.wav     usa um WAV (16 kHz, mono, 16 bits) no lugar do microfone
"""

import argparse
import fcntl
import json
import math
import os
import queue
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import unicodedata
import wave

# ------------------------------ CONFIGURAÇÃO ------------------------------
PASTA = os.path.dirname(os.path.abspath(__file__))
MODELO = os.environ.get("IRIS_MODELO", os.path.join(PASTA, "modelo"))  # vosk-model-small-pt-0.3
PLAYLISTS = os.path.join(PASTA, "playlists.json")
LOG = os.path.join(PASTA, "iris.log")
KOKORO = os.path.join(PASTA, "kokoro")  # kokoro-v1.0.int8.onnx e voices-v1.0.bin
USAR_GRAMATICA = True     # True = só reconhece as frases da lista (mais leve e erra menos)
CONFIANCA_MINIMA = 0.70   # confiança mínima (0 a 1) da palavra "Iris" pra ativar
ESPERA_COMANDO = 5.0      # segundos esperando o comando depois de um "Iris" sozinho
ESPERA_CONFIRMA = 10.0    # segundos esperando "sim" ou "não" no desligar
SPOTIFY_CMD = None        # ex.: ["flatpak", "run", "com.spotify.Client"]. None = detecta sozinho
VOZ = None                # ex.: "mb-br4" ou "pt-br+f3". None = a melhor voz feminina instalada
VELOCIDADE_VOZ = 160      # palavras por minuto
VOZ_KOKORO = "pf_dora"    # voz neural feminina da Kokoro (pasta kokoro/). None = não usar a Kokoro
VELOCIDADE_KOKORO = 1.0   # 1.0 = normal; 1.2 = mais rápida
DOTFILES = os.path.expanduser(os.environ.get("IRIS_DOTFILES", "~/dotfiles"))  # Super+End e Super+P
SITE_FILMES = "https://web.gocine.app/"
TAXA = 16000              # 16 kHz, mono, 16 bits
BLOCO = 4000              # bytes lidos por vez (0,125 s de áudio)
# --------------------------------------------------------------------------

WAKE = "iris"
URI_VALIDA = re.compile(r"^spotify:playlist:[A-Za-z0-9]{22}$")
MPRIS = "org.mpris.MediaPlayer2.spotify"
CANCELOU = 77             # código que o desligar-hacker.sh devolve quando você cancela a barra

# Frases fixas (do jeito que você fala) -> ação. Os "tocar <nome>" vêm do playlists.json.
COMANDOS = {
    "pausar": "pausar",
    "continuar": "continuar",
    "desligar o computador": "desligar",
    "desligar computador": "desligar",
    "espelhar tela": "espelhar",
    "espelhar as telas": "espelhar",
    "estender tela": "estender",
    "estender as telas": "estender",
    "só notebook": "notebook",
    "só o notebook": "notebook",
    "só monitor": "monitor",
    "só o monitor": "monitor",
    "abrir filmes": "filmes",
    "abrir séries": "filmes",
    "abrir cinema": "filmes",
}

# Ação de tela -> o que a Iris fala. O nome da ação é a opção do escolher-telas.sh.
TELAS = {
    "espelhar": "Espelhando as telas, Senhor.",
    "estender": "Estendendo as telas, Senhor.",
    "notebook": "Deixando só a tela do notebook, Senhor.",
    "monitor": "Deixando só o monitor, Senhor.",
}


def normalizar(texto):
    """'Íris, TOCAR Treino!' -> 'iris tocar treino' (minúsculo, sem acento, sem pontuação)."""
    texto = unicodedata.normalize("NFD", texto.replace("[unk]", " ").lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z0-9]+", texto))


def carregar_playlists():
    with open(PLAYLISTS, encoding="utf-8") as f:
        dados = json.load(f)
    playlists = {}
    for nome, uri in dados.items():
        chave = normalizar(nome)
        if not chave or not isinstance(uri, str):
            print(f"⚠ playlists.json: entrada inválida ignorada: {nome!r}")
            continue
        playlists[chave] = {"nome": " ".join(nome.lower().split()), "uri": uri.strip()}
        if not URI_VALIDA.match(uri.strip()):
            print(f"⚠ playlist '{nome}': ID ainda não preenchido ou inválido ({uri})")
    return playlists


def interpretar(palavras, playlists):
    """Frase normalizada (sem o 'iris') -> (ação, argumento) ou None. Lista FIXA."""
    frase = " ".join(palavras)
    for comando, acao in COMANDOS.items():
        if frase == normalizar(comando):
            return (acao, None)
    if palavras[:1] == ["tocar"] and " ".join(palavras[1:]) in playlists:
        return ("tocar", " ".join(palavras[1:]))
    return None


def ler_resultado(js):
    """JSON do Vosk -> lista de (palavra_normalizada, confiança), sem [unk]."""
    r = json.loads(js)
    if "result" in r:
        itens = [(w["word"], w.get("conf", 1.0)) for w in r["result"]]
    else:
        itens = [(w, 1.0) for w in r.get("text", "").split()]
    return [(normalizar(w), c) for w, c in itens if normalizar(w)]


# ------------------------------- SAÍDA DE SOM -------------------------------
def _tocador():
    return next((p for p in ("paplay", "pw-play", "aplay") if shutil.which(p)), None)


def apitar():
    """Bipe curto avisando que ouviu o 'Iris'."""
    tocador = _tocador()
    if not tocador:
        return
    caminho = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "iris-bipe.wav")
    if not os.path.exists(caminho):
        with wave.open(caminho, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(TAXA)
            n = int(TAXA * 0.15)
            w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 880 * i / TAXA))) for i in range(n)))
    try:
        subprocess.run([tocador, caminho], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
    except (OSError, subprocess.TimeoutExpired):
        pass


def vozes_da_iris():
    """Vozes femininas, da melhor pra reserva: a sua (VOZ), a br4 do MBROLA e a feminina do espeak-ng."""
    vozes = [VOZ] if VOZ else []
    if shutil.which("mbrola") and os.path.exists("/usr/share/mbrola/br4/br4"):
        vozes.append("mb-br4")    # pacote mbrola-br4: voz feminina brasileira, mais natural
    vozes.append("pt-br+f3")      # já vem no espeak-ng: feminina, mais robótica
    return vozes


_kokoro = None  # o modelo de voz da Kokoro: carregado na 1ª fala (False = não tem)


def voz_kokoro():
    """A voz neural da Kokoro, carregada uma vez só. None se não estiver instalada."""
    global _kokoro
    if _kokoro is None:
        _kokoro = False
        modelo = os.path.join(KOKORO, "kokoro-v1.0.int8.onnx")
        vozes = os.path.join(KOKORO, "voices-v1.0.bin")
        if VOZ_KOKORO and os.path.exists(modelo) and os.path.exists(vozes):
            try:
                from kokoro_onnx import Kokoro
                _kokoro = Kokoro(modelo, vozes)
            except Exception as e:  # sem a biblioteca ou arquivo com defeito: fica a voz de antes
                print(f"⚠ não consegui carregar a voz Kokoro ({e}): usando o espeak-ng")
    return _kokoro or None


def falar_kokoro(texto, caminho, tocador):
    """Fala com a Kokoro: gera o áudio, grava num WAV de 16 bits e toca. False se não deu."""
    kokoro = voz_kokoro()
    if not kokoro:
        return False
    try:
        audio, taxa = kokoro.create(texto, voice=VOZ_KOKORO, speed=VELOCIDADE_KOKORO, lang="pt-br")
        with wave.open(caminho, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(taxa)
            w.writeframes((audio.clip(-1, 1) * 32767).astype("<i2").tobytes())
        subprocess.run([tocador, caminho], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        return True
    except Exception as e:  # qualquer falha da Kokoro: a fala sai pelo espeak-ng
        print(f"⚠ a voz Kokoro falhou ({e}): usando o espeak-ng")
        return False


def falar(texto):
    """Fala com voz feminina: a Kokoro (neural) grava um WAV e o paplay toca.
    Sem a Kokoro, usa o espeak-ng; sem ele, o spd-say. Sem nada, só mostra no terminal e apita."""
    print(f"🔊 {texto}")
    tocador = _tocador()
    caminho = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "iris-fala.wav")
    if tocador and falar_kokoro(texto, caminho, tocador):
        return
    if shutil.which("espeak-ng") and tocador:
        for voz in vozes_da_iris():
            try:
                if os.path.exists(caminho):
                    os.remove(caminho)  # nunca repetir uma fala antiga se esta falhar
                subprocess.run(["espeak-ng", "-v", voz, "-s", str(VELOCIDADE_VOZ), "-w", caminho, texto],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
                if os.path.exists(caminho) and os.path.getsize(caminho) > 44:  # 44 = WAV vazio
                    subprocess.run([tocador, caminho], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=30)
                    return
            except (OSError, subprocess.TimeoutExpired):
                pass
    if shutil.which("spd-say"):
        try:
            subprocess.run(["spd-say", "-w", "-l", "pt", "-t", "female1", texto],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            return
        except (OSError, subprocess.TimeoutExpired):
            pass
    apitar()


# --------------------------------- SPOTIFY ---------------------------------
def _dbus(*args):
    try:
        r = subprocess.run(["dbus-send", "--session", "--print-reply", *args],
                           capture_output=True, text=True, timeout=3)
        return r.returncode == 0, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False, ""


def _player(metodo, *args):
    return _dbus(f"--dest={MPRIS}", "/org/mpris/MediaPlayer2", f"org.mpris.MediaPlayer2.Player.{metodo}", *args)[0]


def spotify_aberto():
    ok, out = _dbus("--dest=org.freedesktop.DBus", "/org/freedesktop/DBus",
                    "org.freedesktop.DBus.NameHasOwner", f"string:{MPRIS}")
    return ok and "boolean true" in out


def status_spotify():
    ok, out = _dbus(f"--dest={MPRIS}", "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties.Get",
                    "string:org.mpris.MediaPlayer2.Player", "string:PlaybackStatus")
    m = re.search(r'string "(\w+)"', out)
    return m.group(1) if ok and m else None


def comando_spotify():
    """Descobre como o Spotify foi instalado: Flatpak, Snap ou .deb."""
    if SPOTIFY_CMD:
        return SPOTIFY_CMD
    if shutil.which("flatpak") and subprocess.run(["flatpak", "info", "com.spotify.Client"],
                                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        return ["flatpak", "run", "com.spotify.Client"]
    if os.path.exists("/snap/bin/spotify"):
        return ["/snap/bin/spotify"]
    if shutil.which("spotify"):
        return ["spotify"]
    return None


def abrir_spotify():
    cmd = comando_spotify()
    if not cmd:
        falar("Não achei o Spotify instalado, Senhor.")
        return False
    print(f"🚀 abrindo o Spotify: {' '.join(cmd)}")
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(40):  # espera até 20 s o Spotify aparecer no D-Bus
        if spotify_aberto():
            time.sleep(2)  # dá um tempo pro app terminar de carregar
            return True
        time.sleep(0.5)
    falar("O Spotify não abriu, Senhor.")
    return False


def tocar(playlist):
    if not URI_VALIDA.match(playlist["uri"]):
        falar(f"Senhor, a playlist {playlist['nome']} está sem ID no arquivo.")
        return
    if not spotify_aberto():
        falar("Abrindo o Spotify, Senhor.")
        if not abrir_spotify():
            return
    _player("Pause")                              # truque antigo: algumas versões só tocam o OpenUri se estiver pausado
    falar(f"Tocando a playlist {playlist['nome']}, Senhor.")  # fala com a música parada, pra dar pra ouvir
    _player("OpenUri", f"string:{playlist['uri']}")
    time.sleep(1.5)
    if status_spotify() != "Playing":
        _player("Play")
    print(f"▶ tocando: {playlist['nome']} (status: {status_spotify()})")


def pausar():
    if spotify_aberto():
        _player("Pause")                          # pausa antes de falar, pra música não abafar a voz
        print("⏸ pausado")
        falar("Música pausada, Senhor.")
    else:
        print("⏸ o Spotify não está aberto")
        falar("O Spotify está fechado, Senhor.")


def continuar():
    if spotify_aberto():
        falar("Continuando a música, Senhor.")            # fala antes de soltar a música
        _player("Play")
        print("▶ continuando")
    else:
        falar("O Spotify está fechado, Senhor.")


# ------------------------- DOTFILES (Super+End e Super+P) -------------------------
def script_dotfiles(nome):
    """Caminho de um script do atalhos-do-sistema/ do dotfiles, ou None se não existir."""
    caminho = os.path.join(DOTFILES, "atalhos-do-sistema", nome)
    return caminho if os.path.isfile(caminho) else None


def desligar(dry_run):
    """Abre a mesma barra DESLIGANDO do Super+End. Cancelar (Esc ou botão) não desliga."""
    script = script_dotfiles("desligar-hacker.sh")
    if not script:  # sem o dotfiles: desliga do jeito simples
        print(f"⚠ não achei o desligar-hacker.sh em {DOTFILES}: desligando sem a barra")
        if dry_run:
            print("🧪 [dry-run] aqui eu rodaria: systemctl poweroff  (NÃO executado)")
            falar("Simulação, Senhor. Eu desligaria agora, sem a barra.")
            return
        falar("Desligando o computador, Senhor.")
        subprocess.run(["systemctl", "poweroff"])
        return
    if dry_run:
        falar("Simulação, Senhor. Vou mostrar a tela de desligar, sem desligar.")
        env = dict(os.environ, DRY_RUN="1")       # o próprio script não desliga no modo teste
    else:
        falar("Desligando o computador, Senhor.")
        env = None
    print(f"🖥 abrindo a barra: {script} --barra")
    try:
        codigo = subprocess.run(["bash", script, "--barra"], env=env).returncode
    except OSError:
        codigo = None
    if codigo == CANCELOU:
        print("❌ barra cancelada: o computador continua ligado")
        falar("Cancelado, Senhor. O computador continua ligado.")
    elif dry_run:
        falar("Simulação concluída, Senhor. O computador continua ligado.")
    elif codigo is None:  # nem conseguiu abrir o script: desliga do jeito simples
        subprocess.run(["systemctl", "poweroff"])


def mudar_telas(acao, dry_run):
    """Espelhar, estender, só notebook ou só monitor, com o mesmo script do Super+P."""
    script = script_dotfiles("escolher-telas.sh")
    if not script:
        print(f"⚠ não achei o escolher-telas.sh em {DOTFILES}")
        falar("Senhor, não achei o script de telas do dotfiles.")
        return
    falar(TELAS[acao])
    env = dict(os.environ, DRY_RUN="1") if dry_run else None
    try:
        r = subprocess.run(["bash", script, acao], env=env, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        falar("Senhor, não consegui mudar as telas.")
        return
    for linha in (r.stdout + r.stderr).splitlines():
        print(f"   {linha}")
    if r.returncode != 0:
        falar("Senhor, não consegui mudar as telas.")


def abrir_filmes():
    """Abre o site de filmes e séries no navegador padrão. O endereço é fixo (SITE_FILMES)."""
    if not shutil.which("xdg-open"):
        falar("Senhor, não achei o navegador.")
        return
    falar("Abrindo o Gocine, Senhor.")
    subprocess.Popen(["xdg-open", SITE_FILMES], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    print(f"🎬 abrindo {SITE_FILMES}")


# ----------------------------- CÉREBRO (estados) -----------------------------
class Iris:
    """parado -> (ouviu 'Iris') -> esperando -> executa | desligar -> confirmando -> sim/não/tempo."""

    def __init__(self, playlists, dry_run=False, so_ouvir=False, limpar_audio=lambda: None):
        self.playlists = playlists
        self.dry_run = dry_run
        self.so_ouvir = so_ouvir
        self.limpar_audio = limpar_audio  # joga fora o áudio gravado enquanto a Iris falava
        self.estado = "parado"
        self.prazo = 0.0
        self.t = 0.0                      # tempo de áudio já ouvido (s)
        self.falas = self.ativacoes = 0

    def _falar(self, texto):
        falar(texto)
        self.limpar_audio()

    def _ativa(self, itens):
        """'Iris' precisa ser a PRIMEIRA palavra e ter confiança suficiente."""
        return bool(itens) and itens[0][0] == WAKE and itens[0][1] >= CONFIANCA_MINIMA

    def ouviu(self, itens):
        palavras = [p for p, _ in itens]
        if not palavras:
            return
        if self.so_ouvir:
            self.falas += 1
            ativa = self._ativa(itens)
            self.ativacoes += ativa
            confs = " ".join(f"{p}({c:.2f})" for p, c in itens)
            print(f"[{self.t:7.1f}s] {confs:<45} {'→ ATIVARIA' if ativa else '  -'}   "
                  f"[ativações: {self.ativacoes} de {self.falas} falas]")
            return

        if self.estado == "confirmando":
            resposta = palavras[1:] if palavras[0] == WAKE else palavras
            if not resposta:  # só "Iris" de novo: continua esperando o sim/não
                return
            self.estado = "parado"
            if resposta == ["sim"]:
                print("✅ confirmado")
                desligar(self.dry_run)
                self.limpar_audio()  # joga fora o que gravou enquanto a barra estava aberta
            else:  # "não" ou qualquer outra coisa cancela
                print(f"❌ cancelado (ouvi: {' '.join(resposta)})")
                self._falar("Cancelado, Senhor. O computador continua ligado.")
            return

        if self.estado == "esperando":
            resto = palavras[1:] if palavras[0] == WAKE else palavras
            if resto:
                self.estado = "parado"
                self.executar(resto)
            return

        # estado "parado": sem "Iris" no começo, ignora em silêncio
        if not self._ativa(itens):
            return
        resto = palavras[1:]
        if not resto:
            print("👂 ouvi 'Iris', pode falar...")
            self.estado = "esperando"
            self._falar("Pode falar, Senhor.")
            self.prazo = self.t + ESPERA_COMANDO
            return
        self.executar(resto)

    def executar(self, palavras):
        intencao = interpretar(palavras, self.playlists)
        if intencao is None:
            print(f"❓ não entendi: '{' '.join(palavras)}' (nada executado)")
            self._falar("Não entendi, Senhor.")
            return
        acao, arg = intencao
        print(f"🎯 comando: {acao}{' ' + arg if arg else ''}")
        if acao == "tocar":
            tocar(self.playlists[arg])
        elif acao == "pausar":
            pausar()
        elif acao == "continuar":
            continuar()
        elif acao in TELAS:
            mudar_telas(acao, self.dry_run)
        elif acao == "filmes":
            abrir_filmes()
        elif acao == "desligar":
            self.estado = "confirmando"
            self._falar("Desligar o computador. Confirma, Senhor? Diga sim ou não.")
            self.prazo = self.t + ESPERA_CONFIRMA
            return
        self.limpar_audio()  # joga fora o áudio acumulado enquanto o Spotify abria/tocava

    def passou_tempo(self):
        if self.estado == "esperando" and self.t > self.prazo:
            self.estado = "parado"
            print("⌛ nenhum comando depois do 'Iris'")
            self._falar("Não ouvi o comando, Senhor.")
        elif self.estado == "confirmando" and self.t > self.prazo:
            self.estado = "parado"
            print(f"⌛ {ESPERA_CONFIRMA:.0f} s sem resposta: desligamento cancelado")
            self._falar("Sem resposta, Senhor. O computador continua ligado.")


# ------------------------------ ENTRADA DE ÁUDIO ------------------------------
class Microfone:
    """Lê o microfone padrão com parec (PipeWire/PulseAudio) ou arecord. Nada sai do PC."""

    def __init__(self):
        self.fila = queue.Queue()
        if shutil.which("parec"):
            self.cmd = ["parec", "--format=s16le", f"--rate={TAXA}", "--channels=1", "--latency-msec=100"]
        elif shutil.which("arecord"):
            self.cmd = ["arecord", "-q", "-f", "S16_LE", "-r", str(TAXA), "-c", "1", "-t", "raw"]
        else:
            sys.exit("✗ Não achei 'parec' nem 'arecord' pra ler o microfone.")

    def _abrir(self):
        self.proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        threading.Thread(target=self._ler, args=(self.proc,), daemon=True).start()

    def _ler(self, proc):
        while dados := proc.stdout.read(BLOCO):
            self.fila.put(dados)
        self.fila.put(None)  # microfone parou

    def __iter__(self):
        self._abrir()
        falhas = 0
        while True:
            dados = self.fila.get()
            if dados is None:  # ex.: o áudio ainda não tinha subido no login
                falhas += 1
                if falhas > 20:
                    sys.exit("✗ O microfone parou de responder.")
                print("⚠ microfone indisponível, tentando de novo em 3 s")
                time.sleep(3)
                self._abrir()
                continue
            falhas = 0
            yield dados

    def descartar(self):
        while True:
            try:
                dados = self.fila.get_nowait()
            except queue.Empty:
                return
            if dados is None:
                self.fila.put(None)
                return


class Arquivo:
    """WAV no lugar do microfone (pra testes). No fim, 12 s de silêncio pros prazos vencerem."""

    def __init__(self, caminho):
        self.w = wave.open(caminho, "rb")
        if (self.w.getnchannels(), self.w.getsampwidth(), self.w.getframerate()) != (1, 2, TAXA):
            sys.exit("✗ O WAV precisa ser 16 kHz, mono, 16 bits. Converta com:\n"
                     "  ffmpeg -i entrada.wav -ar 16000 -ac 1 -sample_fmt s16 saida.wav")

    def __iter__(self):
        while dados := self.w.readframes(BLOCO // 2):
            yield dados
        for _ in range(int(12 * TAXA * 2 / BLOCO)):
            yield b"\0" * BLOCO

    def descartar(self):
        pass


# ----------------------------------- MAIN -----------------------------------
def montar_gramatica(modelo, playlists):
    """Só estas frases podem ser reconhecidas. Palavra que o modelo não conhece é avisada e tirada."""
    conhece = lambda frase: all(modelo.vosk_model_find_word(p) != -1 for p in frase.split())
    wakes = [w for w in ("íris", "iris") if conhece(w)]
    if not wakes:
        sys.exit("✗ O modelo não conhece a palavra 'íris'. Troque o modelo ou a palavra.")
    comandos = list(COMANDOS)
    comandos += [f"tocar {p['nome']}" for p in playlists.values()]
    for c in comandos:
        if not conhece(c):
            print(f"⚠ o modelo não conhece alguma palavra de '{c}': essa frase vai ficar de fora "
                  f"(se for playlist, troque o nome por palavras em português)")
    comandos = [c for c in comandos if conhece(c)]
    frases = wakes + comandos + ["sim", "não"] + [f"{w} {c}" for w in wakes for c in comandos]
    return frases + ["[unk]"]


def rodar(fonte, rec, iris):
    for dados in fonte:
        iris.t += len(dados) / 2 / TAXA
        if rec.AcceptWaveform(dados):
            resultado = rec.Result()
            if iris.so_ouvir and json.loads(resultado).get("text") and not ler_resultado(resultado):
                print(f"[{iris.t:7.1f}s] [unk]  → ouviu som, mas não bateu com nenhuma frase da lista")
            iris.ouviu(ler_resultado(resultado))
        iris.passou_tempo()
    iris.ouviu(ler_resultado(rec.FinalResult()))


def main():
    ap = argparse.ArgumentParser(description="Iris — assistente de voz local")
    ap.add_argument("--dry-run", action="store_true",
                    help="simula o desligar e as telas (a barra aparece, mas não desliga)")
    ap.add_argument("--ouvir", action="store_true", help="diagnóstico: mostra o que ouviu e se ativaria; não executa nada")
    ap.add_argument("--arquivo", help="WAV 16 kHz mono 16 bits no lugar do microfone")
    args = ap.parse_args()

    if not args.arquivo:
        if not sys.stdin.isatty():  # iniciado pelo login (sem terminal): escreve no iris.log
            sys.stdout = sys.stderr = open(LOG, "a", buffering=1, encoding="utf-8")
        trava = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "iris.lock"), "w")
        try:
            fcntl.flock(trava, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("✗ A Iris já está rodando.")

    try:
        from vosk import KaldiRecognizer, Model, SetLogLevel
    except ImportError:
        sys.exit("✗ Falta o vosk. Rode:  ~/iris/.venv/bin/pip install vosk")
    if not os.path.isdir(MODELO):
        sys.exit(f"✗ Modelo não encontrado em {MODELO}")

    SetLogLevel(-1)
    playlists = carregar_playlists()
    modelo = Model(MODELO)
    if USAR_GRAMATICA:
        rec = KaldiRecognizer(modelo, TAXA, json.dumps(montar_gramatica(modelo, playlists), ensure_ascii=False))
    else:
        rec = KaldiRecognizer(modelo, TAXA)
    rec.SetWords(True)

    fonte = Arquivo(args.arquivo) if args.arquivo else Microfone()

    def limpar_audio():
        fonte.descartar()
        rec.Reset()

    iris = Iris(playlists, dry_run=args.dry_run, so_ouvir=args.ouvir, limpar_audio=limpar_audio)
    modo = "DIAGNÓSTICO (não executa nada)" if args.ouvir else ("dry-run" if args.dry_run else "normal")
    print(f"🟢 Iris pronta ({time.strftime('%d/%m %H:%M')}) | modo: {modo} | playlists: {', '.join(playlists) or 'nenhuma'}")
    falar("Iris pronta, Senhor.")
    try:
        rodar(fonte, rec, iris)
    except KeyboardInterrupt:
        print("\n👋 Iris desligada.")


if __name__ == "__main__":
    main()
