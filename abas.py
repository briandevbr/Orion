"""
Abas do Chrome: "Orion, fecha o YouTube" fecha as abas do YouTube.

Quem fecha é a extensão do Orion (extensao-chrome/), no seu Chrome de sempre. O Orion fala com ela por uma ponte
(extensao-chrome/ponte.py, que o próprio Chrome abre) num socket só seu ($XDG_RUNTIME_DIR, permissão 600).
O pedido leva só host e caminho tirados do SITES do ajustes.py: a voz nunca chega aqui.
Só biblioteca padrão e nada do Orion (a ponte usa este arquivo e não pode escrever nada na saída).
"""

import json
import os
import re
import socket
import struct
from urllib.parse import urlsplit

SOCKET = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", "orion-abas.sock")
PRAZO = 4.0           # segundos esperando a resposta do Chrome
MAIOR_MENSAGEM = 64 * 1024
_HOST_OK = re.compile(r"^[a-z0-9.-]{1,253}$")


def alvo(url):
    """'https://www.youtube.com/' -> {'host': 'youtube.com', 'caminho': '/'} (o que a extensão compara)."""
    partes = urlsplit(url)
    host = (partes.hostname or "").lower()
    host = host[4:] if host.startswith("www.") else host
    return {"host": host, "caminho": partes.path or "/"}


def alvos_validos(alvos):
    """Só host de letras, números, ponto e hífen, e caminho começando com '/' sem espaço.
    O resto é jogado fora."""
    if not isinstance(alvos, list):
        return []
    return [a for a in alvos if isinstance(a, dict) and isinstance(a.get("host"), str)
            and _HOST_OK.match(a["host"]) and isinstance(a.get("caminho"), str)
            and a["caminho"].startswith("/") and not re.search(r"\s", a["caminho"])]


def fechar_abas(alvos, caminho=SOCKET, prazo=PRAZO):
    """Pede pra extensão fechar as abas desses alvos. Devolve quantas fechou, ou None se não deu pra falar com
    ela (Chrome fechado, extensão não instalada ou ponte travada)."""
    alvos = alvos_validos(alvos)
    if not alvos:
        return 0
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(prazo)
            s.connect(caminho)
            s.sendall((json.dumps({"fechar": alvos}) + "\n").encode())
            dados = b""
            while not dados.endswith(b"\n") and len(dados) < MAIOR_MENSAGEM:
                parte = s.recv(4096)
                if not parte:
                    break
                dados += parte
        resposta = json.loads(dados.decode() or "{}")
    except (OSError, ValueError):
        return None
    fechadas = resposta.get("fechadas") if isinstance(resposta, dict) else None
    return fechadas if isinstance(fechadas, int) and not isinstance(fechadas, bool) and fechadas >= 0 else None


# ------------- o formato do native messaging (4 bytes com o tamanho + JSON), usado pela ponte -------------
def ler_mensagem(entrada):
    """Uma mensagem do Chrome, ou None se ele fechou a entrada."""
    cabeca = entrada.read(4)
    if len(cabeca) < 4:
        return None
    tamanho = struct.unpack("=I", cabeca)[0]
    if tamanho > MAIOR_MENSAGEM:
        return None
    corpo = entrada.read(tamanho)
    if len(corpo) < tamanho:
        return None
    try:
        return json.loads(corpo.decode())
    except ValueError:
        return {}


def escrever_mensagem(saida, objeto):
    corpo = json.dumps(objeto).encode()
    saida.write(struct.pack("=I", len(corpo)) + corpo)
    saida.flush()
