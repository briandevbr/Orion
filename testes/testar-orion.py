"""
Testes do Orion com programas FALSOS (ver rodar-testes.sh). Nada é desligado, aberto ou mudado de verdade.

Cada cenário cria um Orion, "fala" frases pra ele (como se viessem do Vosk) e confere
o que ele respondeu (as falas), o que mostrou no terminal e o que os programas falsos anotaram.
"""

import contextlib
import io
import json
import os
import sys
import time
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

import frases  # noqa: E402
import orion as I  # noqa: E402
import voz  # noqa: E402

FAKES = os.environ["ORION_FAKES"]
# Segurança: com /usr/bin no PATH, um teste podia achar e rodar um programa de verdade (ex.: o Minecraft).
if any(d.rstrip("/") in ("/bin", "/usr/bin", "/usr/local/bin", "/usr/games", "/sbin", "/usr/sbin")
       for d in os.environ["PATH"].split(":")):
    sys.exit("✗ Rode pelo testes/rodar-testes.sh: o PATH dos testes não pode ter os programas de verdade.")
DOTFILES_TESTE = os.environ["ORION_DOTFILES"]
PL = {"treino": {"nome": "treino", "uri": "spotify:playlist:" + "A" * 22}}
FALAS = []
AGORA = [0.0]  # relógio falso do Orion (o despertador usa a hora de verdade)


def hora(texto):
    """'21/12 22:00' -> põe o relógio falso nessa hora."""
    AGORA[0] = datetime.strptime(f"2026/{texto}", "%Y/%d/%m %H:%M").timestamp()
resultados = []


def dizer_falso(texto):
    """No lugar do SOM da voz: só guarda o texto (o teste da voz de verdade fica no fim).
    O resto do voz.py roda de verdade: o "repete" e o resumo dos comandos emendados."""
    FALAS.append(texto)


def dizer_ingles_falso(texto, devagar=False):
    FALAS.append(f"[en{' devagar' if devagar else ''}] {texto}")


DIZER_DE_VERDADE = voz._dizer
voz._dizer, voz._dizer_ingles = dizer_falso, dizer_ingles_falso
I.pc.SPEEDTEST_NA_VENV = os.path.join(FAKES, "nao-existe")  # nunca o speedtest-cli de verdade da sua .venv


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
            dry=False, spotify="Playing", ambiente=None, antes=None, depois=None, sem=()):
    """falas = [(segundo, "orion pausar", confiança)]; frase None = só o tempo passa.
    sem = programas falsos que somem durante o cenário (o de verdade não está no PATH dos testes)."""
    time.sleep(0.05)  # deixa terminar o que ficou em segundo plano no cenário anterior
    arquivo("log", "")
    arquivo("spotify", spotify)
    arquivo("volume", "50")
    arquivo("mudo", "no")
    arquivo("sink-inputs.json", "[]")
    if os.path.exists(os.environ["ORION_ESTADO"]):
        os.remove(os.environ["ORION_ESTADO"])
    hora("21/12 22:00")
    FALAS.clear()
    velho = {k: os.environ.get(k) for k in (ambiente or {})}
    os.environ.update(ambiente or {})
    tela = io.StringIO()
    for p in sem:
        os.rename(os.path.join(FAKES, "bin", p), os.path.join(FAKES, p))
    try:
        with contextlib.redirect_stdout(tela):
            if antes:
                antes()
            ir = I.Orion(PL, dry_run=dry, agora=lambda: AGORA[0])
            for t, frase, conf in falas:
                ir.t = t
                ir.passou_tempo()
                if frase:
                    ir.ouviu([(frases.normalizar(w), conf) for w in frase.split()])
            if depois:
                depois(ir)
    finally:
        for p in sem:
            os.rename(os.path.join(FAKES, p), os.path.join(FAKES, "bin", p))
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
cenario("tocar playlist", [(1, "orion tocar treino", .95)], ["Tocando a playlist treino, Senhor."], log_tem=["OpenUri"])
cenario("tocar com o Spotify fechado: abre e toca", [(1, "orion tocar treino", .95)],
        ["Abrindo o Spotify, Senhor.", "Tocando a playlist treino, Senhor."], spotify="fechado",
        log_tem=["flatpak run com.spotify.Client", "OpenUri"])
cenario("pausar", [(1, "orion pausar", .95)], ["Música pausada, Senhor."], log_tem=["Player.Pause"])
cenario("pausar com o Spotify fechado", [(1, "orion pausar", .95)], ["O Spotify está fechado, Senhor."], spotify="fechado")
cenario("continuar", [(1, "orion continuar", .95)], ["Continuando a música, Senhor."], spotify="Paused",
        log_tem=["Player.Play"])

for f in ("que música é essa", "o que está tocando", "nome da música"):
    cenario(f, [(1, "orion " + f, .95)], ["Está tocando Tempo Perdido, de Legião Urbana, Senhor."], log_tem=["Metadata"])
cenario("que música é essa (pausada)", [(1, "orion qual é a música", .95)],
        ["A música pausada é Tempo Perdido, de Legião Urbana, Senhor."], spotify="Paused")
cenario("que música é essa (Spotify fechado)", [(1, "orion que música é essa", .95)],
        ["O Spotify está fechado, Senhor."], spotify="fechado")

cenario("próxima", [(1, "orion próxima", .95)], ["Próxima música, Senhor."], log_tem=["Player.Next"])
cenario("pular música", [(1, "orion pular música", .95)], ["Próxima música, Senhor."], log_tem=["Player.Next"])
cenario("voltar", [(1, "orion voltar", .95)], ["Voltando a música, Senhor."], log_tem=["Player.Previous"])
cenario("próxima com o Spotify fechado", [(1, "orion próxima", .95)], ["O Spotify está fechado, Senhor."],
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


cenario_estado("volume trinta", [(1, "orion volume trinta", .95)], ["Volume em 30 por cento, Senhor."], ("volume", "30"))
cenario_estado("volume em oitenta por cento", [(1, "orion volume oitenta por cento", .95)],
               ["Volume em 80 por cento, Senhor."], ("volume", "80"))
cenario_estado("volume máximo", [(1, "orion volume no máximo", .95)], ["Volume no máximo, Senhor."], ("volume", "100"))
cenario_estado("aumentar o volume (+10)", [(1, "orion aumentar o volume", .95)], ["Volume em 60 por cento, Senhor."],
               ("volume", "60"))
cenario_estado("mais baixo (-10)", [(1, "orion mais baixo", .95)], ["Volume em 40 por cento, Senhor."], ("volume", "40"))
cenario_estado("aumentar não passa de 100", [(1, "orion mais alto", .95)], ["Volume em 100 por cento, Senhor."],
               ("volume", "100"), antes=lambda: arquivo("volume", "95"))
cenario("qual é o volume", [(1, "orion qual é o volume", .95)], ["O volume está em 50 por cento, Senhor."])
cenario_estado("mudo: fala antes e silencia", [(1, "orion mudo", .95)], ["Silenciando, Senhor."], ("mudo", "yes"))
cenario_estado("voltar o som", [(1, "orion voltar o som", .95)], ["Som de volta, Senhor."], ("mudo", "no"),
               antes=lambda: arquivo("mudo", "yes"))
cenario_estado("volume tira do mudo", [(1, "orion volume vinte", .95)], ["Volume em 20 por cento, Senhor."],
               ("mudo", "no"), antes=lambda: arquivo("mudo", "yes"))
cenario("sem pactl: avisa", [(1, "orion volume trinta", .95)], ["Senhor, não consegui mudar o volume."],
        sem=["pactl"])

# ==================== ABAIXAR A MÚSICA QUANDO CHAMA "ORION" ====================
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
PARCIAL = '{"partial": "orion"}'


def teste(nome, funcao, **kw):
    """Cenário livre: a função recebe o Orion e levanta AssertionError se algo deu errado."""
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
    assert ABAIXA in log(), "não abaixou o Spotify no 'orion' parcial"
    assert "set-sink-input-volume 43" not in log(), "abaixou a voz do próprio Orion"
    assert "set-sink-input-volume 44" not in log(), "mexeu num som pausado"
    ir.ouviu([("orion", .95), ("pausar", 1)])
    ir.som_de_volta(fim_da_conversa=True)
    assert DEVOLVE in log(), "não devolveu o volume no fim"


def orion_sozinho(ir):
    ir.t = 1
    ir.parcial(PARCIAL)
    ir.ouviu([("orion", .95)])
    ir.som_de_volta(fim_da_conversa=True)
    assert DEVOLVE not in log(), "devolveu o volume antes do comando"
    ir.t = 2
    ir.passou_tempo()  # silêncio depois do "Orion": ele fala "Pode falar"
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


def som_trocado(ir):
    """O Spotify trocou de som (faixa ou vídeo novo) enquanto estava abaixado: o PipeWire fez o som novo nascer
    baixo, e ele também volta. Um som baixo de OUTRO programa não é mexido."""
    ir.t = 1
    ir.parcial(PARCIAL)
    arquivo("sink-inputs.json", json.dumps([
        {"index": 50, "corked": False, "mute": False, "properties": {"application.process.binary": "spotify"},
         "volume": {"front-left": {"value": 19700}, "front-right": {"value": 18000}}},
        {"index": 51, "corked": False, "mute": False, "properties": {"application.process.binary": "chrome"},
         "volume": {"mono": {"value": 19660}}}]))
    ir.ouviu([("orion", .95), ("pausar", 1)])
    ir.som_de_volta(fim_da_conversa=True)
    _com(DEVOLVE)
    _com("set-sink-input-volume 50 65536 60000")
    _sem("set-sink-input-volume 51")


def desliga_com_sinal(ir):
    """pkill (SIGTERM) e fechar o terminal (SIGHUP) desligam pelo caminho normal, que devolve o volume."""
    import signal
    velhos = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGHUP)}
    try:
        I.desligar_com_calma()
        for s in velhos:
            try:
                signal.getsignal(s)(s, None)
            except SystemExit:
                continue
            raise AssertionError(f"o {s.name} não desligou pelo caminho normal")
    finally:
        for s, h in velhos.items():
            signal.signal(s, h)


def no_diagnostico(ir):
    ir.so_ouvir = True
    ir.parcial(PARCIAL)
    assert "set-sink-input-volume" not in log(), "o --ouvir não pode mexer em nada"


def outra_palavra(ir):
    ir.parcial('{"partial": "tocar"}')
    assert "set-sink-input-volume" not in log(), "abaixou sem ouvir 'orion'"


teste("abaixa no 'orion' e devolve no fim do comando", comando_inteiro, falou=["Música pausada, Senhor."])
teste("'orion' sozinho: continua abaixado até o comando", orion_sozinho, falou=["Pode falar, Senhor."])
teste("som trocado enquanto abaixado (vídeo novo): o som novo também volta", som_trocado)
teste("pkill e fechar o terminal: desliga pelo caminho que devolve o volume", desliga_com_sinal,
      saida=["desligado (sinal SIGTERM)", "desligado (sinal SIGHUP)"])
teste("'orion' que não virou frase: devolve depois de 10 s", alarme_falso)
teste("--ouvir não abaixa nada", no_diagnostico)
teste("sem 'orion' não abaixa", outra_palavra)
teste("confirmação: só devolve depois da resposta", lambda ir: (
    ir.parcial(PARCIAL), ir.ouviu([("orion", .95), ("desligar", 1), ("o", 1), ("computador", 1)]),
    ir.som_de_volta(fim_da_conversa=True), _sem(DEVOLVE),
    setattr(ir, "t", 3), ir.ouviu([("nao", 1)]), ir.som_de_volta(fim_da_conversa=True), _com(DEVOLVE)))


