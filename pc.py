"""
PC: como está o computador (só LÊ o /proc e o /sys do Linux), print, faxina, brilho do monitor,
teste da internet, atualizar o sistema e gravar a tela.
"""

import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime

import musica
import sistema
from ajustes import APT_HISTORICO, BRILHO_DIA, BRILHO_NOITE, GRAVAR_OPCOES, MONITOR_DDC, VOLUME_NOITE
from relogio import duracao_falada, extenso
from voz import falar, feito

RAIZ = os.environ.get("ORION_RAIZ", "/")  # nos testes: um /proc e um /sys falsos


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
    try:
        return duracao_falada(float(_ler("/proc/uptime").split()[0]))
    except (IndexError, ValueError):
        return None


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
def pasta_do_usuario(tipo, nomes):
    """A pasta do sistema (xdg-user-dir PICTURES/VIDEOS), ou a primeira de 'nomes' que existir (ou é criada)."""
    if shutil.which("xdg-user-dir"):
        try:
            r = subprocess.run(["xdg-user-dir", tipo], capture_output=True, text=True, timeout=3)
            pasta = r.stdout.strip()
            if r.returncode == 0 and pasta and pasta != os.path.expanduser("~") and os.path.isdir(pasta):
                return pasta
        except (OSError, subprocess.TimeoutExpired):
            pass
    for nome in nomes:
        pasta = os.path.expanduser(f"~/{nome}")
        if os.path.isdir(pasta):
            return pasta
    pasta = os.path.expanduser(f"~/{nomes[0]}")
    os.makedirs(pasta, exist_ok=True)
    return pasta


