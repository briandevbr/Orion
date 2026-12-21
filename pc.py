"""
PC: como está o computador (só LÊ o /proc e o /sys do Linux), print, faxina e brilho do monitor.
"""

import glob
import os
import re
import shutil
import subprocess
import threading
import time

import musica
from ajustes import BRILHO_DIA, BRILHO_NOITE, MONITOR_DDC, VOLUME_NOITE
from voz import falar

RAIZ = os.environ.get("IRIS_RAIZ", "/")  # nos testes: um /proc e um /sys falsos


def _ler(caminho):
    try:
        with open(os.path.join(RAIZ, caminho.lstrip("/")), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _pastas(padrao):
    """Pastas que batem com o padrão (ex.: 'sys/class/hwmon/hwmon*'), relativas à RAIZ."""
    return sorted(os.path.relpath(p, RAIZ) for p in glob.glob(os.path.join(RAIZ, padrao)))


def _numero(valor):
    """5.0 -> '5'; 5.24 -> '5,2' (do jeito que se fala)."""
    texto = f"{valor:.1f}".replace(".", ",")
    return texto[:-2] if texto.endswith(",0") else texto


# ------------------------------- LEITURAS -------------------------------
def _amostra_cpu():
    campos = _ler("/proc/stat").split("\n", 1)[0].split()
    if not campos or campos[0] != "cpu" or len(campos) < 6:
        return None
    nums = [int(x) for x in campos[1:9]]  # user nice system idle iowait irq softirq steal
    return sum(nums), nums[3] + nums[4]


def uso_cpu(intervalo=0.5):
    """% do processador em uso (média de meio segundo). None se não deu pra ler."""
    a = _amostra_cpu()
    time.sleep(intervalo)
    b = _amostra_cpu()
    if not a or not b or b[0] <= a[0]:
        return None
    return round(100 * (1 - (b[1] - a[1]) / (b[0] - a[0])))


def memoria():
    """(usado_gb, total_gb, %) ou None."""
    info = {}
    for linha in _ler("/proc/meminfo").splitlines():
        nome, _, resto = linha.partition(":")
        if resto.split():
            info[nome] = int(resto.split()[0])  # kB
    if "MemTotal" not in info or "MemAvailable" not in info:
        return None
    total, livre = info["MemTotal"], info["MemAvailable"]
    return (total - livre) / 1024 ** 2, total / 1024 ** 2, round(100 * (total - livre) / total)


def temperatura():
    """Temperatura do processador em °C, ou None. Prefere o sensor do pacote (coretemp/k10temp)."""
    sensores = {}
    for pasta in _pastas("sys/class/hwmon/hwmon*"):
        nome = _ler(os.path.join(pasta, "name")).strip()
        valor = _ler(os.path.join(pasta, "temp1_input")).strip()
        if valor.isdigit():
            sensores.setdefault(nome, int(valor) / 1000)
    for pasta in _pastas("sys/class/thermal/thermal_zone*"):
        nome = _ler(os.path.join(pasta, "type")).strip()
        valor = _ler(os.path.join(pasta, "temp")).strip()
        if valor.isdigit():
            sensores.setdefault(nome, int(valor) / 1000)
    for nome in ("coretemp", "k10temp", "zenpower", "x86_pkg_temp", "cpu_thermal", "acpitz"):
        if nome in sensores and sensores[nome] > 0:
            return round(sensores[nome])
    return None


def disco_livre():
    """GB livres na partição da sua pasta pessoal."""
    try:
        return shutil.disk_usage(os.path.expanduser("~")).free / 1024 ** 3
    except OSError:
        return None


def ligado_ha():
    """'três horas e vinte minutos' desde que o PC ligou."""
    from relogio import extenso
    try:
        segundos = int(float(_ler("/proc/uptime").split()[0]))
    except (IndexError, ValueError):
        return None
    dias, resto = divmod(segundos, 86400)
    horas, minutos = resto // 3600, resto % 3600 // 60
    partes = []
    for n, um, varios in ((dias, "dia", "dias"), (horas, "hora", "horas"), (minutos, "minuto", "minutos")):
        if n:
            feminino = um == "hora"
            partes.append(f"{extenso(n, feminino) if n <= 100 else n} {um if n == 1 else varios}")
    if not partes:
        return "menos de um minuto"
    return " e ".join([", ".join(partes[:-1]), partes[-1]]) if len(partes) > 1 else partes[0]


def bateria():
    """(%, carregando) do notebook, ou None (sem bateria)."""
    for pasta in _pastas("sys/class/power_supply/BAT*"):
        valor = _ler(os.path.join(pasta, "capacity")).strip()
        if valor.isdigit():
            return int(valor), _ler(os.path.join(pasta, "status")).strip() in ("Charging", "Full")
    return None


# ------------------------------- A FALA -------------------------------
def como_esta():
    """'Como tá o PC?': veredito primeiro, depois os números."""
    cpu, mem, temp, livre, ligado, bat = uso_cpu(), memoria(), temperatura(), disco_livre(), ligado_ha(), bateria()
    print(f"🖥 CPU {cpu}% | RAM {mem and f'{mem[0]:.1f}/{mem[1]:.1f} GB ({mem[2]}%)'} | {temp} °C | "
          f"disco livre {livre and f'{livre:.0f} GB'} | ligado há {ligado} | bateria {bat}")
    alertas = []
    if cpu is not None and cpu >= 85:
        alertas.append("o processador está puxado")
    if mem and mem[2] >= 85:
        alertas.append("a memória está quase cheia")
    if temp is not None and temp >= 85:
        alertas.append("a temperatura está alta")
    if livre is not None and livre < 10:
        alertas.append("o disco está quase cheio")
    if bat and bat[0] <= 20 and not bat[1]:
        alertas.append("a bateria está acabando")
    frases = [f"Atenção, Senhor: {' e '.join(alertas)}." if alertas else "Tudo tranquilo, Senhor."]
    if cpu is not None:
        frases.append(f"Processador em {cpu} por cento" + (f", a {temp} graus." if temp is not None else "."))
    elif temp is not None:
        frases.append(f"Processador a {temp} graus.")
    if mem:
        frases.append(f"Memória: {_numero(mem[0])} de {_numero(round(mem[1]))} gigas em uso.")
    if livre is not None:
        frases.append(f"{_numero(round(livre))} gigas livres no disco.")
    if bat:
        frases.append(f"Bateria em {bat[0]} por cento{', carregando' if bat[1] and bat[0] < 100 else ''}.")
    if ligado:
        frases.append(f"Ligado há {ligado}.")
    falar(" ".join(frases))


# -------------------------------- PRINT --------------------------------
def pasta_imagens():
    """A pasta Imagens do sistema (xdg-user-dir PICTURES), ou ~/Imagens, ou ~/Pictures."""
    if shutil.which("xdg-user-dir"):
        try:
            r = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True, timeout=3)
            pasta = r.stdout.strip()
            if r.returncode == 0 and pasta and pasta != os.path.expanduser("~") and os.path.isdir(pasta):
                return pasta
        except (OSError, subprocess.TimeoutExpired):
            pass
    for nome in ("Imagens", "Pictures"):
        pasta = os.path.expanduser(f"~/{nome}")
        if os.path.isdir(pasta):
            return pasta
    pasta = os.path.expanduser("~/Imagens")
    os.makedirs(pasta, exist_ok=True)
    return pasta


