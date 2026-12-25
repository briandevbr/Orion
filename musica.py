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
import tempos
from voz import falar, feito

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


def _player(metodo, *args, efeito=True):
    """efeito=False: o comando não conta na medição de tempo (o Pause de truque do tocar)."""
    ok = _dbus(f"--dest={MPRIS}", "/org/mpris/MediaPlayer2", f"org.mpris.MediaPlayer2.Player.{metodo}", *args)[0]
    if efeito:
        tempos.marcar("efeito")
    return ok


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
    _player("Pause", efeito=False)                # truque antigo: algumas versões só tocam o OpenUri se estiver pausado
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
            feito("Música pausada, Senhor.")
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
    feito(fala)
    return True


def proxima():
    _no_spotify("Next", "Próxima música, Senhor.")


def anterior():
    _no_spotify("Previous", "Voltando a música, Senhor.")


def continuar():
    if spotify_aberto():
        feito("Continuando a música, Senhor.")            # fala antes de soltar a música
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
    tempos.marcar("efeito")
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
        feito("Volume no máximo, Senhor.")
    else:
        feito(f"Volume em {porcento} por cento, Senhor.")


def volume_passo(passo):
    """'Aumentar o volume' (+10) e 'diminuir o volume' (-10)."""
    atual = volume_atual()
    novo = None if atual is None else _mudar_volume(atual + passo)
    if novo is None:
        falar("Senhor, não consegui mudar o volume.")
    else:
        feito(f"Volume em {novo} por cento, Senhor.")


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
    feito(f"Silenciando, Senhor. Para voltar, diga {NOME}, voltar o som.", agora=True)
    if not _pactl("set-sink-mute", SAIDA, "1")[0]:
        falar("Senhor, não consegui silenciar.")
    else:
        print("🔇 mudo")


def tirar_mudo():
    if _pactl("set-sink-mute", SAIDA, "0")[0]:
        print("🔊 som de volta")
        feito("Som de volta, Senhor.")
    else:
        falar("Senhor, não consegui tirar do mudo.")


# ------------------------- ABAIXAR A MÚSICA QUANDO CHAMAM O ORION -------------------------
# a voz do próprio Orion. No Ubuntu/Pop!_OS o paplay é um atalho pro pacat, e o som dele chega com o executável
# "pacat" (o nome "paplay" fica só no application.name): sem o pacat aqui, um "Orion" no meio da fala abaixava a
# própria voz pra 30%, e o PipeWire guardava esses 30% pra todas as falas seguintes.
PROPRIOS = {"paplay", "pacat", "pw-play", "pw-cat", "aplay", "spd-say", "speech-dispatcher"}


def _sons_tocando():
    """[(índice, programa, [volume de cada canal], som)] de quem está mandando som agora (pactl)."""
    ok, out = _pactl("-f", "json", "list", "sink-inputs")
    try:
        sons = json.loads(out) if ok else []
    except ValueError:
        return []
    return [(som.get("index"), _programa(som.get("properties", {})),
             [c.get("value") for c in som.get("volume", {}).values() if isinstance(c, dict)], som)
            for som in (sons if isinstance(sons, list) else [])]


def _programa(propriedades):
    """Nome do programa do som: o executável ('chrome', 'paplay') ou, se não vier (o Spotify em Flatpak não
    manda), o nome do aplicativo. Sem isso, todo som sem executável era o mesmo programa ''."""
    return propriedades.get("application.process.binary") or propriedades.get("application.name") or ""


def _no_nivel(volumes, baixo):
    """O som ainda está no volume abaixado (1% de folga)."""
    return len(volumes) == len(baixo) and all(isinstance(v, int) and abs(v - b) <= 700 for v, b in zip(volumes, baixo))


