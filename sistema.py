"""
Sistema: desligar, reiniciar, bloquear, suspender, telas (pelos scripts do dotfiles) e abrir sites.
"""

import os
import shutil
import subprocess

import musica
import tempos
from ajustes import DOTFILES, SITE_FILMES
from voz import falar

CANCELOU = 77             # código que o desligar-hacker.sh devolve quando você cancela a barra

# Opção de tela -> o que o Orion fala. O nome da opção é o do escolher-telas.sh.
TELAS = {
    "espelhar": "Espelhando as telas, Senhor.",
    "estender": "Estendendo as telas, Senhor.",
    "notebook": "Deixando só a tela do notebook, Senhor.",
    "monitor": "Deixando só o monitor, Senhor.",
}


def abrir(cmd, pasta=None):
    """Abre um programa em segundo plano (o Orion não espera ele fechar). None se não deu."""
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True, cwd=pasta)
        tempos.marcar("efeito")
        return proc
    except OSError as e:
        print(f"⚠ não consegui abrir {cmd[0]}: {e}")
        return None


# ------------------------- DOTFILES (Super+End e Super+P) -------------------------
def script_dotfiles(nome):
    """Caminho de um script do atalhos-do-sistema/ do dotfiles, ou None se não existir."""
    caminho = os.path.join(DOTFILES, "atalhos-do-sistema", nome)
    return caminho if os.path.isfile(caminho) else None


# Desligar e reiniciar: o que o Orion fala e o comando de verdade
ENERGIA = {
    "desligar": {"fala": "Desligando o computador, Senhor.", "faria": "desligaria", "cmd": ["systemctl", "poweroff"]},
    "reiniciar": {"fala": "Reiniciando o computador, Senhor.", "faria": "reiniciaria", "cmd": ["systemctl", "reboot"]},
}


def com_barra(acao, dry_run):
    """Abre a mesma barra do Super+End antes de desligar ou reiniciar, sem falar nada antes (a barra é o aviso).
    Cancelar (Esc ou botão) não faz nada."""
    e = ENERGIA[acao]
    script = script_dotfiles("desligar-hacker.sh")
    if not script:  # sem o dotfiles: do jeito simples
        print(f"⚠ não achei o desligar-hacker.sh em {DOTFILES}: sem a barra")
        if dry_run:
            print(f"🧪 [dry-run] aqui eu rodaria: {' '.join(e['cmd'])}  (NÃO executado)")
            falar(f"Simulação, Senhor. Eu {e['faria']} agora, sem a barra.")
            return
        falar(e["fala"])
        subprocess.run(e["cmd"])
        return
    if dry_run:
        print(f"🧪 [dry-run] a barra de {acao} aparece com DRY_RUN=1: o script não executa nada")
        env = dict(os.environ, DRY_RUN="1")       # o próprio script não desliga no modo teste
    else:
        env = None
    # desligar: o script já desliga por padrão. Reiniciar: o comando vai depois do --barra
    cmd = ["bash", script, "--barra"] + ([] if acao == "desligar" else e["cmd"])
    print(f"🖥 abrindo a barra: {' '.join(cmd[1:])}")
    try:
        codigo = subprocess.run(cmd, env=env).returncode
    except OSError:
        codigo = None
    if codigo == CANCELOU:
        print("❌ barra cancelada: o computador continua ligado")
        falar("Cancelado, Senhor. O computador continua ligado.")
    elif dry_run:
        falar("Simulação concluída, Senhor. O computador continua ligado.")
    elif codigo is None:  # nem conseguiu abrir o script: do jeito simples
        subprocess.run(e["cmd"])


def desligar(dry_run):
    com_barra("desligar", dry_run)


def reiniciar(dry_run):
    com_barra("reiniciar", dry_run)


