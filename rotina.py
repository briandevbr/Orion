"""
Rotina: modo jogo, modo cinema, "tô saindo" e "bom dia" (horas, clima e agenda).
"""

import shutil
import subprocess

import musica
import sistema
from ajustes import FECHAR_NO_MODO_JOGO, MINECRAFT_CMD, SITE_FILMES
from relogio import duracao_falada
from voz import falar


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


def fechar_programas(dry_run):
    """Fecha com calma (SIGTERM no processo principal): o VS Code guarda o que não foi salvo
    e o Chrome oferece reabrir as abas. Devolve os nomes dos que estavam abertos."""
    fechados = []
    for nome, processo in FECHAR_NO_MODO_JOGO.items():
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


# ------------------------------ MODO CINEMA ------------------------------
def modo_cinema(dry_run):
    """Pausa a música, deixa só o monitor (Super+P) e abre o site de filmes."""
    musica.pausar(falando=False)
    falar("Modo cinema, Senhor. Música pausada, só o monitor ligado e o Gocine abrindo. Bom filme.")
    sistema.mudar_telas("monitor", dry_run, falando=False)
    sistema.abrir_site(SITE_FILMES, None)


# ------------------------------ TÔ SAINDO / VOLTEI ------------------------------
class Ausencia:
    """'Tô saindo': pausa a música e tranca a tela. 'Voltei': diz quanto tempo você ficou fora
    e solta a música de novo, se ela estava tocando."""

    def __init__(self, relogio):
        self.relogio = relogio
        self.saiu_em = None
        self.tocava = False

    def sair(self, dry_run):
        self.tocava = musica.tocando()
        if self.tocava:
            musica.pausar(falando=False)
        self.saiu_em = self.relogio.agora()
        falar("Até mais, Senhor. Vou trancar a tela, e o monitor apaga sozinho daqui a pouco. "
              "Quando voltar, diga Iris, voltei.")
        sistema.bloquear(dry_run, falando=False)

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
