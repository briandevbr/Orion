"""
Frases do Orion: a lista FIXA do que ele entende.

Cada frase falada vira uma ação (e às vezes um argumento). O texto reconhecido
NUNCA vira comando de shell: ele só escolhe uma ação desta lista.
Os "tocar <nome>" vêm do playlists.json.
"""

import re
import sys
import unicodedata

from ajustes import (APPS, FRASES_CONTADOR, MAX_CONTADORES, NOME, PROJETOS, SITES, TRILHAS,  # 'abre o youtube'...
                     UNIDADE_SEM_NOME, UNIDADES_DE_TEMPO)
from relogio import extenso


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

# Enquanto o Orion fala: qualquer uma destas cala a voz (sem precisar do "Orion" antes). Ficam numa
# gramática só delas, então não brigam com o "tá bom" das iscas nem com o "valeu" do obrigado.
PARAR = ["tá bom", "já deu", "chega", "pode parar", "beleza", "ok", "entendi", "já entendi"]

# Ditado (reconhecedor livre): só estas frases saem do ditado; todo o resto é DIGITADO, nunca executado.
PARAR_DITADO = ["parar ditado", "para ditado", "parar o ditado", "para o ditado", "sair do ditado",
                "fim do ditado", "encerrar ditado", "encerrar o ditado", "pare o ditado", "pare ditado"]
# Tradução: o que vem depois disto (e antes do "em inglês") é a frase a traduzir.
PEDIR_TRADUCAO = ["como se diz", "como que se diz", "como é que se diz", "como eu digo", "como fala",
                  "como se fala", "traduz", "traduzir", "traduza", "tradutor"]
FIM_TRADUCAO = ["em inglês", "no inglês", "pro inglês", "para o inglês", "para inglês", "pra inglês", "inglês"]

# Palavras que o PRÓPRIO Orion fala: iscas da gramática de parar (sem elas, "Não ACHEI o Spotify" virava "chega").
ISCAS_DA_VOZ = """aberta aberto abrindo abriu acabou aceitou achei acordar agora ajustes apaga apagado aperte aqui
arquivo assistente barra bloqueando bloquearia bons cancelado chance chova code coloque comando começo completou
concluída consegui continuando control copie cronometrado daqui dele descanse desligado deve diga ele encerrado
exemplo existe falar falei fechado fecharia fechei ficou fim fora funcionando grande guarda iniciado instalado
inteiro internet leve ligado limpo local marcado menu meu mostrar navegador nenhum olhar ouvi palavras pasta pausada
pedir ponto pro programa pronto quiser repositório resposta rodando rodo salvo script selecione senhor significa
silenciando simulação sistemas sou sozinho sua suspendendo suspenderia talvez tenha terminal tinha toco todos
vazia veja vindo voz ótimo graus minutos foco tocando""".split()

# Conectores: ligam comandos na mesma fala ("pausar e abrir filmes"). Sozinhos, não fazem nada.
# Entram na gramática como frases soltas: o Vosk monta a gramática como um modelo de pares de palavras
# (bigrama) que volta pro começo depois de cada frase, então "comando + conector + comando" já passa.
CONECTORES = ["e", "e também", "também", "quero também", "e depois", "depois", "aí", "e aí", "em seguida",
              "além disso", "e ainda", "e mais", "junto com",
              "e logo depois", "depois disso", "e na sequência", "na sequência", "aí depois", "e por fim", "por fim",
              "por último", "mais", "ah e", "vírgula"]

# Frase (do jeito que você fala) -> (ação, argumento)
COMANDOS = {}


# Verbos no infinitivo -> como a gente fala mandando ("tocar" -> "toca", "toque"). Toda frase que começa com
# um destes ganha sozinha as outras formas, e mais "pode <infinitivo>" ("pode pausar", "pode abrir filmes").
VERBOS = {
    "tocar": ["toca", "toque"], "pausar": ["pausa", "pause"], "abrir": ["abre", "abra"], "pular": ["pula", "pule"],
    "voltar": ["volta", "volte"], "aumentar": ["aumenta", "aumente"], "diminuir": ["diminui", "diminua"],
    "abaixar": ["abaixa", "abaixe"], "subir": ["sobe", "suba"], "ligar": ["liga", "ligue"],
    "desligar": ["desliga", "desligue"], "tirar": ["tira", "tire"], "fazer": ["faz", "faça"],
    "bloquear": ["bloqueia", "bloqueie"], "travar": ["trava", "trave"], "suspender": ["suspende", "suspenda"],
    "reiniciar": ["reinicia", "reinicie"], "cancelar": ["cancela", "cancele"], "começar": ["começa", "comece"],
    "iniciar": ["inicia", "inicie"], "parar": ["para", "pare"], "fechar": ["fecha", "feche"],
    "espelhar": ["espelha"], "estender": ["estende"], "jogar": ["joga"], "continuar": ["continua", "continue"],
    "passar": ["passa"], "avançar": ["avança"], "limpar": ["limpa"], "encerrar": ["encerra"],
    "silenciar": ["silencia"], "ficar": ["fica"], "repetir": ["repete"], "ativar": ["ativa"], "mudar": ["muda"],
    "entrar": ["entra", "entre"], "gravar": ["grava", "grave"], "testar": ["testa", "teste"],
    "atualizar": ["atualiza", "atualize"], "traduzir": ["traduz", "traduza"], "medir": ["mede"],
    "terminar": ["termina"],
}
CONFLITOS = []  # frase que já queria dizer outra coisa (o teste confere que fica vazia)
# Formas automáticas que a medição mandou tirar: "Orion, volta aqui" voltava a música.
NAO_VARIAR = {"volta", "volte"}


