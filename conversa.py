"""
Conversa: obrigado, repete, ajuda, "tudo bem?", "quem é você?" e "esquece".
"""

import itertools

import voz
from ajustes import NOME
from voz import falar, falar_ingles

_de_nada = itertools.cycle(["Às ordens, Senhor.", "Disponha, Senhor.", "Sempre às ordens, Senhor.",
                            "Por nada, Senhor."])

# O que o Orion conta no "ajuda" (a lista completa vai pro terminal)
RESUMO_AJUDA = ("Eu sei tocar e pausar música, pular, mudar o volume, dizer que música é, "
                "despertar você, modo estudo, pomodoro, abrir o OrganizeMe, status dos projetos, "
                "ler em inglês, palavra do dia, como está o PC, print, bloquear, suspender, reiniciar, faxina, "
                "modo noite, modo jogo, modo cinema, tô saindo e bom dia. A lista completa está no terminal, Senhor.")


def obrigado():
    falar(next(_de_nada))


def tudo_bem():
    falar("Tudo ótimo, Senhor. Todos os sistemas funcionando.")


def quem_sou():
    falar(f"Eu sou o {NOME}, seu assistente de voz. Eu rodo inteiro aqui no seu computador, "
          "e nada do que você fala sai daqui, Senhor.")


def esquece():
    falar("Tudo bem, Senhor.", lembrar_fala=False)


def repetir():
    anterior = voz.resposta_anterior()
    if not anterior:
        falar("Senhor, eu ainda não falei nada para repetir.", lembrar_fala=False)
        return
    for lingua, texto in anterior:
        if lingua == "en":
            falar_ingles(texto)
        else:
            falar(texto)


def ajuda(comandos):
    """Fala um resumo e mostra no terminal todas as frases, agrupadas por ação."""
    por_acao = {}
    for frase, (acao, _) in comandos.items():
        por_acao.setdefault(acao, []).append(frase)
    print(f"📖 o que o {NOME} entende (sempre com '{NOME}' antes):")
    for acao, frases in por_acao.items():
        exemplo = ", ".join(f'"{f}"' for f in frases[:6]) + (f" (+{len(frases) - 6})" if len(frases) > 6 else "")
        print(f"   {acao:<22} {exemplo}")
    print('   tocar <playlist>       "tocar" + o nome de uma playlist do playlists.json')
    falar(RESUMO_AJUDA, lembrar_fala=False)