def abaixar(fator, presos=()):
    """Abaixa tudo o que está tocando (Spotify, vídeo no Chrome...).
    Devolve [(índice, volumes, programa, volumes abaixados)] pra devolver depois.
    presos = [(programa, volumes, volumes abaixados)] que ficaram baixos de uma vez anterior (ver consertar):
    o volume normal deles é o de antes, não o baixo de agora. Sem isso, cada "Orion" abaixava mais (30%, 9%...)."""
    abaixados = []
    for indice, programa, canais, som in _sons_tocando():
        if programa in PROPRIOS or som.get("properties", {}).get("application.name") in PROPRIOS \
                or som.get("corked") or som.get("mute") or not canais \
                or not all(isinstance(v, int) for v in canais):
            continue  # a voz do Orion, som pausado ou no mudo: deixa quieto
        preso = next((p for p in presos if p[0] == programa and _no_nivel(canais, p[2])), None)
        if preso:  # já está baixo: só lembra o volume normal, pra devolver certo no fim
            abaixados.append((indice, preso[1], programa, canais))
            continue
        baixo = [int(v * fator) for v in canais]
        if _pactl("set-sink-input-volume", str(indice), *map(str, baixo))[0]:
            abaixados.append((indice, canais, programa, baixo))
    if abaixados:
        print(f"🔉 abaixei {len(abaixados)} som(ns) enquanto ouço")
    return abaixados


def devolver(abaixados):
    """Volta cada som pro volume que ele tinha antes do 'Orion'. Se o programa trocou de som enquanto estava
    abaixado (vídeo ou aba nova no Chrome), o PipeWire guarda o volume baixo pra ele e o som novo já nasce
    baixo: esse som novo, do mesmo programa e com o volume abaixado, também volta.
    Devolve os presos: [(programa, volumes, volumes abaixados)] de som que SUMIU abaixado (aba fechada, vídeo
    que acabou) sem som novo no lugar. O PipeWire guardou o volume baixo, e o próximo som deles vai nascer
    baixo: quem chamou fica de olho com consertar()."""
    if not abaixados:
        return []
    indices = {a[0] for a in abaixados}
    agora = _sons_tocando()
    presos = []
    for indice, canais, programa, baixo in abaixados:
        voltou = _pactl("set-sink-input-volume", str(indice), *map(str, canais))[0]
        for outro, prog, vol, _ in agora:
            if outro not in indices and prog == programa and _no_nivel(vol, baixo):
                voltou = _pactl("set-sink-input-volume", str(outro), *map(str, canais))[0] or voltou
                indices.add(outro)
        if not voltou and all(p[0] != programa for p in presos):
            presos.append((programa, canais, baixo))
    print("🔊 som de volta ao normal")
    if presos:
        print(f"👀 o som de {', '.join(p[0] for p in presos)} sumiu abaixado: fico de olho no próximo")
    return presos


def _sem_escape(texto):
    """Chave da memória do WirePlumber: 'Google\\sChrome' -> 'Google Chrome' (\\s espaço, \\e =, \\o [, \\c ])."""
    return re.sub(r"\\(.)", lambda m: {"s": " ", "e": "=", "o": "[", "c": "]"}.get(m.group(1), m.group(1)), texto)


def _memoria_do_pipewire():
    """A memória de volume por programa do WirePlumber: {(propriedade, valor): [volume de cada canal]}.
    0.5: stream-properties (um JSON por chave); 0.4: restore-stream (um campo por linha). Só a saída de som."""
    pasta = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "wireplumber")
    memoria = {}
    for nome in ("stream-properties", "restore-stream"):
        try:
            with open(os.path.join(pasta, nome), encoding="utf-8") as f:
                linhas = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for linha in linhas:
            chave, _, valor = linha.partition("=")
            partes = chave.split(":")
            if not valor or partes[0] != "Output/Audio" or len(partes) < 3:
                continue
            if valor.startswith("{"):  # 0.5
                try:
                    volumes = json.loads(valor).get("channelVolumes")
                except (ValueError, AttributeError):
                    continue
                prop, quem = partes[1], ":".join(partes[2:])
            elif partes[-1] == "channelVolumes" and len(partes) >= 4:  # 0.4
                try:
                    volumes = [float(v) for v in valor.split(";") if v]
                except ValueError:
                    continue
                prop, quem = partes[1], ":".join(partes[2:-1])
            else:
                continue
            if isinstance(volumes, list) and volumes and all(isinstance(v, (int, float)) for v in volumes):
                memoria[(prop, _sem_escape(quem))] = [float(v) for v in volumes]
    return memoria


