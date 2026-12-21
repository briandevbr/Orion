"""
Tradução offline português -> inglês ("Orion, como se diz bom dia em inglês").

Usa o modelo pt -> en do Argos Translate rodando direto no CTranslate2 + SentencePiece: nada sai do PC e não
precisa do pacote argostranslate inteiro (ele puxa o PyTorch, que é enorme). O texto só é traduzido e falado;
nunca vira comando.
"""

import os
import sys

from ajustes import TRADUCAO

_tradutor = None  # (sentencepiece, ctranslate2.Translator), carregado na primeira tradução


def _arquivos():
    return os.path.join(TRADUCAO, "model"), os.path.join(TRADUCAO, "sentencepiece.model")


def falta():
    """O que falta pra traduzir (texto pro terminal), ou None se está tudo pronto."""
    try:
        import ctranslate2  # noqa: F401
        import sentencepiece  # noqa: F401
    except ImportError:
        return (f"falta o ctranslate2 e o sentencepiece:  {os.path.dirname(sys.executable)}/pip install "
                "ctranslate2 sentencepiece")
    modelo, pedacos = _arquivos()
    if not (os.path.isdir(modelo) and os.path.isfile(pedacos)):
        return f"falta o modelo pt -> en do Argos Translate em {TRADUCAO} (ver o README)"
    return None


def traduzir(texto):
    """'bom dia' -> 'good morning'. Levanta exceção se der errado (quem chama avisa)."""
    global _tradutor
    if _tradutor is None:
        import ctranslate2
        import sentencepiece
        modelo, pedacos = _arquivos()
        _tradutor = (sentencepiece.SentencePieceProcessor(model_file=pedacos),
                     ctranslate2.Translator(modelo, device="cpu"))
    sp, tradutor = _tradutor
    resultado = tradutor.translate_batch([sp.encode(texto, out_type=str)], beam_size=4, replace_unknowns=True)
    # O vocabulário de saída do modelo tem pedaços que o sentencepiece.model (o de entrada) não conhece, e o
    # sp.decode deixava o "▁" grudado ("Good▁morning"). O "▁" marca o começo de cada palavra: vira espaço.
    return "".join(resultado[0].hypotheses[0]).replace("\u2581", " ").strip()
