"""
Voz do Orion: a Kokoro (neural, masculina: VOZ_KOKORO) fala e o paplay toca.
Sem a Kokoro, usa o espeak-ng; sem ele, o spd-say. Sem nada, só mostra no terminal e apita.
"""

import contextlib
import hashlib
import math
import os
import re
import shutil
import struct
import subprocess
import threading
import time
import wave

import tempos
from ajustes import (CACHE_ATE, CACHE_FALAS, KOKORO, TAXA, VELOCIDADE_KOKORO, VELOCIDADE_VOZ, VOZ, VOZ_KOKORO,
                     VOZ_KOKORO_INGLES)


def _tocador():
    return next((p for p in ("paplay", "pw-play", "aplay") if shutil.which(p)), None)


def _arquivo(nome):
    """Arquivo temporário do Orion, na pasta da sessão (some quando você sai)."""
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", nome)


def apitar():
    """Bipe curto (quando não tem voz nenhuma instalada)."""
    tocador = _tocador()
    if not tocador:
        return
    caminho = _arquivo("orion-bipe.wav")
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


def vozes_do_orion():
    """Vozes femininas do espeak-ng, da melhor pra reserva: a sua (VOZ), a br4 do MBROLA e a pt-br+f3."""
    vozes = [VOZ] if VOZ else []
    if shutil.which("mbrola") and os.path.exists("/usr/share/mbrola/br4/br4"):
        vozes.append("mb-br4")    # pacote mbrola-br4: voz feminina brasileira, mais natural
    vozes.append("pt-br+f3")      # já vem no espeak-ng: feminina, mais robótica
    return vozes


_trava_fala = threading.RLock()  # uma fala de cada vez (o contador e o modo estudo falam de outra thread)
_kokoro = None  # o modelo de voz da Kokoro: carregado uma vez só (False = não tem)
_trava_kokoro = threading.Lock()  # carregar e gerar: uma thread de cada vez (o contador fala da thread dele)


def voz_kokoro():
    """A voz neural da Kokoro, carregada uma vez só. None se não estiver instalada."""
    global _kokoro
    with _trava_kokoro:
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


def carregar_cedo():
    """Carrega a Kokoro numa thread enquanto o Vosk carrega: o 'Orion pronto' sai antes."""
    t = threading.Thread(target=voz_kokoro, name="carregar-kokoro", daemon=True)
    t.start()
    return t


# ------------- falas guardadas (CACHE_FALAS): a mesma frase não é gerada de novo -------------
def pasta_do_cache():
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "orion", "falas")


def _guardado(texto, voz, lingua, velocidade):
    """O WAV guardado desta frase (existindo ou não). None se a frase não entra no cache."""
    if CACHE_FALAS <= 0 or len(texto) > CACHE_ATE:
        return None
    chave = hashlib.sha1(f"{voz}|{lingua}|{velocidade}|{texto}".encode()).hexdigest()
    return os.path.join(pasta_do_cache(), f"{chave}.wav")


def _limpar_cache():
    """Deixa só as CACHE_FALAS frases usadas mais recentemente."""
    pasta = pasta_do_cache()
    try:
        nomes = [os.path.join(pasta, n) for n in os.listdir(pasta) if n.endswith(".wav")]
        if len(nomes) <= CACHE_FALAS:
            return
        nomes.sort(key=os.path.getmtime)
        for velho in nomes[:len(nomes) - CACHE_FALAS]:
            os.remove(velho)
    except OSError:
        pass


def _duracao(caminho):
    with wave.open(caminho, "rb") as w:
        return w.getnframes() / w.getframerate()


