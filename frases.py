"""
Frases do Orion: a lista FIXA do que ele entende.

Cada frase falada vira uma ação (e às vezes um argumento). O texto reconhecido
NUNCA vira comando de shell: ele só escolhe uma ação desta lista.
Os "tocar <nome>" vêm do playlists.json.
"""

import re
import sys
import unicodedata

from ajustes import NOME, PROJETOS  # 'abrir organize me' e os outros


def normalizar(texto):
    """'Orion, TOCAR Treino!' -> 'orion tocar treino' (minúsculo, sem acento, sem pontuação)."""
    texto = unicodedata.normalize("NFD", texto.replace("[unk]", " ").lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z0-9]+", texto))


WAKE = normalizar(NOME)  # "orion"

# Respostas quando o Orion pede confirmação ("Confirma, Senhor?")
SIM = ["sim", "pode", "confirmo", "pode sim", "sim pode"]
NAO = ["não", "cancela", "cancelar", "não quero"]
# "Iscas": palavras que soam parecido com "sim". Ficam na gramática da confirmação pra absorver
# o que NÃO é um sim ("assim", "cinco", "sinto"...). Elas não confirmam nada: só cancelam.
ISCAS = ["assim", "cinco", "sinto", "senha", "sei", "seis", "saindo", "isso", "se", "sério", "sem", "tá bom",
         "muito", "lá", "sinceramente", "sempre", "silêncio", "cena", "sino", "seu"]

# Frase (do jeito que você fala) -> (ação, argumento)
COMANDOS = {}


def _frases(acao, *frases, arg=None):
    for frase in frases:
        COMANDOS[frase] = (acao, arg)


# ------------------------------- MÚSICA -------------------------------
_frases("pausar", "pausar")
_frases("continuar", "continuar")
_frases("proxima", "próxima", "próxima música", "pular", "pular música", "pular essa", "passar música",
        "avançar música")
_frases("anterior", "voltar", "voltar música", "voltar a música", "música anterior", "anterior")
_frases("que_musica", "que música é essa", "qual é essa música", "qual música é essa", "qual é a música",
        "que música está tocando", "o que está tocando", "nome da música", "que música é")

# -------------------------------- VOLUME --------------------------------
# Sem "cem": soa igual a "sim" e atrapalharia as confirmações. Pra 100%, diga "volume máximo".
VOLUMES = {"dez": 10, "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60,
           "setenta": 70, "oitenta": 80, "noventa": 90}
for _nome, _n in VOLUMES.items():
    _frases("volume", f"volume {_nome}", f"volume em {_nome}", f"volume {_nome} por cento", arg=_n)
_frases("volume", "volume máximo", "volume no máximo", arg=100)
_frases("volume", "volume mínimo", "volume no mínimo", arg=10)
_frases("volume_passo", "aumentar o volume", "aumentar volume", "aumenta o volume", "subir o volume",
        "sobe o volume", "mais alto", "mais volume", arg=10)
_frases("volume_passo", "diminuir o volume", "diminuir volume", "diminui o volume", "abaixar o volume",
        "abaixa o volume", "mais baixo", "menos volume", arg=-10)
_frases("qual_volume", "qual é o volume", "qual o volume", "que volume é esse")
_frases("mudo", "mudo", "ficar mudo", "modo mudo", "silêncio", "silenciar")
_frases("tirar_mudo", "tirar do mudo", "voltar o som", "ligar o som", "som de volta")

# ------------------------------ DESPERTADOR ------------------------------
HORAS = {"uma": 1, "duas": 2, "três": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9,
         "dez": 10, "onze": 11, "doze": 12}
for _prefixo in ("me acorda às", "despertador às", "despertador para as"):
    for _hora, _h in HORAS.items():
        for _min, _m in (("", 0), (" e quinze", 15), (" e meia", 30)):
            for _per, _p in (("", None), (" da manhã", "manha"), (" da madrugada", "manha"),
                             (" da tarde", "tarde"), (" da noite", "noite")):
                _frases("despertador", f"{_prefixo} {_hora}{_min}{_per}", arg=(_h, _m, _p))
_frases("cancelar_despertador", "cancelar despertador", "cancelar o despertador", "desligar despertador",
        "desligar o despertador", "tirar o despertador", "já acordei")
_frases("qual_despertador", "quando é o despertador", "que horas é o despertador", "despertador")
_frases("soneca", "soneca", "mais cinco minutos", arg=5)
_frases("soneca", "mais dez minutos", arg=10)