def tirar_print():
    """Print da tela inteira, sem perguntar nada, salvo na pasta Imagens."""
    pasta = pasta_imagens()
    if shutil.which("cosmic-screenshot"):
        cmd = ["cosmic-screenshot", "--interactive=false", "--modal=false", "--notify=true", f"--save-dir={pasta}"]
    elif shutil.which("gnome-screenshot"):
        cmd = ["gnome-screenshot", "-f", os.path.join(pasta, time.strftime("Print %Y-%m-%d %H-%M-%S.png"))]
    else:
        falar("Senhor, não achei o programa de print.")
        return
    try:
        ok = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    print(f"📸 {' '.join(cmd)} -> {'ok' if ok else 'falhou'}")
    falar(f"Print salvo em {os.path.basename(pasta)}, Senhor." if ok else "Senhor, o print falhou.")


# -------------------------------- FAXINA --------------------------------
_faxina = None  # a faxina rodando agora (uma por vez)


def disco_livre_bytes():
    try:
        return shutil.disk_usage("/").free
    except OSError:
        return 0


def tamanho_falado(n_bytes):
    """1288490188 -> '1,2 gigas'; 350000000 -> '334 megas'."""
    if n_bytes >= 1024 ** 3:
        return f"{_numero(n_bytes / 1024 ** 3)} gigas"
    return f"{max(1, round(n_bytes / 1024 ** 2))} megas"


