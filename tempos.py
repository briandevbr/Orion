"""
Medição de tempo por comando (TEMPOS=True no ajustes.py, ou ORION_TEMPOS=1): uma linha por comando no orion.log,
com as marcas na ordem em que acontecem:

  espera do Vosk  o áudio entre o fim da última palavra e o Vosk fechar a fala (o silêncio que ele espera)
  comando         o comando foi escolhido na lista
  ação            a ação começou
  efeito          o primeiro processo da ação saiu (dbus-send do Spotify, pactl, xdg-open, script de telas...)
  último efeito   o último deles (no modo estudo, a música)
  fala começa     a resposta começou a tocar
  fala termina    a resposta acabou de tocar

Os tempos de "comando" em diante contam do momento em que o Vosk fechou a fala (relógio de verdade).
Total = espera do Vosk + fala termina (ou o último que houver). Desligado, nada disto roda.
"""

import threading
import time
from datetime import datetime

from ajustes import LOG, TEMPOS

ORDEM = ("comando", "acao", "efeito", "efeito_fim", "fala_inicio", "fala_fim")
NOMES = {"comando": "comando", "acao": "ação", "efeito": "efeito", "efeito_fim": "último efeito",
         "fala_inicio": "fala começa", "fala_fim": "fala termina"}
ULTIMA = {"efeito": "efeito_fim", "fala_fim": "fala_fim"}  # marcas que também guardam a última vez
_trava = threading.Lock()
_atual = None  # a medida do comando em andamento: {"inicio", "espera", "marcas", "rotulo"}


def ligado():
    return TEMPOS


def comecar(espera_do_vosk):
    """O Vosk fechou uma fala. espera_do_vosk = segundos de áudio entre o fim da última palavra e agora."""
    global _atual
    if not TEMPOS:
        return
    with _trava:
        _atual = {"inicio": time.perf_counter(), "espera": max(0.0, espera_do_vosk), "marcas": {}, "rotulo": None}


def marcar(nome, rotulo=None):
    """Guarda a primeira vez de cada marca (e a última do efeito e da fala). Sem medida aberta, não faz nada."""
    if not TEMPOS:
        return
    with _trava:
        if _atual is None:
            return
        if rotulo and not _atual["rotulo"]:
            _atual["rotulo"] = rotulo
        agora = time.perf_counter() - _atual["inicio"]
        if nome not in _atual["marcas"]:
            _atual["marcas"][nome] = agora
        if nome in ULTIMA:
            _atual["marcas"][ULTIMA[nome]] = agora


def linha(medida):
    """A medida -> o texto da linha do log."""
    partes = [f"espera do Vosk {medida['espera']:.2f} s"]
    for nome in ORDEM:
        if nome in medida["marcas"]:
            partes.append(f"{NOMES[nome]} {medida['marcas'][nome]:.3f} s")
    ultimo = max(medida["marcas"].values(), default=0.0)
    partes.append(f"total {medida['espera'] + ultimo:.2f} s")
    return f"⏱ {medida['rotulo'] or '?'} | " + " | ".join(partes)


def fechar(arquivo=None):
    """Fecha a medida aberta (só se um comando foi escolhido) e escreve a linha no orion.log."""
    global _atual
    if not TEMPOS:
        return None
    with _trava:
        medida, _atual = _atual, None
    if not medida or not medida["rotulo"]:
        return None
    texto = linha(medida)
    print(texto)
    try:
        with open(arquivo or LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {texto}\n")
    except OSError as e:
        print(f"⚠ não consegui escrever a medição em {arquivo or LOG}: {e}")
    return texto
