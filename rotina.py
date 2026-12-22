"""
Rotina: modo jogo, modo cinema, "tô saindo" e "bom dia" (horas, data, clima e agenda).
O clima vem do wttr.in (precisa de internet); todo o resto é local.
"""

import json
import shutil
import subprocess
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import timedelta

import musica
import sistema
from ajustes import (AGENDA, CIDADE, CLIMA_URL, FECHAR_NO_MODO_JOGO, FECHAR_TUDO, MINECRAFT_CMD, NOME, SAIR_SUSPENDE,
                     SITE_FILMES)
from relogio import duracao_falada, extenso
from voz import falar, juntar_lista


def _lista_falada(nomes):
    """['VS Code', 'Chrome'] -> 'o VS Code e o Chrome'."""
    nomes = [f"o {n}" for n in nomes]
    return " e ".join([", ".join(nomes[:-1]), nomes[-1]]) if len(nomes) > 1 else nomes[0]


# ------------------------------- MODO JOGO -------------------------------
def comando_minecraft():
    """Descobre o Minecraft: launcher oficial (.deb ou Flatpak), Prism Launcher ou TLauncher."""
    if MINECRAFT_CMD:
        return MINECRAFT_CMD
    if shutil.which("minecraft-launcher"):
        return ["minecraft-launcher"]
    if shutil.which("flatpak"):
        for app in ("com.mojang.Minecraft", "org.prismlauncher.PrismLauncher"):
            if subprocess.run(["flatpak", "info", app], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0:
                return ["flatpak", "run", app]
    for programa in ("prismlauncher", "tlauncher"):
        if shutil.which(programa):
            return [programa]
    return None


def abrir_minecraft(falando=True):
    cmd = comando_minecraft()
    if not cmd:
        falar("Senhor, não achei o Minecraft. Coloque o comando dele em MINECRAFT_CMD, no ajustes.py.")
        return False
    print(f"🎮 {' '.join(cmd)}")
    if falando:
        falar("Abrindo o Minecraft, Senhor.")
    return sistema.abrir(cmd) is not None


def fechar_programas(dry_run, lista=FECHAR_NO_MODO_JOGO):
    """Fecha com calma (SIGTERM no processo principal): o VS Code guarda o que não foi salvo
    e o Chrome oferece reabrir as abas. Devolve os nomes dos que estavam abertos."""
    fechados = []
    for nome, processo in lista.items():
        if dry_run:
            print(f"🧪 [dry-run] aqui eu rodaria: pkill -TERM -o -x {processo}  (NÃO executado)")
            continue
        try:
            achou = subprocess.run(["pkill", "-TERM", "-o", "-x", processo], timeout=5).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            achou = False
        if achou:
            fechados.append(nome)
    return fechados


def modo_jogo(dry_run):
    fechados = fechar_programas(dry_run)
    if dry_run:
        falar(f"Simulação, Senhor. Eu fecharia {_lista_falada(list(FECHAR_NO_MODO_JOGO))}.")
    elif fechados:
        falar(f"Modo jogo, Senhor. Fechei {_lista_falada(fechados)}.")
    else:
        falar("Modo jogo, Senhor. Não tinha nada aberto para fechar.")
    if abrir_minecraft(falando=False):
        falar("Abrindo o Minecraft. Bom jogo, Senhor.")


# ------------------------------ FECHA TUDO ------------------------------
# Nunca fecham, mesmo se estiverem no FECHAR_TUDO: o terminal, o Orion (python), o shell e a sessão.
PROTEGIDOS = {"cosmic-term", "gnome-terminal", "gnome-terminal-server", "kitty", "alacritty", "python", "python3",
              "bash", "zsh", "sh", "systemd", "cosmic-comp", "cosmic-session", "cosmic-panel", "cosmic-launcher",
              "cosmic-greeter", "pipewire", "wireplumber", "pulseaudio", "Xwayland", "dbus-daemon", "parec"}


def fechar_tudo(dry_run):
    """'Orion, fecha tudo' (depois do "sim"): SIGTERM nos apps do FECHAR_TUDO, um por um."""
    lista = {nome: p for nome, p in FECHAR_TUDO.items() if p not in PROTEGIDOS and "orion" not in p.lower()}
    for nome, p in FECHAR_TUDO.items():
        if nome not in lista:
            print(f"🛡 {p} está protegido: não fecho")
    if not lista:
        falar("Senhor, a lista do fecha tudo está vazia.")
        return
    fechados = fechar_programas(dry_run, lista)
    if dry_run:
        falar(f"Simulação, Senhor. Eu fecharia {juntar_lista(lista)}.")
    elif fechados:
        falar(f"Fechei {juntar_lista(fechados)}, Senhor.")
    else:
        falar("Não tinha nada aberto para fechar, Senhor.")


def fechar_app(dry_run, app):
    """'Orion, fecha o Spotify': SIGTERM no processo exato do APPS (pkill -x). Os PROTEGIDOS nunca fecham."""
    nome, processo = app["nome"], app.get("processo")
    if not processo:
        falar(f"Senhor, {nome} eu ainda não sei fechar.")
        return
    if processo in PROTEGIDOS or "orion" in processo.lower():
        print(f"🛡 {processo} está protegido: não fecho")
        falar(f"Senhor, {nome} eu não fecho: está na lista de protegidos.")
        return
    fechou = fechar_programas(dry_run, {nome: processo})
    if dry_run:
        falar(f"Simulação, Senhor. Eu fecharia {nome}.")
    elif fechou:
        falar(f"Fechei {nome}, Senhor.")
    else:
        aberto = "abertas" if nome.startswith("as ") else "abertos" if nome.startswith("os ") else \
            "aberta" if nome.startswith("a ") else "aberto"
        falar(f"{nome[0].upper()}{nome[1:]} não estava{'m' if aberto.endswith('s') else ''} {aberto}, Senhor.")


# ------------------------------ MODO CINEMA ------------------------------
def modo_cinema(dry_run):
    """Pausa a música, deixa só o monitor (Super+P) e abre o site de filmes."""
    musica.pausar(falando=False)
    falar("Modo cinema, Senhor. Música pausada, só o monitor ligado e o Gocine abrindo. Bom filme.")
    sistema.mudar_telas("monitor", dry_run, falando=False)
    sistema.abrir_site(SITE_FILMES, None)


# ------------------------------ TÔ SAINDO / VOLTEI ------------------------------
class Ausencia:
    """'Já volto': pausa a música, TRANCA a tela e, com SAIR_SUSPENDE, suspende (nessa ordem).
    'Voltei': diz quanto tempo você ficou fora (relógio de parede: conta o tempo dormindo) e solta a música de
    novo, se ela estava tocando. impedimento() diz por que não suspender agora (ou None)."""

    def __init__(self, relogio, impedimento=lambda: None):
        self.relogio = relogio
        self.impedimento = impedimento
        self.saiu_em = None
        self.tocava = False

    def sair(self, dry_run):
        self.tocava = musica.tocando()
        if self.tocava:
            musica.pausar(falando=False)
        self.saiu_em = self.relogio.agora()
        motivo = self.impedimento() if SAIR_SUSPENDE else None
        suspende = SAIR_SUSPENDE and motivo is None
        if suspende:  # fala ANTES: depois do suspend, a fala só ia tocar quando ele acordasse
            falar(f"Até mais, Senhor. Vou trancar a tela e suspender. Pra acordar, aperte uma tecla, "
                  f"e depois diga {NOME}, voltei.")
        elif motivo:
            falar(f"Até mais, Senhor. Só vou trancar a tela, sem suspender: {motivo}. "
                  f"Quando voltar, diga {NOME}, voltei.")
        else:
            falar("Até mais, Senhor. Vou trancar a tela, e o monitor apaga sozinho daqui a pouco. "
                  f"Quando voltar, diga {NOME}, voltei.")
        trancou = sistema.bloquear(dry_run, falando=False)
        if not suspende:
            return
        if not trancou:  # nunca suspende com a tela aberta
            falar("Senhor, não consegui trancar a tela, então não suspendi.")
            return
        print("💤 já volto: tela trancada, suspendendo")
        sistema.suspender(dry_run, pausar_musica=False)

    def voltar(self):
        if self.saiu_em is None:
            falar("Bem-vindo, Senhor.")
            return
        fora = duracao_falada(self.relogio.agora() - self.saiu_em)
        self.saiu_em = None
        falar(f"Bem-vindo de volta, Senhor. Você ficou fora {fora}.")
        if self.tocava:
            self.tocava = False
            musica.continuar()


# ------------------------------- DATA E HORA -------------------------------
DIAS_DA_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]


