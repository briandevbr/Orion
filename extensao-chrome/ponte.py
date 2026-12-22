#!/usr/bin/env python3
"""
Ponte do Orion com a extensão do Chrome (native messaging). Não rode na mão: o Chrome abre este programa
quando a extensão liga, e fecha quando o Chrome fecha.

Ela escuta num socket só seu ($XDG_RUNTIME_DIR/orion-abas.sock, permissão 600). O Orion manda
{"fechar": [{"host": "youtube.com", "caminho": "/"}]} e recebe {"fechadas": 2}. A ponte só repassa isso pra
extensão: não abre site, não lê página e não roda comando nenhum.
A saída (stdout) é do Chrome: aviso vai pro stderr.
"""

import itertools
import json
import os
import socket
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # a pasta do Orion
from abas import MAIOR_MENSAGEM, PRAZO, SOCKET, alvos_validos, escrever_mensagem, ler_mensagem  # noqa: E402


class Ponte:
    """Repassa pedidos do socket pro Chrome e devolve a resposta certa pra cada um (pelo número do pedido)."""

    def __init__(self, entrada, saida):
        self.entrada, self.saida = entrada, saida
        self._trava = threading.Lock()
        self._chegou = threading.Condition(self._trava)
        self._respostas = {}
        self._numeros = itertools.count(1)
        self.aberta = True

    def ouvir_o_chrome(self):
        """Thread: lê as respostas da extensão. Quando o Chrome fecha a entrada, a ponte acaba."""
        while (msg := ler_mensagem(self.entrada)) is not None:
            if isinstance(msg, dict) and isinstance(msg.get("pedido"), int):
                with self._chegou:
                    self._respostas[msg["pedido"]] = msg
                    self._chegou.notify_all()
        with self._chegou:
            self.aberta = False
            self._chegou.notify_all()

    def pedir(self, alvos):
        """Manda pro Chrome e espera a resposta (até PRAZO). Devolve {"fechadas": n} ou {"erro": ...}."""
        with self._chegou:
            if not self.aberta:
                return {"erro": "o Chrome fechou"}
            numero = next(self._numeros)
            escrever_mensagem(self.saida, {"pedido": numero, "fechar": alvos})
            if not self._chegou.wait_for(lambda: numero in self._respostas or not self.aberta, timeout=PRAZO):
                return {"erro": "o Chrome não respondeu"}
            resposta = self._respostas.pop(numero, None)
        if not resposta:
            return {"erro": "o Chrome fechou"}
        fechadas = resposta.get("fechadas")
        return {"fechadas": fechadas} if isinstance(fechadas, int) else {"erro": str(resposta.get("erro"))[:200]}

    def atender(self, conexao):
        """Um pedido por conexão: uma linha JSON e uma linha de resposta."""
        with conexao:
            conexao.settimeout(PRAZO)
            dados = b""
            try:
                while not dados.endswith(b"\n") and len(dados) < MAIOR_MENSAGEM:
                    parte = conexao.recv(4096)
                    if not parte:
                        break
                    dados += parte
                pedido = json.loads(dados.decode() or "{}")
            except (OSError, ValueError):
                return
            alvos = alvos_validos(pedido.get("fechar") if isinstance(pedido, dict) else None)
            resposta = self.pedir(alvos) if alvos else {"fechadas": 0}
            try:
                conexao.sendall((json.dumps(resposta) + "\n").encode())
            except OSError:
                pass


def abrir_socket(caminho=SOCKET):
    """O socket do Orion. Se já tem outra ponte viva (outro perfil do Chrome), devolve None e esta fica quieta."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.bind(caminho)
    except OSError:
        teste = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            teste.connect(caminho)
            teste.close()
            s.close()
            return None  # tem outra ponte atendendo
        except OSError:
            teste.close()
            os.unlink(caminho)  # sobrou de uma ponte que morreu
            s.bind(caminho)
    os.chmod(caminho, 0o600)
    s.listen(4)
    return s


def main():
    ponte = Ponte(sys.stdin.buffer, sys.stdout.buffer)
    servidor = abrir_socket()
    if servidor is None:
        print("ponte do Orion: já tem outra rodando", file=sys.stderr)
        ponte.ouvir_o_chrome()
        return
    def ouvir_e_desligar():
        ponte.ouvir_o_chrome()
        try:
            servidor.shutdown(socket.SHUT_RDWR)  # acorda o accept() lá embaixo: o Chrome fechou
        except OSError:
            pass
    threading.Thread(target=ouvir_e_desligar, daemon=True).start()
    try:
        while ponte.aberta:
            try:
                conexao, _ = servidor.accept()
            except OSError:
                break
            ponte.atender(conexao)
    finally:
        servidor.close()
        try:
            os.unlink(SOCKET)
        except OSError:
            pass


if __name__ == "__main__":
    main()