def faxina(relogio, dry_run):
    """Roda o 'clean' do dotfiles num terminal (lá ele pede a senha do sudo). Quando você fecha o
    terminal, a Iris mede o disco de novo e fala quanto liberou. No --dry-run roda o 'clean -n'."""
    global _faxina
    if _faxina and _faxina.is_alive():
        falar("Senhor, a faxina já está aberta no terminal.")
        return
    if not shutil.which("cosmic-term"):
        falar("Senhor, não achei o terminal do COSMIC.")
        return
    limpar = "clean -n" if dry_run else "clean"
    cmd = ["cosmic-term", "--no-daemon", "-e", "bash", "-ic",
           f"{limpar}; echo; read -rp 'Pronto. Aperte Enter para fechar. '"]
    antes = disco_livre_bytes()
    if dry_run:
        falar("Simulação da faxina, Senhor. Nada vai ser apagado.")
    else:
        falar("Abrindo a faxina no terminal, Senhor. Ele vai pedir a sua senha.")
    print(f"🧹 {' '.join(cmd[:5])} '{limpar}; ...'")

    def esperar():
        try:
            subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=3 * 3600)
        except (OSError, subprocess.TimeoutExpired):
            relogio.avisar("Senhor, não consegui acompanhar a faxina.")
            return
        liberado = disco_livre_bytes() - antes
        print(f"🧹 faxina terminou: {liberado / 1024 ** 2:.0f} MB a mais livres")
        if dry_run:
            relogio.avisar("A simulação da faxina terminou, Senhor. Nada foi apagado.")
        elif liberado >= 50 * 1024 ** 2:
            relogio.avisar(f"Faxina terminada, Senhor. Liberou {tamanho_falado(liberado)}.")
        else:
            relogio.avisar("Faxina terminada, Senhor. O sistema já estava limpo.")

    _faxina = threading.Thread(target=esperar, daemon=True)
    _faxina.start()


# --------------------- BRILHO DO MONITOR (ddcutil) E MODO NOITE ---------------------
def _ddcutil(*args):
    """(deu_certo, texto). O ddcutil fala com o monitor externo pelo cabo (DDC/CI)."""
    cmd = ["ddcutil"] + (["--display", str(MONITOR_DDC)] if MONITOR_DDC else []) + list(args)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return r.returncode == 0, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False, ""


def brilho_atual():
    ok, out = _ddcutil("getvcp", "10")
    m = re.search(r"current value\s*=\s*(\d+)", out) if ok else None
    return int(m.group(1)) if m else None


def _tem_ddcutil():
    if shutil.which("ddcutil"):
        return True
    print("⚠ falta o ddcutil. Instale com:  sudo apt install ddcutil")
    falar("Senhor, falta o programa ddcutil para mudar o brilho do monitor. O comando está no terminal.")
    return False


def mudar_brilho(porcento, dry_run):
    """True se mudou. Sem o ddcutil, avisa e mostra o comando pra instalar."""
    porcento = max(0, min(100, porcento))
    if not _tem_ddcutil():
        return False
    if dry_run:
        print(f"🧪 [dry-run] aqui eu rodaria: ddcutil setvcp 10 {porcento}  (NÃO executado)")
        return True
    ok = _ddcutil("setvcp", "10", str(porcento))[0]
    print(f"🔆 brilho {porcento}%: {'ok' if ok else 'falhou'}")
    if not ok:
        falar("Senhor, o monitor não aceitou mudar o brilho. Veja se o DDC está ligado no menu dele.")
    return ok


def brilho(porcento, dry_run):
    if mudar_brilho(porcento, dry_run):
        falar(f"Brilho em {porcento} por cento, Senhor.")


def brilho_passo(passo, dry_run):
    if not _tem_ddcutil():
        return
    atual = 50 if dry_run else brilho_atual()
    if atual is None:
        falar("Senhor, não consegui ler o brilho do monitor.")
        return
    novo = max(0, min(100, atual + passo))
    if mudar_brilho(novo, dry_run):
        falar(f"Brilho em {novo} por cento, Senhor.")


def modo_noite(dry_run):
    falar(f"Modo noite, Senhor. Brilho do monitor em {BRILHO_NOITE} e volume em {VOLUME_NOITE} por cento.")
    mudar_brilho(BRILHO_NOITE, dry_run)
    musica.mudar_volume_quieto(VOLUME_NOITE)


def modo_dia(dry_run):
    falar(f"Modo dia, Senhor. Brilho do monitor em {BRILHO_DIA} por cento.")
    mudar_brilho(BRILHO_DIA, dry_run)
