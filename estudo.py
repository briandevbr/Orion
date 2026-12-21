"""
Estudo e código: modo estudo, pomodoro, projetos, status do git, leitura em inglês e palavra do dia.
"""

import json
import math
import os
import shutil
import socket
import subprocess
import time

import musica
import sistema
from ajustes import (CODE_CMD, PASTA, PASTA_PROJETOS, PLAYLIST_ESTUDO, POMODORO_FOCO, POMODORO_PAUSA,
                     POMODORO_PAUSA_LONGA, PORTA_SERVIDOR, PROJETOS, SITE_ESTUDO)
from relogio import extenso
from voz import apitar, falar


def quantos(n, singular, plural):
    """(3, 'arquivo', 'arquivos') -> 'três arquivos'."""
    return f"{extenso(n) if n <= 100 else n} {singular if n == 1 else plural}"


def nome_falado(nome):
    """'organize me' -> 'Organize Me' (do jeito que a Iris fala)."""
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
    falar("Bons estudos, Senhor. Se quiser foco cronometrado, diga Iris, pomodoro.")


# ------------------------------- POMODORO -------------------------------
class Pomodoro:
    """25 min de foco, 5 de pausa (15 depois de 4 focos), falando cada troca. Usa o relógio da Iris."""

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
_servidor = None  # o servidor local que a Iris abriu (só esse ela pode fechar)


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


def abrir_codigo_iris():
    falar("Abrindo o meu código, Senhor.")
    abrir_vscode(PASTA)
