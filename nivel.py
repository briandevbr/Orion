#!/usr/bin/env python3
"""
nivel.py: mede o microfone por 5 s (pico e média) pra saber se o áudio está chegando.

Uso: python3 nivel.py   (fale normalmente enquanto ele mede)

Lê o microfone padrão do mesmo jeito que o Orion (parec ou arecord, 16 kHz, mono, 16 bits).
Só biblioteca padrão. Nada é gravado e nada sai do PC.
"""

import array
import shutil
import subprocess
import sys

TAXA = 16000                 # 16 kHz, mono, 16 bits (igual ao Orion)
SEGUNDOS = 5
BLOCO = TAXA * 2 // 2        # bytes de 0,5 s de áudio (uma linha na tela)
MAXIMO = 32767               # maior valor de uma amostra de 16 bits


def comando_microfone():
    if shutil.which("parec"):
        return ["parec", "--format=s16le", f"--rate={TAXA}", "--channels=1", "--latency-msec=100"]
    if shutil.which("arecord"):
        return ["arecord", "-q", "-f", "S16_LE", "-r", str(TAXA), "-c", "1", "-t", "raw"]
    sys.exit("✗ Não achei 'parec' nem 'arecord' pra ler o microfone.")


def medir(dados):
    """Devolve (pico, média) do volume de um pedaço de áudio."""
    amostras = array.array("h", dados[: len(dados) // 2 * 2])
    if sys.byteorder == "big":
        amostras.byteswap()
    if not amostras:
        return 0, 0
    volumes = [abs(a) for a in amostras]
    return min(max(volumes), MAXIMO), sum(volumes) // len(volumes)


def main():
    cmd = comando_microfone()
    print(f"🎙️  Medindo o microfone por {SEGUNDOS} s (via {cmd[0]}). Fale normalmente...\n")

    picos, medias = [], []
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for i in range(SEGUNDOS * 2):
            dados = proc.stdout.read(BLOCO)
            if not dados:
                break
            pico, media = medir(dados)
            picos.append(pico)
            medias.append(media)
            barra = "█" * round(30 * pico / MAXIMO)
            print(f"{(i + 1) / 2:4.1f} s   pico {pico:5d}   média {media:5d}   {barra}", flush=True)
    except KeyboardInterrupt:
        print()
    finally:
        proc.terminate()
        proc.wait()

    if not picos:
        sys.exit("✗ Não chegou nenhum áudio. Confira se o microfone está conectado.")

    pico, media = max(picos), sum(medias) // len(medias)
    print(f"\nResultado: pico {pico}, média {media}")
    if pico >= MAXIMO:
        print("⚠️  Estourando: baixe o volume de entrada e desligue a amplificação.")
    elif pico < 100:
        print("✗ Quase silêncio: microfone mudo ou entrada errada.")
        print("  Tente a tecla de mutar, Configurações → Som, ou: pactl set-source-mute @DEFAULT_SOURCE@ 0")
    elif pico < 1000:
        print("⚠️  Baixo: o áudio chega, mas fraco. Fale mais perto ou suba o volume de entrada.")
    else:
        print("✅ Microfone ok. Próximo passo: .venv/bin/python orion.py --ouvir")


if __name__ == "__main__":
    main()
