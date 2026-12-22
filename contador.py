"""
Contador do Orion: "conta vinte", "me avisa em dez minutos"... e o pomodoro (estudo.py), feito em cima dele.

Temporizador: um tempo no relógio de parede (o Relogio do Orion) que pausa, continua e cancela. A voz e a janela
    mexem nele ao mesmo tempo, então tudo nele passa por um lock.
Contadores: os que você pediu por voz (até MAX_CONTADORES). Sem número, o comando vale pro mais recente.
Janela: o zenity com a cara da barra DESLIGANDO do dotfiles. Tem o próprio relógio (uma thread): conta sozinha,
    mesmo com o Orion ocupado. Fechar, Esc ou Cancelar cancela o contador. O Orion fecha todas quando sai, e se ele
    morrer de vez, o zenity vê a entrada fechar e some sozinho (--auto-close): nunca fica janela órfã.
"""

import os
import shutil
import subprocess
import threading

from ajustes import DOTFILES, JANELA_CONTADOR, MAX_CONTADORES
from relogio import extenso
from voz import apitar, falar

TOLERANCIA_SONO = 5.0   # segundos: atraso maior que isso, com o relógio de parede pulando, = o computador dormiu
MAIOR_TEMPO = 24 * 3600  # "conta mil horas" não vira contador


def quantos_de(n, singular, plural, feminino=False):
    """(2, 'hora', 'horas', True) -> 'duas horas'."""
    return f"{extenso(n, feminino) if n <= 100 else n} {singular if n == 1 else plural}"


def tempo_falado(segundos):
    """5400 -> 'uma hora e trinta minutos'; 90 -> 'um minuto e trinta segundos'; 30 -> 'trinta segundos'.
    Com hora, os segundos não entram."""
    s = max(0, int(round(segundos)))
    h, resto = divmod(s, 3600)
    m, seg = divmod(resto, 60)
    partes = [quantos_de(h, "hora", "horas", True)] if h else []
    partes += [quantos_de(m, "minuto", "minutos")] if m else []
    partes += [quantos_de(seg, "segundo", "segundos")] if seg and not h else []
    if not partes:
        return "zero segundos"
    return " e ".join([", ".join(partes[:-1]), partes[-1]]) if len(partes) > 1 else partes[0]


