"""
Testes da Iris com programas FALSOS (ver rodar-testes.sh). Nada é desligado, aberto ou mudado de verdade.

Cada cenário cria uma Iris, "fala" frases pra ela (como se viessem do Vosk) e confere
o que ela respondeu (as falas), o que mostrou no terminal e o que os programas falsos anotaram.
"""

import contextlib
import io
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

import frases  # noqa: E402
import iris as I  # noqa: E402
import voz  # noqa: E402

FAKES = os.environ["IRIS_FAKES"]
PL = {"treino": {"nome": "treino", "uri": "spotify:playlist:" + "A" * 22}}
FALAS = []
resultados = []


def falar_falso(texto):
    """No lugar da voz: só guarda o texto (o teste da voz de verdade fica no fim)."""
    print(f"🔊 {texto}")
    FALAS.append(texto)


FALAR_DE_VERDADE = voz.falar
for _modulo in list(sys.modules.values()):
    if _modulo is not voz and getattr(_modulo, "falar", None) is FALAR_DE_VERDADE:
        _modulo.falar = falar_falso


def log():
    caminho = os.path.join(FAKES, "log")
    if not os.path.exists(caminho):
        return ""
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def arquivo(nome, conteudo):
    with open(os.path.join(FAKES, nome), "w", encoding="utf-8") as f:
        f.write(conteudo)


def esperar_log(trechos, segundos=3.0):
    """Programas abertos em segundo plano (ex.: xdg-open): espera o registro deles aparecer."""
    fim = time.time() + segundos
    while time.time() < fim and not all(x in log() for x in trechos):
        time.sleep(0.05)


def conferir(nome, erros):
    resultados.append((nome, erros))
    print(f"{'✅' if not erros else '❌'} {nome}" + "".join(f"\n     {e}" for e in erros))


def cenario(nome, falas, falou=(), nao_falou=(), saida=(), log_tem=(), log_nao_tem=(),
            dry=False, spotify="Playing", ambiente=None, antes=None, depois=None):
    """falas = [(segundo, "íris pausar", confiança)]; frase None = só o tempo passa."""
    time.sleep(0.05)  # deixa terminar o que ficou em segundo plano no cenário anterior
    arquivo("log", "")
    arquivo("spotify", spotify)
    arquivo("volume", "50")
    arquivo("mudo", "no")
    arquivo("sink-inputs.json", "[]")
    FALAS.clear()
    velho = {k: os.environ.get(k) for k in (ambiente or {})}
    os.environ.update(ambiente or {})
    tela = io.StringIO()
    try:
        with contextlib.redirect_stdout(tela):
            if antes:
                antes()
            ir = I.Iris(PL, dry_run=dry)
            for t, frase, conf in falas:
                ir.t = t
                ir.passou_tempo()
                if frase:
                    ir.ouviu([(frases.normalizar(w), conf) for w in frase.split()])
            if depois:
                depois(ir)
    finally:
        for k, v in velho.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    esperar_log(log_tem)
    falado, texto, registro = " | ".join(FALAS), tela.getvalue(), log()
    erros = [f"faltou a fala: {x!r}  (falou: {falado!r})" for x in falou if x not in falado]
    erros += [f"não devia falar: {x!r}" for x in nao_falou if x in falado]
    erros += [f"faltou no terminal: {x!r}" for x in saida if x not in texto]
    erros += [f"faltou no log: {x!r}" for x in log_tem if x not in registro]
    erros += [f"não devia ter no log: {x!r}" for x in log_nao_tem if x in registro]
    conferir(nome, erros)
    return ir


# ================================ MÚSICA ================================
cenario("tocar playlist", [(1, "íris tocar treino", .95)], ["Tocando a playlist treino, Senhor."], log_tem=["OpenUri"])
cenario("tocar com o Spotify fechado: abre e toca", [(1, "íris tocar treino", .95)],
        ["Abrindo o Spotify, Senhor.", "Tocando a playlist treino, Senhor."], spotify="fechado",
        log_tem=["flatpak run com.spotify.Client", "OpenUri"])
cenario("pausar", [(1, "íris pausar", .95)], ["Música pausada, Senhor."], log_tem=["Player.Pause"])
cenario("pausar com o Spotify fechado", [(1, "íris pausar", .95)], ["O Spotify está fechado, Senhor."], spotify="fechado")
cenario("continuar", [(1, "íris continuar", .95)], ["Continuando a música, Senhor."], spotify="Paused",
        log_tem=["Player.Play"])

for f in ("que música é essa", "o que está tocando", "nome da música"):
    cenario(f, [(1, "íris " + f, .95)], ["Está tocando Tempo Perdido, de Legião Urbana, Senhor."], log_tem=["Metadata"])
