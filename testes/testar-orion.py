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


def falar_falso(texto, lembrar_fala=True):
    """No lugar da voz: só guarda o texto (o teste da voz de verdade fica no fim)."""
    print(f"🔊 {texto}")
    FALAS.append(texto)
    if lembrar_fala:
        voz.lembrar(texto)


def falar_ingles_falso(texto, devagar=False):
    print(f"🔊 [en] {texto}")
    voz.lembrar(texto, "en")
    FALAS.append(f"[en{' devagar' if devagar else ''}] {texto}")


FALAR_DE_VERDADE = voz.falar
FALSOS = {"falar": (voz.falar, falar_falso), "falar_ingles": (voz.falar_ingles, falar_ingles_falso)}
for _modulo in list(sys.modules.values()):
    for _nome, (_verdadeira, _falsa) in FALSOS.items():
        if getattr(_modulo, _nome, None) is _verdadeira:
            setattr(_modulo, _nome, _falsa)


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


def no_diagnostico(ir):
    ir.so_ouvir = True
    ir.parcial(PARCIAL)
    assert "set-sink-input-volume" not in log(), "o --ouvir não pode mexer em nada"


def outra_palavra(ir):
    ir.parcial('{"partial": "tocar"}')
    assert "set-sink-input-volume" not in log(), "abaixou sem ouvir 'orion'"


teste("abaixa no 'orion' e devolve no fim do comando", comando_inteiro, falou=["Música pausada, Senhor."])
teste("'orion' sozinho: continua abaixado até o comando", orion_sozinho, falou=["Pode falar, Senhor."])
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
for f in ("modo estudo", "hora de estudar", "vamos estudar"):
    cenario(f, [(1, "orion " + f, .95)],
            ["Modo estudo, Senhor.", "Tocando a playlist lo-fi de estudo, Senhor.", "Bons estudos, Senhor."],
            log_tem=["code", "xdg-open https://www.freecodecamp.org/learn",
                     "OpenUri string:spotify:playlist:56bePllyaTBG06tEazV54v"])
cenario("modo estudo usa a playlist 'estudo' do playlists.json, se tiver", [(1, "orion modo estudo", .95)],
        ["Tocando a playlist estudo, Senhor."],
        antes=lambda: PL.update(estudo={"nome": "estudo", "uri": "spotify:playlist:" + "E" * 22}),
        depois=lambda ir: PL.pop("estudo"))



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
cenario("frase fora da lista", [(1, "orion abrir youtube", .95)], ["Não entendi, Senhor."], log_nao_tem=["xdg-open"])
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
    ir.ouviu([(w, .95) for w in "orion abrir youtube".split()])  # "Não entendi" não conta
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
                     if any(modelo.vosk_model_find_word(p) == -1 for p in c.split())]
    conferir("o modelo Vosk conhece todas as palavras das frases",
             [f"o modelo não conhece: {desconhecidas}"] if desconhecidas else [])
else:
    print("⏭  sem a pasta modelo/ ou sem o vosk: pulei o teste das palavras do modelo")

# ============================== VOZ DE VERDADE ==============================
antes = len(os.listdir(os.path.join(FAKES, "falas"))) if os.path.isdir(os.path.join(FAKES, "falas")) else 0
with contextlib.redirect_stdout(io.StringIO()):
    FALAR_DE_VERDADE("Teste de voz, Senhor.")
depois = len(os.listdir(os.path.join(FAKES, "falas"))) if os.path.isdir(os.path.join(FAKES, "falas")) else 0
conferir(f"a voz gerou áudio ({'Kokoro' if voz.voz_kokoro() else 'espeak-ng'})",
         [] if depois > antes else ["nenhuma fala foi gerada (a Kokoro ou o espeak-ng estão instalados?)"])

falhas = [n for n, e in resultados if e]
print(f"\nRESULTADO: {len(resultados) - len(falhas)} de {len(resultados)} passaram"
      + (f" | FALHARAM: {falhas}" if falhas else ""))
sys.exit(1 if falhas else 0)