def falta_falado(segundos):
    """Quanto falta, arredondado pra cima: em segundos abaixo de um minuto, senão em minutos (como o pomodoro)."""
    s = max(0, int(-(-segundos // 1)))
    return tempo_falado(s if s < 60 else -(-s // 60) * 60)


def faltam(segundos):
    """'Faltam vinte minutos' / 'Falta um minuto'."""
    texto = falta_falado(segundos)
    return f"{'Falta' if texto.startswith(('um ', 'uma ')) else 'Faltam'} {texto}"


class Temporizador:
    """Um tempo que corre no relógio de parede: 'rodando', 'pausado', 'acabou' ou 'cancelado'.
    ao_acabar(temporizador, dormiu) roda no laço de voz (pelo Relogio), uma vez só."""

    def __init__(self, relogio, nome, segundos, ao_acabar):
        self.relogio, self.nome, self.duracao, self.ao_acabar = relogio, nome, segundos, ao_acabar
        self._trava = threading.RLock()
        self.estado = "rodando"
        self.fim = relogio.agora() + segundos
        self._resta = None
        self._desvio = relogio.desvio()  # relógio de parede - monotônico: se pular, o computador dormiu
        relogio.marcar(nome, self.fim, self._acabou)

    def falta(self):
        with self._trava:
            if self.estado == "pausado":
                return self._resta
            if self.estado == "rodando":
                return max(0.0, self.fim - self.relogio.agora())
            return 0.0

    def feito(self):
        """Quanto já correu, de 0 a 1 (pra barra)."""
        return 1.0 if self.duracao <= 0 else min(1.0, max(0.0, 1 - self.falta() / self.duracao))

    def pausar(self):
        """Congela o que falta. False se não estava rodando (pausar duas vezes não estraga nada)."""
        with self._trava:
            if self.estado != "rodando":
                return False
            self._resta = max(0.0, self.fim - self.relogio.agora())
            self.relogio.cancelar(self.nome)
            self.estado = "pausado"
            return True

    def continuar(self):
        """Recalcula o fim a partir de agora. False se não estava pausado."""
        with self._trava:
            if self.estado != "pausado":
                return False
            self.fim = self.relogio.agora() + self._resta
            self._resta = None
            self._desvio = self.relogio.desvio()
            self.relogio.marcar(self.nome, self.fim, self._acabou)
            self.estado = "rodando"
            return True

    def cancelar(self):
        with self._trava:
            if self.estado in ("acabou", "cancelado"):
                return False
            self.relogio.cancelar(self.nome)
            self.estado = "cancelado"
            return True

    def _acabou(self):
        with self._trava:
            if self.estado != "rodando":
                return
            self.estado = "acabou"
            atrasou = self.relogio.agora() - self.fim > TOLERANCIA_SONO
            dormiu = atrasou and self.relogio.desvio() - self._desvio > TOLERANCIA_SONO
        self.ao_acabar(self, dormiu)


# ---------------------------------- A JANELA ----------------------------------
# Dígitos grandes de 3x5 "pixels", desenhados com meio-bloco (▀ ▄ █): o zenity só aceita texto simples nas
# atualizações, então o "mm:ss grande" é desenho de terminal, na letra monoespaçada do tema.
_DIGITOS = {"0": "111101101101111", "1": "110010010010111", "2": "111001111100111", "3": "111001111001111",
            "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001001001001",
            "8": "111101111101111", "9": "111101111001111", ":": "0" * 3 + "010" + "0" * 3 + "010" + "0" * 3}
_MEIO_BLOCO = {("1", "1"): "█", ("1", "0"): "▀", ("0", "1"): "▄", ("0", "0"): " "}


def numeros_grandes(texto):
    """'19:42' -> 3 linhas de dígitos grandes (cada "pixel" com 2 colunas, pra ficar quadrado)."""
    linhas = []
    for topo, baixo in ((0, 1), (2, 3), (4, None)):
        partes = []
        for c in texto:
            px = _DIGITOS[c]
            cols = range(1, 2) if c == ":" else range(3)
            partes.append("".join(_MEIO_BLOCO[(px[topo * 3 + x], px[baixo * 3 + x] if baixo else "0")] * 2
                                  for x in cols))
        linhas.append("  ".join(partes))
    return linhas


def mm_ss(segundos):
    """1185 -> '19:45'; 5400 -> '90:00' (minutos podem passar de 60)."""
    s = max(0, int(-(-segundos // 1)))
    return f"{s // 60:02d}:{s % 60:02d}"


def texto_da_janela(cima, temporizador, baixo):
    """As linhas da janela, no estilo [ .. ] da barra DESLIGANDO."""
    marca = "[ || ]" if temporizador.estado == "pausado" else "[ >> ]"
    return "\n".join([f"{marca}  {cima}", ""] + numeros_grandes(mm_ss(temporizador.falta())) + ["", baixo])


class Janela:
    """Uma janela do zenity pra um Temporizador. A thread dela redesenha a cada segundo, sozinha.
    Botão extra "Pausar"/"Continuar": o zenity fecha ao clicar, então a janela pausa (ou continua) o tempo e reabre
    na hora com o outro botão (pisca uma vez). Pausou pela voz? Ela reabre sozinha com o botão certo.
    Se você fechar (X, Esc, Cancelar), chama ao_fechar(). fechar() é do Orion e não chama nada."""

    def __init__(self, titulo, temporizador, linhas, ao_fechar, ao_botao=None):
        self.titulo, self.temporizador, self.linhas = titulo, temporizador, linhas
        self.ao_fechar, self.ao_botao = ao_fechar, ao_botao
        self._trava = threading.Lock()
        self._parar = threading.Event()
        self._zenity = None
        self._proc = None
        self._estado_aberto = None   # o estado do tempo quando esta janela abriu (pra saber o botão certo)
        self._thread = None

    def abrir(self, zenity):
        """zenity = o caminho do programa (os argumentos vêm do código, nunca da voz). False se não abriu."""
        self._zenity = zenity
        if not self._novo_zenity():
            return False
        self._thread = threading.Thread(target=self._rodar, daemon=True)
        self._thread.start()
        return True

    def _novo_zenity(self):
        tema = os.path.join(DOTFILES, "atalhos-do-sistema", "tema")
        env = dict(os.environ, ZENITY_CANCEL="77", ZENITY_ESC="77", ADW_DEBUG_COLOR_SCHEME="prefer-dark")
        if os.path.isdir(tema):
            env["XDG_CONFIG_HOME"] = tema
        estado = self.temporizador.estado
        comando = [self._zenity] + Janelas.COMANDO + [f"--title={self.titulo}"]
        if self.ao_botao:
            comando.append(f"--extra-button={'Continuar' if estado == 'pausado' else 'Pausar'}")
        try:
            proc = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, env=env, text=True)
        except OSError as e:
            print(f"⚠ não consegui abrir a janela do {self.titulo.lower()}: {e}")
            return None
        with self._trava:
            self._proc, self._estado_aberto = proc, estado
        return proc

    def _escrever(self, proc):
        cima, baixo = self.linhas()
        texto = texto_da_janela(cima, self.temporizador, baixo).replace("\\", "/").replace("\n", "\\n")
        proc.stdin.write(f"# {texto}\n{min(99, int(self.temporizador.feito() * 100))}\n")
        proc.stdin.flush()

    def _alimentar(self, proc):
        """Redesenha a cada segundo. Devolve por que parou: 'parou' (o Orion), 'acabou', 'trocou' (pausou ou
        continuou pela voz: o botão tem que mudar) ou 'saiu' (você clicou ou fechou)."""
        while not self._parar.is_set():
            if proc.poll() is not None:
                return "saiu"
            try:
                self._escrever(proc)
            except (OSError, ValueError):
                return "saiu"
            estado = self.temporizador.estado
            if estado in ("acabou", "cancelado"):
                return "acabou"
            if self.ao_botao and estado != self._estado_aberto:
                return "trocou"
            self._parar.wait(1.0)
        return "parou"

    def _rodar(self):
        """O relógio da janela: até acabar, até o Orion fechar ou até você fechar a janela."""
        proc = self._proc
        while True:
            motivo = self._alimentar(proc)
            self._encerrar(proc)
            if self._parar.is_set() or motivo == "acabou":
                return
            clicou = ""
            if motivo == "saiu" and proc.returncode not in (0, None):
                try:
                    clicou = proc.stdout.read().strip()
                except (OSError, ValueError):
                    clicou = ""
            if motivo == "saiu" and clicou not in ("Pausar", "Continuar"):
                if proc.returncode not in (0, None):
                    self.ao_fechar()  # foi você que fechou (X, Esc ou Cancelar)
                return
            if clicou:
                self.ao_botao(clicou)
            proc = self._novo_zenity()  # o botão novo (ou o mesmo, se nada mudou)
            if proc is None:
                return

    def _encerrar(self, proc):
        """Fecha a entrada: com --auto-close, o zenity enche a barra e some. Se travar, termina na marra."""
        try:
            proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()

    def fechar(self):
        """O Orion fechando (acabou, cancelou por voz, ou ele está saindo). Não chama o ao_fechar()."""
        self._parar.set()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=8)

    def viva(self):
        return self._thread is not None and self._thread.is_alive()


def apertou(temporizador, botao):
    """O botão da janela: 'Pausar' pausa, 'Continuar' continua (repetido não estraga nada)."""
    if botao == "Pausar":
        temporizador.pausar()
    elif botao == "Continuar":
        temporizador.continuar()


class Janelas:
    """Abre as janelas dos temporizadores e fecha todas quando o Orion sai. Sem zenity: só a voz, com um aviso."""

    COMANDO = ["--progress", "--auto-close", "--width=380", "--text= \n \n \n \n \n \n "]

    def __init__(self, ligado=JANELA_CONTADOR):
        self.ligado = ligado
        self._trava = threading.Lock()
        self._abertas = []
        self._avisou = False

    def abrir(self, titulo, temporizador, linhas, ao_fechar, botoes=True):
        """Devolve a Janela, ou None (desligada no ajustes.py, ou sem zenity)."""
        if not self.ligado:
            return None
        zenity = shutil.which("zenity")
        if not zenity:
            if not self._avisou:
                self._avisou = True
                print("⚠ não achei o zenity: o contador e o pomodoro ficam só na voz (sudo apt install zenity)")
                falar("Senhor, não achei o zenity, então o contador fica só na voz.")
            return None
        janela = Janela(titulo, temporizador, linhas, ao_fechar,
                        (lambda botao: apertou(temporizador, botao)) if botoes else None)
        if not janela.abrir(zenity):
            return None
        with self._trava:
            self._abertas = [j for j in self._abertas if j.viva()] + [janela]
        return janela

    def fechar_todas(self):
        with self._trava:
            abertas, self._abertas = self._abertas, []
        for j in abertas:
            j.fechar()


# -------------------------------- OS CONTADORES --------------------------------
class Contadores:
    """Os contadores pedidos por voz. Cada um tem um número (1, 2, 3) e a sua janela."""

    def __init__(self, relogio, janelas):
        self.relogio, self.janelas = relogio, janelas
        self._trava = threading.RLock()  # a lista é mexida pela voz e pela janela (Cancelar)
        self.lista = []                  # (número, Temporizador, Janela ou None), do mais antigo pro mais recente

    def _nome(self, numero):
        with self._trava:
            sozinho = len(self.lista) <= 1
        return "o contador" if sozinho else f"o contador {extenso(numero)}"

    def iniciar(self, segundos):
        if not isinstance(segundos, int) or isinstance(segundos, bool) or segundos <= 0:
            falar("Senhor, não entendi o tempo do contador.")
            return
        if segundos > MAIOR_TEMPO:
            falar("Senhor, o contador vai até vinte e quatro horas.")
            return
        with self._trava:
            if len(self.lista) >= MAX_CONTADORES:
                falar(f"Senhor, já tem {quantos_de(len(self.lista), 'contador', 'contadores')} rodando. "
                      "Cancela um antes.")
                return
            usados = {n for n, _, _ in self.lista}
            numero = min(n for n in range(1, MAX_CONTADORES + 1) if n not in usados)
            t = Temporizador(self.relogio, f"contador {numero}", segundos, self._acabou)
            t.numero = numero
            item = [numero, t, None]
            self.lista.append(item)
            varios = len(self.lista) > 1
        print(f"⏳ contador {numero}: {mm_ss(segundos)}")
        item[2] = self.janelas.abrir(  # a janela antes da fala: aparece enquanto ele fala
            "CONTADOR", t, lambda: (f"contador {numero} · {mm_ss(segundos)}",
                                    "PAUSADO · Continuar retoma" if t.estado == "pausado"
                                    else "rodando · Cancelar encerra"),
            lambda: self._fechado_na_janela(t))
        falar(f"Contando {tempo_falado(segundos)}, Senhor." + (f" É o contador {extenso(numero)}." if varios else ""))

    def _achar(self, numero):
        """O contador pedido (sem número: o mais recente), ou None depois de falar o porquê."""
        with self._trava:
            if not self.lista:
                falar("Senhor, não tem contador rodando.")
                return None
            if numero is None:
                return self.lista[-1]
            for item in self.lista:
                if item[0] == numero:
                    return item
        falar(f"Senhor, não tem contador {extenso(numero)}.")
        return None

    def _tirar(self, t):
        with self._trava:
            itens = [i for i in self.lista if i[1] is t]
            self.lista = [i for i in self.lista if i[1] is not t]
        for i in itens:
            if i[2]:
                i[2].fechar()

    def pausar(self, numero=None):
        item = self._achar(numero)
        if not item:
            return
        nome = self._nome(item[0])
        if not item[1].pausar():
            falar(f"{nome.capitalize()} já está pausado, Senhor.")
            return
        falar(f"Pausei {nome}, Senhor. {faltam(item[1].falta())}.")

    def continuar(self, numero=None):
        item = self._achar(numero)
        if not item:
            return
        nome = self._nome(item[0])
        if not item[1].continuar():
            falar(f"{nome.capitalize()} não está pausado, Senhor.")
            return
        falar(f"Continuando {nome}, Senhor. {faltam(item[1].falta())}.")

    def cancelar(self, numero=None):
        item = self._achar(numero)
        if not item:
            return
        nome = self._nome(item[0])
        item[1].cancelar()
        self._tirar(item[1])
        falar(f"Cancelei {nome}, Senhor.")

    def quanto_falta(self, numero=None):
        item = self._achar(numero)
        if item:
            falar(self.falta(item))

    def falta(self, item=None):
        """'Faltam vinte minutos no contador, Senhor.' (pausado: avisa)."""
        with self._trava:
            item = item or (self.lista[-1] if self.lista else None)
        if not item:
            return "Não tem contador rodando, Senhor."
        nome = self._nome(item[0])
        pausado = " Ele está pausado." if item[1].estado == "pausado" else ""
        return f"{faltam(item[1].falta())} n{nome}, Senhor.{pausado}"

    def _acabou(self, t, dormiu):
        nome = self._nome(t.numero)
        self._tirar(t)
        apitar()
        sono = " Passou enquanto o computador dormia." if dormiu else ""
        falar("Acabou o tempo, Senhor." + sono if nome == "o contador"
              else f"Acabou o tempo d{nome}, Senhor.{sono}")

    def _fechado_na_janela(self, t):
        """Você fechou a janela (thread da janela): cancela, e o Orion avisa quando estiver livre."""
        if t.cancelar():
            nome = self._nome(t.numero)
            self._tirar(t)
            self.relogio.avisar(f"Cancelei {nome}, Senhor. A janela foi fechada.")

    def vivos(self):
        with self._trava:
            return len(self.lista)
