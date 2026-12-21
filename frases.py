"""
Frases da Iris: a lista FIXA do que ela entende.

Cada frase falada vira uma ação (e às vezes um argumento). O texto reconhecido
NUNCA vira comando de shell: ele só escolhe uma ação desta lista.
Os "tocar <nome>" vêm do playlists.json.
"""

import re
import sys
import unicodedata

WAKE = "iris"

# Respostas quando a Iris pede confirmação ("Confirma, Senhor?")
SIM = ["sim", "pode", "confirmo", "pode sim", "sim pode"]
NAO = ["não", "cancela", "cancelar", "não quero"]

# Frase (do jeito que você fala) -> (ação, argumento)
COMANDOS = {}


def _frases(acao, *frases, arg=None):
    for frase in frases:
        COMANDOS[frase] = (acao, arg)


# ------------------------------- MÚSICA -------------------------------
_frases("pausar", "pausar")
_frases("continuar", "continuar")
_frases("que_musica", "que música é essa", "qual é essa música", "qual música é essa", "qual é a música",
        "que música está tocando", "o que está tocando", "nome da música", "que música é")

# -------------------------------- TELAS --------------------------------
_frases("telas", "espelhar tela", "espelhar as telas", arg="espelhar")
_frases("telas", "estender tela", "estender as telas", arg="estender")
_frases("telas", "só notebook", "só o notebook", arg="notebook")
_frases("telas", "só monitor", "só o monitor", arg="monitor")

# ------------------------------- FILMES --------------------------------
_frases("filmes", "abrir filmes", "abrir séries", "abrir cinema")

# --------------------------------- PC ----------------------------------
_frases("desligar", "desligar o computador", "desligar computador")


def normalizar(texto):
    """'Íris, TOCAR Treino!' -> 'iris tocar treino' (minúsculo, sem acento, sem pontuação)."""
    texto = unicodedata.normalize("NFD", texto.replace("[unk]", " ").lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z0-9]+", texto))


def interpretar(palavras, playlists):
    """Frase normalizada (sem o 'iris') -> (ação, argumento) ou None. Lista FIXA."""
    frase = " ".join(palavras)
    for comando, intencao in COMANDOS.items():
        if frase == normalizar(comando):
            return intencao
    if palavras[:1] == ["tocar"] and " ".join(palavras[1:]) in playlists:
        return ("tocar", " ".join(palavras[1:]))
    return None


def resposta(palavras):
    """'sim' (e parecidos) -> True. Qualquer outra coisa -> False (cancela)."""
    return " ".join(palavras) in [normalizar(s) for s in SIM]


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
    respostas = [r for r in SIM + NAO if conhece(r)]
    frases = wakes + comandos + respostas + [f"{w} {c}" for w in wakes for c in comandos + respostas]
    return list(dict.fromkeys(frases)) + ["[unk]"]