cenario("que música é essa (pausada)", [(1, "íris qual é a música", .95)],
        ["A música pausada é Tempo Perdido, de Legião Urbana, Senhor."], spotify="Paused")
cenario("que música é essa (Spotify fechado)", [(1, "íris que música é essa", .95)],
        ["O Spotify está fechado, Senhor."], spotify="fechado")

cenario("próxima", [(1, "íris próxima", .95)], ["Próxima música, Senhor."], log_tem=["Player.Next"])
cenario("pular música", [(1, "íris pular música", .95)], ["Próxima música, Senhor."], log_tem=["Player.Next"])
cenario("voltar", [(1, "íris voltar", .95)], ["Voltando a música, Senhor."], log_tem=["Player.Previous"])
cenario("próxima com o Spotify fechado", [(1, "íris próxima", .95)], ["O Spotify está fechado, Senhor."],
        spotify="fechado", log_nao_tem=["Player.Next"])

# =============================== VOLUME ===============================
def volume_e(n):
    return lambda ir: conferir_estado("volume", str(n))


def conferir_estado(nome, esperado):
    with open(os.path.join(FAKES, nome), encoding="utf-8") as f:
        valor = f.read().strip()
    if valor != esperado:
        raise AssertionError(f"{nome}: esperava {esperado!r}, ficou {valor!r}")


def cenario_estado(nome, falas, falou, estado, **kw):
    """Igual ao cenario(), e no fim confere um arquivo de estado do programa falso (volume, mudo...)."""
    erro = []

    def depois(ir):
        try:
            conferir_estado(*estado)
        except AssertionError as e:
            erro.append(str(e))
    cenario(nome, falas, falou, depois=depois, **kw)
    if erro:
        resultados[-1] = (nome, erro)
        print(f"     ❌ {erro[0]}")


cenario_estado("volume trinta", [(1, "íris volume trinta", .95)], ["Volume em 30 por cento, Senhor."], ("volume", "30"))
cenario_estado("volume em oitenta por cento", [(1, "íris volume oitenta por cento", .95)],
               ["Volume em 80 por cento, Senhor."], ("volume", "80"))
cenario_estado("volume máximo", [(1, "íris volume no máximo", .95)], ["Volume no máximo, Senhor."], ("volume", "100"))
cenario_estado("aumentar o volume (+10)", [(1, "íris aumentar o volume", .95)], ["Volume em 60 por cento, Senhor."],
               ("volume", "60"))
cenario_estado("mais baixo (-10)", [(1, "íris mais baixo", .95)], ["Volume em 40 por cento, Senhor."], ("volume", "40"))
cenario_estado("aumentar não passa de 100", [(1, "íris mais alto", .95)], ["Volume em 100 por cento, Senhor."],
               ("volume", "100"), antes=lambda: arquivo("volume", "95"))
cenario("qual é o volume", [(1, "íris qual é o volume", .95)], ["O volume está em 50 por cento, Senhor."])
cenario_estado("mudo: fala antes e silencia", [(1, "íris mudo", .95)], ["Silenciando, Senhor."], ("mudo", "yes"))
cenario_estado("voltar o som", [(1, "íris voltar o som", .95)], ["Som de volta, Senhor."], ("mudo", "no"),
               antes=lambda: arquivo("mudo", "yes"))
cenario_estado("volume tira do mudo", [(1, "íris volume vinte", .95)], ["Volume em 20 por cento, Senhor."],
               ("mudo", "no"), antes=lambda: arquivo("mudo", "yes"))
cenario("sem pactl: avisa", [(1, "íris volume trinta", .95)], ["Senhor, não consegui mudar o volume."],
        ambiente={"PATH": "/usr/bin:/bin"})

# ==================== ABAIXAR A MÚSICA QUANDO CHAMA "IRIS" ====================
SONS = json.dumps([
    {"index": 42, "corked": False, "mute": False, "properties": {"application.process.binary": "spotify"},
     "volume": {"front-left": {"value": 65536, "value_percent": "100%"},
                "front-right": {"value": 60000, "value_percent": "92%"}}},
    {"index": 43, "corked": False, "mute": False, "properties": {"application.process.binary": "paplay"},
     "volume": {"mono": {"value": 65536, "value_percent": "100%"}}},
    {"index": 44, "corked": True, "mute": False, "properties": {"application.process.binary": "chrome"},
     "volume": {"mono": {"value": 65536, "value_percent": "100%"}}},
])
ABAIXA, DEVOLVE = "set-sink-input-volume 42 19660 18000", "set-sink-input-volume 42 65536 60000"
PARCIAL = '{"partial": "íris"}'


