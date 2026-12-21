"""
Música: o Spotify pelo MPRIS (dbus-send, que já vem no sistema).
"""

import json
import os
import re
import shutil
import subprocess
import time

from ajustes import NOME, PLAYLISTS, SPOTIFY_CMD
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


def _no_spotify(metodo, fala):
    """Manda um comando pro Spotify (Next, Previous...) e avisa."""
    if not spotify_aberto():
        falar("O Spotify está fechado, Senhor.")
        return False
    _player(metodo)
    print(f"⏭ {metodo}")
    falar(fala)
    return True


def proxima():
    _no_spotify("Next", "Próxima música, Senhor.")


def anterior():
    _no_spotify("Previous", "Voltando a música, Senhor.")


def continuar():
    if spotify_aberto():
        falar("Continuando a música, Senhor.")            # fala antes de soltar a música
        _player("Play")
        print("▶ continuando")
    else:
        falar("O Spotify está fechado, Senhor.")


# ------------------------------ VOLUME (o som do PC todo) ------------------------------
SAIDA = "@DEFAULT_SINK@"  # a saída de som padrão (fone, caixa ou monitor)


def _pactl(*args):
    """pactl em inglês (LC_ALL=C), pra dar pra ler a resposta. Devolve (deu_certo, texto)."""
    try:
        r = subprocess.run(["pactl", *args], capture_output=True, text=True, timeout=3,
                           env=dict(os.environ, LC_ALL="C"))
        return r.returncode == 0, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False, ""


def volume_atual():
    ok, out = _pactl("get-sink-volume", SAIDA)
    m = re.search(r"(\d+)%", out) if ok else None
    return int(m.group(1)) if m else None


def no_mudo():
    ok, out = _pactl("get-sink-mute", SAIDA)
    return ok and "yes" in out


def _mudar_volume(porcento):
    porcento = max(0, min(100, porcento))
    ok = _pactl("set-sink-volume", SAIDA, f"{porcento}%")[0]
    if ok:
        _pactl("set-sink-mute", SAIDA, "0")  # mudar o volume também tira do mudo
        print(f"🔉 volume: {porcento}%")
    return porcento if ok else None


def mudar_volume_quieto(porcento):
    """Muda o volume sem falar nada (pro modo noite). None se não deu."""
    return _mudar_volume(porcento)


def volume(porcento):
    """'Volume trinta' -> 30%."""
    if _mudar_volume(porcento) is None:
        falar("Senhor, não consegui mudar o volume.")
    elif porcento >= 100:
        falar("Volume no máximo, Senhor.")
    else:
        falar(f"Volume em {porcento} por cento, Senhor.")


def volume_passo(passo):
    """'Aumentar o volume' (+10) e 'diminuir o volume' (-10)."""
    atual = volume_atual()
    novo = None if atual is None else _mudar_volume(atual + passo)
    if novo is None:
        falar("Senhor, não consegui mudar o volume.")
    else:
        falar(f"Volume em {novo} por cento, Senhor.")


def qual_volume():
    atual = volume_atual()
    if atual is None:
        falar("Senhor, não consegui ler o volume.")
    elif no_mudo():
        falar(f"O som está no mudo, Senhor. O volume é {atual} por cento.")
    else:
        falar(f"O volume está em {atual} por cento, Senhor.")


def garantir_som(minimo):
    """Pro despertador: tira do mudo e sobe o volume se estiver baixo demais."""
    atual = volume_atual()
    if no_mudo() or (atual is not None and atual < minimo):
        _mudar_volume(max(minimo, atual or 0))


def mudo():
    """Fala antes de silenciar: no mudo o próprio Orion também fica sem voz."""
    falar(f"Silenciando, Senhor. Para voltar, diga {NOME}, voltar o som.", agora=True)
    if not _pactl("set-sink-mute", SAIDA, "1")[0]:
        falar("Senhor, não consegui silenciar.")
    else:
        print("🔇 mudo")


def tirar_mudo():
    if _pactl("set-sink-mute", SAIDA, "0")[0]:
        print("🔊 som de volta")
        falar("Som de volta, Senhor.")
    else:
        falar("Senhor, não consegui tirar do mudo.")


# ------------------------- ABAIXAR A MÚSICA QUANDO CHAMAM O ORION -------------------------
PROPRIOS = {"paplay", "pw-play", "pw-cat", "aplay", "spd-say", "speech-dispatcher"}  # a voz do próprio Orion


def _sons_tocando():
    """[(índice, programa, [volume de cada canal], som)] de quem está mandando som agora (pactl)."""
    ok, out = _pactl("-f", "json", "list", "sink-inputs")
    try:
        sons = json.loads(out) if ok else []
    except ValueError:
        return []
    return [(som.get("index"), som.get("properties", {}).get("application.process.binary", ""),
             [c.get("value") for c in som.get("volume", {}).values() if isinstance(c, dict)], som)
            for som in (sons if isinstance(sons, list) else [])]


def abaixar(fator):
    """Abaixa tudo o que está tocando (Spotify, vídeo no Chrome...).
    Devolve [(índice, volumes, programa, volumes abaixados)] pra devolver depois."""
    abaixados = []
    for indice, programa, canais, som in _sons_tocando():
        if programa in PROPRIOS or som.get("corked") or som.get("mute") or not canais \
                or not all(isinstance(v, int) for v in canais):
            continue  # a voz do Orion, som pausado ou no mudo: deixa quieto
        baixo = [int(v * fator) for v in canais]
        if _pactl("set-sink-input-volume", str(indice), *map(str, baixo))[0]:
            abaixados.append((indice, canais, programa, baixo))
    if abaixados:
        print(f"🔉 abaixei {len(abaixados)} som(ns) enquanto ouço")
    return abaixados


def devolver(abaixados):
    """Volta cada som pro volume que ele tinha antes do 'Orion'. Se o programa trocou de som enquanto estava
    abaixado (vídeo ou aba nova no Chrome), o PipeWire guarda o volume baixo pra ele e o som novo já nasce
    baixo: esse som novo, do mesmo programa e com o volume abaixado, também volta."""
    if not abaixados:
        return
    indices = {a[0] for a in abaixados}
    agora = _sons_tocando()
    for indice, canais, programa, baixo in abaixados:
        _pactl("set-sink-input-volume", str(indice), *map(str, canais))
        for outro, prog, vol, _ in agora:
            if outro not in indices and prog == programa and len(vol) == len(baixo) \
                    and all(isinstance(v, int) and abs(v - b) <= 700 for v, b in zip(vol, baixo)):  # 1% de folga
                _pactl("set-sink-input-volume", str(outro), *map(str, canais))
                indices.add(outro)
    print("🔊 som de volta ao normal")
