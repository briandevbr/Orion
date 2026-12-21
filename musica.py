"""
Música: o Spotify pelo MPRIS (dbus-send, que já vem no sistema).
"""

import json
import os
import re
import shutil
import subprocess
import time

from ajustes import PLAYLISTS, SPOTIFY_CMD
from frases import normalizar
from voz import falar

URI_VALIDA = re.compile(r"^spotify:playlist:[A-Za-z0-9]{22}$")
MPRIS = "org.mpris.MediaPlayer2.spotify"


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


# ------------------------------- MPRIS -------------------------------
def _dbus(*args):
    try:
        r = subprocess.run(["dbus-send", "--session", "--print-reply", *args],
                           capture_output=True, text=True, timeout=3)
        return r.returncode == 0, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False, ""


def _player(metodo, *args):
    return _dbus(f"--dest={MPRIS}", "/org/mpris/MediaPlayer2", f"org.mpris.MediaPlayer2.Player.{metodo}", *args)[0]


def _propriedade(nome):
    """Lê uma propriedade do player do Spotify (PlaybackStatus, Metadata...). Devolve o texto do dbus-send."""
    ok, out = _dbus(f"--dest={MPRIS}", "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties.Get",
                    "string:org.mpris.MediaPlayer2.Player", f"string:{nome}")
    return out if ok else ""


def spotify_aberto():
    ok, out = _dbus("--dest=org.freedesktop.DBus", "/org/freedesktop/DBus",
                    "org.freedesktop.DBus.NameHasOwner", f"string:{MPRIS}")
    return ok and "boolean true" in out


def status_spotify():
    m = re.search(r'string "(\w+)"', _propriedade("PlaybackStatus"))
    return m.group(1) if m else None


def tocando():
    return spotify_aberto() and status_spotify() == "Playing"


# ------------------------------ SPOTIFY ------------------------------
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
        _player("Play")                           # algumas versões só abrem a página da playlist
    print(f"▶ tocando: {playlist['nome']} (status: {status_spotify()})")


def pausar(falando=True):
    if spotify_aberto():
        _player("Pause")                          # pausa antes de falar, pra música não abafar a voz
        print("⏸ pausado")
        if falando:
            falar("Música pausada, Senhor.")
    else:
        print("⏸ o Spotify não está aberto")
        if falando:
            falar("O Spotify está fechado, Senhor.")


def _musica_atual():
    """(título, artistas) da música do Spotify, lidos do Metadata do MPRIS. None se não deu."""
    titulo, artistas, campo = None, [], None
    for linha in _propriedade("Metadata").splitlines():
        m = re.search(r'string "(.*)"', linha)
        if 'string "xesam:' in linha:
            campo = m.group(1)
        elif "]" in linha and campo == "xesam:artist":
            campo = None
        elif m and campo == "xesam:title":
            titulo, campo = m.group(1), None
        elif m and campo == "xesam:artist":
            artistas.append(m.group(1))
    return (titulo, artistas) if titulo else None


def _nome_da_musica(info):
    titulo, artistas = info
    return f"{titulo}, de {' e '.join(artistas)}" if artistas else titulo


def que_musica():
    """'Que música é essa?': fala o nome da música e do artista."""
    if not spotify_aberto():
        falar("O Spotify está fechado, Senhor.")
        return
    info = _musica_atual()
    if not info:
        falar("Senhor, não consegui ver o nome da música.")
        return
    print(f"🎵 {_nome_da_musica(info)}")
    if status_spotify() == "Playing":
        falar(f"Está tocando {_nome_da_musica(info)}, Senhor.")
    else:
        falar(f"A música pausada é {_nome_da_musica(info)}, Senhor.")


def continuar():
    if spotify_aberto():
        falar("Continuando a música, Senhor.")            # fala antes de soltar a música
        _player("Play")
        print("▶ continuando")
    else:
        falar("O Spotify está fechado, Senhor.")