def _variacoes(frase):
    palavras = frase.split()
    formas = VERBOS.get(palavras[0], [])
    variacoes = [" ".join([f] + palavras[1:]) for f in formas] + ([f"pode {frase}"] if formas else [])
    return [v for v in variacoes if v not in NAO_VARIAR]


def _frases(acao, *frases, arg=None):
    for frase in frases:
        if COMANDOS.get(frase, (acao, arg)) != (acao, arg):
            CONFLITOS.append((frase, COMANDOS[frase], (acao, arg)))
        COMANDOS[frase] = (acao, arg)
    for frase in frases:  # as formas automáticas nunca passam por cima de uma frase escrita à mão
        for v in _variacoes(frase):
            COMANDOS.setdefault(v, (acao, arg))


# ------------------------------- MÚSICA -------------------------------
# "playlist" não existe no modelo: ele ouve "pela eles" (medido nas 5 vozes de teste). "pela lista" fica de reserva.
PLAYLIST_FALADA = ["pela eles", "pela lista"]
TOCAR = ["tocar", "toca", "toque", "solta", "bota", "coloca", "põe", "pode tocar", "quero ouvir"]
ANTES_DO_NOME = ["", "a ", "o ", "minha ", "a minha "] + [f"{a}{p} " for p in PLAYLIST_FALADA for a in ("", "a ", "minha ")]


def frases_da_playlist(nome):
    """'principal' -> 'tocar principal', 'toca a principal', 'solta minha principal', 'coloca a pela eles principal'..."""
    return [f"{v} {meio}{nome}" for v in TOCAR for meio in ANTES_DO_NOME]


_frases("pausar", "pausar", "pausar a música", "pausar música", "pausa aí", "parar a música", "pare a música",
        "pausar o som", "dar uma pausa")
_frases("continuar", "continuar", "continuar a música", "voltar a tocar", "soltar a música", "solta a música",
        "tocar a música", "toca a música", "continua aí")
_frases("proxima", "próxima", "próxima música", "pular", "pular música", "pular essa", "passar música",
        "avançar música", "pular a música", "pular essa música", "passar a música", "passar essa", "a próxima",
        "manda a próxima", "trocar a música", "trocar de música", "mudar a música", "outra música")
_frases("anterior", "voltar", "voltar música", "voltar a música", "música anterior", "anterior", "a anterior",
        "voltar uma música", "tocar a anterior", "voltar pra anterior", "a música anterior")
_frases("que_musica", "que música é essa", "qual é essa música", "qual música é essa", "qual é a música",
        "que música está tocando", "o que está tocando", "nome da música", "que música é",
        "que música tá tocando", "qual música tá tocando", "o que tá tocando", "me diz que música é essa",
        "me fala que música é essa", "qual o nome da música", "qual é o nome da música", "nome dessa música",
        "que música é essa que está tocando")

# -------------------------------- VOLUME --------------------------------
# Sem "cem": soa igual a "sim" e atrapalharia as confirmações. Pra 100%, diga "volume máximo".
VOLUMES = {"dez": 10, "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60,
           "setenta": 70, "oitenta": 80, "noventa": 90}
for _nome, _n in VOLUMES.items():
    _frases("volume", f"volume {_nome}", f"volume em {_nome}", f"volume {_nome} por cento", f"volume pra {_nome}",
            f"volume para {_nome}", f"coloca o volume em {_nome}",
            f"bota o volume em {_nome}", f"põe o volume em {_nome}", f"deixa o volume em {_nome}",
            f"mudar o volume para {_nome}", arg=_n)
_frases("volume", "volume máximo", "volume no máximo", "volume total", "coloca o volume no máximo",
        "bota o volume no máximo", arg=100)
_frases("volume", "volume mínimo", "volume no mínimo", "coloca o volume no mínimo", arg=10)
_frases("volume_passo", "aumentar o volume", "aumentar volume", "aumenta o volume", "subir o volume",
        "sobe o volume", "mais alto", "mais volume", "aumentar o som", "subir o som", "aumentar um pouco",
        "aumentar a música", "som mais alto", "aumenta aí", arg=10)
_frases("volume_passo", "diminuir o volume", "diminuir volume", "diminui o volume", "abaixar o volume",
        "abaixa o volume", "mais baixo", "menos volume", "diminuir o som", "abaixar o som", "baixa o som",
        "baixa o volume", "abaixar um pouco", "abaixar a música", "som mais baixo", "abaixa aí", arg=-10)
_frases("qual_volume", "qual é o volume", "qual o volume", "que volume é esse", "como tá o volume",
        "em quanto está o volume", "em quanto tá o volume", "qual volume")