def pasta_imagens():
    """A pasta Imagens do sistema (xdg-user-dir PICTURES), ou ~/Imagens, ou ~/Pictures."""
    return pasta_do_usuario("PICTURES", ("Imagens", "Pictures"))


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
    terminal, o Orion mede o disco de novo e fala quanto liberou. No --dry-run roda o 'clean -n'."""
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


# --------------------------- ATUALIZAR O SISTEMA ---------------------------
_atualizacao = None  # a atualização rodando agora (uma por vez)


def pacotes_atualizados(desde):
    """Quantos pacotes o apt atualizou desde 'desde' (lendo o histórico do apt). None se não deu pra ler."""
    try:
        with open(APT_HISTORICO, encoding="utf-8", errors="replace") as f:
            linhas = f.read().splitlines()
    except OSError:
        return None
    total, valendo = 0, False
    for linha in linhas:
        chave, _, valor = linha.partition(": ")
        if chave == "Start-Date":
            try:
                valendo = datetime.strptime(" ".join(valor.split()), "%Y-%m-%d %H:%M:%S").timestamp() >= desde - 5
            except ValueError:
                valendo = False
        elif chave == "Upgrade" and valendo:
            total += len(re.findall(r"[^\s,]+ \(", valor))
    return total


def atualizar_sistema(relogio, dry_run):
    """Roda o 'upgrade' do dotfiles num terminal (lá ele pede a senha do sudo). Quando você fecha o terminal,
    o Orion conta no histórico do apt quantos pacotes foram atualizados. No --dry-run só lista o que tem."""
    global _atualizacao
    if _atualizacao and _atualizacao.is_alive():
        falar("Senhor, a atualização já está aberta no terminal.")
        return
    if not shutil.which("cosmic-term"):
        falar("Senhor, não achei o terminal do COSMIC.")
        return
    rodar = "apt list --upgradable" if dry_run else "upgrade"
    cmd = ["cosmic-term", "--no-daemon", "-e", "bash", "-ic",
           f"{rodar}; echo; read -rp 'Pronto. Aperte Enter para fechar. '"]
    inicio = time.time()
    if dry_run:
        falar("Simulação da atualização, Senhor. Só vou mostrar o que tem para atualizar.")
    else:
        falar("Abrindo a atualização no terminal, Senhor. Ele vai pedir a sua senha.")
    print(f"⟳ {' '.join(cmd[:5])} '{rodar}; ...'")

    def esperar():
        try:
            subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=3 * 3600)
        except (OSError, subprocess.TimeoutExpired):
            relogio.avisar("Senhor, não consegui acompanhar a atualização.")
            return
        if dry_run:
            relogio.avisar("A simulação da atualização terminou, Senhor. Nada foi atualizado.")
            return
        n = pacotes_atualizados(inicio)
        print(f"⟳ atualização terminou: {n} pacotes do apt")
        if n is None:
            texto = "Atualização terminada, Senhor."
        elif n == 0:
            texto = "Atualização terminada, Senhor. O apt já estava em dia."
        else:
            texto = f"Atualização terminada, Senhor. {extenso(n)} {'pacote atualizado' if n == 1 else 'pacotes atualizados'} pelo apt."
        if os.path.exists(os.path.join(RAIZ, "var/run/reboot-required")):
            texto += " O sistema pede para reiniciar quando puder."
        relogio.avisar(texto)

    _atualizacao = threading.Thread(target=esperar, daemon=True)
    _atualizacao.start()


# ---------------------------- TESTE DA INTERNET ----------------------------
_internet = None
SPEEDTEST_NA_VENV = os.path.join(os.path.dirname(sys.executable), "speedtest-cli")  # o Orion roda sem ativar a .venv


def comando_speedtest():
    if shutil.which("speedtest-cli"):
        return ["speedtest-cli"]
    return [SPEEDTEST_NA_VENV] if os.path.isfile(SPEEDTEST_NA_VENV) else None


def megas(mbps):
    """95.3 -> '95 megas'; 2.46 -> '2,5 megas' (megabits por segundo, como se fala da internet)."""
    return f"{round(mbps) if mbps >= 10 else _numero(mbps)} megas"


def testar_internet(relogio):
    """speedtest-cli em segundo plano (leva uns 30 s); o resultado é falado quando o Orion estiver livre."""
    global _internet
    if _internet and _internet.is_alive():
        falar("Senhor, o teste da internet ainda está rodando.")
        return
    cmd = comando_speedtest()
    if not cmd:
        print(f"⚠ falta o speedtest-cli. Instale dentro da .venv:  {os.path.dirname(sys.executable)}/pip install speedtest-cli")
        falar("Senhor, falta o programa do teste de internet. O comando para instalar está no terminal.")
        return
    falar("Testando a internet, Senhor. Leva uns trinta segundos.")

    def medir():
        try:
            r = subprocess.run(cmd + ["--json", "--secure"], capture_output=True, text=True, timeout=120)
            d = json.loads(r.stdout)
            baixar, enviar, ping = d["download"] / 1e6, d["upload"] / 1e6, float(d["ping"])
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
            relogio.avisar("Senhor, não consegui testar a internet. Ela está conectada?")
            return
        print(f"🌐 internet: {baixar:.1f} Mb/s pra baixar, {enviar:.1f} Mb/s pra enviar, ping {ping:.0f} ms")
        relogio.avisar(f"Internet: download de {megas(baixar)}, upload de {megas(enviar)} e ping de "
                       f"{round(ping)} milissegundos, Senhor.")

    _internet = threading.Thread(target=medir, daemon=True)
    _internet.start()


# ------------------------------- GRAVAR A TELA -------------------------------
GRAVADOR_FLATPAK = "com.dec05eba.gpu_screen_recorder"
_gravacao = None  # {"proc", "arquivo", "inicio"} da gravação que o Orion começou


def comando_gravador():
    """O GPU Screen Recorder: o programa no PATH ou o Flatpak (o programa de linha de comando que vem nele)."""
    if shutil.which("gpu-screen-recorder"):
        return ["gpu-screen-recorder"]
    if shutil.which("flatpak") and subprocess.run(["flatpak", "info", GRAVADOR_FLATPAK], stdout=subprocess.DEVNULL,
                                                  stderr=subprocess.DEVNULL).returncode == 0:
        return ["flatpak", "run", "--command=gpu-screen-recorder", GRAVADOR_FLATPAK]
    return None


def pasta_videos():
    return pasta_do_usuario("VIDEOS", ("Videos", "Vídeos"))


def gravando():
    return bool(_gravacao and _gravacao["proc"].poll() is None)


def atualizando():
    """True enquanto a atualização do sistema que o Orion começou está rodando."""
    return bool(_atualizacao and _atualizacao.is_alive())


def _ja_escolheu_a_tela():
    """O gravador guarda a tela escolhida no portal (-restore-portal-session): depois da 1ª vez, não pergunta."""
    return any(os.path.exists(os.path.expanduser(p)) for p in (
        "~/.config/gpu-screen-recorder/restore_token",
        f"~/.var/app/{GRAVADOR_FLATPAK}/config/gpu-screen-recorder/restore_token"))


def gravar_tela():
    global _gravacao
    if gravando():
        falar("Senhor, já estou gravando a tela.")
        return
    cmd = comando_gravador()
    if not cmd:
        print(f"⚠ falta o gravador de tela. Instale o GPU Screen Recorder:  flatpak install flathub {GRAVADOR_FLATPAK}")
        falar("Senhor, falta o gravador de tela. O comando para instalar está no terminal.")
        return
    arquivo = os.path.join(pasta_videos(), time.strftime("Tela %Y-%m-%d %H-%M-%S.mp4"))
    cmd = cmd + GRAVAR_OPCOES + ["-o", arquivo]
    print(f"🎬 {' '.join(cmd)}")
    proc = sistema.abrir(cmd)  # numa sessão própria: o Ctrl+C no terminal do Orion não corta a gravação
    time.sleep(0.5)  # erro logo de cara (ex.: sem portal) aparece aqui
    if proc is None or proc.poll() is not None:
        falar("Senhor, o gravador de tela não conseguiu começar.")
        return
    _gravacao = {"proc": proc, "arquivo": arquivo, "inicio": time.time()}
    dica = "" if _ja_escolheu_a_tela() else " Na janela que abriu, escolha a tela."
    falar(f"Gravando a tela, Senhor.{dica} Para terminar, diga: Orion, para de gravar.")


def _processos_do_gravador(arquivo):
    """PIDs do gravador que está gravando ESTE arquivo (no Flatpak, ele roda dentro da caixa de areia)."""
    pids = []
    for pasta in glob.glob("/proc/[0-9]*"):
        try:
            with open(os.path.join(pasta, "cmdline"), "rb") as f:
                args = [a.decode(errors="replace") for a in f.read().split(b"\0") if a]
        except OSError:
            continue
        programa = args[1] if args and os.path.basename(args[0]) in ("bash", "sh") and len(args) > 1 else \
            (args[0] if args else "")
        if os.path.basename(programa) == "gpu-screen-recorder" and arquivo in args:
            pids.append(int(os.path.basename(pasta)))
    return pids


def parar_gravacao(falando=True):
    """SIGINT no gravador (é assim que ele fecha o arquivo direitinho) e espera ele salvar."""
    global _gravacao
    if not gravando():
        _gravacao = None
        if falando:
            falar("Senhor, não estou gravando a tela.")
        return
    g, _gravacao = _gravacao, None
    pids = _processos_do_gravador(g["arquivo"]) or [g["proc"].pid]
    for pid in pids:
        try:
            os.kill(pid, signal.SIGINT)
        except OSError:
            pass
    try:
        g["proc"].wait(timeout=15)
    except subprocess.TimeoutExpired:
        g["proc"].terminate()
    duracao = duracao_falada(time.time() - g["inicio"])
    print(f"🎬 gravação salva: {g['arquivo']}")
    if falando:
        falar(f"Gravação de {duracao} salva na pasta {os.path.basename(os.path.dirname(g['arquivo']))}, Senhor. "
              "O nome tem a data e a hora.")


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
        feito(f"Brilho em {porcento} por cento, Senhor.")


def brilho_passo(passo, dry_run):
    if not _tem_ddcutil():
        return
    atual = 50 if dry_run else brilho_atual()
    if atual is None:
        falar("Senhor, não consegui ler o brilho do monitor.")
        return
    novo = max(0, min(100, atual + passo))
    if mudar_brilho(novo, dry_run):
        feito(f"Brilho em {novo} por cento, Senhor.")


def modo_noite(dry_run):
    falar(f"Modo noite, Senhor. Brilho do monitor em {BRILHO_NOITE} e volume em {VOLUME_NOITE} por cento.")
    mudar_brilho(BRILHO_NOITE, dry_run)
    musica.mudar_volume_quieto(VOLUME_NOITE)


def modo_dia(dry_run):
    falar(f"Modo dia, Senhor. Brilho do monitor em {BRILHO_DIA} por cento.")
    mudar_brilho(BRILHO_DIA, dry_run)