def teste(nome, funcao, **kw):
    """Cenário livre: a função recebe a Iris e levanta AssertionError se algo deu errado."""
    erro = []

    def depois(ir):
        try:
            funcao(ir)
        except AssertionError as e:
            erro.append(str(e))
    cenario(nome, [], depois=depois, antes=lambda: arquivo("sink-inputs.json", SONS), **kw)
    if erro:
        resultados[-1] = (nome, erro)
        print(f"     ❌ {erro[0]}")


def _sem(trecho):
    assert trecho not in log(), f"não devia ter: {trecho}"


def _com(trecho):
    assert trecho in log(), f"faltou: {trecho}"


def comando_inteiro(ir):
    ir.t = 1
    ir.parcial(PARCIAL)
    assert ABAIXA in log(), "não abaixou o Spotify no 'íris' parcial"
    assert "set-sink-input-volume 43" not in log(), "abaixou a voz da própria Iris"
    assert "set-sink-input-volume 44" not in log(), "mexeu num som pausado"
    ir.ouviu([("iris", .95), ("pausar", 1)])
    ir.som_de_volta(fim_da_conversa=True)
    assert DEVOLVE in log(), "não devolveu o volume no fim"


def iris_sozinha(ir):
    ir.t = 1
    ir.parcial(PARCIAL)
    ir.ouviu([("iris", .95)])
    ir.som_de_volta(fim_da_conversa=True)
    assert DEVOLVE not in log(), "devolveu o volume antes do comando"
    ir.parcial(PARCIAL)
    assert log().count("set-sink-input-volume 42") == 1, "abaixou duas vezes"
    ir.t = 3
    ir.ouviu([("pausar", 1)])
    ir.som_de_volta(fim_da_conversa=True)
    assert DEVOLVE in log(), "não devolveu depois do comando"


def alarme_falso(ir):
    ir.t = 1
    ir.parcial(PARCIAL)
    ir.t = 5
    ir.som_de_volta()
    assert DEVOLVE not in log(), "devolveu cedo demais"
    ir.t = 12
    ir.som_de_volta()
    assert DEVOLVE in log(), "ficou abaixado pra sempre"


def no_diagnostico(ir):
    ir.so_ouvir = True
    ir.parcial(PARCIAL)
    assert "set-sink-input-volume" not in log(), "o --ouvir não pode mexer em nada"


def outra_palavra(ir):
    ir.parcial('{"partial": "tocar"}')
    assert "set-sink-input-volume" not in log(), "abaixou sem ouvir 'íris'"


teste("abaixa no 'íris' e devolve no fim do comando", comando_inteiro, falou=["Música pausada, Senhor."])
teste("'íris' sozinha: continua abaixado até o comando", iris_sozinha, falou=["Pode falar, Senhor."])
teste("'íris' que não virou frase: devolve depois de 10 s", alarme_falso)
teste("--ouvir não abaixa nada", no_diagnostico)
teste("sem 'íris' não abaixa", outra_palavra)
teste("confirmação: só devolve depois da resposta", lambda ir: (
    ir.parcial(PARCIAL), ir.ouviu([("iris", .95), ("desligar", 1), ("o", 1), ("computador", 1)]),
    ir.som_de_volta(fim_da_conversa=True), _sem(DEVOLVE),
    setattr(ir, "t", 3), ir.ouviu([("nao", 1)]), ir.som_de_volta(fim_da_conversa=True), _com(DEVOLVE)))


# ============================ FILMES E TELAS ============================
for f in ("abrir filmes", "abrir séries", "abrir cinema"):
    cenario(f, [(1, "íris " + f, .95)], ["Abrindo o Gocine, Senhor."], log_tem=["xdg-open https://web.gocine.app/"])
for f, fala, opcao in (("espelhar tela", "Espelhando as telas, Senhor.", "espelhar"),
                       ("estender as telas", "Estendendo as telas, Senhor.", "estender"),
                       ("só notebook", "Deixando só a tela do notebook, Senhor.", "notebook"),
                       ("só o monitor", "Deixando só o monitor, Senhor.", "monitor")):
    cenario(f"{f} (dry-run)", [(1, "íris " + f, .95)], [fala], saida=["DRY_RUN=1: rodaria"], dry=True,
            log_tem=[f"escolher-telas {opcao} DRY_RUN=1"])
cenario("só monitor (normal: chama o script sem DRY_RUN)", [(1, "íris só monitor", .95)],
        ["Deixando só o monitor, Senhor."], log_tem=["escolher-telas monitor DRY_RUN=0"])

# ============================== CONVERSA ==============================
cenario("sem 'Iris' no começo: ignora", [(1, "tocar treino", .95)], nao_falou=["Senhor"], log_nao_tem=["OpenUri"])
cenario("confiança baixa: ignora", [(1, "íris pausar", .5)], nao_falou=["Senhor"], log_nao_tem=["Pause"])
cenario("frase fora da lista", [(1, "íris abrir youtube", .95)], ["Não entendi, Senhor."], log_nao_tem=["xdg-open"])
cenario("'Iris' sozinha e depois o comando", [(1, "íris", .95), (3, "pausar", 1)],
        ["Pode falar, Senhor.", "Música pausada, Senhor."])