_frases("mudo", "mudo", "ficar mudo", "modo mudo", "silêncio", "silenciar", "tirar o som", "cortar o som",
        "desligar o som")
_frases("tirar_mudo", "tirar do mudo", "voltar o som", "ligar o som", "som de volta", "devolve o som",
        "tirar o mudo")

# ------------------------------ DESPERTADOR ------------------------------
HORAS = {"uma": 1, "duas": 2, "três": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9,
         "dez": 10, "onze": 11, "doze": 12}
# Sem "colocar": nas medições ele roubava o "como tá" ("como tá o tempo" virava "colocar o tempo").
for _prefixo in ("me acorda às", "despertador às", "despertador para as", "me acorde às", "me chama às",
                 "coloca o despertador para as", "marca o despertador para as"):
    for _hora, _h in HORAS.items():
        for _min, _m in (("", 0), (" e quinze", 15), (" e meia", 30)):
            for _per, _p in (("", None), (" da manhã", "manha"), (" da madrugada", "manha"),
                             (" da tarde", "tarde"), (" da noite", "noite")):
                _frases("despertador", f"{_prefixo} {_hora}{_min}{_per}", arg=(_h, _m, _p))
_frases("cancelar_despertador", "cancelar despertador", "cancelar o despertador", "desligar despertador",
        "desligar o despertador", "tirar o despertador", "já acordei", "parar o despertador",
        "desativar o despertador", "desativa o despertador")
_frases("qual_despertador", "quando é o despertador", "que horas é o despertador", "despertador",
        "que horas tá o despertador", "quando toca o despertador", "pra que horas é o despertador",
        "a que horas é o despertador")
_frases("soneca", "soneca", "mais cinco minutos", "só mais cinco minutos", "me deixa dormir mais cinco minutos",
        arg=5)
_frases("soneca", "mais dez minutos", "só mais dez minutos", arg=10)

# -------------------------------- ESTUDO --------------------------------
_frases("modo_estudo", "modo estudo", "modo estudos", "hora de estudar", "vamos estudar", "bora estudar",
        "começar a estudar", "modo de estudo", "ativar o modo estudo", "ligar o modo estudo", "quero estudar",
        "começar o modo estudo")
# Medido e tirado: "vou estudar" e "partiu estudar" (conversa normal virava modo estudo).
# Trilhas do ajustes.py: "modo estudo java", "estudar java"... ({} = como o Vosk escreve o nome da trilha)
FRASES_TRILHA = ["modo estudo {}", "estudar {}", "vamos estudar {}", "bora estudar {}"]
for _trilha, _item in TRILHAS.items():
    for _f in _item["falado"]:
        _frases("modo_estudo", *[m.format(_f) for m in FRASES_TRILHA], arg=_trilha)

_frases("pomodoro", "pomodoro", "iniciar pomodoro", "começar pomodoro", "começar o pomodoro", "modo foco",
        "iniciar o pomodoro", "ligar o pomodoro", "ativar o pomodoro", "ativar o modo foco")
_frases("parar_pomodoro", "parar pomodoro", "parar o pomodoro", "cancelar pomodoro", "encerrar pomodoro",
        "cancelar o pomodoro", "encerrar o pomodoro", "desligar o pomodoro")
_frases("quanto_falta", "quanto falta", "quanto tempo falta", "como está o pomodoro", "como tá o pomodoro",
        "quanto falta do pomodoro", "quanto tempo ainda")
_frases("pausar_pomodoro", "pausar o pomodoro", "pausar pomodoro", "dar uma pausa no pomodoro")
_frases("continuar_pomodoro", "continuar o pomodoro", "continuar pomodoro", "voltar o pomodoro",
        "voltar pro pomodoro")


# -------------------------------- CONTADOR --------------------------------
def tempos_falados():
    """Os tempos que dá pra pedir, do UNIDADES_DE_TEMPO: 'vinte minutos' -> 1200, 'uma hora e meia' -> 5400,
    'meia hora' -> 1800 e, da UNIDADE_SEM_NOME, o número sozinho: 'vinte' -> 1200."""
    tempos = {}
    for nome, u in UNIDADES_DE_TEMPO.items():
        um, varios = u["falado"]
        fem = u.get("feminino", False)
        meia = "meia" if fem else "meio"
        for n in range(1, u["ate"] + 1):
            numero = extenso(n, feminino=fem)
            tempos[f"{numero} {um if n == 1 else varios}"] = n * u["segundos"]
            if u.get("e_meia"):
                tempos[f"{numero} {um if n == 1 else varios} e {meia}"] = n * u["segundos"] + u["segundos"] // 2
            if nome == UNIDADE_SEM_NOME:
                tempos.setdefault(numero, n * u["segundos"])
        if u.get("e_meia"):
            tempos[f"{meia} {um}"] = u["segundos"] // 2
    return tempos


for _tempo, _s in tempos_falados().items():
    _frases("contador", *[m.format(_tempo) for m in FRASES_CONTADOR], arg=_s)