# -------------------------------- ESTUDO --------------------------------
_frases("modo_estudo", "modo estudo", "modo estudos", "hora de estudar", "vamos estudar", "bora estudar",
        "começar a estudar")

_frases("pomodoro", "pomodoro", "iniciar pomodoro", "começar pomodoro", "começar o pomodoro", "modo foco")
_frases("parar_pomodoro", "parar pomodoro", "parar o pomodoro", "cancelar pomodoro", "encerrar pomodoro")
_frases("quanto_falta", "quanto falta", "quanto tempo falta", "como está o pomodoro")

for _nome in PROJETOS:
    _frases("abrir_projeto", f"abrir {_nome}", f"abrir o {_nome}", f"abrir projeto {_nome}",
            f"abrir o projeto {_nome}", arg=_nome)
_frases("codigo_orion", "abrir o seu código", "abrir seu código", f"abrir o código do {WAKE}")
_frases("parar_servidor", "parar o servidor", "desligar o servidor", "fechar o servidor")

_frases("status_projetos", "status dos projetos", "status do projeto", "como estão os projetos",
        "mudanças nos projetos")
for _nome in PROJETOS:
    _frases("status_projetos", f"status do {_nome}", f"status do projeto {_nome}", arg=_nome)
_frases("status_projetos", f"status do {WAKE}", "seu status", arg=WAKE)

# Nenhuma frase com "isso": com o nome antigo, um "Íris" dito sozinho virava "isso" (13 de 90 nas medições).
for _ler in ("lê", "ler", "leia"):
    _frases("ler", f"{_ler} em inglês", arg=("en", False))
    _frases("ler", f"{_ler} em inglês devagar", arg=("en", True))
    _frases("ler", f"{_ler} em português", f"{_ler} o texto", arg=("pt", False))

_frases("palavra_do_dia", "palavra do dia", "qual é a palavra do dia", "palavra em inglês",
        "uma palavra em inglês")
_frases("outra_palavra", "outra palavra", "mais uma palavra", "próxima palavra")
_frases("repetir_palavra", "repete a palavra", "repetir a palavra", "repete devagar")

# ------------------------------- CONVERSA -------------------------------
_frases("obrigado", "obrigado", "obrigada", "muito obrigado", "valeu", f"obrigado {WAKE}", f"valeu {WAKE}")
_frases("repetir", "repete", "repetir", "o que você disse", "fala de novo", "fala outra vez")
_frases("ajuda", "ajuda", "o que você faz", "o que você sabe fazer", "quais são os comandos", "comandos")
_frases("tudo_bem", "tudo bem", "tudo bem com você", "como você está")
_frases("quem_sou", "quem é você", "qual é o seu nome", "qual o seu nome")
_frases("esquece", "esquece", "deixa pra lá", "nada")

# -------------------------------- TELAS --------------------------------
_frases("telas", "espelhar tela", "espelhar as telas", arg="espelhar")
_frases("telas", "estender tela", "estender as telas", arg="estender")
_frases("telas", "só notebook", "só o notebook", arg="notebook")
_frases("telas", "só monitor", "só o monitor", arg="monitor")

# ------------------------------- FILMES --------------------------------
_frases("filmes", "abrir filmes", "abrir séries", "abrir cinema")

# -------------------------------- LAZER --------------------------------
_frases("modo_jogo", "modo jogo", "vamos jogar", "bora jogar", "hora de jogar")
_frases("modo_cinema", "modo cinema", "modo filme", "hora do filme", "vamos ver um filme")
_frases("sair", "tô saindo", "estou saindo", "vou sair", "já volto", "fui", "tchau", "até mais")
_frases("voltei", "voltei", "cheguei", "já voltei", "estou de volta", "tô de volta")
_frases("resumo", "bom dia", f"bom dia {WAKE}", arg="dia")
_frases("resumo", "boa tarde", f"boa tarde {WAKE}", arg="tarde")
_frases("resumo", "boa noite", f"boa noite {WAKE}", arg="noite")
_frases("horas", "que horas são", "que horas", "horas", "me diz as horas")
_frases("data", "que dia é hoje", "que dia é", "data de hoje", "qual é a data")
_frases("clima", "clima", "como está o clima", "previsão do tempo", "como está o tempo", "qual a previsão", arg=False)
_frases("clima", "previsão de amanhã", "clima de amanhã", "como vai estar amanhã", arg=True)
_frases("chover", "vai chover", "vai chover hoje", "vai chover amanhã")
_frases("agenda", "agenda", "minha agenda", "agenda de hoje", "o que tenho hoje", "compromissos",
        "compromissos de hoje", arg=False)
