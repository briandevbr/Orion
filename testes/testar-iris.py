"""
Testes da Iris com programas FALSOS (ver rodar-testes.sh). Nada é desligado, aberto ou mudado de verdade.

Cada cenário cria uma Iris, "fala" frases pra ela (como se viessem do Vosk) e confere
o que ela respondeu (as falas), o que mostrou no terminal e o que os programas falsos anotaram.
"""

import contextlib
import io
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