# Sem número: o contador mais recente. Com número ("pausa o contador dois"): aquele.
for _acao, _jeitos in (("pausar_contador", ["pausar o contador", "pausar contador"]),
                       ("continuar_contador", ["continuar o contador", "continuar contador", "voltar o contador"]),
                       ("cancelar_contador", ["cancelar o contador", "cancelar contador", "parar o contador",
                                              "encerrar o contador", "desligar o contador", "tirar o contador"]),
                       ("quanto_falta_contador", ["quanto falta do contador", "quanto falta no contador",
                                                  "quanto tempo falta do contador", "como está o contador",
                                                  "como tá o contador"])):
    _frases(_acao, *_jeitos)
    for _n in range(1, MAX_CONTADORES + 1):
        _frases(_acao, *[f"{j} {extenso(_n)}" for j in _jeitos], arg=_n)

for _nome in PROJETOS:
    _frases("abrir_projeto", f"abrir {_nome}", f"abrir o {_nome}", f"abrir projeto {_nome}",
            f"abrir o projeto {_nome}", arg=_nome)
_frases("codigo_orion", "abrir o seu código", "abrir seu código", f"abrir o código do {WAKE}",
        "me mostra o seu código", "mostra o seu código")
_frases("parar_servidor", "parar o servidor", "desligar o servidor", "fechar o servidor", "derruba o servidor")

_frases("status_projetos", "status dos projetos", "status do projeto", "como estão os projetos",
        "mudanças nos projetos", "como tão os projetos", "como tá o projeto")
for _nome in PROJETOS:
    _frases("status_projetos", f"status do {_nome}", f"status do projeto {_nome}", f"como tá o {_nome}", arg=_nome)
_frases("status_projetos", f"status do {WAKE}", "seu status", arg=WAKE)

# Nenhuma frase com "isso": com o nome antigo, um "Íris" dito sozinho virava "isso" (13 de 90 nas medições).
for _ler in ("lê", "ler", "leia", "pode ler"):
    _frases("ler", f"{_ler} em inglês", f"{_ler} o texto em inglês", f"{_ler} pra mim em inglês", arg=("en", False))
    _frases("ler", f"{_ler} em inglês devagar", f"{_ler} devagar em inglês", arg=("en", True))
    _frases("ler", f"{_ler} em português", f"{_ler} o texto", f"{_ler} pra mim", f"{_ler} o texto copiado",
            arg=("pt", False))

_frases("palavra_do_dia", "palavra do dia", "qual é a palavra do dia", "palavra em inglês",
        "uma palavra em inglês", "qual a palavra do dia", "me ensina uma palavra", "me ensina uma palavra em inglês")
_frases("outra_palavra", "outra palavra", "mais uma palavra", "próxima palavra", "me dá outra palavra")
_frases("repetir_palavra", "repete a palavra", "repetir a palavra", "repete devagar", "fala a palavra de novo")

# ------------------------------- CONVERSA -------------------------------
_frases("obrigado", "obrigado", "obrigada", "muito obrigado", "valeu", f"obrigado {WAKE}", f"valeu {WAKE}",
        "brigado", "valeu mesmo")
_frases("repetir", "repete", "repetir", "o que você disse", "fala de novo", "fala outra vez", "o que você falou",
        "repete aí", "repete por favor", "pode repetir")
_frases("ajuda", "ajuda", "o que você faz", "o que você sabe fazer", "quais são os comandos", "comandos",
        "me ajuda", "lista de comandos", "o que você consegue fazer")
_frases("tudo_bem", "tudo bem", "tudo bem com você", "como você está", "tudo bom", "como você tá", "como vai")
_frases("quem_sou", "quem é você", "qual é o seu nome", "qual o seu nome", "como você se chama", "se apresenta")
_frases("esquece", "esquece", "deixa pra lá", "nada", "nada não", "deixa quieto")

# -------------------------------- TELAS --------------------------------
_frases("telas", "espelhar tela", "espelhar as telas", "espelhar a tela", "duplicar a tela", "duplica a tela",
        arg="espelhar")
_frases("telas", "estender tela", "estender as telas", "estender a tela", "tela estendida", arg="estender")
# "só notebook" fica SEM variações de propósito: com a tampa fechada, a tela apaga. Menos jeitos de cair nele.
_frases("telas", "só notebook", "só o notebook", arg="notebook")
_frases("telas", "só monitor", "só o monitor", "deixa só o monitor", "só a tela do monitor", arg="monitor")

# --------------------------- SITES E APPS (ajustes.py) ---------------------------
# "abrir o X", "abre o X", "abrir X", "entra no X", "vai no X" (e "pode abrir o X"...). O endereço vem do ajustes.
NO = {"o": "no", "a": "na", "os": "nos", "as": "nas"}
for _qual, _item in list(SITES.items()) + list(APPS.items()):
    _art = _item.get("artigo", "o")
    for _f in _item["falado"]:
        _acao, _arg = ("minecraft", None) if _qual == "minecraft" else ("abrir", _qual)  # Minecraft já tinha ação
        _frases(_acao, f"abrir {_art} {_f}", f"abrir {_f}", f"entrar {NO[_art]} {_f}", f"vai {NO[_art]} {_f}",
                f"ir {NO[_art]} {_f}", arg=_arg)