def _rodar(cmd):
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def bloquear(dry_run, falando=True):
    """Tranca a tela (a mesma tela de senha do COSMIC). Não fecha nada."""
    if dry_run:
        print("🧪 [dry-run] aqui eu rodaria: loginctl lock-session  (NÃO executado)")
        falar("Simulação, Senhor. Eu bloquearia a tela agora.")
        return True
    if falando:
        falar("Bloqueando a tela, Senhor.")
    ok = _rodar(["loginctl", "lock-session"]) or _rodar(["loginctl", "lock-sessions"])
    print(f"🔒 bloquear: {'ok' if ok else 'falhou'}")
    if not ok:
        falar("Senhor, não consegui bloquear a tela.")
    return ok


def suspender(dry_run, pausar_musica=True):
    """Pausa a música e suspende na hora (o PC dorme; a tecla ou o mouse acordam). Não fala antes nem depois:
    o systemctl volta antes do PC dormir, e uma fala gerada agora só ia tocar quando ele acordasse.
    A tela tranca antes de dormir: o bloqueio do COSMIC segura a suspensão (inibidor do logind) até aparecer."""
    if dry_run:
        print("🧪 [dry-run] aqui eu rodaria: systemctl suspend  (NÃO executado)")
        falar("Simulação, Senhor. Eu suspenderia agora.")
        return True
    if pausar_musica:
        musica.pausar(falando=False)
    ok = _rodar(["systemctl", "suspend"])
    if not ok:
        falar("Senhor, não consegui suspender.")
    return ok


def mudar_telas(opcao, dry_run, falando=True):
    """Espelhar, estender, só notebook ou só monitor, com o mesmo script do Super+P."""
    script = script_dotfiles("escolher-telas.sh")
    if not script:
        print(f"⚠ não achei o escolher-telas.sh em {DOTFILES}")
        falar("Senhor, não achei o script de telas do dotfiles.")
        return
    if falando:
        falar(TELAS[opcao])
    env = dict(os.environ, DRY_RUN="1") if dry_run else None
    tempos.marcar("efeito")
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
    abrir(["xdg-open", url])  # abre antes de falar: o navegador carrega enquanto ele fala
    print(f"🌐 abrindo {url}")
    if fala:
        falar(fala)
    return True


def comando_app(app):
    """O programa do app (se estiver no PATH) ou o Flatpak dele. None se não achou."""
    if app.get("cmd") and shutil.which(app["cmd"][0]):
        return list(app["cmd"])
    if app.get("flatpak") and shutil.which("flatpak") and subprocess.run(
            ["flatpak", "info", app["flatpak"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        return ["flatpak", "run", app["flatpak"]]
    return None


def abrir_app(app, cmd=None):
    """Abre um app da lista APPS do ajustes.py. cmd = o comando já achado (VS Code, Spotify, Minecraft)."""
    cmd = cmd or comando_app(app)
    if not cmd:
        falar(f"Senhor, não achei {app['nome']} instalado.")
        return False
    print(f"🚀 {' '.join(cmd)}")
    falar(f"Abrindo {app['nome']}, Senhor.")
    return abrir(cmd) is not None


# --------------------------- DITADO (digitar o que você fala) ---------------------------
def digitador():
    """O programa que digita no Wayland do COSMIC: wtype (o melhor: digita acento) ou ydotool."""
    for programa in ("wtype", "ydotool"):
        if shutil.which(programa):
            return programa
    return None


def digitar(texto):
    """Digita o texto onde estiver o cursor. Só letras e espaços: NUNCA aperta Enter, Tab nem atalho."""
    texto = "".join(c for c in texto if c.isprintable()).lstrip("-")
    if not texto.strip():
        return True
    programa = digitador()
    if not programa:
        return False
    cmd = ["wtype", texto] if programa == "wtype" else ["ydotool", "type", texto]
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def abrir_filmes():
    """Abre o site de filmes e séries (SITE_FILMES)."""
    abrir_site(SITE_FILMES, "Abrindo o Gocine, Senhor.")