def data_falada(dt):
    """'segunda-feira, vinte e um de dezembro' (dia 1 = 'primeiro')."""
    dia = "primeiro" if dt.day == 1 else extenso(dt.day)
    return f"{DIAS_DA_SEMANA[dt.weekday()]}, {dia} de {MESES[dt.month - 1]}"


# --------------------------------- CLIMA ---------------------------------
_clima = {"quando": 0.0, "dados": None}  # guarda a resposta por 30 min


def buscar_clima():
    """Previsão do wttr.in (JSON). None sem internet. O endereço é fixo: só a CIDADE do ajustes entra nele."""
    if _clima["dados"] and time.time() - _clima["quando"] < 30 * 60:
        return _clima["dados"]
    url = CLIMA_URL.format(cidade=urllib.parse.quote(CIDADE))
    try:
        pedido = urllib.request.Request(url, headers={"User-Agent": "curl/8"})  # o wttr.in responde JSON pro curl
        with urllib.request.urlopen(pedido, timeout=6) as r:
            dados = json.loads(r.read().decode("utf-8"))
        dados["weather"][1]  # confere se veio a previsão de amanhã
    except Exception as e:  # sem internet, site fora do ar, JSON estranho: só avisa
        print(f"⚠ clima: {e}")
        return None
    _clima.update(quando=time.time(), dados=dados)
    return dados