# "fecha o X", "fechar o X", "fecha a guia do X", "pode fechar o X"... (site = a aba; app = o programa)
# Sem "fechar a aba do X": medido, o "aba do" virava concorrente do "abre o" (os acertos do "abre o X" caíram
# de 166 pra 156 em 200). "Guia" é o nome que o Chrome usa em português.
DO = {"o": "do", "a": "da", "os": "dos", "as": "das"}
for _qual, _item in list(SITES.items()) + list(APPS.items()):
    _art = _item.get("artigo", "o")
    for _f in _item["falado"]:
        _frases("fechar", f"fechar {_art} {_f}", f"fechar {_f}", arg=_qual)
        if _qual in SITES:
            _frases("fechar", *[f"fechar {g} {DO[_art]} {_f}" for g in ("a guia", "as guias")],
                    arg=_qual)

# ------------------------------- FILMES --------------------------------
_frases("filmes", "abrir filmes", "abrir séries", "abrir cinema", "abrir os filmes", "abrir o cinema")

# -------------------------------- LAZER --------------------------------
_frases("modo_jogo", "modo jogo", "vamos jogar", "bora jogar", "hora de jogar", "quero jogar", "ativar o modo jogo",
        "partiu jogar", "modo game")
_frases("modo_cinema", "modo cinema", "modo filme", "hora do filme", "vamos ver um filme", "bora ver um filme",
        "quero ver um filme", "ativar o modo cinema")
_frases("sair", "tô saindo", "estou saindo", "vou sair", "já volto", "fui", "tchau", "até mais", "até logo",
        "tô indo", "vou ali", "volto já", "volto logo", "já já eu volto", "vou ali e já volto", "vou ali já volto")
# Medido e tirado: "vou dar uma saída" (o Vosk ouvia "voltar uma saída": voltava a música).
_frases("voltei", "voltei", "cheguei", "já voltei", "estou de volta", "tô de volta", "já cheguei")
_frases("resumo", "bom dia", f"bom dia {WAKE}", "resumo do dia", "me dá o resumo do dia", arg="dia")
_frases("resumo", "boa tarde", f"boa tarde {WAKE}", arg="tarde")
_frases("resumo", "boa noite", f"boa noite {WAKE}", arg="noite")
_frases("horas", "que horas são", "que horas", "horas", "me diz as horas", "me fala as horas", "que hora é",
        "fala as horas", "diz as horas", "sabe que horas são", "que horas que é")
_frases("data", "que dia é hoje", "que dia é", "data de hoje", "qual é a data", "qual a data de hoje",
        "hoje é que dia", "me diz a data", "que dia é hoje mesmo")
_frases("clima", "clima", "como está o clima", "previsão do tempo", "como está o tempo", "qual a previsão",
        "como tá o tempo", "como tá o clima", "qual a previsão do tempo", "me fala o clima", "qual o clima",
        "previsão de hoje", arg=False)
_frases("clima", "previsão de amanhã", "clima de amanhã", "como vai estar amanhã", "previsão para amanhã",
        "como vai ser o tempo amanhã", "o tempo amanhã", "como vai estar o tempo amanhã", arg=True)
_frases("chover", "vai chover", "vai chover hoje", "vai chover amanhã", "será que vai chover", "tem chuva hoje")
_frases("agenda", "agenda", "minha agenda", "agenda de hoje", "o que tenho hoje", "compromissos",
        "compromissos de hoje", "o que eu tenho hoje", "meus compromissos", "o que tem pra hoje",
        "me fala a agenda", "minha agenda de hoje", arg=False)
_frases("agenda", "agenda de amanhã", "o que tenho amanhã", "compromissos de amanhã", "o que eu tenho amanhã",
        "o que tem pra amanhã", "minha agenda de amanhã", arg=True)
_frases("minecraft", "abrir maine craft", "abrir o maine craft", "jogar maine craft", "quero jogar maine craft",
        "bora jogar maine craft")

# --------------------------------- PC ----------------------------------
_frases("como_esta_pc", "como tá o pê cê", "como está o pê cê", "como tá o computador", "como está o computador",
        "status do computador", "status do pê cê", "saúde do computador", "temperatura do computador",
        "temperatura do pê cê", "tudo bem com o computador", "como tá a máquina", "como está a máquina")
_frases("faxina", "faxina", "fazer faxina", "fazer uma faxina", "faxina no computador", "faxina no sistema",
        "faxina no pê cê", "limpar o computador", "limpeza do sistema", "limpar o pê cê", "limpar o sistema")
_frases("modo_noite", "modo noite", "modo noturno", "modo escuro", "ativar o modo noite", "ligar o modo noite")
_frases("modo_dia", "modo dia", "modo diurno", "modo claro", "ativar o modo dia", "ligar o modo dia")
for _nome, _n in VOLUMES.items():
    _frases("brilho", f"brilho {_nome}", f"brilho em {_nome}", f"brilho {_nome} por cento", f"brilho pra {_nome}",
            f"coloca o brilho em {_nome}", f"bota o brilho em {_nome}",
            f"deixa o brilho em {_nome}", arg=_n)