_frases("agenda", "agenda de amanhã", "o que tenho amanhã", "compromissos de amanhã", arg=True)
_frases("minecraft", "abrir maine craft", "abrir o maine craft", "jogar maine craft")

# --------------------------------- PC ----------------------------------
_frases("como_esta_pc", "como tá o pê cê", "como está o pê cê", "como tá o computador", "como está o computador",
        "status do computador", "status do pê cê", "saúde do computador", "temperatura do computador",
        "temperatura do pê cê", "tudo bem com o computador")
_frases("faxina", "faxina", "fazer faxina", "fazer uma faxina", "faxina no computador", "faxina no sistema",
        "faxina no pê cê", "limpar o computador", "limpeza do sistema")
_frases("modo_noite", "modo noite", "modo noturno", "modo escuro")
_frases("modo_dia", "modo dia", "modo diurno", "modo claro")
for _nome, _n in VOLUMES.items():
    _frases("brilho", f"brilho {_nome}", f"brilho em {_nome}", f"brilho {_nome} por cento", arg=_n)
_frases("brilho", "brilho máximo", "brilho no máximo", arg=100)
_frases("brilho_passo", "aumentar o brilho", "aumentar brilho", "mais brilho", arg=20)
_frases("brilho_passo", "diminuir o brilho", "diminuir brilho", "abaixar o brilho", "menos brilho", arg=-20)
_frases("print", "print", "tirar print", "tirar um print", "tira um print", "tira print", "faz um print",
        "print da tela", "captura de tela")
_frases("desligar", "desligar o computador", "desligar computador", "desligar o pê cê")
_frases("reiniciar", "reiniciar", "reiniciar o computador", "reiniciar computador", "reiniciar o pê cê")
_frases("bloquear", "bloquear", "bloquear a tela", "bloquear tela", "bloquear o computador", "bloquear o pê cê",
        "travar a tela")
_frases("suspender", "suspender", "suspender o computador", "suspender o pê cê", "modo suspensão")


_NORMAIS = {}  # frase normalizada -> (ação, argumento); montado na primeira vez


def interpretar(palavras, playlists):
    """Frase normalizada (sem o 'orion') -> (ação, argumento) ou None. Lista FIXA."""
    if len(_NORMAIS) != len(COMANDOS):
        _NORMAIS.clear()
        _NORMAIS.update({normalizar(c): i for c, i in COMANDOS.items()})
    frase = " ".join(palavras)
    if frase in _NORMAIS:
        return _NORMAIS[frase]
    if palavras[:1] == ["tocar"] and " ".join(palavras[1:]) in playlists:
        return ("tocar", " ".join(palavras[1:]))
    return None


def resposta(palavras):
    """'sim' (e parecidos) -> True. Qualquer outra coisa -> False (cancela)."""
    return " ".join(palavras) in [normalizar(s) for s in SIM]


def gramatica_confirmacao(modelo):
    """Gramática pequena, de sim, não e iscas, usada enquanto o Orion espera a confirmação.
    Com a lista grande, um "sim" curto vira outra palavra (ex.: "cinco", de "me acorda às cinco").
    Medido com vozes de teste: 19 de 24 "sim" aceitos e 4 falsos em 51 (a gramática original: 8 e 10)."""
    conhece = lambda frase: all(modelo.vosk_model_find_word(p) != -1 for p in frase.split())
    wakes = [w for w in dict.fromkeys((NOME.lower(), WAKE)) if conhece(w)]
    respostas = [r for r in SIM + NAO if conhece(r)]
    iscas = [i for i in ISCAS if conhece(i)]
    return list(dict.fromkeys(wakes + respostas + [f"{w} {r}" for w in wakes for r in respostas] + iscas)) + ["[unk]"]


def montar_gramatica(modelo, playlists):
    """Só estas frases podem ser reconhecidas. Palavra que o modelo não conhece é avisada e tirada."""
    conhece = lambda frase: all(modelo.vosk_model_find_word(p) != -1 for p in frase.split())
    wakes = [w for w in dict.fromkeys((NOME.lower(), WAKE)) if conhece(w)]
    if not wakes:
        sys.exit(f"✗ O modelo não conhece a palavra '{NOME}'. Troque o NOME no ajustes.py.")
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