cenario("'Iris' sozinha e silêncio", [(1, "íris", .95), (7, None, 0)], ["Pode falar, Senhor.", "Não ouvi o comando, Senhor."])

# =============================== DESLIGAR ===============================
cenario("desligar -> não", [(1, "íris desligar o computador", .95), (3, "não", 1)],
        ["Confirma, Senhor?", "Cancelado, Senhor. O computador continua ligado."], log_nao_tem=["desligar-hacker", "systemctl"])
cenario("desligar -> silêncio 10 s", [(1, "íris desligar o computador", .95), (12, None, 0)],
        ["Sem resposta, Senhor. O computador continua ligado."], log_nao_tem=["desligar-hacker", "systemctl"])
cenario("desligar -> outra frase cancela", [(1, "íris desligar o computador", .95), (3, "pausar", 1)],
        ["Cancelado, Senhor."], log_nao_tem=["desligar-hacker", "Pause"])
cenario("desligar -> sim (dry-run): barra com DRY_RUN=1", [(1, "íris desligar o computador", .95), (3, "sim", 1)],
        ["Simulação concluída, Senhor."], dry=True, log_tem=["desligar-hacker --barra DRY_RUN=1"], log_nao_tem=["systemctl"])
cenario("desligar -> 'pode' também confirma", [(1, "íris desligar o computador", .95), (3, "pode", 1)],
        ["Simulação concluída, Senhor."], dry=True, log_tem=["desligar-hacker --barra DRY_RUN=1"])
cenario("desligar -> sim -> Cancelar na barra", [(1, "íris desligar o computador", .95), (3, "sim", 1)],
        ["Cancelado, Senhor. O computador continua ligado."], ambiente={"FAKE_BARRA": "77"},
        saida=["barra cancelada"], log_nao_tem=["systemctl"])
cenario("desligar -> sim (normal): abre a barra de verdade (falsa)", [(1, "íris desligar o computador", .95), (3, "sim", 1)],
        ["Desligando o computador, Senhor."], log_tem=["desligar-hacker --barra DRY_RUN=0"])


# =============================== GRAMÁTICA ===============================
class ModeloFalso:  # conhece todas as palavras
    def vosk_model_find_word(self, palavra):
        return 0


g = frases.montar_gramatica(ModeloFalso(), PL)
faltando = [c for c in frases.COMANDOS if c not in g or f"íris {c}" not in g]
conferir("gramática tem todas as frases (com e sem 'íris')", [f"faltou: {faltando}"] if faltando else [])
acoes = I.Iris(PL).acoes()
sem_acao = sorted({a for a, _ in frases.COMANDOS.values()} - set(acoes))
conferir("toda frase leva a uma ação que existe", [f"sem ação: {sem_acao}"] if sem_acao else [])

modelo_dir = os.path.join(os.path.dirname(AQUI), "modelo")
try:
    from vosk import Model, SetLogLevel
    SetLogLevel(-1)
    modelo = Model(modelo_dir) if os.path.isdir(modelo_dir) else None
except ImportError:
    modelo = None
if modelo:
    desconhecidas = [c for c in list(frases.COMANDOS) + frases.SIM + frases.NAO
                     if any(modelo.vosk_model_find_word(p) == -1 for p in c.split())]
    conferir("o modelo Vosk conhece todas as palavras das frases",
             [f"o modelo não conhece: {desconhecidas}"] if desconhecidas else [])
else:
    print("⏭  sem a pasta modelo/ ou sem o vosk: pulei o teste das palavras do modelo")

# ============================== VOZ DE VERDADE ==============================
antes = len(os.listdir(os.path.join(FAKES, "falas"))) if os.path.isdir(os.path.join(FAKES, "falas")) else 0
with contextlib.redirect_stdout(io.StringIO()):
    voz.falar("Teste de voz, Senhor.")
depois = len(os.listdir(os.path.join(FAKES, "falas"))) if os.path.isdir(os.path.join(FAKES, "falas")) else 0
conferir(f"a voz gerou áudio ({'Kokoro' if voz.voz_kokoro() else 'espeak-ng'})",
         [] if depois > antes else ["nenhuma fala foi gerada (a Kokoro ou o espeak-ng estão instalados?)"])

falhas = [n for n, e in resultados if e]
print(f"\nRESULTADO: {len(resultados) - len(falhas)} de {len(resultados)} passaram"
      + (f" | FALHARAM: {falhas}" if falhas else ""))
sys.exit(1 if falhas else 0)
