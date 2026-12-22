"""
Estudo e código: modo estudo, pomodoro, projetos, status do git, leitura em inglês e palavra do dia.
"""

import json
import math
import os
import random
import re
import shutil
import socket
import subprocess
import threading
import time
from datetime import date

import musica
import sistema
from ajustes import (CODE_CMD, DOTFILES, LIMITE_LEITURA, NOME, PALAVRAS, PASTA, PASTA_PROJETOS, PLAYLIST_ESTUDO,
                     POMODORO_FOCO, POMODORO_PAUSA, POMODORO_PAUSA_LONGA, PORTA_SERVIDOR, PROJETOS, SITE_ESTUDO,
                     SITE_NOTION, TRILHAS)
from contador import Temporizador
from relogio import extenso
from voz import apitar, falar, falar_ingles, ler


def quantos(n, singular, plural):
    """(3, 'arquivo', 'arquivos') -> 'três arquivos'."""
    return f"{extenso(n) if n <= 100 else n} {singular if n == 1 else plural}"


def nome_falado(nome):
    """'organize me' -> 'Organize Me' (do jeito que o Orion fala)."""
    return nome.title()


# ------------------------------- VS CODE -------------------------------
def comando_vscode():
    if CODE_CMD:
        return CODE_CMD
    if shutil.which("code"):
        return ["code"]
    if shutil.which("flatpak") and subprocess.run(["flatpak", "info", "com.visualstudio.code"],
                                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        return ["flatpak", "run", "com.visualstudio.code"]
    if shutil.which("codium"):
        return ["codium"]
    return None


def abrir_vscode(pasta=None):
    cmd = comando_vscode()
    if not cmd:
        falar("Senhor, não achei o VS Code instalado.")
        return False
    print(f"🚀 {' '.join(cmd)} {pasta or ''}")
    return sistema.abrir(cmd + ([pasta] if pasta else [])) is not None


# ------------------------------ MODO ESTUDO ------------------------------
def modo_estudo(dry_run, trilha=None):
    """Estende as telas, abre o Notion e o freeCodeCamp e toca a PLAYLIST_ESTUDO. Sem VS Code.
    trilha = uma chave do TRILHAS ("java"): o freeCodeCamp abre direto nela."""
    def preparar():  # telas e sites ENQUANTO ele fala (antes: só depois da fala, uns 5 s parado)
        sistema.mudar_telas("estender", dry_run, falando=False)
        sistema.abrir_site(SITE_NOTION, None)
        sistema.abrir_site(TRILHAS[trilha]["url"] if trilha in TRILHAS else SITE_ESTUDO, None)
    acoes = threading.Thread(target=preparar, name="modo-estudo", daemon=True)
    acoes.start()
    if trilha in TRILHAS:
        falar(f"Modo estudo de {TRILHAS[trilha]['nome']}, Senhor. Estendendo as telas, abrindo o Notion, "
              "a trilha no freeCodeCamp e um lo-fi.")
    else:
        falar("Modo estudo, Senhor. Estendendo as telas, abrindo o Notion, o freeCodeCamp e um lo-fi.")
    acoes.join(timeout=90)  # o script de telas tem prazo de 60 s
    musica.tocar({"nome": "lo-fi de estudo", "uri": PLAYLIST_ESTUDO})  # sempre esta, nunca a do playlists.json
    falar(f"Bons estudos, Senhor. Se quiser foco cronometrado, diga {NOME}, pomodoro.")


# ------------------------------- POMODORO -------------------------------
class Pomodoro:
    """25 min de foco, 5 de pausa (15 depois de 4 focos), falando cada troca. Cada fase é um Temporizador
    (contador.py): o pausar, o continuar, a janela e a suspensão são os mesmos do contador."""

    def __init__(self, relogio, janelas=None):
        self.relogio = relogio
        self.janelas = janelas    # Janelas do contador.py (None = sem janela)
        self.fase = None          # None, "foco" ou "pausa"
        self.focos = 0            # qual foco da volta de 4 ("FOCO 2 de 4")
        self.feitos = 0           # focos terminados
        self.tempo = None         # o Temporizador da fase atual
        self.janela = None

    def _comecar(self, fase, minutos, ao_acabar):
        self._fechar_janela()
        self.fase = fase
        self.tempo = Temporizador(self.relogio, "pomodoro", minutos * 60, ao_acabar)
        if self.janelas:
            tempo = self.tempo
            self.janela = self.janelas.abrir("POMODORO", tempo, lambda: self._linhas(tempo),
                                             lambda: self._fechado_na_janela(tempo))

    def _linhas(self, tempo):
        cima = f"FOCO {self.focos} de 4" if self.fase == "foco" else "PAUSA"
        if tempo.estado == "pausado":
            return cima, "PAUSADO · Continuar retoma"
        return cima, "rodando · Cancelar encerra"

    def _fechar_janela(self):
        janela, self.janela = self.janela, None
        if janela:
            janela.fechar()

    def iniciar(self):
        if self.fase:
            falar(f"O pomodoro já está rodando, Senhor. {self.falta()}")
            return
        self.focos = self.feitos = 0
        self._foco(primeiro=True)

    def _foco(self, tempo=None, dormiu=False, primeiro=False):
        self.focos = self.focos % 4 + 1 if not primeiro else 1
        self._comecar("foco", POMODORO_FOCO, self._fim_do_foco)
        print(f"🍅 foco {self.focos}: {POMODORO_FOCO} min")
        if primeiro:
            falar(f"Pomodoro iniciado, Senhor. {quantos(POMODORO_FOCO, 'minuto', 'minutos').capitalize()} de foco. "
                  "Bom trabalho.")
        else:
            apitar()
            sono = "Passou enquanto o computador dormia. " if dormiu else ""
            falar(f"A pausa acabou, Senhor. {sono}Mais {quantos(POMODORO_FOCO, 'minuto', 'minutos')} de foco.")

    def _fim_do_foco(self, tempo=None, dormiu=False):
        longa = self.focos % 4 == 0
        minutos = POMODORO_PAUSA_LONGA if longa else POMODORO_PAUSA
        self.feitos += 1
        self._comecar("pausa", minutos, self._foco)
        print(f"☕ pausa: {minutos} min")
        apitar()
        extra = f"Você completou {quantos(self.feitos, 'foco', 'focos')}. " if longa else ""
        sono = "Passou enquanto o computador dormia. " if dormiu else ""
        falar(f"Fim do foco, Senhor. {sono}{extra}{quantos(minutos, 'minuto', 'minutos').capitalize()} de pausa. "
              "Levanta, bebe água.")

    def parar(self):
        if not self.fase:
            falar("Senhor, não tem pomodoro rodando.")
            return
        self.tempo.cancelar()
        self._fechar_janela()
        self.fase = None
        falar(f"Pomodoro encerrado, Senhor. Você completou {quantos(self.feitos, 'foco', 'focos')}.")

    def pausar(self):
        if not self.fase:
            falar("Senhor, não tem pomodoro rodando.")
        elif not self.tempo.pausar():
            falar("O pomodoro já está pausado, Senhor.")
        else:
            falar(f"Pomodoro pausado, Senhor. {self._resto()}.")

    def continuar(self):
        if not self.fase:
            falar("Senhor, não tem pomodoro rodando.")
        elif not self.tempo.continuar():
            falar("O pomodoro não está pausado, Senhor.")
        else:
            falar(f"Continuando o pomodoro, Senhor. {self._resto()}.")

    def _fechado_na_janela(self, tempo):
        """Você fechou a janela (thread da janela): encerra, e o Orion avisa quando estiver livre."""
        if tempo is self.tempo and tempo.cancelar():
            self.fase = None
            self.janela = None
            self.relogio.avisar(f"Pomodoro encerrado, Senhor. A janela foi fechada. "
                                f"Você completou {quantos(self.feitos, 'foco', 'focos')}.")

    def _resto(self):
        """'Faltam treze minutos de foco' (arredondado pra cima)."""
        minutos = max(1, math.ceil(self.tempo.falta() / 60))
        return f"{'Falta' if minutos == 1 else 'Faltam'} {quantos(minutos, 'minuto', 'minutos')} de {self.fase}"

    def falta(self):
        if not self.fase:
            return "Não tem pomodoro rodando, Senhor."
        pausado = " Ele está pausado." if self.tempo.estado == "pausado" else ""
        return f"{self._resto()}, Senhor.{pausado}"

    def quanto_falta(self):
        falar(self.falta())


# ------------------------------- PROJETOS -------------------------------
_servidor = None  # o servidor local que o Orion abriu (só esse ele pode fechar)


def pasta_do_projeto(nome):
    return os.path.join(PASTA_PROJETOS, os.path.expanduser(PROJETOS[nome]))


def porta_ocupada(porta):
    try:
        with socket.create_connection(("127.0.0.1", porta), timeout=0.2):
            return True
    except OSError:
        return False


def _script_dev(pasta):
    try:
        with open(os.path.join(pasta, "package.json"), encoding="utf-8") as f:
            return "dev" in json.load(f).get("scripts", {})
    except (OSError, ValueError, AttributeError):
        return False


def abrir_projeto(nome):
    """VS Code na pasta + servidor local + navegador."""
    global _servidor
    pasta = pasta_do_projeto(nome)
    if not os.path.isdir(pasta):
        print(f"⚠ não achei {pasta} (mude PROJETOS ou PASTA_PROJETOS no ajustes.py)")
        falar(f"Senhor, não achei a pasta do {nome_falado(nome)}.")
        return
    falar(f"Abrindo o {nome_falado(nome)}, Senhor.")
    abrir_vscode(pasta)
    if _script_dev(pasta):  # projeto com npm: roda num terminal, pra você ver o endereço e os erros
        print("🚀 npm run dev (num terminal)")
        if not sistema.abrir(["cosmic-term", "-e", "bash", "-c", "npm run dev; exec bash"], pasta=pasta):
            falar("Senhor, não consegui abrir o terminal pro servidor.")
        return
    if not porta_ocupada(PORTA_SERVIDOR):
        print(f"🚀 servidor local na porta {PORTA_SERVIDOR}")
        _servidor = sistema.abrir(["python3", "-m", "http.server", str(PORTA_SERVIDOR), "--bind", "127.0.0.1",
                                   "--directory", pasta])
        for _ in range(20):  # espera até 2 s o servidor subir
            if porta_ocupada(PORTA_SERVIDOR):
                break
            time.sleep(0.1)
    sistema.abrir_site(f"http://127.0.0.1:{PORTA_SERVIDOR}/", None)


def parar_servidor():
    global _servidor
    if _servidor and _servidor.poll() is None:
        _servidor.terminate()
        _servidor = None
        falar("Servidor local desligado, Senhor.")
    else:
        falar("Senhor, não tem servidor que eu tenha aberto rodando.")


def abrir_codigo_orion():
    falar("Abrindo o meu código, Senhor.")
    abrir_vscode(PASTA)


# ------------------------------- GIT (só lê) -------------------------------
def repositorios():
    """(nome falado, pasta) dos repositórios conhecidos: PROJETOS, o Orion e o dotfiles."""
    lista = [(nome_falado(n), pasta_do_projeto(n)) for n in PROJETOS] + [(NOME, PASTA), ("dotfiles", DOTFILES)]
    return [(n, p) for n, p in lista if os.path.isdir(os.path.join(p, ".git"))]


def status_git(pasta):
    """{'branch', 'mudados', 'enviar', 'baixar'} ou None. Só LÊ: git status sem travar nada."""
    try:
        r = subprocess.run(["git", "-C", pasta, "status", "--porcelain=v1", "--branch"], capture_output=True,
                           text=True, timeout=10, env=dict(os.environ, GIT_OPTIONAL_LOCKS="0", LC_ALL="C"))
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    linhas = r.stdout.splitlines()
    cabeca = linhas[0] if linhas and linhas[0].startswith("##") else ""
    branch = re.match(r"## (?:No commits yet on )?(\S+?)(?:\.\.\.|\s|$)", cabeca)
    numero = lambda chave: int(m.group(1)) if (m := re.search(rf"{chave} (\d+)", cabeca)) else 0
    return {"branch": branch.group(1) if branch else "?", "mudados": len(linhas) - (1 if cabeca else 0),
            "enviar": numero("ahead"), "baixar": numero("behind")}


def frase_status(nome, st):
    partes = []
    if st["mudados"]:
        partes.append(quantos(st["mudados"], "arquivo mudado", "arquivos mudados"))
    if st["enviar"]:
        partes.append(quantos(st["enviar"], "commit para enviar", "commits para enviar"))
    if st["baixar"]:
        partes.append(quantos(st["baixar"], "commit para baixar", "commits para baixar"))
    branch = "" if st["branch"] in ("main", "master") else f", na branch {st['branch'].split('/')[-1]}"
    if not partes:
        return f"{nome}{branch}: tudo limpo."
    return f"{nome}{branch}: {', '.join(partes[:-1]) + ' e ' + partes[-1] if len(partes) > 1 else partes[0]}."


def status_projetos(qual=None):
    repos = [(n, p) for n, p in repositorios() if qual is None or n.lower() == qual]
    if not repos:
        falar("Senhor, não achei nenhum repositório para olhar.")
        return
    sujos, limpos = [], []
    for nome, pasta in repos:
        st = status_git(pasta)
        if st is None:
            continue
        print(f"📦 {nome} ({pasta}): {st}")
        (sujos if st["mudados"] or st["enviar"] or st["baixar"] else limpos).append(frase_status(nome, st))
    if not sujos and not limpos:
        falar("Senhor, não consegui ler o git.")
    elif not sujos:
        falar("Tudo limpo, Senhor." if qual else "Todos os projetos estão limpos, Senhor.")
    else:
        resto = " O resto está limpo." if limpos and qual is None else ""
        falar(" ".join(sujos) + resto + " É só isso, Senhor.")


# ------------------------------- ONDE EU PAREI -------------------------------
def _git(pasta, *args):
    """Roda um git que só LÊ (sem travar nada). A saída, ou None."""
    try:
        r = subprocess.run(["git", "-C", pasta, *args], capture_output=True, text=True, timeout=10,
                           env=dict(os.environ, GIT_OPTIONAL_LOCKS="0", LC_ALL="C"))
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def ultima_mudanca(pasta):
    """{'quando', 'assunto', 'commit_em', 'mudados'} do repositório: quando mudou por último (o último commit
    ou o arquivo sem commit mais novo). None se não é um repositório git."""
    if not os.path.isdir(os.path.join(pasta, ".git")):
        return None
    log = _git(pasta, "log", "-1", "--format=%ct%x00%s")
    status = _git(pasta, "status", "--porcelain=v1", "-z")
    if status is None:
        return None
    commit_em, assunto = 0, None
    if log and log.strip():
        tempo, _, assunto = log.strip().partition("\0")
        commit_em = int(tempo) if tempo.isdigit() else 0
    arquivos = [e[3:] for e in status.split("\0") if len(e) > 3 and e[2] == " "]
    mexidos = [os.path.getmtime(os.path.join(pasta, a)) for a in arquivos if os.path.exists(os.path.join(pasta, a))]
    return {"quando": max([commit_em] + mexidos), "assunto": assunto, "commit_em": commit_em,
            "mudados": len(arquivos)}


def projetos_com_git():
    """(nome falado, pasta) de cada repositório em PASTA_PROJETOS e no PROJETOS."""
    achados = {}
    for nome in PROJETOS:
        achados[os.path.realpath(pasta_do_projeto(nome))] = nome_falado(nome)
    if os.path.isdir(PASTA_PROJETOS):
        for item in sorted(os.listdir(PASTA_PROJETOS)):
            achados.setdefault(os.path.realpath(os.path.join(PASTA_PROJETOS, item)), item)
    return [(nome, pasta) for pasta, nome in achados.items() if os.path.isdir(os.path.join(pasta, ".git"))]


def tempo_atras(segundos):
    """Há quanto tempo, do jeito que se fala: 'agora há pouco', 'há três horas', 'ontem', 'há cinco dias'."""
    minutos, horas, dias = segundos / 60, segundos / 3600, segundos / 86400
    if minutos < 2:
        return "agora há pouco"
    if horas < 1:
        return f"há {quantos(int(minutos), 'minuto', 'minutos')}"
    if dias < 1:
        return f"há {extenso(int(horas), feminino=True)} {'hora' if int(horas) == 1 else 'horas'}"
    if dias < 2:
        return "ontem"
    return f"há {quantos(int(dias), 'dia', 'dias')}"


def assunto_falado(assunto):
    """'feat(login): tela de login' -> 'tela de login' (o 'feat:' do Conventional Commits não se fala)."""
    return re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", assunto).strip() or assunto


def onde_parei(ultimo=None, agora=time.time):
    """'Orion, onde eu parei?': o projeto mexido por último (ou o último aberto com 'abrir projeto'), aberto
    no VS Code, e a mensagem do último commit. O git só é LIDO."""
    ultimo = ultimo if isinstance(ultimo, dict) else {}
    candidatos = []
    for nome, pasta in projetos_com_git():
        info = ultima_mudanca(pasta)
        if info is None:
            continue
        quando = info["quando"]
        if os.path.realpath(str(ultimo.get("pasta", ""))) == pasta and isinstance(ultimo.get("quando"), (int, float)):
            quando = max(quando, ultimo["quando"])
        candidatos.append((quando, nome, pasta, info))
    if not candidatos:
        print(f"⚠ nenhum repositório git em {PASTA_PROJETOS} (mude PASTA_PROJETOS no ajustes.py)")
        falar("Senhor, não achei nenhum projeto com git na pasta de projetos.")
        return
    _, nome, pasta, info = max(candidatos, key=lambda c: c[0])
    print(f"📍 parou em {nome} ({pasta}): {info}")
    partes = [f"Você parou no {nome}, Senhor."]
    if info["assunto"]:
        partes.append(f"O último commit foi {tempo_atras(agora() - info['commit_em'])}: "
                      f"{assunto_falado(info['assunto'])}.")
    else:
        partes.append("Ele ainda não tem commit.")
    if info["mudados"]:
        partes.append(f"E tem {quantos(info['mudados'], 'arquivo mudado', 'arquivos mudados')} sem commit.")
    falar(" ".join(partes))
    abrir_vscode(pasta)


# --------------------------- LER A ÁREA DE TRANSFERÊNCIA ---------------------------
def area_de_transferencia():
    """O texto copiado (Ctrl+C). None se não tem programa pra ler."""
    for cmd in (["wl-paste", "--no-newline", "--type", "text"], ["xclip", "-o", "-selection", "clipboard"],
                ["xsel", "-bo"]):
        if shutil.which(cmd[0]):
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
            except (OSError, subprocess.TimeoutExpired):
                continue
            if r.returncode == 0:
                return r.stdout
            return ""  # o programa existe, mas não tem texto copiado
    return None


def ler_copiado(ingles, devagar=False):
    texto = area_de_transferencia()
    if texto is None:
        print("⚠ falta o wl-clipboard. Instale com:  sudo apt install wl-clipboard")
        falar("Senhor, falta o programa que lê o texto copiado. O comando está no terminal.")
        return
    texto = " ".join(texto.split())
    if not re.search(r"\w", texto):
        falar("Senhor, não tem texto copiado. Selecione e aperte Control C.")
        return
    if len(texto) > LIMITE_LEITURA:
        falar("O texto é grande, Senhor. Vou ler só o começo.")
        texto = texto[:LIMITE_LEITURA].rsplit(" ", 1)[0]
    print(f"📋 lendo {len(texto)} letras ({'inglês' if ingles else 'português'})")
    ler(texto, ingles=ingles, devagar=devagar)


# ------------------------------ PALAVRA DO DIA ------------------------------
class Palavras:
    """A sua lista de palavras em inglês (palavras.json). Uma por dia, sempre a mesma no mesmo dia."""

    def __init__(self, arquivo=PALAVRAS, hoje=date.today):
        self.arquivo = arquivo
        self.hoje = hoje
        self.ultima = None

    def lista(self):
        try:
            with open(self.arquivo, encoding="utf-8") as f:
                dados = json.load(f)
        except (OSError, ValueError) as e:
            print(f"⚠ não consegui ler {self.arquivo}: {e}")
            return []
        return [p for p in dados if isinstance(p, dict) and p.get("palavra") and p.get("significa")]

    def _falar(self, p, titulo):
        self.ultima = p
        print(f"📖 {p['palavra']} = {p['significa']}")
        falar(f"{titulo}, Senhor.")
        falar_ingles(p["palavra"])
        falar(f"Significa: {p['significa']}.")
        if p.get("exemplo"):
            falar("Por exemplo:")
            falar_ingles(p["exemplo"])

    def do_dia(self):
        lista = self.lista()
        if not lista:
            falar("Senhor, a lista de palavras está vazia.")
            return
        self._falar(lista[self.hoje().toordinal() % len(lista)], "Palavra do dia")

    def outra(self):
        lista = [p for p in self.lista() if p is not self.ultima and p != self.ultima]
        if not lista:
            falar("Senhor, a lista de palavras está vazia.")
            return
        self._falar(random.choice(lista), "Outra palavra")

    def repetir(self):
        if not self.ultima:
            self.do_dia()
            return
        falar_ingles(self.ultima["palavra"], devagar=True)
        if self.ultima.get("exemplo"):
            falar_ingles(self.ultima["exemplo"], devagar=True)