def _descricao(item):
    try:
        return (item.get("lang_pt") or item["weatherDesc"])[0]["value"].strip().lower()
    except (KeyError, IndexError, TypeError):
        return ""


def _chance_de_chuva(dia):
    try:
        return max(int(h.get("chanceofrain", 0)) for h in dia["hourly"])
    except (KeyError, ValueError):
        return 0


def _lugar(dados):
    try:
        return dados["nearest_area"][0]["areaName"][0]["value"]
    except (KeyError, IndexError):
        return ""


def clima_falado(amanha=False):
    """Uma ou duas frases sobre o clima de hoje (ou de amanhã). None sem internet."""
    dados = buscar_clima()
    if not dados:
        return None
    try:
        lugar = _lugar(dados)
        em = f"em {lugar}" if lugar else ""
        dia = dados["weather"][1 if amanha else 0]
        maxima, minima, chuva = dia["maxtempC"], dia["mintempC"], _chance_de_chuva(dia)
        chuva_txt = (f"com {chuva} por cento de chance de chuva" if chuva >= 30 else "sem previsão de chuva")
        if amanha:
            meio_dia = _descricao(dia["hourly"][len(dia["hourly"]) // 2])
            meio_dia = f"{meio_dia}, " if meio_dia else ""
            return f"Amanhã {em}: {meio_dia}máxima de {maxima} e mínima de {minima} graus, {chuva_txt}."
        atual = dados["current_condition"][0]
        agora = _descricao(atual)
        return (f"Agora {em} faz {atual['temp_C']} graus{', ' + agora if agora else ''}. "
                f"Máxima de {maxima} e mínima de {minima}, {chuva_txt}.")
    except (KeyError, IndexError, TypeError) as e:
        print(f"⚠ clima: resposta estranha ({e})")
        return None


def vai_chover(dt):
    dados = buscar_clima()
    if not dados:
        falar("Senhor, não consegui ver o clima agora. Estou sem internet?")
        return
    amanha = dt.hour >= 20  # de noite, pergunta sobre amanhã
    chance = _chance_de_chuva(dados["weather"][1 if amanha else 0])
    quando = "amanhã" if amanha else "hoje"
    if chance >= 60:
        falar(f"Deve chover {quando}, Senhor: {chance} por cento de chance. Leve o guarda-chuva.")
    elif chance >= 30:
        falar(f"Talvez chova {quando}, Senhor: {chance} por cento de chance.")
    else:
        falar(f"Não deve chover {quando}, Senhor.")


# --------------------------------- AGENDA ---------------------------------
def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def agenda_do_dia(dt):
    """Compromissos de uma data (todo dia + dia da semana + datas). None se não tem agenda.json."""
    try:
        with open(AGENDA, encoding="utf-8") as f:
            agenda = json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        print(f"⚠ não consegui ler {AGENDA}: {e}")
        return None
    if not isinstance(agenda, dict):
        return None
    semana = {_sem_acento(k).split("-")[0]: v for k, v in (agenda.get("toda_semana") or {}).items()}
    hoje = _sem_acento(DIAS_DA_SEMANA[dt.weekday()]).split("-")[0]
    itens = list(agenda.get("todo_dia") or []) + list(semana.get(hoje) or [])
    itens += list((agenda.get("datas") or {}).get(dt.strftime("%Y-%m-%d")) or [])
    return [str(i) for i in itens if str(i).strip()]


def _juntar(itens):
    return " e ".join([", ".join(itens[:-1]), itens[-1]]) if len(itens) > 1 else itens[0]


def agenda_falada(dt, quando="hoje"):
    """'Hoje você tem: aula, e prova.' / 'Agenda livre hoje.' / None sem agenda.json."""
    itens = agenda_do_dia(dt)
    if itens is None:
        return None
    if not itens:
        return f"Agenda livre {quando}."
    return f"{quando.capitalize()} você tem: {_juntar(itens)}."


def agenda(dt, amanha=False):
    alvo, quando = (dt + timedelta(days=1), "amanhã") if amanha else (dt, "hoje")
    texto = agenda_falada(alvo, quando)
    if texto is None:
        print(f"💡 crie {AGENDA} (copie o agenda.exemplo.json e escreva os seus compromissos)")
        falar("Senhor, a sua agenda ainda não existe. Copie o arquivo agenda ponto exemplo para agenda ponto json.")
        return
    falar(f"Senhor, {texto[0].lower()}{texto[1:]}")
