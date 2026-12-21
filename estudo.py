"""
Estudo e código: modo estudo, pomodoro, projetos, status do git, leitura em inglês e palavra do dia.
"""

import shutil
import subprocess

import musica
import sistema
from ajustes import CODE_CMD, PLAYLIST_ESTUDO, SITE_ESTUDO
from relogio import extenso
from voz import falar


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