_frases("brilho", "brilho máximo", "brilho no máximo", "coloca o brilho no máximo", arg=100)
_frases("brilho_passo", "aumentar o brilho", "aumentar brilho", "mais brilho", "subir o brilho", arg=20)
_frases("brilho_passo", "diminuir o brilho", "diminuir brilho", "abaixar o brilho", "menos brilho", arg=-20)
_frases("print", "print", "tirar print", "tirar um print", "tira um print", "tira print", "faz um print",
        "print da tela", "captura de tela", "capturar a tela", "tirar uma foto da tela", "fazer um print")
_frases("desligar", "desligar o computador", "desligar computador", "desligar o pê cê")
_frases("reiniciar", "reiniciar", "reiniciar o computador", "reiniciar computador", "reiniciar o pê cê")
_frases("bloquear", "bloquear", "bloquear a tela", "bloquear tela", "bloquear o computador", "bloquear o pê cê",
        "travar a tela", "travar o computador", "tranca a tela", "trancar a tela")
_frases("suspender", "suspender", "suspender o computador", "suspender o pê cê", "modo suspensão")

_frases("fechar_tudo", "fechar tudo", "fechar todos os programas", "fechar todas as janelas", "fechar os programas")
_frases("atualizar", "atualizar o sistema", "atualizar sistema", "atualizar o computador", "atualizar o pê cê",
        "atualizar os pacotes", "atualização do sistema")
_frases("internet", "testar a internet", "testar internet", "teste de internet", "teste da internet",
        "teste de velocidade", "velocidade da internet", "qual a velocidade da internet", "como tá a internet",
        "como está a internet", "medir a internet", "medir a velocidade da internet")
_frases("gravar_tela", "gravar a tela", "gravar tela", "começar a gravar", "começar a gravação",
        "iniciar a gravação", "ligar a gravação", "gravação de tela", "gravar a tela pra mim",
        "gravar as telas", "gravar telas")  # o Vosk costuma ouvir "grava a telas"
_frases("parar_gravacao", "parar de gravar", "parar a gravação", "parar gravação", "encerrar a gravação",
        "desligar a gravação", "terminar a gravação")

# ------------------------------ DITADO E TRADUÇÃO ------------------------------
# No ditado e no "qual frase?" da tradução, quem ouve é um reconhecedor SEM lista (orion.py): o que você fala
# é digitado ou traduzido, nunca executado. Aqui ficam só as frases que LIGAM essas coisas.
_frases("ditado", "modo ditado", "ditado", "ativar o ditado", "ligar o ditado", "começar o ditado",
        "começar ditado", "iniciar o ditado", "quero ditar", "modo de ditado")
_frases("parar_ditado", "parar ditado", "parar o ditado", "sair do ditado")
_frases("traduzir", "como se diz", "como se diz em inglês", "como é que se diz", "como fala em inglês",
        "como é em inglês", "como eu digo em inglês", "traduzir", "tradutor", "traduzir pra mim",
        "traduzir pro inglês", "traduzir para o inglês")
_frases("onde_parei", "onde eu parei", "onde parei", "onde é que eu parei", "onde a gente parou", "onde nós paramos",
        "em que projeto eu parei", "no que eu estava trabalhando", "o que eu estava fazendo")


_NORMAIS = {}  # frase normalizada -> (ação, argumento); montado na primeira vez


def interpretar(palavras, playlists):
    """Frase normalizada (sem o 'orion') -> (ação, argumento) ou None. Lista FIXA."""
    if len(_NORMAIS) != len(COMANDOS):
        _NORMAIS.clear()
        _NORMAIS.update({normalizar(c): i for c, i in COMANDOS.items()})
    frase = " ".join(palavras)
    chave = tuple(playlists)
    if _TOCAR_DE[0] != chave:  # "toca a principal", "solta minha principal"... de cada playlist
        _TOCAR.clear()
        _TOCAR.update({normalizar(f): ("tocar", nome) for nome in playlists for f in frases_da_playlist(nome)})
        _CURTAS.clear()
        for f, intencao in list(_NORMAIS.items()) + list(_TOCAR.items()):
            _CURTAS.setdefault(curta(f), set()).add(intencao)
        _TOCAR_DE[0] = chave
    if frase in _NORMAIS or frase in _TOCAR:
        return _NORMAIS.get(frase) or _TOCAR.get(frase)
    if frase in ("o", "a", "de"):
        return None
    # No barulho, o Vosk engole palavrinhas ("bota principal", "me chama sete"): sem elas, vale se não tiver
    # dúvida (uma ação só com essa forma curta).
    intencoes = _CURTAS.get(curta(frase), ())
    return next(iter(intencoes)) if len(intencoes) == 1 else None


PALAVRINHAS = {"o", "a", "os", "as", "da", "do", "de", "no", "na", "em"}  # sem "uma": é hora ("me acorda às uma")


def curta(frase):
    """'me chama às sete' -> 'me chama sete' (sem artigos e preposições curtas)."""
    return " ".join(p for p in frase.split() if p not in PALAVRINHAS)