def _gravar_wav(caminho, audio, taxa):
    """Grava em .tmp e troca de nome: nunca fica um WAV pela metade (nem no cache)."""
    temporario = f"{caminho}.{threading.get_ident()}.tmp"
    with wave.open(temporario, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(taxa)
        w.writeframes((audio.clip(-1, 1) * 32767).astype("<i2").tobytes())
    os.replace(temporario, caminho)


def gerar(texto, caminho, voz=VOZ_KOKORO, lingua="pt-br", velocidade=VELOCIDADE_KOKORO):
    """O WAV desta frase: do cache se já foi falada, senão a Kokoro gera (e guarda). (arquivo, segundos)."""
    guardado = _guardado(texto, voz, lingua, velocidade)
    if guardado and os.path.exists(guardado):
        try:
            os.utime(guardado)  # usada agora: fica no cache
            return guardado, _duracao(guardado)
        except (OSError, EOFError, wave.Error):
            pass  # arquivo estragado: gera de novo
    kokoro = voz_kokoro()
    with _trava_kokoro:
        audio, taxa = kokoro.create(texto, voice=voz, speed=velocidade, lang=lingua)
    if guardado:
        try:
            os.makedirs(os.path.dirname(guardado), exist_ok=True)
            _gravar_wav(guardado, audio, taxa)
            _limpar_cache()
            return guardado, len(audio) / taxa
        except OSError:
            pass  # sem espaço ou sem permissão: fala do arquivo temporário mesmo
    _gravar_wav(caminho, audio, taxa)
    return caminho, len(audio) / taxa


def frases_da_fala(texto):
    """Corta a fala nas frases ("Modo estudo, Senhor. Estendendo as telas..."): a 1ª sai enquanto a Kokoro gera
    a próxima."""
    return [f for f in re.split(r"(?<=[.!?])\s+", texto.strip()) if f] or [texto]


# ------------- interromper: "chega", "já entendi"... ENQUANTO ele fala -------------
escuta = None    # o orion.py põe aqui o ouvido das frases de parar (Escuta). None = não dá pra interromper
_calado = False  # você mandou parar: o resto desta resposta não é falado (a ação continua)


def liberar():
    """Chamado a cada pedaço de áudio novo do microfone: a próxima resposta fala normalmente."""
    global _calado
    _calado = False


def _tocar(tocador, caminho, segundos):
    """Toca o WAV e espera acabar. Enquanto toca, a escuta ouve se você mandou parar: aí a voz para
    na hora. O prazo cresce com o tamanho da fala (leituras longas)."""
    global _calado
    try:
        proc = subprocess.Popen([tocador, caminho], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return
    tempos.marcar("fala_inicio")
    prazo = time.monotonic() + segundos + 15
    if escuta:
        escuta.inicio()
    while proc.poll() is None and time.monotonic() < prazo:
        if escuta and escuta.ouviu_parar():  # espera até um bloco de áudio (0,125 s)
            _calado = True
            print("🤫 parei de falar (você pediu)")
            break
        if not escuta:
            time.sleep(0.05)
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
    tempos.marcar("fala_fim")


def falar_kokoro(texto, caminho, tocador, voz=VOZ_KOKORO, lingua="pt-br", velocidade=VELOCIDADE_KOKORO):
    """Fala com a Kokoro, uma frase de cada vez: enquanto uma toca, a próxima já está sendo gerada.
    False se não deu nada (aí sai pelo espeak-ng). Se a Kokoro falhar no meio, o resto fica calado."""
    if not voz_kokoro():
        return False
    frases = frases_da_fala(texto)
    base, ext = os.path.splitext(caminho)
    arquivos = [f"{base}-{i % 2}{ext}" for i in range(len(frases))]  # 2 arquivos: um toca, o outro é gerado
    falou = False
    try:
        atual = gerar(frases[0], arquivos[0], voz, lingua, velocidade)
        for i in range(len(frases)):
            proxima, seguinte = None, {}
            if i + 1 < len(frases):
                def gerar_seguinte(n=i + 1):
                    try:
                        seguinte["wav"] = gerar(frases[n], arquivos[n], voz, lingua, velocidade)
                    except Exception as e:  # noqa: BLE001 (a falha aparece abaixo, na thread de quem fala)
                        seguinte["erro"] = e
                proxima = threading.Thread(target=gerar_seguinte, name="gerar-fala", daemon=True)
                proxima.start()
            _tocar(tocador, *atual)
            falou = True
            if proxima is None:
                break
            proxima.join()
            if _calado:  # você mandou parar: o resto não sai
                break
            if "erro" in seguinte:
                raise seguinte["erro"]
            atual = seguinte["wav"]
        return True
    except Exception as e:  # qualquer falha da Kokoro: a fala sai pelo espeak-ng
        print(f"⚠ a voz Kokoro falhou ({e})" + ("" if falou else ": usando o espeak-ng"))
        return falou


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
                with wave.open(caminho, "rb") as w:
                    segundos = w.getnframes() / w.getframerate()
                _tocar(tocador, caminho, segundos)
                return True
        except (OSError, subprocess.TimeoutExpired):
            pass
    return False


# ------------------- o que o Orion falou (pro "repete") -------------------
_resposta = []  # [(língua, texto)] da resposta que está sendo falada agora
_anterior = []  # a resposta anterior completa


def lembrar(texto, lingua="pt"):
    _resposta.append((lingua, texto))


def nova_resposta():
    """Chamado antes de cada comando: a resposta que acabou vira a 'anterior' (se teve alguma)."""
    liberar()
    if _resposta:
        _anterior[:] = _resposta
        _resposta.clear()


def resposta_anterior():
    return list(_anterior)


# ------------- comandos emendados: UMA fala só no fim ("Música pausada e abrindo o Gocine") -------------
_juntando = None  # [(texto, lembrar)] guardados enquanto o Orion faz vários comandos de uma fala
PROPRIOS = {"Orion", "Spotify", "Gocine", "Minecraft", "VS", "YouTube", "Organize", "Notion", "GitHub", "OBS"}


def _sem_senhor(texto):
    """'Volume em 30 por cento, Senhor.' -> 'Volume em 30 por cento' (o resumo fala 'Senhor' uma vez só)."""
    texto = re.sub(r",\s*Senhor(?=[.!?:,]|$)", "", texto.strip())
    texto = re.sub(r"(^|(?<=[.!?]\s))Senhor,\s*(\w)", lambda m: m.group(1) + m.group(2).upper(), texto)
    return texto.rstrip(" .!")


def _minuscula(texto):
    primeira = texto.split()[0] if texto.split() else ""
    if primeira in PROPRIOS or not primeira[1:].islower():
        return texto
    return texto[0].lower() + texto[1:]


def juntar(textos):
    """Várias respostas -> um resumo. Curtas: 'A, b e c, Senhor.' Com frases dentro: 'A. B. C, Senhor.'"""
    textos = list(dict.fromkeys(textos))
    if len(textos) == 1:
        return textos[0]
    partes = [p for p in (_sem_senhor(t) for t in textos) if p]
    if not partes:
        return "Pronto, Senhor."
    if all(not re.search(r"[.!?:;]", p) for p in partes):
        texto = partes[0] if len(partes) == 1 else (
            ", ".join([partes[0]] + [_minuscula(p) for p in partes[1:-1]]) + " e " + _minuscula(partes[-1]))
    else:
        texto = ". ".join(p[0].upper() + p[1:] for p in partes)
    return texto if texto.endswith("?") else f"{texto}, Senhor."


def juntar_lista(itens):
    """['a', 'b', 'c'] -> 'a, b e c'."""
    itens = list(itens)
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]


@contextlib.contextmanager
def juntando_falas():
    """Dentro do with, as falas ficam guardadas; o soltar() fala o resumo de uma vez."""
    global _juntando
    _juntando = []
    try:
        yield
    finally:
        soltar()
        _juntando = None


def soltar(depois=()):
    """Fala agora o resumo do que foi guardado, mais frases que vão no fim (pergunta, 'não entendi')."""
    global _juntando
    guardadas, _juntando = (_juntando or []), ([] if _juntando is not None else None)
    textos = ([juntar([t for t, _ in guardadas])] if guardadas else []) + [d for d in depois if d]
    if not textos:
        return
    texto = " ".join(textos)
    print(f"{'🤫' if _calado else '🔊'} {texto}")
    if any(lembra for _, lembra in guardadas) or (depois and not guardadas):
        lembrar(texto)
    if not _calado:
        _dizer(texto)


def falar(texto, lembrar_fala=True, agora=False):
    """Fala com a voz da Kokoro (neural): ela grava um WAV e o paplay toca.
    Sem a Kokoro, usa o espeak-ng; sem ele, o spd-say. Sem nada, só mostra no terminal e apita.
    lembrar_fala=False: frases de conversa ("Pode falar", "Não entendi") que o "repete" pula.
    Em comandos emendados, a fala fica guardada pro resumo; agora=True fala já (ex.: antes do mudo)."""
    if _juntando is not None:
        print(f"   ↳ {texto}")
        _juntando.append((texto, lembrar_fala))
        if agora:
            soltar()
        return
    print(f"{'🤫' if _calado else '🔊'} {texto}")  # 🤫 = você mandou parar: só aparece no terminal
    if lembrar_fala:
        lembrar(texto)
    if not _calado:
        _dizer(texto)


_sem_feedback = threading.local()  # .ligado = True durante uma ação do SEM_FEEDBACK (só nesta thread)


@contextlib.contextmanager
def sem_feedback(ligado=True):
    """Durante uma ação da lista SEM_FEEDBACK do ajustes.py: o feito() fica calado; erro (falar) continua saindo."""
    antes = getattr(_sem_feedback, "ligado", False)
    _sem_feedback.ligado = ligado
    try:
        yield
    finally:
        _sem_feedback.ligado = antes


def feito(texto, **kw):
    """Fala que deu certo ("Música pausada, Senhor."). Calada nas ações do SEM_FEEDBACK."""
    if getattr(_sem_feedback, "ligado", False):
        print(f"🤐 {texto}")
        return
    falar(texto, **kw)


def _dizer(texto):
    """Só a parte do som: Kokoro -> espeak-ng -> spd-say -> bipe. Uma fala de cada vez, nunca duas juntas."""
    with _trava_fala:
        _dizer_ja(texto)


def _dizer_ja(texto):
    tocador = _tocador()
    caminho = _arquivo("orion-fala.wav")
    if tocador and falar_kokoro(texto, caminho, tocador):
        return
    if _falar_espeak(texto, caminho, tocador, vozes_do_orion(), VELOCIDADE_VOZ):
        return
    if shutil.which("spd-say"):
        try:
            subprocess.run(["spd-say", "-w", "-l", "pt", "-t", "female1", texto],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            return
        except (OSError, subprocess.TimeoutExpired):
            pass
    apitar()


def falar_ingles(texto, devagar=False):
    """Fala em inglês (Kokoro af_heart; sem ela, espeak-ng en-us). devagar=True pra treinar o ouvido."""
    soltar()  # em comandos emendados: o resumo em português sai antes do inglês
    print(f"{'🤫' if _calado else '🔊'} [en] {texto}")
    lembrar(texto, "en")
    if not _calado:
        _dizer_ingles(texto, devagar)


def _dizer_ingles(texto, devagar=False):
    with _trava_fala:
        _dizer_ingles_ja(texto, devagar)


def _dizer_ingles_ja(texto, devagar=False):
    tocador = _tocador()
    caminho = _arquivo("orion-fala.wav")
    if tocador and falar_kokoro(texto, caminho, tocador, voz=VOZ_KOKORO_INGLES, lingua="en-us",
                                velocidade=0.8 if devagar else 1.0):
        return
    if _falar_espeak(texto, caminho, tocador, ["en-us"], 120 if devagar else 160):
        return
    apitar()


def pedacos(texto, tamanho=220):
    """Corta um texto longo em pedaços de frases inteiras, pra começar a ler sem esperar o texto todo."""
    frases = re.split(r"(?<=[.!?;:])\s+", " ".join(texto.split()))
    saida, atual = [], ""
    for frase in frases:
        while len(frase) > tamanho:  # frase enorme sem ponto: corta no último espaço
            corte = frase.rfind(" ", 0, tamanho)
            corte = corte if corte > 0 else tamanho
            if atual:
                saida.append(atual)
                atual = ""
            saida.append(frase[:corte])
            frase = frase[corte:].strip()
        if atual and len(atual) + len(frase) + 1 > tamanho:
            saida.append(atual)
            atual = frase
        else:
            atual = f"{atual} {frase}".strip()
    if atual:
        saida.append(atual)
    return saida


def ler(texto, ingles=False, devagar=False):
    """Lê um texto longo, um pedaço de cada vez."""
    for pedaco in pedacos(texto):
        if ingles:
            falar_ingles(pedaco, devagar)
        else:
            falar(pedaco, agora=True)  # texto lido não espera o resumo dos comandos emendados
