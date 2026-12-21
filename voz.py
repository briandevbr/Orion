"""
Voz da Iris: a Kokoro (neural, feminina) fala e o paplay toca.
Sem a Kokoro, usa o espeak-ng; sem ele, o spd-say. Sem nada, só mostra no terminal e apita.
"""

import math
import os
import shutil
import struct
import subprocess
import wave

from ajustes import KOKORO, TAXA, VELOCIDADE_KOKORO, VELOCIDADE_VOZ, VOZ, VOZ_KOKORO


def _tocador():
    return next((p for p in ("paplay", "pw-play", "aplay") if shutil.which(p)), None)


def _arquivo(nome):
    """Arquivo temporário da Iris, na pasta da sessão (some quando você sai)."""
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", nome)


def apitar():
    """Bipe curto (quando não tem voz nenhuma instalada)."""
    tocador = _tocador()
    if not tocador:
        return
    caminho = _arquivo("iris-bipe.wav")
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
    """Vozes femininas do espeak-ng, da melhor pra reserva: a sua (VOZ), a br4 do MBROLA e a pt-br+f3."""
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


def falar_kokoro(texto, caminho, tocador, voz=VOZ_KOKORO, lingua="pt-br", velocidade=VELOCIDADE_KOKORO):
    """Fala com a Kokoro: gera o áudio, grava num WAV de 16 bits e toca. False se não deu."""
    kokoro = voz_kokoro()
    if not kokoro:
        return False
    try:
        audio, taxa = kokoro.create(texto, voice=voz, speed=velocidade, lang=lingua)
        with wave.open(caminho, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(taxa)
            w.writeframes((audio.clip(-1, 1) * 32767).astype("<i2").tobytes())
        subprocess.run([tocador, caminho], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        return True
    except Exception as e:  # qualquer falha da Kokoro: a fala sai pelo espeak-ng
        print(f"⚠ a voz Kokoro falhou ({e}): usando o espeak-ng")
        return False


def _falar_espeak(texto, caminho, tocador, vozes, velocidade):
    """Fala com o espeak-ng: grava um WAV e toca. False se nenhuma voz deu certo."""
    if not (shutil.which("espeak-ng") and tocador):
        return False
    for voz in vozes:
        try:
            if os.path.exists(caminho):
                os.remove(caminho)  # nunca repetir uma fala antiga se esta falhar
            subprocess.run(["espeak-ng", "-v", voz, "-s", str(velocidade), "-w", caminho, texto],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            if os.path.exists(caminho) and os.path.getsize(caminho) > 44:  # 44 = WAV vazio
                subprocess.run([tocador, caminho], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=60)
                return True
        except (OSError, subprocess.TimeoutExpired):
            pass
    return False


def falar(texto):
    """Fala com voz feminina: a Kokoro (neural) grava um WAV e o paplay toca.
    Sem a Kokoro, usa o espeak-ng; sem ele, o spd-say. Sem nada, só mostra no terminal e apita."""
    print(f"🔊 {texto}")
    tocador = _tocador()
    caminho = _arquivo("iris-fala.wav")
    if tocador and falar_kokoro(texto, caminho, tocador):
        return
    if _falar_espeak(texto, caminho, tocador, vozes_da_iris(), VELOCIDADE_VOZ):
        return
    if shutil.which("spd-say"):
        try:
            subprocess.run(["spd-say", "-w", "-l", "pt", "-t", "female1", texto],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            return
        except (OSError, subprocess.TimeoutExpired):
            pass
    apitar()