_TOCAR = {}
_TOCAR_DE = [None]  # de quais playlists o _TOCAR foi montado. Ficava DENTRO do _TOCAR, na chave "de": aí um "de"
                    # solto virava o comando ('principal',) e os emendados quebravam ("pausar e de")
_CURTAS = {}


MAIOR_FRASE = 12  # nenhum comando passa de 12 palavras


def segmentar(palavras, playlists):
    """Fala com um ou mais comandos emendados -> partes na ordem em que você falou:
    ("comando", (ação, argumento), palavras), ("?", palavras) pro trecho que ele não entendeu
    e ("+", palavras) pros conectores ("e", "depois", "em seguida"...). Nunca corta no "e" às cegas: escolhe a divisão
    com MENOS palavras sem sentido e, empatando, com MENOS comandos. Assim a frase conhecida mais longa
    ganha: "me acorda às cinco e meia e pausar" = despertador 5h30 + pausar (o 1º "e" não corta)."""
    conectores = {normalizar(c) for c in CONECTORES}
    n = len(palavras)
    melhor = [((0, 0), [])] + [None] * n  # melhor[j] = (custo, partes) pras primeiras j palavras
    for j in range(1, n + 1):
        custo, partes = melhor[j - 1]
        opcoes = [((custo[0] + 1, custo[1]), partes + [("?", palavras[j - 1:j])])]
        for i in range(max(0, j - MAIOR_FRASE), j):
            custo, partes = melhor[i]
            trecho = palavras[i:j]
            if " ".join(trecho) in conectores or (i == 0 and trecho in (["o"], ["a"])):  # "o" solto no começo
                opcoes.append((custo, partes + [("+", trecho)]))
            intencao = interpretar(trecho, playlists) or _sem_o_verbo(partes, trecho, playlists)
            if intencao is not None:
                opcoes.append(((custo[0], custo[1] + 1), partes + [("comando", intencao, trecho)]))
        melhor[j] = min(opcoes, key=lambda o: o[0])
    partes, saida = melhor[n][1], []
    for k, parte in enumerate(partes):  # palavras sem sentido vizinhas viram um trecho só
        if parte[0] == "?" and saida and saida[-1][0] == "?":
            saida[-1] = ("?", saida[-1][1] + parte[1])
        elif parte[0] == "+" and saida and saida[-1][0] == "?" and partes[k + 1:k + 2] and partes[k + 1][0] == "?":
            saida[-1] = ("?", saida[-1][1] + parte[1])  # conector no meio de um trecho sem sentido: é do trecho
        else:
            saida.append(parte)
    return saida


def _sem_o_verbo(partes, trecho, playlists):
    """"abre o claude e o zape": depois de um conector, o verbo do comando anterior vale pro trecho
    ("o zape" -> "abre o zape"). Só completa com o começo da frase anterior e só aceita frase da lista.
    O "e" curtinho costuma sumir no reconhecimento ("abrir claude o zape"): logo depois de um comando,
    vale também sem conector, se o trecho começa com "o" ou "a" ("o zape"). Com "no" não: "abre o youtube no
    celular" virava "abrir youtube no chão" (o Notion)."""
    depois_do_e = len(partes) >= 2 and partes[-1][0] == "+" and partes[-2][0] == "comando"
    e_sumiu = bool(partes) and partes[-1][0] == "comando" and trecho[0] in ("o", "a", "os", "as")
    if not (depois_do_e or e_sumiu):
        return None
    for parte in reversed(partes):  # "abre o youtube e o instagram e o gmail": o verbo vem do 1º
        if parte[0] == "?":
            return None
        if parte[0] == "comando":
            anterior = parte[2]
            for k in range(1, len(anterior)):
                intencao = interpretar(anterior[:k] + trecho, playlists)
                if intencao is not None:
                    return intencao
    return None


def separado_por_conectores(partes):
    """Sobrou trecho sem sentido? Então cada parte precisa vir separada por um conector. Sem essa regra,
    "Orion, que filme a gente vai ver hoje?" (ouvido "que filme agenda vai chover hoje") rodava a agenda
    e a chuva. Com conector ("pausar e [não entendi]") é você emendando comandos de propósito."""
    if not any(p[0] == "?" for p in partes):
        return True
    sem = [p for p in partes if p != partes[0] or p[0] != "+"]  # conector no começo não conta
    return all(a[0] == "+" or b[0] == "+" for a, b in zip(sem, sem[1:]))


def com_acentos(palavras):
    """['la', 'sei'] -> 'lá sei': devolve os acentos das palavras da lista (pra voz falar certo)."""
    if not _ACENTOS:
        _ACENTOS.update({normalizar(p): p for f in list(COMANDOS) + CONECTORES + SIM + NAO for p in f.split()})
    return " ".join(_ACENTOS.get(p, p) for p in palavras)


_ACENTOS = {}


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