def presos_na_memoria(fator):
    """[(propriedade, valor, canais)] que o PipeWire guardou EXATAMENTE no volume que o Orion abaixa: 30%
    (19660 de 65536, que vira 0.026997 na memória) ou 9% (abaixado duas vezes, de uma versão antiga).
    Um 30% escolhido à mão vira 0.027000 e fica de fora."""
    baixo = int(65536 * fator)
    niveis = [(baixo / 65536) ** 3, (int(baixo * fator) / 65536) ** 3]  # a memória guarda o volume ao cubo
    return [(prop, quem, len(vols)) for (prop, quem), vols in _memoria_do_pipewire().items()
            if any(all(abs(v - n) <= 1.5e-6 for v in vols) for n in niveis)]


def _silencio_com_chave(prop, quem, canais, baixos, abrir, esperar):
    """Toca silêncio com a mesma chave da memória (ex.: application.name=Google Chrome): o PipeWire dá a ele o volume
    guardado. Se nasceu no volume abaixado, sobe pra 100% e o PipeWire guarda. Devolve True se consertou."""
    try:
        proc = abrir(["paplay", "--raw", f"--channels={canais}", f"--property={prop}={quem}", "/dev/zero"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    curou = False
    try:
        for _ in range(15):  # até 1,5 s pro som aparecer
            esperar(0.1)
            som = next((s for s in _sons_tocando()
                        if str(s[3].get("properties", {}).get("application.process.id")) == str(proc.pid)), None)
            if som:
                indice, _, vol, _ = som
                if vol and any(_no_nivel(vol, [b] * len(vol)) for b in baixos):
                    curou = _pactl("set-sink-input-volume", str(indice), *["65536"] * len(vol))[0]
                    esperar(0.5)  # o PipeWire guarda o volume novo
                break
    finally:
        proc.kill()
        proc.wait()
    return curou


def curar_memoria(fator, abrir=subprocess.Popen, esperar=time.sleep):
    """O PipeWire lembra o último volume de cada programa. Se ele guardou o volume que o Orion abaixa (versão antiga,
    aba ou jogo fechado enquanto estava abaixado, Orion fechado à força...), todo som novo daquele programa nasce
    baixo, pra sempre. Aqui: lê a memória, e pra cada programa preso EXATAMENTE nesse nível, volta pra 100% o som
    dele que estiver tocando e conserta a memória (silêncio com a mesma chave, sobe pra 100%). Volume escolhido à
    mão fica como está. Roda ao ligar e de minuto em minuto. Devolve os programas consertados."""
    presos = presos_na_memoria(fator)
    if not presos or not (shutil.which("paplay") and shutil.which("pactl")):
        return []
    baixos = [int(65536 * fator), int(int(65536 * fator) * fator)]
    consertados = []
    for prop, quem, canais in presos:
        tocando = False
        for indice, _, vol, som in _sons_tocando():  # o som de verdade, se estiver tocando agora preso
            if str(som.get("properties", {}).get(prop, "")).lower() == quem.lower() and vol \
                    and any(_no_nivel(vol, [b] * len(vol)) for b in baixos):
                tocando = _pactl("set-sink-input-volume", str(indice), *["65536"] * len(vol))[0] or tocando
        if _silencio_com_chave(prop, quem, canais, baixos, abrir, esperar) or tocando:
            consertados.append(quem)
    if consertados:
        print(f"🔊 {', '.join(consertados)}: o PipeWire tinha guardado o volume abaixado; voltou ao normal")
    return consertados


def consertar(presos):
    """Som novo de um programa preso (ver devolver) que nasceu no volume abaixado: volta pro normal.
    Devolve os presos que ainda não apareceram."""
    if not presos:
        return []
    sons, sobra = _sons_tocando(), []
    for programa, canais, baixo in presos:
        achou = False
        for indice, prog, vol, _ in sons:
            if prog == programa and _no_nivel(vol, baixo) \
                    and _pactl("set-sink-input-volume", str(indice), *map(str, canais))[0]:
                achou = True
        if achou:
            print(f"🔊 {programa}: o som novo nasceu baixo (lembrança do PipeWire) e voltou ao normal")
        else:
            sobra.append((programa, canais, baixo))
    return sobra