# ============================== DESPERTADOR ==============================
def estado_orion():
    try:
        with open(os.environ["ORION_ESTADO"], encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        return {}


def marcado_para(texto):
    quando = estado_orion().get("despertador")
    achou = datetime.fromtimestamp(quando).strftime("%d/%m %H:%M") if quando else None
    assert achou == texto, f"despertador: esperava {texto}, ficou {achou}"


def _sem_despertador(ir):
    assert ir.relogio.quando("despertador") is None and estado_orion().get("despertador") is None, "não cancelou"


def _nao_falou(trecho):
    assert not any(trecho in f for f in FALAS), f"não devia falar {trecho!r} agora"


def horas_por_extenso():
    h = I.relogio.hora_falada
    for (hh, mm), esperado in {(6, 0): "seis horas", (1, 0): "uma hora", (2, 30): "duas e meia",
                                (0, 15): "meia-noite e quinze", (12, 0): "meio-dia", (13, 5): "treze e cinco",
                                (21, 42): "vinte e uma e quarenta e dois", (0, 0): "meia-noite"}.items():
        assert h(hh, mm) == esperado, f"{hh}:{mm} -> {h(hh, mm)!r}, esperava {esperado!r}"
    assert I.relogio.as_horas(1, 0) == "à uma hora" and I.relogio.as_horas(12, 0) == "ao meio-dia"


teste("horas por extenso", lambda ir: horas_por_extenso())
teste("me acorda às seis (22h): amanhã de manhã", lambda ir: (
    ir.ouviu([(w, .95) for w in "orion me acorda as seis".split()]), marcado_para("22/12 06:00")),
    falou=["Despertador marcado para amanhã, às seis horas, Senhor."])
teste("me acorda às seis (10h): hoje às 18h", lambda ir: (
    hora("21/12 10:00"), ir.ouviu([(w, .95) for w in "orion me acorda as seis".split()]), marcado_para("21/12 18:00")),
    falou=["Despertador marcado para hoje, às dezoito horas, Senhor."])
teste("às seis da manhã (10h): amanhã", lambda ir: (
    hora("21/12 10:00"), ir.ouviu([(w, .95) for w in "orion me acorda as seis da manha".split()]),
    marcado_para("22/12 06:00")), falou=["amanhã, às seis horas"])
teste("despertador às sete e meia da noite", lambda ir: (
    hora("21/12 10:00"), ir.ouviu([(w, .95) for w in "orion despertador as sete e meia da noite".split()]),
    marcado_para("21/12 19:30")), falou=["hoje, às dezenove e meia"])


def toca_na_hora(ir):
    ir.ouviu([(w, .95) for w in "orion me acorda as seis".split()])
    hora("22/12 05:59")
    ir.relogio_bate()
    assert not any("acordar" in f for f in FALAS), "tocou antes da hora"
    hora("22/12 06:00")
    ir.relogio_bate()
    assert estado_orion().get("despertador") is None, "o despertador não saiu do arquivo depois de tocar"


teste("o despertador toca na hora, com a playlist", toca_na_hora,
      falou=["Bom dia, Senhor. São seis horas. Hora de acordar.", "Tocando a playlist treino, Senhor."],
      log_tem=["OpenUri"])
teste("despertador sobe o volume se estiver no mudo", lambda ir: (
    arquivo("mudo", "yes"), arquivo("volume", "10"), ir.marcar_despertador(6, 0, None), hora("22/12 06:00"),
    ir.relogio_bate(), conferir_estado("mudo", "no"), conferir_estado("volume", "40")), falou=["Hora de acordar."])


def soneca(ir):
    ir.marcar_despertador(6, 0, None)
    hora("22/12 06:00")
    ir.relogio_bate()
    ir.ouviu([(w, .95) for w in "orion mais cinco minutos".split()])
    assert "Player.Pause" in log(), "a soneca não pausou a música"
    marcado_para("22/12 06:05")
    FALAS.clear()
    hora("22/12 06:05")
    ir.relogio_bate()
    assert any("Hora de acordar" in f for f in FALAS), "não tocou de novo depois da soneca"


teste("soneca: pausa e toca de novo em 5 min", soneca)
teste("soneca sem despertador tocando", lambda ir: ir.ouviu([("orion", .95), ("soneca", 1)]),
      falou=["Senhor, o despertador não está tocando."])
teste("cancelar despertador", lambda ir: (
    ir.marcar_despertador(6, 0, None), ir.ouviu([(w, .95) for w in "orion cancelar o despertador".split()]),
    _sem_despertador(ir)), falou=["Despertador cancelado, Senhor."])


teste("desligar o despertador tocando: pausa a música", lambda ir: (
    ir.marcar_despertador(6, 0, None), hora("22/12 06:00"), ir.relogio_bate(),
    ir.ouviu([(w, .95) for w in "orion desligar o despertador".split()]), _com("Player.Pause")),
    falou=["Despertador desligado, Senhor."])
teste("cancelar sem despertador", lambda ir: ir.ouviu([(w, .95) for w in "orion cancelar despertador".split()]),
      falou=["Senhor, não tem despertador marcado."])
teste("quando é o despertador", lambda ir: (
    ir.marcar_despertador(7, 15, "manha"), ir.ouviu([(w, .95) for w in "orion quando e o despertador".split()])),
    falou=["O despertador está marcado para amanhã, às sete e quinze, Senhor."])
teste("não toca no meio de uma conversa", lambda ir: (
    ir.marcar_despertador(6, 0, None), ir.ouviu([("orion", .95)]), hora("22/12 06:00"), ir.relogio_bate(),
    _nao_falou("Hora de acordar")))


def reinicio(ir, minutos_atras, deve_tocar):
    hora("22/12 06:00")
    arquivo("estado.json", json.dumps({"despertador": AGORA[0] - minutos_atras * 60}))
    ir.carregar_estado()
    ir.relogio_bate()
    tocou = any("Hora de acordar" in f for f in FALAS)
    assert tocou == deve_tocar, f"{'não tocou' if deve_tocar else 'tocou'} depois de reiniciar o Orion"


teste("reiniciou o Orion 10 min depois da hora: toca", lambda ir: reinicio(ir, 10, True))
teste("reiniciou 2 h depois: descarta", lambda ir: reinicio(ir, 120, False))

# ================================ ESTUDO ================================
ESTUDO = ["escolher-telas estender", "xdg-open https://www.notion.so/", "xdg-open https://www.freecodecamp.org/learn",
          "OpenUri string:spotify:playlist:64GNvwaAr0YcwYna3jHRgw"]
for f in ("modo estudo", "hora de estudar", "vamos estudar", "liga o modo estudo", "quero estudar"):
    cenario(f"{f}: estende, Notion, freeCodeCamp e o lo-fi (sem VS Code)", [(1, "orion " + f, .95)],
            ["Modo estudo, Senhor.", "Tocando a playlist lo-fi de estudo, Senhor.", "Bons estudos, Senhor."],
            nao_falou=["Estendendo a tela"], log_tem=ESTUDO,
            log_nao_tem=["code ", "escolher-telas notebook"])  # "code " = o VS Code falso (o freecodecamp tem "code")
cenario("modo estudo ignora a playlist 'estudo' do playlists.json", [(1, "orion modo estudo", .95)],
        ["Tocando a playlist lo-fi de estudo, Senhor."], nao_falou=["Tocando a playlist estudo"],
        log_tem=["OpenUri string:spotify:playlist:64GNvwaAr0YcwYna3jHRgw"], log_nao_tem=["EEEEEEEEEE"],
        antes=lambda: PL.update(estudo={"nome": "estudo", "uri": "spotify:playlist:" + "E" * 22}),
        depois=lambda ir: PL.pop("estudo"))
cenario("modo estudo (dry-run): a tela só é simulada", [(1, "orion modo estudo", .95)], ["Bons estudos, Senhor."],
        dry=True, log_tem=["escolher-telas estender DRY_RUN=1"])



def pomodoro_completo(ir):
    ir.ouviu([("orion", .95), ("pomodoro", 1)])
    assert FALAS[-1] == "Pomodoro iniciado, Senhor. Vinte e cinco minutos de foco. Bom trabalho.", FALAS[-1]
    hora("21/12 22:12")
    ir.ouviu([(w, .95) for w in "orion quanto falta".split()])
    assert FALAS[-1] == "Faltam treze minutos de foco, Senhor.", FALAS[-1]
    hora("21/12 22:25")
    ir.relogio_bate()
    assert FALAS[-1].startswith("Fim do foco, Senhor. Cinco minutos de pausa."), FALAS[-1]
    hora("21/12 22:30")
    ir.relogio_bate()
    assert FALAS[-1] == "A pausa acabou, Senhor. Mais vinte e cinco minutos de foco.", FALAS[-1]
    for fim_foco, fim_pausa in (("22:55", "23:00"), ("23:25", "23:30")):
        hora(f"21/12 {fim_foco}")
        ir.relogio_bate()
        hora(f"21/12 {fim_pausa}")
        ir.relogio_bate()
    hora("21/12 23:55")
    ir.relogio_bate()
    assert "Você completou quatro focos. Quinze minutos de pausa." in FALAS[-1], FALAS[-1]
    ir.ouviu([(w, .95) for w in "orion parar o pomodoro".split()])
    assert FALAS[-1] == "Pomodoro encerrado, Senhor. Você completou quatro focos.", FALAS[-1]
    hora("22/12 01:00")
    ir.relogio_bate()
    assert "pausa acabou" not in FALAS[-1], "o pomodoro continuou depois de parar"


teste("pomodoro: 25/5, quanto falta, pausa longa e parar", pomodoro_completo)
teste("pomodoro já rodando", lambda ir: (ir.ouviu([("orion", .95), ("pomodoro", 1)]),
                                         ir.ouviu([("orion", .95), ("pomodoro", 1)])),
      falou=["O pomodoro já está rodando, Senhor. Faltam vinte e cinco minutos de foco, Senhor."])
cenario("parar sem pomodoro", [(1, "orion parar pomodoro", .95)], ["Senhor, não tem pomodoro rodando."])

PROJ = os.path.join(os.environ["HOME"], "Documents", "projetos", "OrganizeMe")


def criar_projeto(package=None):
    import shutil
    shutil.rmtree(PROJ, ignore_errors=True)
    os.makedirs(PROJ)
    with open(os.path.join(PROJ, "index.html"), "w") as f:
        f.write("<h1>OrganizeMe</h1>")
    if package:
        with open(os.path.join(PROJ, "package.json"), "w") as f:
            json.dump(package, f)


for f in ("abrir organize me", "abrir o projeto organize me"):
    cenario(f, [(1, "orion " + f, .95)], ["Abrindo o Organize Me, Senhor."], antes=criar_projeto,
            log_tem=[f"code {PROJ}", f"python3 -m http.server 5500 --bind 127.0.0.1 --directory {PROJ}",
                     "xdg-open http://127.0.0.1:5500/"])
cenario("projeto com npm: roda npm run dev num terminal", [(1, "orion abrir organize me", .95)],
        ["Abrindo o Organize Me, Senhor."], antes=lambda: criar_projeto({"scripts": {"dev": "vite"}}),
        log_tem=["cosmic-term -e bash -c npm run dev; exec bash (em OrganizeMe)"], log_nao_tem=["http.server"])
cenario("projeto sem pasta", [(1, "orion abrir organize me", .95)], ["Senhor, não achei a pasta do Organize Me."],
        antes=lambda: __import__("shutil").rmtree(PROJ, ignore_errors=True), log_nao_tem=["code"])
cenario("abrir o seu código", [(1, "orion abrir o seu código", .95)], ["Abrindo o meu código, Senhor."],
        log_tem=["code " + os.path.dirname(AQUI)])
cenario("parar o servidor sem servidor", [(1, "orion parar o servidor", .95)],
        ["Senhor, não tem servidor que eu tenha aberto rodando."])



def _igual(a, b):
    assert a == b, f"{a!r} != {b!r}"


def repo_organizeme(sujo):
    import subprocess as sp
    criar_projeto()
    git = ["git", "-C", PROJ, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    sp.run(["git", "init", "-q", "-b", "main", PROJ], check=True)
    sp.run(git + ["add", "."], check=True)
    sp.run(git + ["commit", "-qm", "x"], check=True)
    if sujo:
        with open(os.path.join(PROJ, "index.html"), "a") as f:
            f.write("mudou")
        with open(os.path.join(PROJ, "novo.js"), "w") as f:
            f.write("1")


def sem_mudar_o_git(ir):
    antes = sorted(os.listdir(os.path.join(PROJ, ".git")))
    ir.ouviu([(w, .95) for w in "orion status dos projetos".split()])
    assert sorted(os.listdir(os.path.join(PROJ, ".git"))) == antes, "o status mexeu na pasta .git"


cenario("status do organize me (2 mudados)", [(1, "orion status do organize me", .95)],
        ["Organize Me: dois arquivos mudados. É só isso, Senhor."], antes=lambda: repo_organizeme(True))
cenario("status do organize me (limpo)", [(1, "orion status do organize me", .95)], ["Tudo limpo, Senhor."],
        antes=lambda: repo_organizeme(False))
cenario("status dos projetos (todos)", [(1, "orion status dos projetos", .95)], ["Organize Me: dois arquivos mudados."],
        antes=lambda: repo_organizeme(True), saida=["📦 Orion"])
teste("o status só lê (não mexe no .git)", sem_mudar_o_git)
teste("frase do status com branch e commits", lambda ir: _igual(
    I.estudo.frase_status("Orion", {"branch": "jarvis", "mudados": 1, "enviar": 3, "baixar": 0}),
    "Orion, na branch jarvis: um arquivo mudado e três commits para enviar."))

TEXTO_EN = "Hello, Senhor. This is a test."
for f in ("lê em inglês", "ler em inglês", "leia em inglês"):
    cenario(f, [(1, "orion " + f, .95)], ["[en] Hello, Senhor. This is a test."],
            antes=lambda: arquivo("copiado", TEXTO_EN))
cenario("lê em inglês devagar", [(1, "orion lê em inglês devagar", .95)], ["[en devagar] Hello"],
        antes=lambda: arquivo("copiado", TEXTO_EN))
cenario("lê o texto (português)", [(1, "orion lê o texto", .95)], ["Olá, mundo."],
        antes=lambda: arquivo("copiado", "Olá,\n mundo."))
cenario("nada copiado", [(1, "orion lê em inglês", .95)], ["Senhor, não tem texto copiado."],
        antes=lambda: arquivo("copiado", "  \n"))
cenario("texto grande: lê só o começo", [(1, "orion lê em inglês", .95)], ["O texto é grande, Senhor."],
        antes=lambda: arquivo("copiado", "word " * 1000))
cenario("sem o wl-paste: avisa e mostra o comando", [(1, "orion lê em inglês", .95)],
        ["Senhor, falta o programa que lê o texto copiado."], saida=["sudo apt install wl-clipboard"],
        sem=["wl-paste"])


def pedacos_ok():
    texto = ("This is sentence number one. " * 30) + ("x" * 500)
    partes = voz.pedacos(texto)
    assert all(len(p) <= 220 for p in partes), [len(p) for p in partes]
    assert " ".join(partes).replace(" ", "") == texto.replace(" ", ""), "perdeu texto ao cortar"


teste("textos longos são lidos em pedaços de frases", lambda ir: pedacos_ok())



def palavra_do_dia(ir):
    ir.ouviu([(w, .95) for w in "orion palavra do dia".split()])
    primeira = list(FALAS)
    assert primeira[0] == "Palavra do dia, Senhor." and primeira[1].startswith("[en] "), primeira
    assert primeira[2].startswith("Significa: "), primeira
    FALAS.clear()
    ir.ouviu([(w, .95) for w in "orion qual e a palavra do dia".split()])
    assert FALAS == primeira, "a palavra do dia mudou no mesmo dia"
    FALAS.clear()
    ir.ouviu([(w, .95) for w in "orion outra palavra".split()])
    assert FALAS[0] == "Outra palavra, Senhor." and FALAS[1] != primeira[1], FALAS
    outra = FALAS[1]
    FALAS.clear()
    ir.ouviu([(w, .95) for w in "orion repete a palavra".split()])
    assert FALAS[0] == outra.replace("[en]", "[en devagar]"), FALAS
    hora("22/12 22:00")
    FALAS.clear()
    ir.ouviu([(w, .95) for w in "orion palavra do dia".split()])
    assert FALAS[1] != primeira[1], "a palavra não mudou no outro dia"


def lista_valida():
    lista = I.estudo.Palavras().lista()
    assert len(lista) >= 30, f"só {len(lista)} palavras"
    assert all(p.get("exemplo") for p in lista), "palavra sem exemplo"


teste("palavra do dia: mesma no dia, outra, repete devagar, muda amanhã", palavra_do_dia)
teste("palavras.json: lista válida", lambda ir: lista_valida())

# ================================== PC ==================================
RAIZ = os.environ["ORION_RAIZ"]


def raiz_falsa(arquivos):
    import shutil
    shutil.rmtree(RAIZ, ignore_errors=True)
    for caminho, conteudo in arquivos.items():
        os.makedirs(os.path.dirname(os.path.join(RAIZ, caminho)), exist_ok=True)
        with open(os.path.join(RAIZ, caminho), "w") as f:
            f.write(conteudo)


PC_NORMAL = {
    "proc/meminfo": "MemTotal:       12000000 kB\nMemFree:  1000 kB\nMemAvailable:    6500000 kB\n",
    "proc/uptime": "12000.5 30000.1\n",
    "proc/stat": "cpu  100 0 100 800 0 0 0 0 0 0\ncpu0 1 2 3\n",
    "sys/class/hwmon/hwmon0/name": "acpitz\n", "sys/class/hwmon/hwmon0/temp1_input": "30000\n",
    "sys/class/hwmon/hwmon3/name": "coretemp\n", "sys/class/hwmon/hwmon3/temp1_input": "48000\n",
}


USO_CPU_DE_VERDADE = I.pc.uso_cpu


def _assert(condicao, mensagem):
    assert condicao, mensagem


def com_cpu(porcento):
    return lambda: (raiz_falsa(PC_NORMAL), setattr(I.pc, "uso_cpu", lambda: porcento))


def sem_cpu_falsa(ir):
    I.pc.uso_cpu = USO_CPU_DE_VERDADE


for f in ("como tá o pê cê", "como está o computador", "temperatura do pê cê"):
    cenario(f, [(1, "orion " + f, .95)],
            ["Tudo tranquilo, Senhor. Processador em 12 por cento, a 48 graus. Memória: 5,2 de 11 gigas em uso.",
             "gigas livres no disco.", "Ligado há três horas e vinte minutos."], antes=com_cpu(12), depois=sem_cpu_falsa)
cenario("PC puxado: veredito de atenção primeiro", [(1, "orion como tá o pê cê", .95)],
        ["Atenção, Senhor: o processador está puxado e a temperatura está alta."],
        antes=lambda: (com_cpu(97)(), arquivo("raiz/sys/class/hwmon/hwmon3/temp1_input", "91000")),
        depois=sem_cpu_falsa)


def cpu_em_dois_instantes():
    """O uso_cpu lê o /proc/stat, espera e lê de novo: 300 de 400 'ticks' ocupados = 75%."""
    raiz_falsa(PC_NORMAL)

    class TempoFalso:
        @staticmethod
        def sleep(_):
            arquivo("raiz/proc/stat", "cpu  250 0 250 900 0 0 0 0 0 0\n")
    tempo = I.pc.time
    I.pc.time = TempoFalso
    try:
        _igual(I.pc.uso_cpu(), 75)
    finally:
        I.pc.time = tempo


teste("uso do processador pelo /proc/stat", lambda ir: cpu_em_dois_instantes())
teste("sem sensores: fala só o que conseguiu ler", lambda ir: (
    raiz_falsa({"proc/meminfo": PC_NORMAL["proc/meminfo"]}), I.pc.como_esta(),
    _assert(FALAS[-1].startswith("Tudo tranquilo, Senhor. Memória: 5,2 de 11 gigas"), FALAS[-1])))
teste("bateria acabando e sensor thermal_zone", lambda ir: (
    raiz_falsa({"sys/class/power_supply/BAT0/capacity": "15", "sys/class/power_supply/BAT0/status": "Discharging",
                "sys/class/thermal/thermal_zone0/type": "x86_pkg_temp", "sys/class/thermal/thermal_zone0/temp": "52000"}),
    I.pc.como_esta(), _assert("a bateria está acabando" in FALAS[-1]
                              and "Processador a 52 graus." in FALAS[-1] and "Bateria em 15 por cento." in FALAS[-1],
                              FALAS[-1])))
teste("ligado há (dias, horas e minutos)", lambda ir: (
    raiz_falsa({"proc/uptime": "90060 1"}), _igual(I.pc.ligado_ha(), "um dia, uma hora e um minuto")))


IMAGENS = os.path.join(os.environ["HOME"], "Imagens")
for f in ("print", "tira um print", "captura de tela"):
    cenario(f, [(1, "orion " + f, .95)], ["Print salvo em Imagens, Senhor."], antes=lambda: os.makedirs(IMAGENS, exist_ok=True),
            log_tem=[f"cosmic-screenshot --interactive=false --modal=false --notify=true --save-dir={IMAGENS}"])
cenario("print que falhou", [(1, "orion print", .95)], ["Senhor, o print falhou."], ambiente={"FAKE_PRINT": "1"})

# ============================ FILMES E TELAS ============================
for f in ("abrir filmes", "abrir séries", "abrir cinema"):
    cenario(f, [(1, "orion " + f, .95)], ["Abrindo o Gocine, Senhor."], log_tem=["xdg-open https://web.gocine.app/"])
for f, fala, opcao in (("espelhar tela", "Espelhando as telas, Senhor.", "espelhar"),
                       ("estender as telas", "Estendendo as telas, Senhor.", "estender"),
                       ("só notebook", "Deixando só a tela do notebook, Senhor.", "notebook"),
                       ("só o monitor", "Deixando só o monitor, Senhor.", "monitor")):
    cenario(f"{f} (dry-run)", [(1, "orion " + f, .95)], [fala], saida=["DRY_RUN=1: rodaria"], dry=True,
            log_tem=[f"escolher-telas {opcao} DRY_RUN=1"])
cenario("só monitor (normal: chama o script sem DRY_RUN)", [(1, "orion só monitor", .95)],
        ["Deixando só o monitor, Senhor."], log_tem=["escolher-telas monitor DRY_RUN=0"])

# ============================== CONVERSA ==============================
cenario("sem 'Orion' no começo: ignora", [(1, "tocar treino", .95)], nao_falou=["Senhor"], log_nao_tem=["OpenUri"])
cenario("o nome antigo não ativa mais ('íris pausar')", [(1, "íris pausar", .95)], nao_falou=["Senhor"],
        log_nao_tem=["Pause"])
cenario("confiança baixa: ignora", [(1, "orion pausar", .5)], nao_falou=["Senhor"], log_nao_tem=["Pause"])
cenario("frase fora da lista", [(1, "orion abrir facebook", .95)], ["Não entendi, Senhor."], log_nao_tem=["xdg-open"])
cenario("'Orion' sozinho e depois o comando", [(1, "orion", .95), (3, "pausar", 1)],
        ["Pode falar, Senhor.", "Música pausada, Senhor."])
cenario("'Orion' sozinho e silêncio", [(1, "orion", .95), (2, None, 0), (8, None, 0)],
        ["Pode falar, Senhor.", "Não ouvi o comando, Senhor."])


def continuou_falando(ir):
    """'Orion' [pausinha] 'pausar': o Vosk fecha o 'Orion' sozinho, mas você já está falando o comando."""
    ir.t = 1.0
    ir.ouviu([("orion", .9)])
    ir.t = 1.4
    ir.passou_tempo()
    ir.parcial('{"partial": "pausa"}')  # você continuou falando
    ir.t = 2.0
    ir.passou_tempo()  # passou o tempo do "Pode falar": não fala, porque você está falando
    ir.t = 2.3
    ir.ouviu([("pausar", 1)])


def pausa_longa(ir):
    ir.t = 1.0
    ir.ouviu([("orion", .9)])
    ir.t = 1.5
    ir.passou_tempo()
    assert not FALAS, f"falou cedo demais: {FALAS}"
    ir.t = 1.9
    ir.passou_tempo()


teste("'Orion' e o comando logo depois: não interrompe nem perde o comando", continuou_falando,
      falou=["Música pausada, Senhor."], nao_falou=["Pode falar"], log_tem=["Player.Pause"])
teste("'Orion' e silêncio: pede o comando depois de 0,8 s", pausa_longa, falou=["Pode falar, Senhor."])
teste("'Orion' fraco + comando bem ouvido: executa", lambda ir: ir.ouviu([("orion", .5), ("pausar", .95)]),
      falou=["Música pausada, Senhor."], log_tem=["Player.Pause"])
teste("'Orion' fraco + comando de várias palavras: executa",
      lambda ir: ir.ouviu([("orion", .45), ("que", .9), ("horas", 1), ("sao", .85)]), falou=["Senhor"])
teste("'Orion' fraco + comando duvidoso: ignora", lambda ir: ir.ouviu([("orion", .5), ("pausar", .6)]),
      nao_falou=["Senhor"], log_nao_tem=["Player.Pause"])
teste("'Orion' fraco sozinho: ignora", lambda ir: ir.ouviu([("orion", .5)]), nao_falou=["Senhor"])
teste("'Orion' muito fraco + comando: ignora", lambda ir: ir.ouviu([("orion", .3), ("pausar", 1)]),
      nao_falou=["Senhor"], log_nao_tem=["Player.Pause"])


def fraco_e_pausa(ir, depois, frase, conf=1.0):
    ir.t = 1.0
    ir.ouviu([("orion", .58)])
    ir.t = 1.0 + depois
    ir.passou_tempo()
    ir.ouviu([(p, conf) for p in frase.split()])


teste("'Orion' fraco [pausa] comando claro: executa", lambda ir: fraco_e_pausa(ir, 1.5, "pausar"),
      falou=["Música pausada, Senhor."], log_tem=["Player.Pause"])
teste("'Orion' fraco [pausa] comando duvidoso: ignora", lambda ir: fraco_e_pausa(ir, 1.5, "pausar", .6),
      nao_falou=["Senhor"], log_nao_tem=["Player.Pause"])
teste("'Orion' fraco [pausa longa] comando: ignora", lambda ir: fraco_e_pausa(ir, 4.0, "pausar"),
      nao_falou=["Senhor"], log_nao_tem=["Player.Pause"])
teste("'Orion' fraco: só vale pra fala seguinte",
      lambda ir: (fraco_e_pausa(ir, 1.0, "valeu", .3), setattr(ir, "t", 2.5), ir.ouviu([("pausar", 1)])),
      nao_falou=["Senhor"], log_nao_tem=["Player.Pause"])
teste("'Orion' fraco [pausa] desligar: ainda pede confirmação",
      lambda ir: fraco_e_pausa(ir, 1.5, "desligar o computador"), falou=["Confirma, Senhor?"],
      log_nao_tem=["desligar-hacker", "systemctl"])
teste("'Orion' fraco + frase que não é comando: ignora", lambda ir: ir.ouviu([("orion", .5), ("vamos", 1)]),
      nao_falou=["Senhor"])

# =============================== DESLIGAR ===============================
cenario("desligar -> não", [(1, "orion desligar o computador", .95), (3, "não", 1)],
        ["Confirma, Senhor?", "Cancelado, Senhor. O computador continua ligado."], log_nao_tem=["desligar-hacker", "systemctl"])
cenario("desligar -> silêncio 10 s", [(1, "orion desligar o computador", .95), (12, None, 0)],
        ["Sem resposta, Senhor. O computador continua ligado."], log_nao_tem=["desligar-hacker", "systemctl"])
cenario("desligar -> outra frase cancela", [(1, "orion desligar o computador", .95), (3, "pausar", 1)],
        ["Cancelado, Senhor."], log_nao_tem=["desligar-hacker", "Pause"])
cenario("desligar -> sim (dry-run): barra com DRY_RUN=1", [(1, "orion desligar o computador", .95), (3, "sim", 1)],
        ["Simulação concluída, Senhor."], dry=True, log_tem=["desligar-hacker --barra DRY_RUN=1"], log_nao_tem=["systemctl"])
cenario("desligar -> 'pode' também confirma", [(1, "orion desligar o computador", .95), (3, "pode", 1)],
        ["Simulação concluída, Senhor."], dry=True, log_tem=["desligar-hacker --barra DRY_RUN=1"])
cenario("desligar -> sim -> Cancelar na barra", [(1, "orion desligar o computador", .95), (3, "sim", 1)],
        ["Cancelado, Senhor. O computador continua ligado."], ambiente={"FAKE_BARRA": "77"},
        saida=["barra cancelada"], log_nao_tem=["systemctl"])
cenario("desligar -> sim (normal): abre a barra de verdade (falsa)", [(1, "orion desligar o computador", .95), (3, "sim", 1)],
        ["Desligando o computador, Senhor."], log_tem=["desligar-hacker --barra DRY_RUN=0"])

cenario("desligar o pê cê -> sim (dry-run)", [(1, "orion desligar o pê cê", .95), (3, "sim", 1)],
        ["Simulação concluída, Senhor."], dry=True, log_tem=["desligar-hacker --barra DRY_RUN=1"])

# =============================== REINICIAR ===============================
for f in ("reiniciar", "reiniciar o computador"):
    cenario(f"{f} -> sim (dry-run): barra com systemctl reboot", [(1, "orion " + f, .95), (3, "sim", 1)],
            ["Reiniciar o computador. Confirma, Senhor?", "Simulação, Senhor. Vou mostrar a tela de reiniciar",
             "Simulação concluída, Senhor."], dry=True,
            log_tem=["desligar-hacker --barra systemctl reboot DRY_RUN=1"], log_nao_tem=["FAKE systemctl"])
cenario("reiniciar -> não", [(1, "orion reiniciar", .95), (3, "não", 1)],
        ["Cancelado, Senhor. O computador continua ligado."], log_nao_tem=["desligar-hacker", "systemctl"])
cenario("reiniciar -> sim -> Cancelar na barra", [(1, "orion reiniciar", .95), (3, "sim", 1)],
        ["Cancelado, Senhor. O computador continua ligado."], ambiente={"FAKE_BARRA": "77"}, log_nao_tem=["FAKE systemctl"])
cenario("reiniciar -> sim (normal): barra de verdade (falsa)", [(1, "orion reiniciar", .95), (3, "sim", 1)],
        ["Reiniciando o computador, Senhor."], log_tem=["desligar-hacker --barra systemctl reboot DRY_RUN=0"])
cenario("reiniciar sem o dotfiles (dry-run): só simula", [(1, "orion reiniciar", .95), (3, "sim", 1)],
        ["Simulação, Senhor. Eu reiniciaria agora, sem a barra."], dry=True,
        log_nao_tem=["systemctl"], antes=lambda: setattr(I.sistema, "DOTFILES", "/nao/existe"),
        depois=lambda ir: setattr(I.sistema, "DOTFILES", DOTFILES_TESTE))

# ========================== BLOQUEAR E SUSPENDER ==========================
for f in ("bloquear", "bloquear a tela", "travar a tela"):
    cenario(f, [(1, "orion " + f, .95)], ["Bloqueando a tela, Senhor."], log_tem=["FAKE loginctl lock-session"])
cenario("bloquear (dry-run): não bloqueia", [(1, "orion bloquear", .95)], ["Simulação, Senhor. Eu bloquearia a tela agora."],
        dry=True, log_nao_tem=["loginctl"])
cenario("bloquear que falhou", [(1, "orion bloquear", .95)], ["Senhor, não consegui bloquear a tela."],
        ambiente={"FAKE_LOGINCTL": "1"}, log_tem=["lock-sessions"])
cenario("suspender -> sim: pausa e suspende", [(1, "orion suspender", .95), (3, "sim", 1)],
        ["Suspender o computador. Confirma, Senhor?", "Suspendendo, Senhor. Até já."],
        log_tem=["Player.Pause", "FAKE systemctl suspend"])
cenario("suspender -> não", [(1, "orion suspender o computador", .95), (3, "não", 1)],
        ["Cancelado, Senhor. O computador continua ligado."], log_nao_tem=["systemctl", "Pause"])
cenario("suspender (dry-run)", [(1, "orion suspender", .95), (3, "pode", 1)], ["Simulação, Senhor. Eu suspenderia agora."],
        dry=True, log_nao_tem=["systemctl"])

# ================================ FAXINA ================================
def esperar_faxina(ir):
    if I.pc._faxina:
        I.pc._faxina.join(5)
    ir.relogio_bate()


def liberou(n_bytes):
    valores = iter([10 * 1024 ** 3, 10 * 1024 ** 3 + n_bytes])
    return lambda: setattr(I.pc, "disco_livre_bytes", lambda: next(valores))


DISCO_DE_VERDADE = I.pc.disco_livre_bytes


def disco_de_verdade(ir):
    esperar_faxina(ir)
    I.pc.disco_livre_bytes = DISCO_DE_VERDADE


for f in ("faxina", "fazer uma faxina", "limpar o computador"):
    cenario(f"{f} -> sim: clean no terminal e fala quanto liberou", [(1, "orion " + f, .95), (3, "sim", 1)],
            ["Faxina no sistema", "Confirma, Senhor?", "Abrindo a faxina no terminal, Senhor.",
             "Faxina terminada, Senhor. Liberou 1,2 gigas."], antes=liberou(int(1.2 * 1024 ** 3)),
            depois=disco_de_verdade,
            log_tem=["cosmic-term --no-daemon -e bash -ic clean; echo; read -rp 'Pronto. Aperte Enter para fechar. '"])
cenario("faxina que não liberou nada", [(1, "orion faxina", .95), (3, "sim", 1)],
        ["Faxina terminada, Senhor. O sistema já estava limpo."], antes=liberou(0), depois=disco_de_verdade)
cenario("faxina -> não", [(1, "orion faxina", .95), (3, "não", 1)], ["Cancelado, Senhor. Nada foi apagado."],
        log_nao_tem=["cosmic-term"])
cenario("faxina (dry-run): clean -n, só simula", [(1, "orion faxina", .95), (3, "sim", 1)],
        ["Simulação da faxina, Senhor.", "A simulação da faxina terminou, Senhor. Nada foi apagado."], dry=True,
        depois=esperar_faxina, log_tem=["bash -ic clean -n;"])
teste("tamanho falado", lambda ir: (_igual(I.pc.tamanho_falado(350 * 1024 ** 2), "350 megas"),
                                    _igual(I.pc.tamanho_falado(3 * 1024 ** 3), "3 gigas")))

# ============================== MODO NOITE ==============================
for f in ("modo noite", "modo noturno"):
    cenario_estado(f, [(1, "orion " + f, .95)],
                   ["Modo noite, Senhor. Brilho do monitor em 30 e volume em 20 por cento."], ("volume", "20"),
                   log_tem=["ddcutil setvcp 10 30"])
cenario("modo noite (dry-run): não mexe no monitor", [(1, "orion modo noite", .95)], ["Modo noite, Senhor."], dry=True,
        saida=["[dry-run] aqui eu rodaria: ddcutil setvcp 10 30"], log_nao_tem=["ddcutil"])
cenario("modo dia", [(1, "orion modo dia", .95)], ["Modo dia, Senhor. Brilho do monitor em 80 por cento."],
        log_tem=["ddcutil setvcp 10 80"], log_nao_tem=["set-sink-volume"])
cenario("brilho cinquenta", [(1, "orion brilho cinquenta", .95)], ["Brilho em 50 por cento, Senhor."],
        log_tem=["ddcutil setvcp 10 50"])
cenario("mais brilho (70 -> 90)", [(1, "orion mais brilho", .95)], ["Brilho em 90 por cento, Senhor."],
        antes=lambda: arquivo("brilho", "70"), log_tem=["ddcutil getvcp 10", "ddcutil setvcp 10 90"])
cenario("monitor sem DDC", [(1, "orion modo noite", .95)], ["Senhor, o monitor não aceitou mudar o brilho."],
        ambiente={"FAKE_DDC": "1"})
cenario("sem o ddcutil: avisa, mostra o comando e ainda baixa o volume", [(1, "orion modo noite", .95)],
        ["falta o programa ddcutil"], saida=["sudo apt install ddcutil"],
        sem=["ddcutil"], depois=lambda ir: conferir_estado("volume", "20"))

# =============================== MODO JOGO ===============================
MINE = {"FAKE_FLATPAKS": "com.mojang.Minecraft"}
for f in ("modo jogo", "vamos jogar"):
    cenario(f"{f} -> sim: fecha VS Code e Chrome, abre o Minecraft", [(1, "orion " + f, .95), (3, "sim", 1)],
            ["Salvou tudo? Confirma, Senhor?", "Modo jogo, Senhor. Fechei o VS Code e o Chrome.",
             "Abrindo o Minecraft. Bom jogo, Senhor."], ambiente=MINE,
            log_tem=["FAKE pkill -TERM -o -x code", "FAKE pkill -TERM -o -x chrome", "flatpak run com.mojang.Minecraft"])
cenario("modo jogo -> não: não fecha nada", [(1, "orion modo jogo", .95), (3, "não", 1)],
        ["Cancelado, Senhor. Nada foi fechado."], ambiente=MINE, log_nao_tem=["pkill", "flatpak run"])
cenario("modo jogo (dry-run): não fecha nada", [(1, "orion modo jogo", .95), (3, "sim", 1)],
        ["Simulação, Senhor. Eu fecharia o VS Code e o Chrome."], dry=True, ambiente=MINE,
        saida=["pkill -TERM -o -x chrome  (NÃO executado)"], log_nao_tem=["pkill"])
cenario("modo jogo com nada aberto", [(1, "orion modo jogo", .95), (3, "sim", 1)],
        ["Não tinha nada aberto para fechar."], ambiente=dict(MINE, FAKE_PKILL="1"))
cenario("abrir maine craft: só abre", [(1, "orion abrir maine craft", .95)], ["Abrindo o Minecraft, Senhor."],
        ambiente=MINE, log_tem=["flatpak run com.mojang.Minecraft"], log_nao_tem=["pkill"])
cenario("sem Minecraft instalado", [(1, "orion abrir maine craft", .95)], ["Senhor, não achei o Minecraft."])

# ============================== MODO CINEMA ==============================
for f in ("modo cinema", "hora do filme", "vamos ver um filme"):
    cenario(f"{f} (dry-run)", [(1, "orion " + f, .95)],
            ["Modo cinema, Senhor. Música pausada, só o monitor ligado e o Gocine abrindo. Bom filme."], dry=True,
            nao_falou=["Deixando só o monitor"], saida=["DRY_RUN=1: rodaria"],
            log_tem=["Player.Pause", "escolher-telas monitor DRY_RUN=1", "xdg-open https://web.gocine.app/"])
cenario("modo cinema (normal)", [(1, "orion modo cinema", .95)], ["Bom filme."],
        log_tem=["escolher-telas monitor DRY_RUN=0"], log_nao_tem=["escolher-telas notebook"])

# ============================ TÔ SAINDO / VOLTEI ============================
def sai_e_volta(ir):
    ir.ouviu([(w, .95) for w in "orion to saindo".split()])
    _com("Player.Pause")
    _com("FAKE loginctl lock-session")
    hora("21/12 23:42")
    ir.ouviu([(w, .95) for w in "orion voltei".split()])
    _assert(FALAS[-2] == "Bem-vindo de volta, Senhor. Você ficou fora uma hora e quarenta e dois minutos.", FALAS)
    _assert(FALAS[-1] == "Continuando a música, Senhor.", FALAS[-1])
    _com("Player.Play")


teste("tô saindo -> voltei: pausa, tranca, conta o tempo e solta a música", sai_e_volta,
      falou=["Até mais, Senhor. Vou trancar a tela"])
for f in ("fui", "tchau", "estou saindo"):
    cenario(f, [(1, "orion " + f, .95)], ["Até mais, Senhor."], log_tem=["FAKE loginctl lock-session"])
cenario("tô saindo com a música pausada: não solta depois", [(1, "orion tô saindo", .95), (60, "orion cheguei", .95)],
        ["Bem-vindo de volta, Senhor. Você ficou fora menos de um minuto."], nao_falou=["Continuando"],
        spotify="Paused", log_nao_tem=["Player.Play"])
cenario("tô saindo (dry-run): não tranca", [(1, "orion tô saindo", .95)], ["Até mais, Senhor."], dry=True,
        saida=["loginctl lock-session  (NÃO executado)"], log_nao_tem=["loginctl"])
cenario("voltei sem ter saído", [(1, "orion voltei", .95)], ["Bem-vindo, Senhor."])

# ================================ BOM DIA ================================
import http.server  # noqa: E402
import threading  # noqa: E402


class SiteDoClima(http.server.BaseHTTPRequestHandler):
    """Um wttr.in falso, só no próprio PC (127.0.0.1), pra testar a busca de verdade pela rede."""
    pedidos = []

    def do_GET(self):
        SiteDoClima.pedidos.append(self.path)
        with open(os.path.join(AQUI, "dados", "clima.json"), "rb") as f:
            corpo = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *args):
        pass


SERVIDOR_CLIMA = http.server.HTTPServer(("127.0.0.1", 0), SiteDoClima)
threading.Thread(target=SERVIDOR_CLIMA.serve_forever, daemon=True).start()
CLIMA_FALSO = f"http://127.0.0.1:{SERVIDOR_CLIMA.server_port}/{{cidade}}?format=j1&lang=pt"
AGENDA_TESTE = os.path.join(FAKES, "agenda.json")
I.rotina.AGENDA = AGENDA_TESTE


def clima_e_agenda(internet=True, agenda=True):
    def preparar():
        I.rotina._clima.update(quando=0.0, dados=None)
        I.rotina.CLIMA_URL = CLIMA_FALSO if internet else "http://127.0.0.1:9/{cidade}"
        if os.path.exists(AGENDA_TESTE):
            os.remove(AGENDA_TESTE)
        if agenda:
            arquivo("agenda.json", json.dumps({"todo_dia": ["uma lição do freeCodeCamp"],
                                               "toda_semana": {"segunda": ["aula na faculdade"],
                                                               "terça": ["inglês"]},
                                               "datas": {"2026-12-21": ["prova de Banco de Dados"]}}))
    return preparar


BOM_DIA = clima_e_agenda()
cenario("bom dia: hora, data, clima e agenda", [(1, "orion bom dia", .95)],
        ["Bom dia, Senhor. São sete e quinze.", "Hoje é segunda-feira, vinte e um de dezembro.",
         "Agora em Recife faz 27 graus, parcialmente nublado. Máxima de 30 e mínima de 24, com 70 por cento de "
         "chance de chuva.", "Hoje você tem: uma lição do freeCodeCamp, aula na faculdade e prova de Banco de Dados.",
         "Tenha um ótimo dia, Senhor."], antes=lambda: (BOM_DIA(), hora("21/12 07:15")))
cenario("bom dia sem internet e sem agenda: fala o resto", [(1, "orion bom dia", .95)],
        ["Bom dia, Senhor. São sete e quinze.", "Hoje é segunda-feira"], nao_falou=["graus", "você tem"],
        antes=lambda: (clima_e_agenda(internet=False, agenda=False)(), hora("21/12 07:15")))
cenario("boa noite (de noite): resumo de amanhã + despertador",
        [(1, "orion me acorda às seis", .95), (3, "orion boa noite", .95)],
        ["Boa noite, Senhor. São vinte e três horas.",
         "Amanhã em Recife: ensolarado, máxima de 31 e mínima de 23 graus, sem previsão de chuva.",
         "Amanhã você tem: uma lição do freeCodeCamp e inglês.",
         "O despertador está marcado para amanhã, às seis horas.", "Descanse, Senhor."], nao_falou=["Hoje é"],
        antes=lambda: (BOM_DIA(), hora("21/12 23:00")))
cenario("que horas são", [(1, "orion que horas são", .95)], ["São vinte e duas horas, Senhor."])
cenario("que horas (uma hora)", [(1, "orion horas", .95)], ["É uma hora, Senhor."], antes=lambda: hora("22/12 01:00"))
cenario("que dia é hoje", [(1, "orion que dia é hoje", .95)], ["Hoje é segunda-feira, vinte e um de dezembro, Senhor."])
cenario("dia primeiro", [(1, "orion que dia é", .95)], ["Hoje é sexta-feira, primeiro de janeiro, Senhor."],
        antes=lambda: (AGORA.__setitem__(0, datetime(2027, 1, 1, 9).timestamp())))
cenario("previsão do tempo", [(1, "orion previsão do tempo", .95)],
        ["Senhor, agora em Recife faz 27 graus, parcialmente nublado."], antes=BOM_DIA)
cenario("previsão de amanhã", [(1, "orion previsão de amanhã", .95)], ["Senhor, amanhã em Recife: ensolarado"],
        antes=BOM_DIA)
cenario("vai chover (de dia)", [(1, "orion vai chover", .95)],
        ["Deve chover hoje, Senhor: 70 por cento de chance. Leve o guarda-chuva."],
        antes=lambda: (BOM_DIA(), hora("21/12 10:00")))
cenario("clima sem internet", [(1, "orion clima", .95)], ["Senhor, não consegui ver o clima agora."],
        antes=clima_e_agenda(internet=False))
cenario("agenda de amanhã", [(1, "orion agenda de amanhã", .95)],
        ["Senhor, amanhã você tem: uma lição do freeCodeCamp e inglês."], antes=BOM_DIA)
cenario("agenda sem o arquivo: explica como criar", [(1, "orion agenda", .95)], ["a sua agenda ainda não existe"],
        antes=clima_e_agenda(agenda=False), saida=["agenda.exemplo.json"])
teste("o clima usa o endereço fixo e guarda a resposta 30 min", lambda ir: (
    BOM_DIA(), SiteDoClima.pedidos.clear(), I.rotina.clima_falado(), I.rotina.clima_falado(),
    _igual(SiteDoClima.pedidos, ["/?format=j1&lang=pt"])))
teste("agenda.exemplo.json é um JSON válido", lambda ir: (
    setattr(I.rotina, "AGENDA", os.path.join(os.path.dirname(AQUI), "agenda.exemplo.json")),
    _igual(I.rotina.agenda_do_dia(datetime(2026, 12, 21)), ["uma lição do freeCodeCamp", "aula na faculdade, às sete da noite"]),
    setattr(I.rotina, "AGENDA", AGENDA_TESTE)))

# =============================== CONVERSA ===============================
def repete(ir):
    ir.ouviu([(w, .95) for w in "orion que horas sao".split()])
    ir.ouviu([(w, .95) for w in "orion abrir facebook".split()])  # "Não entendi" não conta
    ir.ouviu([("orion", .95)])                                   # "Pode falar" também não
    ir.ouviu([("repete", 1)])
    _igual(FALAS[-1], "São vinte e duas horas, Senhor.")
    ir.ouviu([(w, .95) for w in "orion repete".split()])
    _igual(FALAS[-1], "São vinte e duas horas, Senhor.")


def repete_palavra(ir):
    ir.ouviu([(w, .95) for w in "orion palavra do dia".split()])
    antes = list(FALAS)
    FALAS.clear()
    ir.ouviu([(w, .95) for w in "orion o que voce disse".split()])
    _igual(FALAS, antes)


teste("repete: a última resposta (pula 'não entendi' e 'pode falar')", repete)
teste("repete a resposta inteira, com as partes em inglês", repete_palavra)
cenario("obrigado", [(1, "orion obrigado", .95), (3, "orion valeu", .95)], ["Às ordens, Senhor.", "Disponha, Senhor."])
cenario("tudo bem", [(1, "orion tudo bem", .95)], ["Tudo ótimo, Senhor. Todos os sistemas funcionando."])
cenario("quem é você", [(1, "orion quem é você", .95)], ["Eu sou o Orion"])
cenario("'Orion' e depois 'esquece'", [(1, "orion", .95), (3, "esquece", 1)], ["Pode falar, Senhor.", "Tudo bem, Senhor."],
        nao_falou=["Não entendi"])
cenario("ajuda: resumo falado e a lista toda no terminal", [(1, "orion ajuda", .95)], ["Eu sei tocar e pausar música"],
        saida=["o que o Orion entende", '"me acorda às uma"', "modo_jogo", "tocar <playlist>"])

# ========================== COMANDOS EMENDADOS ==========================
def partes_de(frase):
    return [p[1][0] if p[0] == "comando" else "?" + " ".join(p[1])
            for p in frases.segmentar(frases.normalizar(frase).split(), PL) if p[0] != "+"]


def segmentacao():
    casos = {
        "me acorda às cinco e meia e pausar": ["despertador", "pausar"],
        "despertador às sete e quinze e volume trinta": ["despertador", "volume"],
        "modo noite e também volume trinta": ["modo_noite", "volume"],
        "que horas são e depois previsão do tempo": ["horas", "clima"],
        "próxima música em seguida volume quarenta": ["proxima", "volume"],
        "pausar abrir filmes": ["pausar", "filmes"],
        "tocar treino e aí volume vinte": ["tocar", "volume"],
        "pausar e mais cinco minutos": ["pausar", "soneca"],
        "pausar lá sei e voltar": ["pausar", "?la sei", "anterior"],
        "volume trinta e cinco": ["volume", "?cinco"],
        "abre e fecha": ["?abre e fecha"],
        "e também": [],
    }
    erros = [f"{f!r} -> {partes_de(f)}, esperava {e}" for f, e in casos.items() if partes_de(f) != e]
    assert not erros, erros
    ac = frases.segmentar("me acorda as cinco e meia e pausar".split(), PL)[0][1]
    assert ac == ("despertador", (5, 30, None)), ac


def sem_o_verbo():
    """"abre o claude e o zape": o verbo do comando anterior vale pro trecho seguinte, mesmo quando o "e" some."""
    casos = {
        "abre o claude e o zape": ["abrir", "abrir"],
        "abrir claude o zape": ["abrir", "abrir"],
        "abre o youtube e o instagram e o gmail": ["abrir", "abrir", "abrir"],
        "entra no claude e no zape": ["abrir", "abrir"],
        "pausa e o zape": ["pausar", "?o zape"],
    }
    erros = [f"{f!r} -> {partes_de(f)}, esperava {e}" for f, e in casos.items() if partes_de(f) != e]
    assert not erros, erros
    longe = frases.segmentar("que filme agenda vai chover hoje".split(), PL)
    assert not frases.separado_por_conectores(longe), "conversa sem conector não pode virar comando"


def abre_dois_sem_o_e(ir):
    ir.ouviu([(w, .95) for w in "orion abrir claude o zape".split()])
    _igual(FALAS, ["Abrindo o Claude e abrindo o WhatsApp, Senhor."])


def emendado_uma_fala(ir):
    ir.ouviu([(w, .95) for w in "orion pausar e abrir filmes".split()])
    _igual(FALAS, ["Música pausada e abrindo o Gocine, Senhor."])
    _com("Player.Pause")


def acorda_e_pausa(ir):
    ir.ouviu([(w, .95) for w in "orion me acorda as cinco e meia e pausar".split()])
    marcado_para("22/12 05:30")
    _com("Player.Pause")
    _igual(FALAS, ["Despertador marcado para amanhã, às cinco e meia e música pausada, Senhor."])


def mudo_fala_antes(ir):
    no_mudo = []

    def dizer(texto):
        no_mudo.append(open(os.path.join(FAKES, "mudo")).read().strip())
        FALAS.append(texto)
    voz._dizer = dizer
    try:
        ir.ouviu([(w, .95) for w in "orion pausar e mudo".split()])
    finally:
        voz._dizer = dizer_falso
    _igual(no_mudo, ["no"])
    conferir_estado("mudo", "yes")


def repete_o_resumo(ir):
    ir.ouviu([(w, .95) for w in "orion pausar e que horas sao".split()])
    resumo = FALAS[-1]
    ir.ouviu([(w, .95) for w in "orion repete".split()])
    _igual(FALAS[-1], resumo)


teste("emendados: divide pela frase conhecida mais longa (o 'e' do meio não corta)", lambda ir: segmentacao())
teste("emendados: 'abre o claude e o zape' usa o mesmo verbo (até quando o 'e' some)", lambda ir: sem_o_verbo())
teste("emendados: 'abrir claude o zape' abre os dois, sem 'Não entendi'", abre_dois_sem_o_e,
      log_tem=["xdg-open https://claude.ai/", "xdg-open https://web.whatsapp.com/"])
teste("emendados: roda na ordem e fala UM resumo", emendado_uma_fala, log_tem=["xdg-open https://web.gocine.app/"])
teste("emendados: 'me acorda às cinco e meia e pausar'", acorda_e_pausa)
cenario_estado("emendados: 'modo noite e também volume trinta' (o volume vem depois)",
               [(1, "orion modo noite e também volume trinta", .95)],
               ["Modo noite. Brilho do monitor em 30 e volume em 20 por cento. Volume em 30 por cento, Senhor."],
               ("volume", "30"), log_tem=["ddcutil setvcp 10 30"])
cenario("emendados: 'que horas são e depois previsão do tempo'",
        [(1, "orion que horas são e depois previsão do tempo", .95)],
        ["São vinte e duas horas. Agora em Recife faz 27 graus"], antes=BOM_DIA)
cenario("emendados: parte que não entendeu é avisada e o resto roda", [(1, "orion pausar e lá sei e voltar", .95)],
        ["Música pausada e voltando a música, Senhor. Não entendi a parte: lá sei."],
        log_tem=["Player.Pause", "Player.Previous"])
cenario("emendados: só uma frase + sobra também roda e avisa", [(1, "orion volume trinta e cinco", .95)],
        ["Volume em 30 por cento, Senhor. Não entendi a parte: cinco."])
cenario("emendados: sobra SEM conector não roda nada ('que filme agenda vai chover hoje')",
        [(1, "orion que filme agenda vai chover hoje", .95)], ["Não entendi, Senhor."], nao_falou=["agenda", "chover"])
cenario("emendados: sem conector vale se entendeu tudo ('pausar abrir filmes')", [(1, "orion pausar abrir filmes", .95)],
        ["Música pausada e abrindo o Gocine, Senhor."])
cenario("emendados: nada conhecido continua 'não entendi'", [(1, "orion lá sei", .95)], ["Não entendi, Senhor."],
        log_nao_tem=["Player"])
cenario("emendados: perigosa pede confirmação, o resto roda antes",
        [(1, "orion pausar e desligar o computador", .95), (3, "sim", 1)],
        ["Música pausada, Senhor. Desligar o computador. Confirma, Senhor? Diga sim ou não.",
         "Simulação concluída, Senhor."], dry=True,
        log_tem=["Player.Pause", "desligar-hacker --barra DRY_RUN=1"], log_nao_tem=["systemctl"])
cenario("emendados: duas perigosas = uma confirmação só, a outra fica de fora",
        [(1, "orion reiniciar e desligar o computador", .95), (3, "não", 1)],
        ["Só confirmo uma coisa por vez, então ficou de fora: desligar. Reiniciar o computador. Confirma, Senhor?",
         "Cancelado, Senhor. O computador continua ligado."], log_nao_tem=["desligar-hacker", "systemctl"])
teste("emendados: o mudo fala ANTES de silenciar", mudo_fala_antes)
cenario("emendados: o resumo em português sai antes do inglês", [(1, "orion pausar e lê em inglês", .95)],
        ["Música pausada, Senhor. | [en] Hello, Senhor. This is a test."], antes=lambda: arquivo("copiado", TEXTO_EN))
teste("emendados: o 'repete' repete o resumo", repete_o_resumo)
teste("emendados: 'Orion' fraco + comandos claros: executa",
      lambda ir: ir.ouviu([("orion", .5), ("pausar", .95), ("e", .9), ("voltar", .95)]),
      falou=["Música pausada e voltando a música, Senhor."], log_tem=["Player.Pause", "Player.Previous"])
teste("emendados: 'Orion' fraco + sobra: ignora",
      lambda ir: ir.ouviu([("orion", .5), ("pausar", .95), ("la", .9)]), nao_falou=["Senhor"],
      log_nao_tem=["Player"])

# ========================= MAIS JEITOS DE FALAR (1.2) =========================
PL_PRINCIPAL = {"principal": {"nome": "principal", "uri": "spotify:playlist:" + "P" * 22}}


def acao_de(frase, playlists=PL):
    r = frases.interpretar(frases.normalizar(frase).split(), playlists)
    return r and (r[0] if r[1] is None else r)


def variacoes_ok():
    esperado = {
        "toca a principal": ("tocar", "principal"), "solta a principal": ("tocar", "principal"),
        "bota a principal": ("tocar", "principal"), "coloca a pela eles principal": ("tocar", "principal"),
        "toca minha principal": ("tocar", "principal"), "põe a minha principal": ("tocar", "principal"),
        "quero ouvir a principal": ("tocar", "principal"), "tocar principal": ("tocar", "principal"),
        "bota principal": ("tocar", "principal"),
    }
    erros = [f"{f!r} -> {acao_de(f, PL_PRINCIPAL)}" for f, e in esperado.items() if acao_de(f, PL_PRINCIPAL) != e]
    esperado = {
        "pausa a música": "pausar", "pode pausar": "pausar", "pula essa música": "proxima", "passa a música": "proxima",
        "volta a música": "anterior", "aumenta o som": ("volume_passo", 10), "abaixa o volume": ("volume_passo", -10),
        "coloca o volume em trinta": ("volume", 30), "me diz que música é essa": "que_musica",
        "que música tá tocando": "que_musica", "me fala as horas": "horas", "como tá o tempo": ("clima", False),
        "o que eu tenho hoje": ("agenda", False), "liga o modo estudo": "modo_estudo", "quero estudar": "modo_estudo",
        "começa o pomodoro": "pomodoro", "para o pomodoro": "parar_pomodoro",
        "abre o organize me": ("abrir_projeto", "organize me"), "lê em inglês": ("ler", ("en", False)),
        "tira um print": "print", "bloqueia a tela": "bloquear", "desliga o despertador": "cancelar_despertador",
        "me chama às sete": ("despertador", (7, 0, None)), "volta o som": "tirar_mudo",
        "ativa o modo noite": "modo_noite", "bora ver um filme": "modo_cinema", "estende a tela": ("telas", "estender"),
        "desliga o computador": "desligar", "reinicia o pc": None, "reinicia o pê cê": "reiniciar",
        "me chama sete": ("despertador", (7, 0, None)), "me acorda às uma": ("despertador", (1, 0, None)),
        "volta": None, "vou estudar": None, "partiu estudar": None, "me acorda": None,
    }
    erros += [f"{f!r} -> {acao_de(f)}, esperava {e}" for f, e in esperado.items() if acao_de(f) != e]
    assert not erros, erros
    assert not frases.CONFLITOS, frases.CONFLITOS
    so_notebook = [f for f, i in frases.COMANDOS.items() if i == ("telas", "notebook")]
    assert so_notebook == ["só notebook", "só o notebook"], f"'só notebook' ganhou variações: {so_notebook}"


teste("variações: imperativo, 'pode', 'me', com e sem artigo (e toda playlist)", lambda ir: variacoes_ok())
for f in ("toca a treino", "solta o treino", "bota minha treino", "coloca a pela eles treino", "toca minha treino"):
    cenario(f"playlist: '{f}'", [(1, "orion " + f, .95)], ["Tocando a playlist treino, Senhor."], log_tem=["OpenUri"])
cenario("variação perigosa ainda confirma ('desliga o computador')", [(1, "orion desliga o computador", .95), (3, "não", 1)],
        ["Desligar o computador. Confirma, Senhor?", "Cancelado"], log_nao_tem=["desligar-hacker", "systemctl"])

# ========================= SITES E APPS (FASE 2) =========================
from ajustes import APPS, SITES

for qual, site in SITES.items():
    f = site["falado"][0]
    cenario(f"abrir site: '{f}' -> {site['url']}", [(1, f"orion abre {site.get('artigo', 'o')} {f}", .95)],
            [f"Abrindo {site['nome']}, Senhor."], log_tem=[f"xdg-open {site['url']}"])
for f in ("entra no instagram", "vai no youtube", "abrir zape", "pode abrir o claude", "abre o meu diário",
          "entra no no chão", "abre o email", "vai no link"):
    cenario(f"abrir site: '{f}'", [(1, "orion " + f, .95)], ["Abrindo "], log_tem=["xdg-open https://"])
cenario("abrir site sem navegador", [(1, "orion abre o youtube", .95)], ["Senhor, não achei o navegador."],
        sem=["xdg-open"])
for f, cmd in (("abre o terminal", "cosmic-term"), ("abre as configurações", "cosmic-settings"),
               ("vai nos arquivos", "cosmic-files"), ("abre o gravador", "obs"), ("abre o vê esse code", "code")):
    cenario(f"abrir app: '{f}' -> {cmd}", [(1, "orion " + f, .95)], ["Abrindo "], log_tem=[cmd])
cenario("abrir app: Spotify", [(1, "orion abre o suporte", .95)], ["Abrindo o Spotify, Senhor."],
        log_tem=["flatpak run com.spotify.Client"])
cenario("abrir app: OBS pelo Flatpak", [(1, "orion abre o gravador", .95)], ["Abrindo o OBS, Senhor."], sem=["obs"],
        ambiente={"FAKE_FLATPAKS": "com.obsproject.Studio"}, log_tem=["flatpak run com.obsproject.Studio"])
cenario("abrir app que não está instalado", [(1, "orion abre o gravador", .95)],
        ["Senhor, não achei o OBS instalado."], sem=["obs"], log_nao_tem=["flatpak run"])
cenario("abrir minecraft pelo 'entra no'", [(1, "orion entra no maine craft", .95)], ["Abrindo o Minecraft, Senhor."],
        ambiente=MINE, log_tem=["flatpak run com.mojang.Minecraft"], log_nao_tem=["pkill"])
cenario("emendado: pausa e abre o youtube", [(1, "orion pausa e abre o youtube", .95)],
        ["Música pausada e abrindo o YouTube, Senhor."], log_tem=["Player.Pause", "xdg-open https://www.youtube.com/"])


def sites_no_codigo():
    """Regra de ouro: o endereço vem do ajustes.py; a fala só escolhe a chave."""
    for frase, (acao, arg) in frases.COMANDOS.items():
        if acao == "abrir":
            assert arg in SITES or arg in APPS, f"{frase!r} -> {arg!r} não está no SITES nem no APPS"
    for qual, site in SITES.items():
        assert site["url"].startswith("https://"), f"{qual}: {site['url']}"


teste("abrir: toda frase aponta pra uma chave fixa do ajustes.py (https)", lambda ir: sites_no_codigo())

# ============================== FASE 3 ==============================
def novas_ok():
    esperado = {
        "onde eu parei": "onde_parei", "onde é que eu parei": "onde_parei", "modo ditado": "ditado",
        "ativa o ditado": "ditado", "parar ditado": "parar_ditado", "testa a internet": "internet",
        "teste de velocidade": "internet", "como tá a internet": "internet", "como se diz": "traduzir",
        "traduz pra mim": "traduzir", "atualiza o sistema": "atualizar", "pode atualizar o sistema": "atualizar",
        "fecha tudo": "fechar_tudo", "fecha todos os programas": "fechar_tudo", "grava a tela": "gravar_tela",
        "começa a gravar": "gravar_tela", "para de gravar": "parar_gravacao", "pare de gravar": "parar_gravacao",
        "para a gravação": "parar_gravacao",
    }
    erros = [f"{f!r} -> {acao_de(f)}, esperava {e}" for f, e in esperado.items() if acao_de(f) != e]
    assert not erros, erros


teste("fase 3: as frases dos comandos novos (e as variações)", lambda ir: novas_ok())

# ---- 6. onde eu parei ----
PASTA_PROJ = os.path.dirname(PROJ)
PORTFOLIO = os.path.join(PASTA_PROJ, "Portfolio")


def repo(pasta, mensagem, horas_atras):
    import shutil
    import subprocess as sp
    shutil.rmtree(pasta, ignore_errors=True)
    os.makedirs(pasta)
    with open(os.path.join(pasta, "index.html"), "w") as f:
        f.write("<h1>oi</h1>")
    quando = f"@{int(time.time() - horas_atras * 3600)} -0300"
    git = ["git", "-C", pasta, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    sp.run(["git", "init", "-q", "-b", "main", pasta], check=True)
    sp.run(git + ["add", "."], check=True)
    sp.run(git + ["commit", "-qm", mensagem], check=True,
           env=dict(os.environ, GIT_COMMITTER_DATE=quando, GIT_AUTHOR_DATE=quando))
    os.utime(os.path.join(pasta, "index.html"), (time.time() - 30 * 86400,) * 2)


def dois_repos(sujo=False):
    repo(PROJ, "feat: lista de tarefas", 72)
    repo(PORTFOLIO, "feat(login): tela de login", 2)
    if sujo:
        with open(os.path.join(PROJ, "novo.js"), "w") as f:
            f.write("1")


def sem_repos(ir=None):
    import shutil
    shutil.rmtree(PORTFOLIO, ignore_errors=True)
    shutil.rmtree(PROJ, ignore_errors=True)


cenario("onde eu parei: o projeto com o commit mais novo", [(1, "orion onde eu parei", .95)],
        ["Você parou no Portfolio, Senhor. O último commit foi há duas horas: tela de login."],
        antes=dois_repos, depois=sem_repos, log_tem=[f"code {PORTFOLIO}"], nao_falou=["sem commit"])
cenario("onde eu parei: arquivo mexido agora (sem commit) ganha", [(1, "orion onde é que eu parei", .95)],
        ["Você parou no Organize Me, Senhor. O último commit foi há três dias: lista de tarefas. "
         "E tem um arquivo mudado sem commit."],
        antes=lambda: dois_repos(sujo=True), depois=sem_repos, log_tem=[f"code {PROJ}"])
cenario("onde eu parei: o último aberto com 'abrir projeto' ganha",
        [(1, "orion abrir organize me", .95), (5, "orion onde eu parei", .95)], ["Você parou no Organize Me"],
        antes=dois_repos, depois=sem_repos)
cenario("onde eu parei: sem projeto com git", [(1, "orion onde eu parei", .95)],
        ["Senhor, não achei nenhum projeto com git na pasta de projetos."], antes=sem_repos, log_nao_tem=["code"])


def onde_parei_so_le(ir):
    dois_repos(sujo=True)
    antes = {p: sorted(os.listdir(os.path.join(p, ".git"))) for p in (PROJ, PORTFOLIO)}
    ir.ouviu([(w, .95) for w in "orion onde eu parei".split()])
    depois = {p: sorted(os.listdir(os.path.join(p, ".git"))) for p in (PROJ, PORTFOLIO)}
    sem_repos()
    assert antes == depois, "o 'onde eu parei' mexeu na pasta .git"


teste("onde eu parei: o git só é lido", onde_parei_so_le)

# ---- 7. ditado ----
class RecLivreFalso:
    """Reconhecedor sem gramática falso: devolve sempre o mesmo texto."""

    def __init__(self, texto=""):
        self.texto = texto

    def Reset(self):
        pass

    def AcceptWaveform(self, dados):
        return True

    def Result(self):
        return json.dumps({"text": self.texto})

    FinalResult = Result


def ditando(ir, *falas):
    ir.criar_livre = lambda *gramatica: RecLivreFalso()
    ir.ouviu([(w, .95) for w in "orion modo ditado".split()])
    assert ir.estado == "ditando", f"não entrou no ditado (estado {ir.estado})"
    for fala in falas:
        ir.ouviu_livre(fala)


def ditado_digita(ir):
    ditando(ir, "oi tudo bem com você", "desligar o computador", "orion pausar")
    assert ir.estado == "ditando", "saiu do ditado sem pedir"
    for t in ("wtype [oi tudo bem com você ]", "wtype [desligar o computador ]", "wtype [orion pausar ]"):
        _com(t)
    for t in ("systemctl", "desligar-hacker", "Player.Pause"):
        _sem(t)
    assert not [f for f in FALAS if "Confirma" in f], "no ditado, 'desligar' virou comando"


def ditado_para(ir):
    ditando(ir, "fim da frase orion parar ditado e mais nada")
    _com("wtype [fim da frase ]")
    _sem("mais nada")
    assert ir.estado == "parado" and ir.livre is None, "não saiu do ditado"
    assert "Ditado encerrado, Senhor." in FALAS, FALAS


def ditado_silencio(ir):
    ditando(ir)
    ir.t += I.DITADO_SILENCIO + 1
    ir.passou_tempo()
    assert ir.estado == "parado", "o ditado não desligou no silêncio"
    assert any("muito tempo sem ouvir" in f for f in FALAS), FALAS


def ditado_sem_enter(ir):
    ditando(ir, "linha um\nlinha dois\t")
    _com("wtype [linha um linha dois ]")


teste("ditado: o que você fala é digitado, nada vira comando", ditado_digita)
teste("ditado: 'parar ditado' digita o que veio antes e sai", ditado_para)
teste("ditado: desliga sozinho depois de muito silêncio", ditado_silencio)
teste("ditado: nunca manda Enter nem Tab", ditado_sem_enter)
cenario("ditado sem o wtype: avisa e mostra o comando", [(1, "orion modo ditado", .95)],
        ["Senhor, falta o programa que digita."], saida=["sudo apt install wtype"], sem=["wtype"])
cenario("ditado sem microfone (no --arquivo dos testes)", [(1, "orion modo ditado", .95)],
        ["Senhor, isso só funciona com o microfone."])
cenario("'parar ditado' fora do ditado", [(1, "orion parar ditado", .95)], ["Senhor, o ditado já está desligado."])


class RecLista:
    """Reconhecedor falso pro rodar(): cada bloco de áudio entrega o próximo texto da lista ("" = nada ainda)."""

    def __init__(self, textos):
        self.textos = list(textos)
        self.ouviu = 0

    def Reset(self):
        pass

    def AcceptWaveform(self, dados):
        self.ouviu += 1
        self.atual = self.textos.pop(0) if self.textos else ""
        return bool(self.atual)

    def Result(self):
        texto, self.atual = self.atual, ""  # como o Vosk: depois do resultado, começa do zero
        return json.dumps({"result": [{"word": w, "conf": .95} for w in texto.split()], "text": texto})

    def PartialResult(self):
        return "{}"

    def FinalResult(self):
        return json.dumps({"text": ""})


def rodar_no_ditado(ir):
    gramatica = RecLista(["orion modo ditado"])
    livre = RecLista(["", "abrir o youtube", "parar ditado"])
    ir.criar_livre = lambda *gramatica: livre
    I.rodar([b"\0" * 4000] * 4, gramatica, ir)
    assert gramatica.ouviu == 1, f"a gramática ouviu {gramatica.ouviu} blocos (devia parar no ditado)"
    _com("wtype [abrir o youtube ]")
    _sem("xdg-open")
    assert ir.estado == "parado"


teste("ditado no laço do microfone: só o reconhecedor livre ouve", rodar_no_ditado)


class RecComTempos:
    """Reconhecedor falso com o tempo de cada palavra (0,5 s por palavra): fecha a fala no bloco 'fecha_em'."""

    def __init__(self, texto, fecha_em):
        self.texto, self.fecha_em, self.blocos = texto, fecha_em, 0

    def Reset(self):
        pass

    def AcceptWaveform(self, dados):
        self.blocos += 1
        return self.blocos == self.fecha_em

    def Result(self):
        return json.dumps({"text": self.texto, "result": [
            {"word": w, "conf": .95, "start": i * .5, "end": i * .5 + .4} for i, w in enumerate(self.texto.split())]})

    FinalResult = Result


def ditado_gramatica_de_parar(ir):
    """O livre ouviu 'para agitado' (errado), mas a gramática pequena ouviu 'parar ditado' aos 2 s:
    o que veio antes (as 4 primeiras palavras) é digitado e o ditado acaba."""
    livre = RecComTempos("o projeto tá pronto para agitado", fecha_em=99)
    parar = RecComTempos("[unk] [unk] [unk] [unk] parar ditado", fecha_em=3)
    ir.gramatica_parar_ditado = ["parar ditado", "[unk]"]
    ir.criar_livre = lambda *gramatica: parar if gramatica else livre
    ir.ouviu([(w, .95) for w in "orion modo ditado".split()])
    assert ir.livre_parar is parar, "a gramática do 'parar ditado' não foi ligada"
    for _ in range(3):
        I.ouviu_livre(ir, b"\0" * 4000)
    _com("wtype [o projeto tá pronto ]")
    _sem("agitado")
    assert ir.estado == "parado" and ir.livre is None and ir.livre_parar is None, ir.estado


teste("ditado: a gramática do 'parar ditado' corta o texto onde o pedido começou", ditado_gramatica_de_parar)
def ditado_parar_colado(ir):
    """A gramática ouviu o ditado como iscas ('projeto pronto') e o 'orion parar ditado' colado no fim:
    para mesmo assim, e nem o 'orion' é digitado."""
    livre = RecComTempos("o projeto tá pronto o rio para agitado", fecha_em=99)
    parar = RecComTempos("projeto pronto [unk] [unk] orion parar ditado", fecha_em=2)
    ir.gramatica_parar_ditado = ["parar ditado", "[unk]"]
    ir.criar_livre = lambda *gramatica: parar if gramatica else livre
    ir.ouviu([(w, .95) for w in "orion modo ditado".split()])
    for _ in range(2):
        I.ouviu_livre(ir, b"\0" * 4000)
    _com("wtype [o projeto tá pronto ]")
    _sem("pronto o")
    assert ir.estado == "parado", ir.estado


teste("ditado: o 'parar ditado' colado no fim da fala também para", ditado_parar_colado)
teste("ditado: só para se a frase de parar FECHA a fala e foi bem ouvida", lambda ir: (
    _igual(frases.fim_de_parar([("projeto", .9), ("parar", .9), ("ditado", .9)], .6, frases.PARAR_DITADO), 1),
    _igual(frases.fim_de_parar([("parar", .9), ("ditado", .9), ("hoje", .9)], .6, frases.PARAR_DITADO), None),
    _igual(frases.fim_de_parar([("parar", .9), ("ditado", .4)], .6, frases.PARAR_DITADO), None)))
teste("ditado: 'parar ditados' e 'para um ditado' (como o livre escreve) também param", lambda ir: (
    _igual(frases.onde_para_o_ditado("orion parar ditados".split()), 1),
    _igual(frases.onde_para_o_ditado("nao para um ditado".split()), 1),
    _igual(frases.onde_para_o_ditado("eu vou parar de ditar".split()), None),
    _igual(frases.onde_para_o_ditado("o ditado acabou".split()), None)))

# ---- 9. como se diz ... em inglês ----
TRADUZ = {"bom dia": "good morning", "eu gosto de café": "I like coffee"}


def tradutor_falso():
    I.traducao.falta = lambda: None
    I.traducao.traduzir = lambda texto: TRADUZ.get(texto, "hello")


TRADUTOR_DE_VERDADE = (I.traducao.falta, I.traducao.traduzir)


def tradutor_de_verdade(ir=None):
    I.traducao.falta, I.traducao.traduzir = TRADUTOR_DE_VERDADE


def traduz_numa_fala(ir):
    tradutor_falso()
    ir.criar_livre = lambda *gramatica: RecLivreFalso("orion como se diz bom dia em inglês")
    ir.fala_audio = [b"\0" * 4000]
    ir.ouviu([(w, .95) for w in "orion como se diz bom dia em ingles".split()])
    tradutor_de_verdade()
    assert FALAS == ["Bom dia, em inglês, é:", "[en] good morning"], FALAS
    assert ir.estado == "parado"
    _sem("Player")  # o "bom dia" do meio NÃO virou o resumo do dia


def traduz_em_duas(ir):
    tradutor_falso()
    ir.criar_livre = lambda *gramatica: RecLivreFalso("orion como se diz")
    ir.fala_audio = [b"\0" * 4000]
    ir.ouviu([(w, .95) for w in "orion como se diz".split()])
    assert ir.estado == "traduzindo" and FALAS[-1] == "Qual frase, Senhor?", (ir.estado, FALAS)
    ir.ouviu_livre("eu gosto de café")
    tradutor_de_verdade()
    assert FALAS[-2:] == ["Eu gosto de café, em inglês, é:", "[en] I like coffee"], FALAS
    assert ir.estado == "parado" and ir.livre is None


def traduz_sem_frase(ir):
    ir.criar_livre = lambda *gramatica: RecLivreFalso("")
    ir.ouviu([(w, .95) for w in "orion traduzir".split()])
    ir.t += 2 * I.ESPERA_COMANDO + 1
    ir.passou_tempo()
    assert FALAS[-1] == "Não ouvi a frase, Senhor." and ir.estado == "parado", (ir.estado, FALAS)


def traduz_sem_modelo(ir):
    velho = I.traducao.TRADUCAO
    I.traducao.TRADUCAO = os.path.join(FAKES, "nao-existe")
    try:
        ir.criar_livre = lambda *gramatica: RecLivreFalso("como se diz bom dia")
        ir.fala_audio = [b"\0" * 4000]
        ir.ouviu([(w, .95) for w in "orion como se diz bom dia".split()])
    finally:
        I.traducao.TRADUCAO = velho
    assert FALAS == ["Senhor, falta o tradutor offline. O que instalar está no terminal."], FALAS


def traduz_pelo_corte(ir):
    """O livre não ouviu o 'como se diz' ('como se um dia ainda'): a gramática pequena acha o fim do pedido
    ('diz' termina em 1,9 s) e o livre ouve só o resto do áudio."""
    tradutor_falso()
    ouvidos = []

    class Rec:
        def __init__(self, gramatica):
            self.gramatica, self.audio = gramatica, b""

        def AcceptWaveform(self, dados):
            self.audio += dados

        def FinalResult(self):
            ouvidos.append(len(self.audio))
            if self.gramatica:
                return json.dumps({"result": [{"word": w, "end": e} for w, e in
                                              (("orion", .5), ("como", 1.0), ("se", 1.4), ("diz", 1.9), ("[unk]", 3))]})
            return json.dumps({"text": "como se um dia ainda" if len(self.audio) == 96000 else "bom dia em inglês"})

    ir.criar_livre = lambda gramatica=None: Rec(gramatica)
    ir.fala_audio = [b"\0" * 32000] * 3  # 3 s
    ir.ouviu([(w, .95) for w in "orion como se diz bom dia em ingles".split()])
    tradutor_de_verdade()
    assert ouvidos == [96000, 96000, 96000 - int(1.9 * 16000) * 2], ouvidos
    assert FALAS == ["Bom dia, em inglês, é:", "[en] good morning"], FALAS


teste("tradução numa fala só: 'como se diz bom dia em inglês' (fala as duas)", traduz_numa_fala)
teste("tradução numa fala só: o livre errou o pedido, então ouve só o que veio depois dele", traduz_pelo_corte)
teste("tradução em duas: 'como se diz' -> 'Qual frase?' -> a frase", traduz_em_duas)
teste("tradução: sem a frase, desiste", traduz_sem_frase)
teste("tradução sem o modelo: avisa o que instalar", traduz_sem_modelo, saida=["tradução: falta"])


def traducao_junta_os_pedacos(ir):
    """O modelo devolve pedaços com o '▁' do começo de palavra: o texto sai sem ele ('Good morning')."""
    class Pedacos:
        def encode(self, texto, out_type=str):
            return texto.split()

    class Resultado:
        hypotheses = [["\u2581Good", "\u2581mor", "ning"]]

    class Tradutor:
        def translate_batch(self, lote, **opcoes):
            return [Resultado()]

    antes = I.traducao._tradutor
    I.traducao._tradutor = (Pedacos(), Tradutor())
    try:
        _igual(TRADUTOR_DE_VERDADE[1]("bom dia"), "Good morning")
    finally:
        I.traducao._tradutor = antes


teste("tradução: junta os pedaços do modelo sem o '▁'", traducao_junta_os_pedacos)
teste("tradução: tira o pedido e o 'em inglês'", lambda ir: (
    _igual(I.frase_a_traduzir("orion como se diz bom dia em inglês"), "bom dia"),
    _igual(I.frase_a_traduzir("como se diz em inglês eu gosto de café"), "eu gosto de café"),
    _igual(I.frase_a_traduzir("traduz onde fica a estação"), "onde fica a estação"),
    _igual(I.frase_a_traduzir("bom dia"), "")))

# ---- 8. testa a internet ----
def esperar_internet(ir):
    if I.pc._internet:
        I.pc._internet.join(5)
    ir.relogio_bate()


for f in ("testa a internet", "teste de velocidade", "como tá a internet"):
    cenario(f"{f}: download, upload e ping", [(1, "orion " + f, .95)],
            ["Testando a internet, Senhor.",
             "Internet: download de 95 megas, upload de 42 megas e ping de 12 milissegundos, Senhor."],
            depois=esperar_internet, log_tem=["speedtest-cli --json --secure"])
cenario("internet: o teste falhou", [(1, "orion testa a internet", .95)],
        ["Senhor, não consegui testar a internet. Ela está conectada?"], depois=esperar_internet,
        ambiente={"FAKE_SPEEDTEST": "erro"})
cenario("internet: sem o speedtest-cli", [(1, "orion testa a internet", .95)],
        ["Senhor, falta o programa do teste de internet."], saida=["pip install speedtest-cli"],
        sem=["speedtest-cli"])
teste("internet: megas falados", lambda ir: (_igual(I.pc.megas(2.46), "2,5 megas"), _igual(I.pc.megas(95.3), "95 megas")))

# ---- 10. atualiza o sistema ----
HISTORICO = os.path.join(FAKES, "apt-history.log")
APT_DE_VERDADE = I.pc.APT_HISTORICO


def historico(pacotes_agora):
    def antes():
        agora = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
        arquivo("apt-history.log",
                "Start-Date: 2020-01-01  10:00:00\nUpgrade: velho:amd64 (1, 2), velho2:amd64 (1, 2)\n"
                "End-Date: 2020-01-01  10:01:00\n\n"
                f"Start-Date: {agora}\nCommandline: apt upgrade\n"
                f"Upgrade: {', '.join(f'pacote{i}:amd64 (1.0, 1.1)' for i in range(pacotes_agora))}\n"
                f"End-Date: {agora}\n")
        I.pc.APT_HISTORICO = HISTORICO
    return antes


def esperar_atualizacao(ir):
    if I.pc._atualizacao:
        I.pc._atualizacao.join(5)
    ir.relogio_bate()
    I.pc.APT_HISTORICO = APT_DE_VERDADE


for f in ("atualiza o sistema", "atualizar o sistema", "atualiza o computador"):
    cenario(f"{f} -> sim: upgrade no terminal e conta os pacotes", [(1, "orion " + f, .95), (3, "sim", 1)],
            ["Atualizar o sistema pelo upgrade do dotfiles.", "Confirma, Senhor?",
             "Abrindo a atualização no terminal, Senhor.", "Atualização terminada, Senhor. três pacotes atualizados pelo apt."],
            antes=historico(3), depois=esperar_atualizacao,
            log_tem=["cosmic-term --no-daemon -e bash -ic upgrade; echo; read -rp 'Pronto. Aperte Enter para fechar. '"])
cenario("atualizar: o apt já estava em dia", [(1, "orion atualiza o sistema", .95), (3, "sim", 1)],
        ["Atualização terminada, Senhor. O apt já estava em dia."], antes=historico(0), depois=esperar_atualizacao)
cenario("atualizar: pede reinício", [(1, "orion atualiza o sistema", .95), (3, "sim", 1)],
        ["um pacote atualizado pelo apt. O sistema pede para reiniciar quando puder."],
        antes=lambda: (historico(1)(), os.makedirs(os.path.join(I.pc.RAIZ, "var/run"), exist_ok=True),
                       arquivo("raiz/var/run/reboot-required", "")),
        depois=lambda ir: (esperar_atualizacao(ir), os.remove(os.path.join(I.pc.RAIZ, "var/run/reboot-required"))))
cenario("atualizar -> não", [(1, "orion atualiza o sistema", .95), (3, "não", 1)],
        ["Cancelado, Senhor. Nada foi atualizado."], log_nao_tem=["cosmic-term"])
cenario("atualizar (dry-run): só lista o que tem", [(1, "orion atualiza o sistema", .95), (3, "sim", 1)],
        ["Simulação da atualização, Senhor.", "A simulação da atualização terminou, Senhor. Nada foi atualizado."],
        dry=True, depois=esperar_atualizacao, log_tem=["bash -ic apt list --upgradable;"], log_nao_tem=["-ic upgrade"])
cenario("atualizar sem histórico do apt: só avisa que terminou", [(1, "orion atualiza o sistema", .95), (3, "sim", 1)],
        ["Atualização terminada, Senhor."], nao_falou=["pacote"],
        antes=lambda: setattr(I.pc, "APT_HISTORICO", os.path.join(FAKES, "nao-existe")), depois=esperar_atualizacao)

# ---- 11. fecha tudo ----
TODOS = "o VS Code, o Chrome, o Firefox, o Spotify, o OBS, o Discord, os Arquivos e as Configurações"
cenario("fecha tudo -> sim: SIGTERM em cada app da lista", [(1, "orion fecha tudo", .95), (3, "sim", 1)],
        ["Fechar tudo: os apps abertos da lista, menos o terminal e eu. Salvou tudo? Confirma, Senhor?",
         f"Fechei {TODOS}, Senhor."],
        log_tem=[f"FAKE pkill -TERM -o -x {p}" for p in I.rotina.FECHAR_TUDO.values()],
        log_nao_tem=["-9", "KILL", "cosmic-term", "python"])
cenario("fecha tudo: fala só o que estava aberto", [(1, "orion fecha tudo", .95), (3, "sim", 1)],
        ["Fechei o VS Code e o Spotify, Senhor."], ambiente={"FAKE_PKILL_ABERTOS": "code spotify"})
cenario("fecha tudo com nada aberto", [(1, "orion fecha todos os programas", .95), (3, "sim", 1)],
        ["Não tinha nada aberto para fechar, Senhor."], ambiente={"FAKE_PKILL": "1"})
cenario("fecha tudo -> não", [(1, "orion fecha tudo", .95), (3, "não", 1)], ["Cancelado, Senhor. Nada foi fechado."],
        log_nao_tem=["pkill"])
cenario("fecha tudo (dry-run)", [(1, "orion fecha tudo", .95), (3, "sim", 1)],
        [f"Simulação, Senhor. Eu fecharia {TODOS}."], dry=True, log_nao_tem=["pkill"])
LISTA_DE_VERDADE = dict(I.rotina.FECHAR_TUDO)
cenario("fecha tudo nunca fecha o terminal nem o Orion (mesmo na lista)", [(1, "orion fecha tudo", .95), (3, "sim", 1)],
        ["Fechei o VS Code, Senhor."], saida=["🛡 cosmic-term está protegido", "🛡 python3 está protegido"],
        antes=lambda: (I.rotina.FECHAR_TUDO.clear(), I.rotina.FECHAR_TUDO.update(
            {"o terminal": "cosmic-term", "o Orion": "python3", "a sessão": "cosmic-session", "o VS Code": "code"})),
        depois=lambda ir: (I.rotina.FECHAR_TUDO.clear(), I.rotina.FECHAR_TUDO.update(LISTA_DE_VERDADE)),
        log_tem=["FAKE pkill -TERM -o -x code"], log_nao_tem=["cosmic-term", "python3", "cosmic-session"])
cenario("emendado: pausa e fecha tudo (a pausa roda, o fecha tudo pergunta)",
        [(1, "orion pausa e fecha tudo", .95), (3, "não", 1)],
        ["Música pausada, Senhor. Fechar tudo:", "Cancelado"], log_tem=["Player.Pause"], log_nao_tem=["pkill"])

# ---- 12. grava a tela ----
VIDEOS = os.path.join(os.environ["HOME"], "Videos")


def para_de_gravar(ir):
    ir.ouviu([(w, .95) for w in "orion para de gravar".split()])
    assert not I.pc.gravando()


def grava_e_para(ir):
    import shutil
    shutil.rmtree(VIDEOS, ignore_errors=True)
    ir.ouviu([(w, .95) for w in "orion grava a tela".split()])
    assert I.pc.gravando(), "não começou a gravar"
    video = I.pc._gravacao["arquivo"]
    assert os.path.dirname(video) == VIDEOS and os.path.basename(video).startswith("Tela "), video
    ir.ouviu([(w, .95) for w in "orion grava a tela".split()])
    para_de_gravar(ir)
    assert os.path.exists(video), f"o vídeo não foi salvo: {video}"


teste("grava a tela -> para de gravar: SIGINT e salva em Vídeos", grava_e_para,
      log_tem=["gpu-screen-recorder -w portal -restore-portal-session yes -f 30 -o " + VIDEOS + "/Tela ",
               "gpu-screen-recorder: SIGINT, salvo"], log_nao_tem=["SIGTERM"])
cenario("grava a tela: o que ele fala", [(1, "orion grava a tela", .95), (2, "orion grava a tela", .95),
                                         (3, "orion para de gravar", .95)],
        ["Gravando a tela, Senhor. Na janela que abriu, escolha a tela. Para terminar, diga: Orion, para de gravar.",
         "Senhor, já estou gravando a tela.",
         "Gravação de menos de um minuto salva na pasta Videos, Senhor. O nome tem a data e a hora."])
teste("grava a tela pelo Flatpak: o SIGINT vai pro gravador dentro da caixa de areia", grava_e_para,
      sem=["gpu-screen-recorder"], ambiente={"FAKE_FLATPAKS": "com.dec05eba.gpu_screen_recorder"},
      log_tem=["flatpak run --command=gpu-screen-recorder com.dec05eba.gpu_screen_recorder -w portal",
               "gpu-screen-recorder: SIGINT, salvo"], log_nao_tem=["SIGTERM"])
cenario("grava a tela sem o gravador: avisa como instalar", [(1, "orion grava a tela", .95)],
        ["Senhor, falta o gravador de tela."], saida=["flatpak install flathub com.dec05eba.gpu_screen_recorder"],
        sem=["gpu-screen-recorder"])
cenario("grava a tela: o gravador não começou", [(1, "orion grava a tela", .95)],
        ["Senhor, o gravador de tela não conseguiu começar."], ambiente={"FAKE_GSR_FALHA": "1"},
        depois=lambda ir: _igual(I.pc.gravando(), False))
cenario("para de gravar sem gravação", [(1, "orion para de gravar", .95)], ["Senhor, não estou gravando a tela."])

# ============================ MICROFONE LIMPO ============================
PAREC = ["parec", "--format=s16le", "--rate=16000", "--channels=1", "--latency-msec=100"]
PADRAO = "37\talsa_input.pci-0000_00_1f.3.analog-stereo\tPipeWire\ts32le 2ch 48000Hz\tSUSPENDED\n"
LIMPO = "38\torion-microfone\tPipeWire\tfloat32le 2ch 48000Hz\tSUSPENDED\n"


def comando_do_microfone(fontes, base=PAREC):
    """O comando que o Orion usaria, com estas entradas de som (None = o pactl dá erro)."""
    if fontes is None:
        with contextlib.suppress(FileNotFoundError):
            os.remove(os.path.join(FAKES, "fontes"))
    else:
        arquivo("fontes", fontes)
    mic = I.Microfone.__new__(I.Microfone)  # sem abrir o parec de verdade
    mic.cmd = list(base)
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        cmd = mic.comando()
    return cmd, saida.getvalue()


cmd, saida = comando_do_microfone(PADRAO + LIMPO)
conferir("microfone limpo: o parec lê o orion-microfone",
         [] if cmd == PAREC + ["--device=orion-microfone"] and "Microfone limpo" in saida else [f"{cmd} {saida!r}"])
cmd, saida = comando_do_microfone(PADRAO)
conferir("sem o filtro: microfone padrão, sem aviso", [] if cmd == PAREC and not saida else [f"{cmd} {saida!r}"])
cmd, _ = comando_do_microfone(PADRAO + LIMPO.replace("orion-microfone", "orion-microfone-velho"))
conferir("nome só parecido não vale", [] if cmd == PAREC else [str(cmd)])
cmd, _ = comando_do_microfone(None)
conferir("pactl com erro: microfone padrão", [] if cmd == PAREC else [str(cmd)])
ARECORD = ["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", "-t", "raw"]
cmd, _ = comando_do_microfone(PADRAO + LIMPO, base=ARECORD)
conferir("com arecord: não mexe no comando", [] if cmd == ARECORD else [str(cmd)])
os.remove(os.path.join(FAKES, "fontes"))


# =============================== GRAMÁTICA ===============================
class ModeloFalso:  # conhece todas as palavras
    def vosk_model_find_word(self, palavra):
        return 0


g = frases.montar_gramatica(ModeloFalso(), PL)
faltando = [c for c in frases.COMANDOS if c not in g or f"orion {c}" not in g]
conferir("gramática tem todas as frases (com e sem 'orion')", [f"faltou: {faltando}"] if faltando else [])
conferir("gramática tem os conectores ('e', 'depois', 'em seguida'...)",
         [f"faltou: {c}" for c in frases.CONECTORES if c not in g])
acoes = I.Orion(PL).acoes()
sem_acao = sorted({a for a, _ in frases.COMANDOS.values()} - set(acoes))
conferir("toda frase leva a uma ação que existe", [f"sem ação: {sem_acao}"] if sem_acao else [])
gc = frases.gramatica_confirmacao(ModeloFalso())
esperado = set(["orion", "[unk]"] + frases.SIM + frases.NAO + frases.ISCAS
               + [f"{w} {r}" for w in ("orion",) for r in frases.SIM + frases.NAO])
conferir("gramática da confirmação: só sim, não, iscas e 'orion'", [] if set(gc) == esperado else [f"veio: {gc}"])
iscas_que_confirmam = [i for i in frases.ISCAS if frases.resposta(frases.normalizar(i).split())]
conferir("nenhuma isca confirma nada", [f"confirmam: {iscas_que_confirmam}"] if iscas_que_confirmam else [])
cenario("isca na confirmação cancela ('cinco' não é 'sim')", [(1, "orion reiniciar", .95), (3, "cinco", 1)],
        ["Cancelado, Senhor. O computador continua ligado."], log_nao_tem=["desligar-hacker", "systemctl"])
# Palavras que soam como "sim" ou "não" fazem a confirmação errar: nenhuma frase pode ter elas
PARECIDAS = {"cem", "sem", "assim", "nao e", "mao", "pao"}
perigosas = sorted({p for c in frases.COMANDOS for p in frases.normalizar(c).split() if p in PARECIDAS})
com_isso = [c for c in frases.COMANDOS if "isso" in c.split()]
conferir("nenhuma frase com 'isso' (roubava o 'Íris' dito sozinho)", [f"tem: {com_isso}"] if com_isso else [])
conferir("nenhuma palavra parecida com 'sim' na gramática", [f"tem: {perigosas}"] if perigosas else [])

modelo_dir = os.path.join(os.path.dirname(AQUI), "modelo")
try:
    from vosk import Model, SetLogLevel
    SetLogLevel(-1)
    modelo = Model(modelo_dir) if os.path.isdir(modelo_dir) else None
except ImportError:
    modelo = None
if modelo:
    desconhecidas = [c for c in [frases.WAKE] + list(frases.COMANDOS) + frases.SIM + frases.NAO + frases.ISCAS
                     + frases.CONECTORES + frases.PARAR + frases.frases_da_playlist("principal")
                     if any(modelo.vosk_model_find_word(p) == -1 for p in c.split())]
    conferir("o modelo Vosk conhece todas as palavras das frases",
             [f"o modelo não conhece: {desconhecidas}"] if desconhecidas else [])
else:
    print("⏭  sem a pasta modelo/ ou sem o vosk: pulei o teste das palavras do modelo")


def ouvido_de_parar(audio, taxa):
    """Passa um áudio (Kokoro) pela gramática de parar, bloco a bloco, igual à Escuta. Devolve o que parou."""
    import numpy as np
    from vosk import KaldiRecognizer
    x = np.interp(np.linspace(0, len(audio) - 1, int(len(audio) * 16000 / taxa)), np.arange(len(audio)), audio)
    x = np.concatenate([np.zeros(8000), x / (np.abs(x).max() + 1e-9) * 0.9, np.zeros(16000)])
    dados = (x * 32000).astype("<i2").tobytes()
    rec = KaldiRecognizer(modelo, 16000, json.dumps(frases.gramatica_parar(modelo), ensure_ascii=False))
    rec.SetWords(True)
    for i in range(0, len(dados), 4000):
        if rec.AcceptWaveform(dados[i:i + 4000]):
            itens = I.ler_resultado(rec.Result())
            if frases.pede_parar(itens, I.CONFIANCA_PARAR):
                return " ".join(p for p, _ in itens)
    return None


kokoro = voz.voz_kokoro() if modelo else None
if kokoro:
    proprias = ["Não achei o Spotify instalado, Senhor.", "Não entendi, Senhor.", "Pode falar, Senhor.",
                "Música pausada e abrindo o Gocine, Senhor.", I.conversa.RESUMO_AJUDA]
    erros = [f"{f[:40]!r} -> {p}" for f in proprias
             if (p := ouvido_de_parar(*kokoro.create(f, voice=voz.VOZ_KOKORO, speed=1.0, lang="pt-br")))]
    conferir("interromper: a voz do próprio Orion (sem filtro de eco) não faz ele se calar", erros)
    erros = [f"{f!r} não parou" for f in ("chega", "já entendi", "pode parar")
             if not ouvido_de_parar(*kokoro.create(f, voice="pf_dora", speed=1.0, lang="pt-br"))]
    conferir("interromper: outra voz falando 'chega', 'já entendi', 'pode parar' faz ele se calar", erros)
else:
    print("⏭  sem o modelo ou sem a Kokoro: pulei o teste de interromper com voz de verdade")

# ======================= INTERROMPER A VOZ (1.3) =======================
class EscutaFalsa:
    """Diz 'parar' na n-ésima vez que é consultada (como se você falasse 'chega' no meio)."""

    def __init__(self, parar_na):
        self.parar_na, self.vezes, self.inicios = parar_na, 0, 0

    def inicio(self):
        self.inicios += 1

    def ouviu_parar(self):
        self.vezes += 1
        time.sleep(0.05)
        return self.vezes >= self.parar_na


def interromper_tocar():
    wav = os.path.join(FAKES, "fala-teste.wav")
    with open(wav, "wb") as f:
        f.write(b"RIFF")
    voz.escuta = EscutaFalsa(parar_na=3)
    os.environ["FAKE_PAPLAY_DEMORA"] = "5"
    try:
        inicio = time.monotonic()
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            voz._tocar("paplay", wav, 5)
        demorou = time.monotonic() - inicio
    finally:
        os.environ.pop("FAKE_PAPLAY_DEMORA")
        escuta, voz.escuta = voz.escuta, None
    assert demorou < 2, f"a voz não parou: levou {demorou:.1f} s (a fala tinha 5 s)"
    assert escuta.inicios == 1 and voz._calado, "não marcou que você mandou parar"
    assert "parei de falar" in saida.getvalue()
    FALAS.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        voz.falar("Resto da resposta, Senhor.")
    assert FALAS == [], "falou o resto da resposta depois do 'chega'"
    voz.liberar()
    with contextlib.redirect_stdout(io.StringIO()):
        voz.falar("Próxima resposta, Senhor.")
    assert FALAS == ["Próxima resposta, Senhor."], "ficou calado pra sempre"


def sem_escuta_toca_tudo():
    wav = os.path.join(FAKES, "fala-teste.wav")
    os.environ["FAKE_PAPLAY_DEMORA"] = "0.3"
    try:
        inicio = time.monotonic()
        voz._tocar("paplay", wav, 1)
        assert time.monotonic() - inicio >= 0.3, "cortou a fala sem ninguém pedir"
    finally:
        os.environ.pop("FAKE_PAPLAY_DEMORA")
    assert not voz._calado


def acao_continua(ir):
    """'Chega' no meio do 'Modo estudo, Senhor...': a voz para, mas o modo estudo abre tudo do mesmo jeito."""
    def dizer_e_ouvir_chega(texto):
        FALAS.append(texto)
        voz._calado = True
    voz._dizer = dizer_e_ouvir_chega
    try:
        ir.ouviu([(w, .95) for w in "orion modo estudo".split()])
    finally:
        voz._dizer = dizer_falso
        voz.liberar()
    assert len(FALAS) == 1, f"continuou falando depois do 'chega': {FALAS}"


class RecFalso:
    """Reconhecedor falso: cada bloco de áudio entrega o próximo resultado da lista."""

    def __init__(self, resultados):
        self.resultados = list(resultados)

    def Reset(self):
        pass

    def AcceptWaveform(self, dados):
        return bool(self.resultados)

    def Result(self):
        return json.dumps({"result": [{"word": p, "conf": c} for p, c in self.resultados.pop(0)]})


class FonteFalsa:
    def descartar(self):
        pass

    def pegar(self, espera):
        return b"\0" * 4000


def escuta_com(resultado):
    e = I.Escuta(FonteFalsa(), RecFalso([resultado]))
    e.inicio()
    with contextlib.redirect_stdout(io.StringIO()):
        return e.ouviu_parar()


def escuta_decide():
    for frase in frases.PARAR:
        assert escuta_com([(p, .95) for p in frases.normalizar(frase).split()]), f"não parou com {frase!r}"
    assert escuta_com([("orion", .4), ("ja", .9), ("entendi", .9)]), "'Orion, já entendi' não parou"
    assert not escuta_com([("ta", .9), ("bom", .5)]), "parou com um 'tá bom' mal ouvido"
    assert not escuta_com([("tudo", .95), ("bem", .95)]), "parou com uma isca"
    assert not escuta_com([("ta", .95), ("bom", .95), ("senhor", .9)]), "parou com uma frase maior"
    assert not escuta_com([("silencio", .95)]), "'silêncio' é o mudo, não o parar"


teste("interromper: a voz para na hora e o resto da resposta não sai", lambda ir: interromper_tocar())
teste("interromper: sem ninguém pedir, a fala toca até o fim", lambda ir: sem_escuta_toca_tudo())
teste("interromper: a ação continua (o modo estudo abre tudo)", acao_continua, log_tem=ESTUDO)
teste("interromper: só as frases de parar inteiras e bem ouvidas", lambda ir: escuta_decide())
gp = frases.gramatica_parar(ModeloFalso())
iscas_de_parar = {p for f in frases.PARAR for p in frases.normalizar(f).split()} & \
                 {p for f in gp if f not in frases.PARAR and " " not in f for p in [frases.normalizar(f)]}
conferir("gramática de parar: frases de parar + iscas que não são palavras de parar",
         [f"faltou: {p}" for p in frases.PARAR if p not in gp] + [f"isca que é palavra de parar: {iscas_de_parar}"] * bool(iscas_de_parar))

# ============================== VOZ DE VERDADE ==============================
antes = len(os.listdir(os.path.join(FAKES, "falas"))) if os.path.isdir(os.path.join(FAKES, "falas")) else 0
with contextlib.redirect_stdout(io.StringIO()):
    DIZER_DE_VERDADE("Teste de voz, Senhor.")
depois = len(os.listdir(os.path.join(FAKES, "falas"))) if os.path.isdir(os.path.join(FAKES, "falas")) else 0
conferir(f"a voz gerou áudio ({'Kokoro' if voz.voz_kokoro() else 'espeak-ng'})",
         [] if depois > antes else ["nenhuma fala foi gerada (a Kokoro ou o espeak-ng estão instalados?)"])

falhas = [n for n, e in resultados if e]
print(f"\nRESULTADO: {len(resultados) - len(falhas)} de {len(resultados)} passaram"
      + (f" | FALHARAM: {falhas}" if falhas else ""))
sys.exit(1 if falhas else 0)