def gramatica_parar(modelo, frases_de_parar=None):
    """Gramática de quando o Orion está falando: as frases de parar e, como iscas, as palavras soltas de
    todos os comandos. A isca absorve o resto (a música, a TV e a própria voz dele, se vazar).
    Com frases_de_parar=PARAR_DITADO, é a que ouve o "parar ditado" junto com o ditado."""
    frases_de_parar = frases_de_parar or PARAR
    conhece = lambda frase: all(modelo.vosk_model_find_word(p) != -1 for p in frase.split())
    wakes = [w for w in dict.fromkeys((NOME.lower(), WAKE)) if conhece(w)]
    parar = [p for p in frases_de_parar if conhece(p)]
    nas_frases_de_parar = {p for f in frases_de_parar for p in f.split()}
    iscas = sorted({p for f in list(COMANDOS) + ISCAS + ISCAS_DA_VOZ for p in f.split()} - nas_frases_de_parar)
    iscas = [i for i in iscas if conhece(i)]
    return list(dict.fromkeys(parar + [f"{w} {p}" for w in wakes for p in parar] + wakes + iscas)) + ["[unk]"]


def pede_parar(itens, minimo, frases_de_parar=None):
    """[(palavra, confiança)] -> True se for uma frase de parar inteira ("orion" antes pode), bem ouvida."""
    if itens[:1] and itens[0][0] == WAKE:
        itens = itens[1:]
    return (bool(itens) and " ".join(p for p, _ in itens) in {normalizar(p) for p in frases_de_parar or PARAR}
            and min(c for _, c in itens) >= minimo)


def fim_de_parar(itens, minimo, frases_de_parar):
    """[(palavra, confiança)] -> índice onde começa a frase de parar que FECHA a fala (bem ouvida), ou None.
    No ditado ela costuma vir colada no texto: "o projeto tá pronto, parar ditado"."""
    alvos = {normalizar(p) for p in frases_de_parar}
    for i in range(len(itens)):
        resto = itens[i:]
        if " ".join(p for p, _ in resto) in alvos and min(c for _, c in resto) >= minimo:
            return i
    return None


def achar(palavras, frases):
    """(começo, fim) da primeira frase de 'frases' dentro de 'palavras' (normalizadas), ou None."""
    alvos = sorted((normalizar(f).split() for f in frases), key=len, reverse=True)
    for i in range(len(palavras)):
        for alvo in alvos:
            if palavras[i:i + len(alvo)] == alvo:
                return i, i + len(alvo)
    return None


def onde_para_o_ditado(palavras):
    """Onde começa o "parar ditado" no texto do reconhecedor livre (palavras normalizadas), ou None.
    Aceita o que ele costuma escrever no lugar: "parar ditados", "para um ditado"."""
    exata = achar(palavras, PARAR_DITADO)
    if exata:
        return exata[0]
    for i, p in enumerate(palavras[:-1]):
        if p in ("parar", "para", "pare", "encerrar", "encerra"):
            j = i + 2 if palavras[i + 1] in ("o", "um", "de", "do") and i + 2 < len(palavras) else i + 1
            if palavras[j].startswith("ditad"):
                return i
    return None


def frase_a_traduzir(texto):
    """'orion como se diz bom dia em inglês' -> 'bom dia'. Vazio se não achou o pedido ou a frase."""
    originais = texto.split()
    palavras = [normalizar(p) for p in originais]
    pedido = achar(palavras, PEDIR_TRADUCAO)
    if pedido is None:
        return ""
    return sem_o_ingles(" ".join(originais[pedido[1]:]))


def sem_o_ingles(texto):
    """'bom dia em inglês' -> 'bom dia'; 'em inglês bom dia' -> 'bom dia'."""
    resto = texto.split()
    fim = achar([normalizar(p) for p in resto], FIM_TRADUCAO)
    if fim is not None:
        resto = resto[fim[1]:] if fim[0] == 0 else resto[:fim[0]]
    return " ".join(resto)


def montar_gramatica(modelo, playlists):
    """Só estas frases podem ser reconhecidas. Palavra que o modelo não conhece é avisada e tirada."""
    conhece = lambda frase: all(modelo.vosk_model_find_word(p) != -1 for p in frase.split())
    wakes = [w for w in dict.fromkeys((NOME.lower(), WAKE)) if conhece(w)]
    if not wakes:
        sys.exit(f"✗ O modelo não conhece a palavra '{NOME}'. Troque o NOME no ajustes.py.")
    comandos = list(COMANDOS)
    comandos += [f for p in playlists.values() for f in frases_da_playlist(p["nome"])]
    for c in comandos:
        if not conhece(c):
            print(f"⚠ o modelo não conhece alguma palavra de '{c}': essa frase vai ficar de fora "
                  f"(se for playlist, troque o nome por palavras em português)")
    comandos = [c for c in comandos if conhece(c)]
    respostas = [r for r in SIM + NAO if conhece(r)]
    conectores = [c for c in CONECTORES if conhece(c)]
    for c in CONECTORES:
        if c not in conectores:
            print(f"⚠ o modelo não conhece alguma palavra do conector '{c}': ele ficou de fora")
    frases = wakes + comandos + respostas + [f"{w} {c}" for w in wakes for c in comandos + respostas] + conectores
    return list(dict.fromkeys(frases)) + ["[unk]"]
