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
import time
from datetime import date

import musica
import sistema
from ajustes import (CODE_CMD, DOTFILES, LIMITE_LEITURA, NOME, PALAVRAS, PASTA, PASTA_PROJETOS, PLAYLIST_ESTUDO,
                     POMODORO_FOCO, POMODORO_PAUSA, POMODORO_PAUSA_LONGA, PORTA_SERVIDOR, PROJETOS, SITE_ESTUDO)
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
def playlist_estudo(playlists):
    for nome in ("estudo", "estudos", "lofi", "lo fi"):
        if nome in playlists:
            return playlists[nome]
    return {"nome": "lo-fi de estudo", "uri": PLAYLIST_ESTUDO}


def modo_estudo(playlists):
    """VS Code + freeCodeCamp no navegador + lo-fi."""
    falar("Modo estudo, Senhor. Abrindo o VS Code, o freeCodeCamp e um lo-fi.")
    abrir_vscode()
    sistema.abrir_site(SITE_ESTUDO, None)
    musica.tocar(playlist_estudo(playlists))
    falar(f"Bons estudos, Senhor. Se quiser foco cronometrado, diga {NOME}, pomodoro.")


# ------------------------------- POMODORO -------------------------------
class Pomodoro:
    """25 min de foco, 5 de pausa (15 depois de 4 focos), falando cada troca. Usa o relógio do Orion."""

    def __init__(self, relogio):
        self.relogio = relogio
        self.fase = None      # None, "foco" ou "pausa"
        self.focos = 0        # focos começados
        self.fim = 0.0

    def _marcar(self, minutos, funcao):
        self.fim = self.relogio.agora() + minutos * 60
        self.relogio.marcar("pomodoro", self.fim, funcao)

    def iniciar(self):
        if self.fase:
            falar(f"O pomodoro já está rodando, Senhor. {self.falta()}")
            return
        self.focos = 0
        self._foco(primeiro=True)

    def _foco(self, primeiro=False):
        self.fase = "foco"
        self.focos += 1
        self._marcar(POMODORO_FOCO, self._fim_do_foco)
        print(f"🍅 foco {self.focos}: {POMODORO_FOCO} min")
        if primeiro:
            falar(f"Pomodoro iniciado, Senhor. {quantos(POMODORO_FOCO, 'minuto', 'minutos').capitalize()} de foco. "
                  "Bom trabalho.")
        else:
            apitar()
            falar(f"A pausa acabou, Senhor. Mais {quantos(POMODORO_FOCO, 'minuto', 'minutos')} de foco.")

    def _fim_do_foco(self):
        longa = self.focos % 4 == 0
        minutos = POMODORO_PAUSA_LONGA if longa else POMODORO_PAUSA
        self.fase = "pausa"
        self._marcar(minutos, self._foco)
        print(f"☕ pausa: {minutos} min")
        apitar()
        extra = f"Você completou {quantos(self.focos, 'foco', 'focos')}. " if longa else ""
        falar(f"Fim do foco, Senhor. {extra}{quantos(minutos, 'minuto', 'minutos').capitalize()} de pausa. "
              "Levanta, bebe água.")

    def parar(self):
        if not self.fase:
            falar("Senhor, não tem pomodoro rodando.")
            return
        feitos = self.focos - (1 if self.fase == "foco" else 0)
        self.relogio.cancelar("pomodoro")
        self.fase = None
        falar(f"Pomodoro encerrado, Senhor. Você completou {quantos(feitos, 'foco', 'focos')}.")

    def falta(self):
        if not self.fase:
            return "Não tem pomodoro rodando, Senhor."
        minutos = max(1, math.ceil((self.fim - self.relogio.agora()) / 60))
        verbo = "Falta" if minutos == 1 else "Faltam"
        return f"{verbo} {quantos(minutos, 'minuto', 'minutos')} de {self.fase}, Senhor."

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
