"""
Relógio do Orion: horas por extenso, despertador e tudo o que tem hora marcada.

O rodar() do orion.py chama Orion.relogio_bate() o tempo todo. Ele roda o que venceu
(despertador, pomodoro...) e fala os avisos de tarefas que rodam em segundo plano.
Nada interrompe uma conversa: espera o Orion voltar a ficar parado.
"""

import json
import os
import queue
import re
import threading
import time
from datetime import datetime, timedelta

from ajustes import ESTADO

_UNIDADES = ("zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze "
             "dezesseis dezessete dezoito dezenove").split()
_DEZENAS = {2: "vinte", 3: "trinta", 4: "quarenta", 5: "cinquenta", 6: "sessenta", 7: "setenta", 8: "oitenta",
            9: "noventa"}


def extenso(n, feminino=False):
    """0 a 100 por extenso: 25 -> 'vinte e cinco'. feminino=True: 'uma', 'duas' (pra horas)."""
    if n == 100:
        return "cem"
    if n < 20:
        palavra = _UNIDADES[n]
    else:
        dezena, unidade = divmod(n, 10)
        palavra = _DEZENAS[dezena] + (f" e {_UNIDADES[unidade]}" if unidade else "")
    if feminino:
        palavra = re.sub(r"\bum\b", "uma", re.sub(r"\bdois\b", "duas", palavra))
    return palavra


def hora_falada(h, m):
    """(6, 30) -> 'seis e meia'; (0, 15) -> 'meia-noite e quinze'; (13, 0) -> 'treze horas'."""
    base = {0: "meia-noite", 12: "meio-dia"}.get(h, extenso(h, feminino=True))
    if m == 0:
        return base if h in (0, 12) else f"{base} {'hora' if h == 1 else 'horas'}"
    return f"{base} e {'meia' if m == 30 else extenso(m)}"


def as_horas(h, m):
    """'às seis horas', 'à uma hora', 'ao meio-dia', 'à meia-noite'."""
    prep = "ao" if h == 12 else "à" if h in (0, 1) else "às"
    return f"{prep} {hora_falada(h, m)}"


def frase_horas(dt):
    """'São seis e meia.' / 'É uma hora.' / 'É meio-dia.'"""
    return f"{'É' if dt.hour in (0, 1, 12) else 'São'} {hora_falada(dt.hour, dt.minute)}."


def saudacao(h):
    return "Bom dia" if 5 <= h < 12 else "Boa tarde" if 12 <= h < 18 else "Boa noite"


def quando_falado(alvo, agora):
    """'hoje, às seis horas' / 'amanhã, às sete e meia'."""
    dia = "hoje" if alvo.date() == agora.date() else "amanhã" if alvo.date() == (agora + timedelta(1)).date() \
        else alvo.strftime("dia %d")
    return f"{dia}, {as_horas(alvo.hour, alvo.minute)}"


def duracao_falada(segundos):
    """9000 -> 'duas horas e trinta minutos'; 90060 -> 'um dia, uma hora e um minuto'."""
    dias, resto = divmod(int(segundos), 86400)
    horas, minutos = resto // 3600, resto % 3600 // 60
    partes = []
    for n, um, varios in ((dias, "dia", "dias"), (horas, "hora", "horas"), (minutos, "minuto", "minutos")):
        if n:
            partes.append(f"{extenso(n, feminino=um == 'hora') if n <= 100 else n} {um if n == 1 else varios}")
    if not partes:
        return "menos de um minuto"
    return " e ".join([", ".join(partes[:-1]), partes[-1]]) if len(partes) > 1 else partes[0]


def proximo_horario(hora, minuto, periodo, agora):
    """'Às seis' -> o próximo 6:00 (da manhã ou da tarde, o que vier primeiro).
    periodo 'manha', 'tarde' ou 'noite' escolhe um dos dois."""
    if periodo == "manha":
        horas = [hora % 12]
    elif periodo == "tarde":
        horas = [hora % 12 + 12]
    elif periodo == "noite":
        horas = [0 if hora == 12 else hora % 12 + 12]
    else:
        horas = [hora % 12, hora % 12 + 12]
    alvos = []
    for h in horas:
        alvo = agora.replace(hour=h, minute=minuto, second=0, microsecond=0)
        if alvo <= agora:
            alvo += timedelta(days=1)
        alvos.append(alvo)
    return min(alvos)


class Relogio:
    """Coisas com hora marcada e avisos vindos de outras threads (ex.: 'a faxina terminou').
    marcar/cancelar podem vir da thread da janela do contador (o botão Cancelar): passam por um lock."""

    def __init__(self, agora=time.time, arquivo=ESTADO, monotonico=None):
        self.agora = agora           # dá pra trocar nos testes
        # O monotônico para enquanto o computador dorme; o de parede, não. Com relógio falso (testes) e sem
        # monotônico, os dois andam juntos: nunca "dormiu".
        self.monotonico = monotonico or (time.monotonic if agora is time.time else agora)
        self.arquivo = arquivo
        self.marcados = {}           # nome -> (quando, função)
        self._trava = threading.Lock()
        self.avisos = queue.Queue()  # textos pra falar quando o Orion estiver livre

    def agora_dt(self):
        return datetime.fromtimestamp(self.agora())

    def desvio(self):
        """Relógio de parede - monotônico. Cresce quando o computador dorme (suspensão)."""
        return self.agora() - self.monotonico()

    def marcar(self, nome, quando, funcao):
        with self._trava:
            self.marcados[nome] = (quando, funcao)

    def cancelar(self, nome):
        with self._trava:
            return self.marcados.pop(nome, None) is not None

    def quando(self, nome):
        with self._trava:
            return self.marcados[nome][0] if nome in self.marcados else None

    def vencidos(self):
        """Tira da lista e devolve as funções cuja hora chegou (a mais antiga primeiro)."""
        agora = self.agora()
        with self._trava:
            prontos = sorted((q, n) for n, (q, _) in self.marcados.items() if q <= agora)
            return [self.marcados.pop(n)[1] for _, n in prontos]

    def avisar(self, texto):
        """Pode ser chamado de outra thread."""
        self.avisos.put(texto)

    def proximo_aviso(self):
        try:
            return self.avisos.get_nowait()
        except queue.Empty:
            return None

    # ------------- o que precisa sobreviver a um reinício do Orion (o despertador) -------------
    def ler_estado(self):
        try:
            with open(self.arquivo, encoding="utf-8") as f:
                dados = json.load(f)
            return dados if isinstance(dados, dict) else {}
        except (OSError, ValueError):
            return {}

    def gravar_estado(self, **campos):
        dados = self.ler_estado()
        dados.update(campos)
        temporario = self.arquivo + ".tmp"
        try:
            with open(temporario, "w", encoding="utf-8") as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)
            os.replace(temporario, self.arquivo)
        except OSError as e:
            print(f"⚠ não consegui gravar {self.arquivo}: {e}")
