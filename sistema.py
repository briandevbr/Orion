"""
Sistema: desligar e telas (pelos scripts do dotfiles) e abrir sites.
"""

import os
import shutil
import subprocess

from ajustes import DOTFILES, SITE_FILMES
from voz import falar

CANCELOU = 77             # código que o desligar-hacker.sh devolve quando você cancela a barra

# Opção de tela -> o que a Iris fala. O nome da opção é o do escolher-telas.sh.
TELAS = {
    "espelhar": "Espelhando as telas, Senhor.",
    "estender": "Estendendo as telas, Senhor.",
    "notebook": "Deixando só a tela do notebook, Senhor.",
    "monitor": "Deixando só o monitor, Senhor.",
}


def abrir(cmd, pasta=None):
    """Abre um programa em segundo plano (a Iris não espera ele fechar). None se não deu."""
    try:
        return subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True, cwd=pasta)
    except OSError as e:
        print(f"⚠ não consegui abrir {cmd[0]}: {e}")
        return None


# ------------------------- DOTFILES (Super+End e Super+P) -------------------------
def script_dotfiles(nome):
    """Caminho de um script do atalhos-do-sistema/ do dotfiles, ou None se não existir."""
    caminho = os.path.join(DOTFILES, "atalhos-do-sistema", nome)
    return caminho if os.path.isfile(caminho) else None


def desligar(dry_run):
    """Abre a mesma barra DESLIGANDO do Super+End. Cancelar (Esc ou botão) não desliga."""
    script = script_dotfiles("desligar-hacker.sh")
    if not script:  # sem o dotfiles: desliga do jeito simples
        print(f"⚠ não achei o desligar-hacker.sh em {DOTFILES}: desligando sem a barra")
        if dry_run:
            print("🧪 [dry-run] aqui eu rodaria: systemctl poweroff  (NÃO executado)")
            falar("Simulação, Senhor. Eu desligaria agora, sem a barra.")
            return
        falar("Desligando o computador, Senhor.")
        subprocess.run(["systemctl", "poweroff"])
        return
    if dry_run:
        falar("Simulação, Senhor. Vou mostrar a tela de desligar, sem desligar.")
        env = dict(os.environ, DRY_RUN="1")       # o próprio script não desliga no modo teste
    else:
        falar("Desligando o computador, Senhor.")
        env = None
    print(f"🖥 abrindo a barra: {script} --barra")
    try:
        codigo = subprocess.run(["bash", script, "--barra"], env=env).returncode
    except OSError:
        codigo = None
    if codigo == CANCELOU:
        print("❌ barra cancelada: o computador continua ligado")
        falar("Cancelado, Senhor. O computador continua ligado.")
    elif dry_run:
        falar("Simulação concluída, Senhor. O computador continua ligado.")
    elif codigo is None:  # nem conseguiu abrir o script: desliga do jeito simples
        subprocess.run(["systemctl", "poweroff"])


def mudar_telas(opcao, dry_run):
    """Espelhar, estender, só notebook ou só monitor, com o mesmo script do Super+P."""
    script = script_dotfiles("escolher-telas.sh")
    if not script:
        print(f"⚠ não achei o escolher-telas.sh em {DOTFILES}")
        falar("Senhor, não achei o script de telas do dotfiles.")
        return
    falar(TELAS[opcao])
    env = dict(os.environ, DRY_RUN="1") if dry_run else None
    try:
        r = subprocess.run(["bash", script, opcao], env=env, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        falar("Senhor, não consegui mudar as telas.")
        return
    for linha in (r.stdout + r.stderr).splitlines():
        print(f"   {linha}")
    if r.returncode != 0:
        falar("Senhor, não consegui mudar as telas.")


# ------------------------------- SITES -------------------------------
def abrir_site(url, fala):
    """Abre um site no navegador padrão. O endereço vem sempre do código, nunca da voz."""
    if not shutil.which("xdg-open"):
        falar("Senhor, não achei o navegador.")
        return False
    if fala:
        falar(fala)
    abrir(["xdg-open", url])
    print(f"🌐 abrindo {url}")
    return True


def abrir_filmes():
    """Abre o site de filmes e séries (SITE_FILMES)."""
    abrir_site(SITE_FILMES, "Abrindo o Gocine, Senhor.")
