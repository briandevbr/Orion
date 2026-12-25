#!/usr/bin/env python3
"""
Orion — assistente de voz LOCAL (antes se chamava Iris).

Fale sempre "Orion" antes do comando:
  "Orion, tocar <nome>"           -> toca a playlist <nome> do playlists.json
  "Orion, pausar" / "Orion, continuar"
  "Orion, que música é essa?"     -> fala o nome da música e do artista
  "Orion, próxima" / "Orion, voltar"
  "Orion, volume trinta"          -> 30% ("aumentar o volume", "diminuir o volume", "mudo", "voltar o som")
  "Orion, me acorda às seis"      -> despertador com playlist ("às sete e meia da manhã", "soneca",
                                     "cancelar despertador", "quando é o despertador")
  "Orion, desligar o computador"  -> sem "sim" (SEM_CONFIRMAR), só com tudo bem ouvido: abre a barra
                                     DESLIGANDO do Super+End (dotfiles), que dá pra cancelar
  "Orion, reiniciar"              -> igual, na mesma barra com systemctl reboot
  "Orion, bloquear"               -> tranca a tela na hora
  "Orion, suspender"              -> sem "sim": pausa a música e suspende
  "Orion, espelhar tela"          -> telas, pelo mesmo script do Super+P (dotfiles).
  "Orion, estender tela"             Também vale "espelhar as telas" e "estender as telas"
  "Orion, só notebook"
  "Orion, só monitor"
  "Orion, abrir filmes"           -> abre o Gocine no navegador ("abrir séries" e "abrir cinema" também)
  "Orion, modo estudo"            -> estende as telas, Notion + freeCodeCamp + lo-fi ("hora de estudar")
  "Orion, pomodoro"               -> 25 min de foco e 5 de pausa, falando cada troca, com janela ("quanto
                                     falta", "pausar o pomodoro", "parar pomodoro")
  "Orion, conta vinte minutos"    -> contador com janela ("conta trinta segundos", "me avisa em dez minutos",
                                     "pausar o contador", "cancelar o contador", "quanto falta no contador")
  "Orion, abrir organize me"      -> VS Code na pasta + servidor local + navegador (PROJETOS no ajustes.py)
  "Orion, status dos projetos"    -> arquivos mudados e commits pra enviar (só LÊ o git, nunca muda nada)
  "Orion, lê em inglês"           -> lê o texto copiado (Ctrl+C) com voz em inglês ("lê em inglês devagar",
                                     "lê o texto" em português)
  "Orion, palavra do dia"         -> uma palavra em inglês da sua lista (palavras.json), com exemplo
                                     ("outra palavra", "repete a palavra")
  "Orion, como tá o pê cê"        -> processador, temperatura, memória, disco e há quanto tempo está ligado
  "Orion, print"                  -> print da tela inteira na pasta Imagens ("tira um print", "captura de tela")
  "Orion, faxina"                 -> pergunta, e no "sim" roda o clean do dotfiles num terminal; quando
                                     você fecha o terminal, ele fala quanto espaço liberou
  "Orion, modo noite"             -> brilho do monitor externo em 30% (ddcutil) e volume em 20%
                                     ("modo dia", "brilho cinquenta", "mais brilho", "menos brilho")
  "Orion, modo jogo"              -> pergunta, e no "sim" fecha o VS Code e o Chrome e abre o Minecraft
                                     ("vamos jogar"; "abrir maine craft" só abre o jogo)
  "Orion, modo cinema"            -> pausa a música, deixa só o monitor e abre o Gocine ("hora do filme")
  "Orion, já volto"               -> sem "sim": pausa a música, tranca a tela e suspende ("tô saindo", "fui").
                                     "Orion, voltei" diz quanto tempo você ficou fora e solta a música de novo
  "Orion, bom dia"                -> hora, data, clima (wttr.in) e a sua agenda (agenda.json). "Boa noite",
                                     de noite: o resumo de amanhã e o despertador. Também: "que horas são",
                                     "que dia é hoje", "previsão do tempo", "vai chover", "agenda"
  "Orion, abre o YouTube"         -> sites e apps da lista fixa (SITES e APPS no ajustes.py): "entra no
                                     instagram", "vai no zape", "abre o terminal", "abre o gravador" (OBS)
  "Orion, fecha o YouTube"        -> fecha só as abas daquele site (extensão do Chrome) ou aquele app
  "Orion, pausa e abre o YouTube" -> vários comandos numa fala só ("e", "depois", "em seguida"...)
  "Orion, onde eu parei?"         -> o projeto mexido por último: abre no VS Code e lê o último commit
  "Orion, modo ditado"            -> o que você fala é digitado onde está o cursor ("parar ditado" sai)
  "Orion, como se diz bom dia em inglês?" -> tradução offline, falada em português e em inglês
  "Orion, testa a internet"       -> download, upload e ping (speedtest-cli)
  "Orion, atualiza o sistema"     -> pergunta, e no "sim" roda o upgrade do dotfiles num terminal
  "Orion, fecha tudo"             -> sem "sim": fecha com calma os apps do FECHAR_TUDO
  "Orion, grava a tela"           -> grava a tela na pasta Vídeos ("para de gravar" salva)
  Enquanto ele fala, "chega", "já entendi", "tá bom"... calam a voz (sem "Orion"; a ação continua).
  "Orion, ajuda"                  -> o que ele sabe fazer (e a lista completa no terminal)
  "Orion, repete"                 -> repete a última resposta inteira ("o que você disse")
  "Orion, obrigado", "tudo bem", "quem é você", "esquece"
A lista completa de frases fica no frases.py.

O Orion fala tudo o que vai fazer (a voz é a VOZ_KOKORO do ajustes.py). Quando ouve "Orion", ele abaixa a música
(e vídeos) e devolve o volume no fim da conversa (ABAIXAR_MUSICA no ajustes.py).

Segurança: o texto reconhecido NUNCA vira comando de shell. Ele só escolhe
uma ação de uma lista fixa (ver frases.py e Orion.acoes). Fora da lista = "não entendi".
Tudo roda no PC: o áudio não sai daqui.

Os arquivos:
  orion.py      o ouvido e o cérebro: microfone -> Vosk -> frase -> ação
  ajustes.py   tudo o que dá pra mudar (confiança, voz, sites...)
  frases.py    a lista fixa de frases que ele entende
  voz.py       a voz (Kokoro, espeak-ng), em português e em inglês
  musica.py    o Spotify e o volume
  estudo.py    modo estudo, pomodoro, projetos, git, leitura em inglês e palavra do dia
  relogio.py   horas por extenso, despertador e tudo o que tem hora marcada
  conversa.py  obrigado, repete, ajuda e conversa
  sistema.py   desligar, telas, sites, apps e o digitar do ditado
  pc.py        como está o computador, print, faxina, brilho, internet, atualizar e gravar a tela
  rotina.py    modo jogo, modo cinema, fecha tudo, "tô saindo" e "bom dia"
  traducao.py  tradução offline português -> inglês (modelo do Argos Translate)

Uso:
  python orion.py                         normal (microfone)
  python orion.py --dry-run               desligar e telas só são simulados (a barra aparece, mas não desliga)
  python orion.py --ouvir                 diagnóstico: mostra o que ouviu e se ativaria (não executa nada)
  python orion.py --arquivo teste.wav     usa um WAV (16 kHz, mono, 16 bits) no lugar do microfone
"""

import argparse
import array
import fcntl
import json
import math
import os
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time
import wave
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # os outros arquivos do Orion moram aqui

import abas  # noqa: E402
import contador  # noqa: E402
import conversa  # noqa: E402
import estudo  # noqa: E402
import musica  # noqa: E402
import pc  # noqa: E402
import relogio  # noqa: E402
import rotina  # noqa: E402
import sistema  # noqa: E402
import tempos  # noqa: E402
import traducao  # noqa: E402
import voz  # noqa: E402
from ajustes import (ABAIXAR_MUSICA, APPS, BLOCO, SITES, CONFIANCA_COM_COMANDO, CONFIANCA_DO_COMANDO,  # noqa: E402
                     CONFIANCA_MINIMA, CONFIANCA_PARAR, DITADO_SILENCIO, ESPERA_COMANDO, INTERROMPER, ESPERA_CONFIRMA, ESPERA_CONTINUAR, FATOR_ABAIXAR,
                     FORA_DA_JANELA, JANELA_CONTINUACAO, JANELA_NOME_FRACO, LOG, MAX_EMENDADOS, MICROFONE_LIMPO, MODELO, NOME,
                     PLAYLIST_DESPERTADOR, SEM_CONFIRMAR,
                     SEM_FEEDBACK, TAXA, TRAVA_SEM_CONFIRMAR, USAR_GRAMATICA, VOLUME_DESPERTADOR, FIM_RAPIDO)
from frases import (COMANDOS, CONECTORES, PALAVRINHAS, PARAR_DITADO, PEDIR_TRADUCAO, WAKE, achar, com_acentos,  # noqa: E402
                    fim_de_parar, frase_a_traduzir, gramatica_confirmacao, gramatica_parar, montar_gramatica, normalizar,
                    onde_para_o_ditado, pede_parar, resposta, segmentar, sem_o_ingles, separado_por_conectores)
from voz import apitar, falar  # noqa: E402

# Por quanto tempo (s, hora de verdade) ele fica de olho num som que sumiu abaixado (aba fechada, jogo fechado
# enquanto ouvia): o PipeWire lembra o volume baixo, e o próximo som daquele programa nasce em 30%, mesmo dias
# depois. Fica guardado no orion-estado.json, então vale depois de religar.
# Só mexe em som EXATAMENTE no nível abaixado.
VIGIAR_PRESOS = 30 * 24 * 3600

# Ações perigosas: ação -> (pergunta, o que continua igual se cancelar, nome falado). Pedem um "sim", menos as do
# SEM_CONFIRMAR do ajustes.py (essas rodam na hora, com as regras de segurança de lá).
# Em comandos emendados, só UMA perigosa por fala (a primeira): as outras ficam de fora, com aviso.
CONFIRMAR = {
    "desligar": ("Desligar o computador. Confirma, Senhor? Diga sim ou não.", "O computador continua ligado.",
                 "desligar"),
    "reiniciar": ("Reiniciar o computador. Confirma, Senhor? Diga sim ou não.", "O computador continua ligado.",
                  "reiniciar"),
    "suspender": ("Suspender o computador. Confirma, Senhor? Diga sim ou não.", "O computador continua ligado.",
                  "suspender"),
    "modo_jogo": ("Modo jogo: vou fechar o VS Code e o Chrome e abrir o Minecraft. Salvou tudo? Confirma, Senhor?",
                  "Nada foi fechado.", "o modo jogo"),
    "faxina": ("Faxina no sistema: caches, lixo e logs antigos. Vai pedir a sua senha no terminal. Confirma, Senhor?",
               "Nada foi apagado.", "a faxina"),
    "atualizar": ("Atualizar o sistema pelo upgrade do dotfiles. Vai pedir a sua senha no terminal. Confirma, Senhor?",
                  "Nada foi atualizado.", "a atualização"),
    "fechar_tudo": ("Fechar tudo: os apps abertos da lista, menos o terminal e eu. Salvou tudo? Confirma, Senhor?",
                    "Nada foi fechado.", "o fecha tudo"),
}



def nome_da_perigosa(acao):
    return CONFIRMAR[acao][2] if acao in CONFIRMAR else acao.replace("_", " ")


def confianca_das_partes(partes, confs):
    """A menor confiança das palavras de cada parte do segmentar() (as partes cobrem a fala, na ordem)."""
    saida, i = [], 0
    for parte in partes:
        n = len(parte[-1])
        saida.append(min(confs[i:i + n], default=1.0))
        i += n
    return saida


def contador_duvidoso(partes):
    """'Conta vinte semanas': palavra desconhecida colada no tempo pode ser outra unidade. Na dúvida, o contador
    não roda: o tempo e a palavra viram um trecho só que ele não entendeu."""
    saida, pular = [], False
    for parte, seguinte in zip(partes, partes[1:] + [None]):
        if pular:
            pular = False
        elif parte[0] == "comando" and parte[1][0] == "contador" and seguinte and seguinte[0] == "?":
            saida.append(("?", list(parte[2]) + list(seguinte[1])))
            pular = True
        else:
            saida.append(parte)
    return saida


def tirar_acoes_desconhecidas(acoes):
    """SEM_CONFIRMAR, SEM_FEEDBACK e FORA_DA_JANELA do ajustes.py: ação que não existe sai da lista, com aviso."""
    for nome, lista in (("SEM_CONFIRMAR", SEM_CONFIRMAR), ("SEM_FEEDBACK", SEM_FEEDBACK),
                        ("FORA_DA_JANELA", FORA_DA_JANELA)):
        for acao in [a for a in lista if a not in acoes]:
            print(f"⚠ ajustes.py: {nome} tem '{acao}', que não é uma ação do {NOME}: ficou de fora")
            lista.remove(acao)


def ler_resultado(js):
    """JSON do Vosk -> lista de (palavra_normalizada, confiança), sem [unk]."""
    r = json.loads(js)
    if "result" in r:
        itens = [(w["word"], w.get("conf", 1.0)) for w in r["result"]]
    else:
        itens = [(w, 1.0) for w in r.get("text", "").split()]
    return [(normalizar(w), c) for w, c in itens if normalizar(w)]


# ----------------------------- CÉREBRO (estados) -----------------------------
def _preso_valido(p):
    """[programa, volumes, volumes abaixados] lido do orion-estado.json (pode ter sido editado à mão)."""
    return (isinstance(p, list) and len(p) == 3 and isinstance(p[0], str) and p[0]
            and all(isinstance(v, list) and v and all(isinstance(x, int) for x in v) for v in p[1:])
            and len(p[1]) == len(p[2]))


class Orion:
    """parado -> (ouviu 'Orion') -> esperando -> executa | ação perigosa -> confirmando -> sim/não/tempo."""

    def __init__(self, playlists, dry_run=False, so_ouvir=False, limpar_audio=lambda: None, agora=time.time):
        self.playlists = playlists
        self.dry_run = dry_run
        self.so_ouvir = so_ouvir
        self._limpar_audio = limpar_audio  # joga fora o áudio gravado enquanto o Orion falava
        self.estado = "parado"  # + "ditando" e "traduzindo": aí só o reconhecedor livre ouve
        self.criar_livre = None           # cria um reconhecedor SEM gramática (ou com uma pequena); o main() liga
        self.livre = None                 # o reconhecedor livre ligado agora (só no ditado e na tradução)
        self.livre_parar = None           # junto com o ditado: uma gramática pequena que só ouve o "parar ditado"
        self.gramatica_parar_ditado = None  # o main() monta (precisa do modelo)
        self.fala_audio = []              # o áudio da fala atual (pra tradução "numa fala só")
        self.ditado_ate = 0.0
        self.pendente = None              # (ação, argumento) esperando o "sim"
        self.prazo = 0.0
        self.avisar_em = None             # quando falar "Pode falar" depois de um "Orion" sozinho
        self.continuou = False            # você continuou falando depois do "Orion": ele não interrompe
        self.talvez_ate = None            # ouviu um "Orion" fraco sozinho: um comando claro até aqui vale
        self.t = 0.0                      # tempo de áudio já ouvido (s)
        self.falas = self.ativacoes = 0
        self.abaixados = []               # sons abaixados enquanto ele ouve (ver ABAIXAR_MUSICA)
        self.presos, self.presos_ate, self.presos_visto = [], 0.0, 0.0  # som que sumiu abaixado (ver som_de_volta)
        self.memoria_vista, self.cura = 0.0, None  # a memória de volumes do PipeWire (ver conferir_memoria)
        self.abaixou_em = 0.0
        self.relogio = relogio.Relogio(agora)  # despertador, pomodoro e avisos (hora de verdade)
        self.despertou_em = None          # quando o despertador tocou (pra soneca)
        self.janelas = contador.Janelas()  # as janelas do contador e do pomodoro (fecham todas quando ele sai)
        self.pomodoro = estudo.Pomodoro(self.relogio, self.janelas)
        self.contadores = contador.Contadores(self.relogio, self.janelas)
        self.ausencia = rotina.Ausencia(self.relogio, self.motivo_pra_nao_suspender)
        self.palavras = estudo.Palavras(hoje=lambda: self.relogio.agora_dt().date())
        self.trava = {}                   # ação do SEM_CONFIRMAR -> até quando pedir de novo é ignorado (self.t)
        self.continua_ate = None          # janela de continuação aberta até aqui (self.t); None = fechada
        self.comecou_em = None            # quando a fala atual começou (o rodar() calcula; None = self.t)
        tirar_acoes_desconhecidas(self.acoes())

    def limpar_audio(self):
        self.fala_audio.clear()
        for rec in (self.livre, self.livre_parar):
            if rec is not None:
                rec.Reset()
        self._limpar_audio()

    def acoes(self):
        """Ação -> o que fazer. É a ÚNICA ponte entre o que foi ouvido e o que roda no PC."""
        return {
            "tocar": lambda arg: musica.tocar(self.playlists[arg]),
            "pausar": lambda arg: musica.pausar(),
            "continuar": lambda arg: musica.continuar(),
            "que_musica": lambda arg: musica.que_musica(),
            "proxima": lambda arg: musica.proxima(),
            "anterior": lambda arg: musica.anterior(),
            "volume": lambda arg: musica.volume(arg),
            "volume_passo": lambda arg: musica.volume_passo(arg),
            "qual_volume": lambda arg: musica.qual_volume(),
            "mudo": lambda arg: musica.mudo(),
            "tirar_mudo": lambda arg: musica.tirar_mudo(),
            "telas": lambda arg: sistema.mudar_telas(arg, self.dry_run),
            "filmes": lambda arg: sistema.abrir_filmes(),
            "desligar": lambda arg: sistema.desligar(self.dry_run),
            "reiniciar": lambda arg: sistema.reiniciar(self.dry_run),
            "bloquear": lambda arg: sistema.bloquear(self.dry_run),
            "suspender": lambda arg: sistema.suspender(self.dry_run),
            "como_esta_pc": lambda arg: pc.como_esta(),
            "print": lambda arg: pc.tirar_print(),
            "faxina": lambda arg: pc.faxina(self.relogio, self.dry_run),
            "modo_noite": lambda arg: pc.modo_noite(self.dry_run),
            "modo_jogo": lambda arg: rotina.modo_jogo(self.dry_run),
            "minecraft": lambda arg: rotina.abrir_minecraft(),
            "modo_cinema": lambda arg: rotina.modo_cinema(self.dry_run),
            "sair": lambda arg: self.ausencia.sair(self.dry_run),
            "voltei": lambda arg: self.ausencia.voltar(),
            "resumo": lambda arg: self.resumo(arg),
            "obrigado": lambda arg: conversa.obrigado(),
            "repetir": lambda arg: conversa.repetir(),
            "ajuda": lambda arg: conversa.ajuda(COMANDOS),
            "tudo_bem": lambda arg: conversa.tudo_bem(),
            "quem_sou": lambda arg: conversa.quem_sou(),
            "esquece": lambda arg: conversa.esquece(),
            "horas": lambda arg: falar(f"{relogio.frase_horas(self.relogio.agora_dt())[:-1]}, Senhor."),
            "data": lambda arg: self.data(),
            "clima": lambda arg: self.clima(amanha=arg),
            "chover": lambda arg: rotina.vai_chover(self.relogio.agora_dt()),
            "agenda": lambda arg: rotina.agenda(self.relogio.agora_dt(), amanha=arg),
            "modo_dia": lambda arg: pc.modo_dia(self.dry_run),
            "brilho": lambda arg: pc.brilho(arg, self.dry_run),
            "brilho_passo": lambda arg: pc.brilho_passo(arg, self.dry_run),
            "despertador": lambda arg: self.marcar_despertador(*arg),
            "cancelar_despertador": lambda arg: self.cancelar_despertador(),
            "qual_despertador": lambda arg: self.qual_despertador(),
            "soneca": lambda arg: self.soneca(arg),
            "palavra_do_dia": lambda arg: self.palavras.do_dia(),
            "outra_palavra": lambda arg: self.palavras.outra(),
            "repetir_palavra": lambda arg: self.palavras.repetir(),
            "ler": lambda arg: estudo.ler_copiado(ingles=arg[0] == "en", devagar=arg[1]),
            "status_projetos": lambda arg: estudo.status_projetos(arg),
            "abrir_projeto": lambda arg: self.abrir_projeto(arg),
            "codigo_orion": lambda arg: estudo.abrir_codigo_orion(),
            "parar_servidor": lambda arg: estudo.parar_servidor(),
            "pomodoro": lambda arg: self.pomodoro.iniciar(),
            "parar_pomodoro": lambda arg: self.pomodoro.parar(),
            "quanto_falta": lambda arg: self.quanto_falta(),
            "pausar_pomodoro": lambda arg: self.pomodoro.pausar(),
            "continuar_pomodoro": lambda arg: self.pomodoro.continuar(),
            "contador": lambda arg: self.contadores.iniciar(arg),
            "pausar_contador": lambda arg: self.contadores.pausar(arg),
            "continuar_contador": lambda arg: self.contadores.continuar(arg),
            "cancelar_contador": lambda arg: self.contadores.cancelar(arg),
            "quanto_falta_contador": lambda arg: self.contadores.quanto_falta(arg),
            "modo_estudo": lambda arg: estudo.modo_estudo(self.dry_run, arg),
            "abrir": lambda arg: self.abrir(arg),
            "fechar": lambda arg: self.fechar(arg),
            "onde_parei": lambda arg: estudo.onde_parei(self.relogio.ler_estado().get("ultimo_projeto")),
            "ditado": lambda arg: self.comecar_ditado(),
            "parar_ditado": lambda arg: falar("Senhor, o ditado já está desligado."),
            "traduzir": lambda arg: self.pedir_traducao(),
            "internet": lambda arg: pc.testar_internet(self.relogio),
            "atualizar": lambda arg: pc.atualizar_sistema(self.relogio, self.dry_run),
            "fechar_tudo": lambda arg: rotina.fechar_tudo(self.dry_run),
            "gravar_tela": lambda arg: pc.gravar_tela(),
            "parar_gravacao": lambda arg: pc.parar_gravacao(),
        }

    def abrir_projeto(self, nome):
        """Abre e lembra qual foi (pro 'onde eu parei')."""
        estudo.abrir_projeto(nome)
        pasta = estudo.pasta_do_projeto(nome)
        if os.path.isdir(pasta):
            self.relogio.gravar_estado(ultimo_projeto={"pasta": pasta, "quando": time.time()})

    # ------------------- DITADO E TRADUÇÃO (reconhecedor sem gramática) -------------------
    def _ligar_livre(self, estado):
        if not self.criar_livre:
            falar("Senhor, isso só funciona com o microfone.")
            return False
        self.livre = self.criar_livre()
        if estado == "ditando" and self.gramatica_parar_ditado:
            self.livre_parar = self.criar_livre(self.gramatica_parar_ditado)
        self.estado = estado
        return True

    def _desligar_livre(self):
        self.livre = self.livre_parar = None
        self.estado = "parado"

    def comecar_ditado(self):
        if not sistema.digitador():
            print("⚠ falta o programa que digita no Wayland. Instale:  sudo apt install wtype")
            falar("Senhor, falta o programa que digita. O comando para instalar está no terminal.")
            return
        if self._ligar_livre("ditando"):
            self.ditado_ate = self.t + DITADO_SILENCIO
            falar("Modo ditado, Senhor. Pode falar. Para sair, diga: parar ditado.")

    def pedir_traducao(self, frase=""):
        """'Como se diz X em inglês': traduz X. Sem o X ('Orion, como se diz'), pergunta e ouve a frase."""
        if frase:
            self.traduzir(frase)
        elif self._ligar_livre("traduzindo"):
            self.prazo = self.t + 2 * ESPERA_COMANDO
            falar("Qual frase, Senhor?")

    def traduzir(self, frase):
        falta = traducao.falta()
        if falta:
            print(f"⚠ tradução: {falta}")
            falar("Senhor, falta o tradutor offline. O que instalar está no terminal.")
            return
        try:
            ingles = traducao.traduzir(frase)
        except Exception as e:  # modelo corrompido, memória... o Orion continua de pé
            print(f"⚠ a tradução falhou: {e}")
            falar("Senhor, a tradução falhou.")
            return
        print(f"🌎 {frase} -> {ingles}")
        if not ingles:
            falar("Senhor, não consegui traduzir.")
            return
        falar(f"{frase[0].upper()}{frase[1:]}, em inglês, é:")
        voz.falar_ingles(ingles)

    def ouviu_livre(self, texto, parar=False):
        """O que o reconhecedor livre ouviu. No ditado, é DIGITADO (nunca executado); na tradução, é traduzido.
        parar=True: a gramática do "parar ditado" ouviu o pedido (o texto já vem cortado antes dele)."""
        texto = " ".join(texto.split())
        if not texto and not parar:
            return
        if self.estado == "traduzindo":
            self._desligar_livre()
            palavras = texto.split()
            frase = " ".join(palavras[1:] if normalizar(palavras[0]) == WAKE else palavras)
            self.traduzir(frase_a_traduzir(frase) or frase)
            self.limpar_audio()
            return
        if self.estado != "ditando":
            return
        self.ditado_ate = self.t + DITADO_SILENCIO
        originais = texto.split()
        onde = onde_para_o_ditado([normalizar(p) for p in originais])
        if onde is not None or parar:
            antes = originais[:onde] if onde is not None else originais
            if antes and normalizar(antes[-1]) == WAKE:  # "... Orion, parar ditado"
                antes = antes[:-1]
            if antes:
                sistema.digitar(" ".join(antes) + " ")
            print(f"⌨ ditado: {' '.join(antes)!r} e saiu")
            self._desligar_livre()
            falar("Ditado encerrado, Senhor.")
            self.limpar_audio()
            return
        print(f"⌨ ditado: {texto!r}")
        if not sistema.digitar(texto + " "):
            falar("Senhor, não consegui digitar.")

    def abrir(self, qual):
        """'Orion, abrir X': um site ou app da lista fixa (SITES e APPS do ajustes.py)."""
        if qual in SITES:
            sistema.abrir_site(SITES[qual]["url"], f"Abrindo {SITES[qual]['nome']}, Senhor.")
        else:
            achar = {"vscode": estudo.comando_vscode, "spotify": musica.comando_spotify}.get(qual)
            sistema.abrir_app(APPS[qual], achar() if achar else None)

    def fechar(self, qual):
        """'Orion, fecha o X': o app (pkill -x do APPS) ou as abas do site (SITES), pela extensão do Chrome."""
        if qual in APPS:
            rotina.fechar_app(self.dry_run, APPS[qual])
            return
        nome, alvo = SITES[qual]["nome"], abas.alvo(SITES[qual]["url"])  # o endereço vem do ajustes, nunca da voz
        if self.dry_run:
            print(f"🧪 [dry-run] aqui eu pediria pra extensão fechar as abas de {alvo}  (NÃO executado)")
            falar(f"Simulação, Senhor. Eu fecharia as abas d{nome}.")
            return
        fechadas = abas.fechar_abas([alvo])
        tempos.marcar("efeito")
        print(f"🗂 fechar abas de {alvo}: {fechadas}")
        if fechadas is None:
            falar("Senhor, não consegui falar com o Chrome. Ele está aberto, com a extensão do Orion?")
        elif fechadas == 0:
            falar(f"Não tinha aba d{nome} aberta, Senhor.")
        else:
            falar(f"Fechei {'a aba' if fechadas == 1 else f'{relogio.extenso(fechadas, True)} abas'} d{nome}, Senhor.")

    def _falar(self, texto, lembrar_fala=True):
        falar(texto, lembrar_fala=lembrar_fala)
        self.limpar_audio()

    def _ativa(self, itens):
        """'Orion' precisa ser a PRIMEIRA palavra e ter confiança suficiente. Um 'Orion' mais fraco
        (CONFIANCA_COM_COMANDO) também vale se o resto for um comando completo da lista, bem ouvido."""
        if not itens or itens[0][0] != WAKE:
            return False
        if itens[0][1] >= CONFIANCA_MINIMA:
            return True
        return itens[0][1] >= CONFIANCA_COM_COMANDO and self._comando_claro(itens[1:])

    def _comando_claro(self, itens, sem_palavrinhas=False):
        """Um ou mais comandos completos da lista (emendados valem), sem sobra, com cada palavra bem ouvida
        (CONFIANCA_DO_COMANDO). sem_palavrinhas=True (a janela): artigos e conectores ("o", "a", "e") não contam
        na confiança: o Vosk dá nota baixa pra eles (medido: "abre o Instagram" passava em 1 de 6, o "o" com 0,6)."""
        leves = PALAVRINHAS | {normalizar(c) for c in CONECTORES} if sem_palavrinhas else set()
        if not itens or min([c for p, c in itens if p not in leves] or [0.0]) < CONFIANCA_DO_COMANDO:
            return False
        partes = segmentar([p for p, _ in itens], self.playlists)
        return any(p[0] == "comando" for p in partes) and all(p[0] != "?" for p in partes)

    def _depois_de_nome_fraco(self, itens):
        """'Orion' [pausa] 'pausar', com o 'Orion' fraco: o comando claro que vem logo depois vale.
        Ao mesmo tempo, guarda se ESTA fala é um 'Orion' fraco sozinho (pra próxima)."""
        vale = (self.talvez_ate is not None and self.t <= self.talvez_ate and itens[0][0] != WAKE
                and self._comando_claro(itens))
        fraco = len(itens) == 1 and itens[0][0] == WAKE and CONFIANCA_COM_COMANDO <= itens[0][1] < CONFIANCA_MINIMA
        self.talvez_ate = self.t + JANELA_NOME_FRACO if fraco else None
        return vale

    def _da_janela(self, itens):
        """Janela de continuação (JANELA_CONTINUACAO): a fala sem "Orion" que COMEÇA logo depois de um comando que
        rodou vale, se for uma lista de comandos completos, cada palavra bem ouvida. Nunca os do SEM_CONFIRMAR
        nem perguntas e conversa (FORA_DA_JANELA), e nunca começando com um artigo solto ("a próxima estação")."""
        inicio = self.comecou_em if self.comecou_em is not None else self.t
        if self.continua_ate is None or inicio > self.continua_ate or itens[0][0] in (WAKE, "o", "a", "os", "as"):
            return False
        if not self._comando_claro(itens, sem_palavrinhas=True):
            return False
        fora = [p[1][0] for p in segmentar([p for p, _ in itens], self.playlists)
                if p[0] == "comando" and (p[1][0] in SEM_CONFIRMAR or p[1][0] in FORA_DA_JANELA)]
        if fora:
            print(f"↪ janela de continuação: {fora[0]} só com o '{NOME}' antes (ignorado)")
            return False
        return True

    def _abrir_janela(self):
        """Depois de um comando que rodou (e o Orion parado, nem no ditado nem na tradução)."""
        self.continua_ate = self.t + JANELA_CONTINUACAO if JANELA_CONTINUACAO > 0 and self.estado == "parado" else None

    def ouviu(self, itens):
        palavras = [p for p, _ in itens]
        if not palavras:
            return
        if self.so_ouvir:
            self.falas += 1
            ativa = self._depois_de_nome_fraco(itens) or self._ativa(itens)
            self.ativacoes += ativa
            confs = " ".join(f"{p}({c:.2f})" for p, c in itens)
            print(f"[{self.t:7.1f}s] {confs:<45} {'→ ATIVARIA' if ativa else '  -'}   "
                  f"[ativações: {self.ativacoes} de {self.falas} falas]")
            return

        if self.estado == "confirmando":
            resto = palavras[1:] if palavras[0] == WAKE else palavras
            if not resto:  # só "Orion" de novo: continua esperando o sim/não
                return
            self.estado = "parado"
            acao, arg = self.pendente
            if resposta(resto):
                print(f"✅ confirmado (ouvi: {' '.join(f'{p}({c:.2f})' for p, c in itens)})")
                self.fazer(acao, arg)
                self.limpar_audio()  # joga fora o que gravou enquanto a ação rodava
            else:  # "não" ou qualquer outra coisa cancela
                print(f"❌ cancelado (ouvi: {' '.join(resto)})")
                self._falar(f"Cancelado, Senhor. {CONFIRMAR[acao][1]}")
            return

        if self.estado == "esperando":  # depois de um "Orion" bem ouvido sozinho
            resto = itens[1:] if palavras[0] == WAKE else itens
            if resto:
                self.estado = "parado"
                self.executar([p for p, _ in resto], [c for _, c in resto], origem="forte")
            return

        # estado "parado": sem "Orion" no começo, ignora em silêncio
        if self._depois_de_nome_fraco(itens):
            print(f"👂 '{NOME}' fraco e, logo depois, um comando claro: {' '.join(palavras)}")
            self.executar(palavras, [c for _, c in itens], origem="fraco")
            return
        if self._da_janela(itens):
            print(f"↪ janela de continuação: {' '.join(palavras)}")
            self.executar(palavras, [c for _, c in itens], origem="continuacao")
            return
        if not self._ativa(itens):
            return
        resto = palavras[1:]
        if not resto:
            print(f"👂 ouvi '{NOME}', pode falar...")
            self.estado = "esperando"
            self.continuou = False
            self.avisar_em = self.t + ESPERA_CONTINUAR  # o "Pode falar" só sai se você não continuar falando
            self.prazo = self.avisar_em + ESPERA_COMANDO
            return
        self.executar(resto, [c for _, c in itens[1:]], origem="forte" if itens[0][1] >= CONFIANCA_MINIMA else "fraco")

    def executar(self, palavras, confs=None, origem="forte"):
        """confs = a confiança de cada palavra. origem = como o comando chegou: "forte" ("Orion" bem ouvido),
        "fraco" ("Orion" fraco + comando claro) ou "continuacao" (a janela de continuação, sem "Orion")."""
        confs = list(confs) if confs is not None else [1.0] * len(palavras)
        # o que ele ouviu, com a confiança: sem isto, o log mostra só a ação, e um comando que você não pediu
        # (ex.: o modo noite baixando o volume) não tinha como ser explicado
        print(f"👂 ouvi: {' '.join(f'{p}({c:.2f})' for p, c in zip(palavras, confs))}"
              + (f" [{origem}]" if origem != "forte" else ""))
        voz.nova_resposta()  # o que ele falou antes vira a "resposta anterior" (pro "repete")
        partes = contador_duvidoso(segmentar(palavras, self.playlists))
        if partes and partes[0][:2] == ("comando", ("traduzir", None)):
            # "Como se diz bom dia em inglês": o resto da fala não está na lista, então ela é ouvida de novo
            # pelo reconhecedor livre (o que vem depois do "como se diz" é só traduzido, nunca executado)
            print(f"🎯 comando: traduzir ({' '.join(palavras)})")
            tempos.marcar("comando", rotulo="traduzir")
            self.pedir_traducao(self.frase_falada())
            self.limpar_audio()
            return
        comandos = [(*p[1], c) for p, c in zip(partes, confianca_das_partes(partes, confs)) if p[0] == "comando"]
        perdidos = [com_acentos(p[1]) for p in partes if p[0] == "?"]
        tempos.marcar("comando", rotulo=" + ".join(a + (f" {g}" if g is not None else "") for a, g, _ in comandos)
                      or "não entendi")
        self.continua_ate = None  # a janela fecha; abre de novo se este comando rodar
        if not comandos or not separado_por_conectores(partes):
            print(f"❓ não entendi: '{' '.join(palavras)}' (nada executado)")
            self._falar("Não entendi, Senhor.", lembrar_fala=False)
            return
        demais = max(0, len(comandos) - MAX_EMENDADOS)
        if demais:
            print(f"✂ {len(comandos)} comandos numa fala: faço os {MAX_EMENDADOS} primeiros (MAX_EMENDADOS)")
            comandos = comandos[:MAX_EMENDADOS]
        if len(comandos) > 1 or perdidos:
            self.emendados(comandos, perdidos, origem, demais)
            return
        acao, arg, conf = comandos[0]
        print(f"🎯 comando: {acao}{f' {arg}' if arg else ''}")
        if acao in SEM_CONFIRMAR:
            motivo = self._sem_confirmar_vale(acao, conf, origem)
            if motivo == "incerto":
                self._falar("Não tenho certeza, Senhor. Repete?", lembrar_fala=False)
            elif motivo is None:
                self._fazer_sem_confirmar(acao, arg)
            return
        if acao in CONFIRMAR:
            self.estado = "confirmando"
            self.pendente = (acao, arg)
            self._falar(CONFIRMAR[acao][0])
            self.prazo = self.t + ESPERA_CONFIRMA
            return
        self.fazer(acao, arg)
        self.limpar_audio()  # joga fora o áudio acumulado enquanto a ação rodava (ex.: o Spotify abrindo)
        self._abrir_janela()

    def emendados(self, comandos, perdidos, origem="forte", demais=0):
        """Vários comandos numa fala: roda na ordem em que você falou e responde com UM resumo.
        O que não entendeu é avisado no fim. Ação perigosa: só UMA por fala (a primeira que você falou).
        A que pede "sim" pergunta depois do resto; a do SEM_CONFIRMAR roda por ÚLTIMO, depois do resumo."""
        print(f"🎯 comandos emendados: {' + '.join(a + (f' {g}' if g else '') for a, g, _ in comandos)}"
              + (f" | não entendi: {perdidos}" if perdidos else ""))
        perigosa, de_fora, incertas = None, [], []
        with voz.juntando_falas():
            for acao, arg, conf in comandos:
                if acao not in CONFIRMAR and acao not in SEM_CONFIRMAR:
                    self.fazer(acao, arg)
                    continue
                motivo = self._sem_confirmar_vale(acao, conf, origem) if acao in SEM_CONFIRMAR else None
                if motivo == "incerto":
                    incertas.append(nome_da_perigosa(acao))
                elif motivo is None and perigosa is None:
                    perigosa = (acao, arg)
                elif motivo is None and acao != perigosa[0]:
                    de_fora.append(nome_da_perigosa(acao))
            fim = []
            if perdidos:
                fim.append(f"Não entendi {'a parte' if len(perdidos) == 1 else 'as partes'}: "
                           f"{voz.juntar_lista(perdidos)}.")
            if incertas:
                fim.append(f"Não tenho certeza, Senhor, então ficou de fora: {voz.juntar_lista(incertas)}. Repete?")
            if de_fora:
                fim.append(f"Só faço uma dessas por vez, então ficou de fora: {voz.juntar_lista(de_fora)}.")
            if demais:
                fim.append(f"Foram muitos comandos de uma vez: fiz os {MAX_EMENDADOS} primeiros e "
                           f"{'ficou um' if demais == 1 else f'ficaram {demais}'} de fora.")
            if perigosa and perigosa[0] not in SEM_CONFIRMAR:
                fim.append(CONFIRMAR[perigosa[0]][0])
            voz.soltar(depois=fim)
        if perigosa and perigosa[0] in SEM_CONFIRMAR:
            self._fazer_sem_confirmar(*perigosa)
        elif perigosa:
            self.estado = "confirmando"
            self.pendente = perigosa
            self.prazo = self.t + ESPERA_CONFIRMA
        self.limpar_audio()
        if not perigosa:
            self._abrir_janela()

    def _sem_confirmar_vale(self, acao, conf, origem):
        """Ação do SEM_CONFIRMAR (roda sem "sim"): None = pode rodar. "incerto" = o "Orion" não foi bem ouvido
        (ou veio da janela de continuação) ou uma palavra do comando ficou abaixo do CONFIANCA_DO_COMANDO.
        "trava" = é repetição logo depois de rodar (TRAVA_SEM_CONFIRMAR): ignora em silêncio."""
        if self.t < self.trava.get(acao, -1.0):
            print(f"🔒 {acao} de novo logo depois de rodar: ignorado")
            return "trava"
        if origem != "forte" or conf < CONFIANCA_DO_COMANDO:
            print(f"🤔 {acao} sem certeza ({'Orion ' + origem if origem != 'forte' else f'confiança {conf:.2f}'}): "
                  "nada executado")
            return "incerto"
        return None

    def _fazer_sem_confirmar(self, acao, arg):
        self.fazer(acao, arg)
        self.trava[acao] = self.t + TRAVA_SEM_CONFIRMAR
        self.limpar_audio()

    def fazer(self, acao, arg):
        tempos.marcar("acao")
        with voz.sem_feedback(acao in SEM_FEEDBACK):
            self.acoes()[acao](arg)

    def _ouvir_de_novo(self, audio, gramatica=None):
        rec = self.criar_livre(gramatica) if gramatica else self.criar_livre()
        rec.AcceptWaveform(audio)
        return json.loads(rec.FinalResult())

    def frase_falada(self):
        """'Como se diz bom dia em inglês': o 'bom dia' desta fala, ouvido de novo pelo reconhecedor livre.
        Se o livre não ouviu o 'como se diz', uma gramática pequena acha onde o pedido termina e o livre
        ouve só o resto (medido: 12 de 50 só com o livre; com isso, bem mais). Vazio se não deu."""
        if not self.criar_livre or not self.fala_audio:
            return ""
        audio = b"".join(self.fala_audio)
        texto = self._ouvir_de_novo(audio).get("text", "")
        print(f"👂 ouvido de novo, sem a lista: {texto!r}")
        frase = frase_a_traduzir(texto)
        if frase:
            return frase
        pedido = self._ouvir_de_novo(audio, [WAKE] + PEDIR_TRADUCAO + ["[unk]"]).get("result", [])
        onde = achar([normalizar(p.get("word", "")) for p in pedido], PEDIR_TRADUCAO)
        if onde is None:
            return ""
        corte = int(pedido[onde[1] - 1].get("end", 0) * TAXA) * 2
        resto = self._ouvir_de_novo(audio[corte:]).get("text", "")
        print(f"👂 depois do pedido: {resto!r}")
        return sem_o_ingles(resto)

    def passou_tempo(self):
        if self.estado == "ditando" and self.t > self.ditado_ate:
            print(f"⌛ {DITADO_SILENCIO} s sem você falar: ditado desligado")
            self._desligar_livre()
            falar("Ditado encerrado, Senhor. Fiquei muito tempo sem ouvir nada.")
            self.limpar_audio()
        elif self.estado == "traduzindo" and self.t > self.prazo:
            self._desligar_livre()
            falar("Não ouvi a frase, Senhor.", lembrar_fala=False)
            self.limpar_audio()
        if self.estado == "esperando" and self.avisar_em is not None and self.t >= self.avisar_em:
            self.avisar_em = None
            if not self.continuou:  # silêncio depois do "Orion": aí sim ele pede o comando
                self._falar("Pode falar, Senhor.", lembrar_fala=False)
                self.prazo = self.t + ESPERA_COMANDO
        if self.estado == "esperando" and self.t > self.prazo:
            self.estado = "parado"
            print(f"⌛ nenhum comando depois do '{NOME}'")
            self._falar("Não ouvi o comando, Senhor.", lembrar_fala=False)
            self.som_de_volta(fim_da_conversa=True)
        elif self.estado == "confirmando" and self.t > self.prazo:
            self.estado = "parado"
            print(f"⌛ {ESPERA_CONFIRMA:.0f} s sem resposta: {self.pendente[0]} cancelado")
            self._falar(f"Sem resposta, Senhor. {CONFIRMAR[self.pendente[0]][1]}")
            self.som_de_volta(fim_da_conversa=True)

    # ------------------------------- RELÓGIO -------------------------------
    def quanto_falta(self):
        """'Quanto falta': o pomodoro e/ou o contador mais recente, o que estiver rodando."""
        partes = ([self.pomodoro.falta()] if self.pomodoro.fase else []) + \
                 ([self.contadores.falta()] if self.contadores.vivos() else [])
        falar(" ".join(partes) or "Não tem pomodoro nem contador rodando, Senhor.")

    def motivo_pra_nao_suspender(self):
        """Por que o 'já volto' só tranca a tela (sem suspender), ou None."""
        if self.relogio.quando("despertador") is not None:
            return "o despertador está marcado, e com o computador dormindo ele não toca"
        if pc.gravando():
            return "a tela está sendo gravada"
        if pc.atualizando():
            return "o sistema está atualizando"
        return None

    def encerrar(self):
        """O Orion saindo: fecha as janelas do contador e do pomodoro (nada de janela órfã)."""
        self.janelas.fechar_todas()

    def relogio_bate(self):
        """Chamado o tempo todo pelo rodar(): roda o que tem hora marcada e fala os avisos.
        Espera o Orion ficar parado, pra não atropelar uma conversa."""
        if self.so_ouvir or self.estado != "parado":
            return
        aconteceu = False
        for funcao in self.relogio.vencidos():
            funcao()
            aconteceu = True
        while (texto := self.relogio.proximo_aviso()) is not None:
            falar(texto)
            aconteceu = True
        if aconteceu:
            self.limpar_audio()

    def carregar_estado(self):
        """Na largada: traz de volta o despertador marcado e os sons presos baixos (ver anotar_presos)."""
        estado = self.relogio.ler_estado()
        presos, ate = estado.get("presos"), estado.get("presos_ate")
        if isinstance(presos, list) and isinstance(ate, (int, float)) and ate > self.relogio.agora():
            self.presos = [(p[0], p[1], p[2]) for p in presos if _preso_valido(p)]
            self.presos_ate = ate
            if self.presos:
                print(f"👀 de olho no som de {', '.join(p[0] for p in self.presos)}: ficou preso baixo antes")
        quando = estado.get("despertador")
        if not isinstance(quando, (int, float)):
            return
        if quando < self.relogio.agora() - 30 * 60:  # passou faz mais de meia hora (PC desligado?)
            print("⏰ o despertador que estava marcado já passou: descartado")
            self.relogio.gravar_estado(despertador=None)
            return
        self.relogio.marcar("despertador", quando, self.tocar_despertador)
        print(f"⏰ despertador marcado: {datetime.fromtimestamp(quando):%d/%m %H:%M}")

    # ------------------------------ BOM DIA ------------------------------
    def resumo(self, periodo):
        """'Bom dia': saudação, hora, data, clima e agenda. 'Boa noite' (de noite): o resumo de AMANHÃ,
        com o despertador. Cada parte é uma fala, pra ele começar a falar logo."""
        agora = self.relogio.agora_dt()
        de_noite = agora.hour >= 18 or agora.hour < 4
        amanha = periodo == "noite" and de_noite
        falar(f"{relogio.saudacao(agora.hour)}, Senhor. {relogio.frase_horas(agora)}")
        if not amanha:
            falar(f"Hoje é {rotina.data_falada(agora)}.")
        clima = rotina.clima_falado(amanha=amanha)
        if clima:
            falar(clima)
        dia = agora + timedelta(days=1) if amanha else agora
        agenda = rotina.agenda_falada(dia, "amanhã" if amanha else "hoje")
        if agenda:
            falar(agenda)
        if amanha:
            quando = self.relogio.quando("despertador")
            if quando:
                alvo = datetime.fromtimestamp(quando)
                falar(f"O despertador está marcado para {relogio.quando_falado(alvo, agora)}.")
            falar("Descanse, Senhor.")
        elif agora.hour < 12:
            falar("Tenha um ótimo dia, Senhor.")

    def data(self):
        agora = self.relogio.agora_dt()
        falar(f"Hoje é {rotina.data_falada(agora)}, Senhor.")

    def clima(self, amanha=False):
        texto = rotina.clima_falado(amanha=amanha)
        if texto:
            falar(f"Senhor, {texto[0].lower()}{texto[1:]}")
        else:
            falar("Senhor, não consegui ver o clima agora. Estou sem internet?")

    # ----------------------------- DESPERTADOR -----------------------------
    def marcar_despertador(self, hora, minuto, periodo):
        agora = self.relogio.agora_dt()
        alvo = relogio.proximo_horario(hora, minuto, periodo, agora)
        self.relogio.marcar("despertador", alvo.timestamp(), self.tocar_despertador)
        self.relogio.gravar_estado(despertador=alvo.timestamp())
        print(f"⏰ despertador: {alvo:%d/%m %H:%M}")
        falar(f"Despertador marcado para {relogio.quando_falado(alvo, agora)}, Senhor.")

    def tocar_despertador(self):
        agora = self.relogio.agora_dt()
        self.despertou_em = self.relogio.agora()
        self.relogio.gravar_estado(despertador=None)
        print(f"⏰ DESPERTADOR {agora:%H:%M}")
        musica.garantir_som(VOLUME_DESPERTADOR)
        apitar()
        falar(f"{relogio.saudacao(agora.hour)}, Senhor. {relogio.frase_horas(agora)} Hora de acordar.")
        nome = PLAYLIST_DESPERTADOR if PLAYLIST_DESPERTADOR in self.playlists else next(iter(self.playlists), None)
        if nome:
            musica.tocar(self.playlists[nome])
        else:
            apitar()

    def cancelar_despertador(self):
        tocando_agora = self.despertou_em and self.relogio.agora() - self.despertou_em < 30 * 60
        self.despertou_em = None
        if self.relogio.cancelar("despertador"):
            self.relogio.gravar_estado(despertador=None)
            falar("Despertador cancelado, Senhor.")
        elif tocando_agora:
            musica.pausar(falando=False)
            falar("Despertador desligado, Senhor. Tenha um ótimo dia.")
        else:
            falar("Senhor, não tem despertador marcado.")

    def qual_despertador(self):
        quando = self.relogio.quando("despertador")
        if quando is None:
            falar("Nenhum despertador marcado, Senhor.")
            return
        alvo = datetime.fromtimestamp(quando)
        falar(f"O despertador está marcado para {relogio.quando_falado(alvo, self.relogio.agora_dt())}, Senhor.")

    def soneca(self, minutos):
        if not (self.despertou_em and self.relogio.agora() - self.despertou_em < 30 * 60):
            falar("Senhor, o despertador não está tocando.")
            return
        musica.pausar(falando=False)
        alvo = self.relogio.agora_dt() + timedelta(minutes=minutos)
        self.relogio.marcar("despertador", alvo.timestamp(), self.tocar_despertador)
        self.relogio.gravar_estado(despertador=alvo.timestamp())
        falar(f"Tudo bem, Senhor. Toco de novo em {relogio.extenso(minutos)} minutos.")

    # ---------- abaixar a música assim que ouve "Orion" (antes mesmo de você terminar a frase) ----------
    def parcial(self, js):
        """Resultado parcial do Vosk. Se começa com 'Orion', abaixa o que está tocando.
        Depois de um 'Orion' sozinho, qualquer fala nova quer dizer que você continuou: ele não interrompe."""
        try:
            texto = normalizar(json.loads(js).get("partial", ""))
        except ValueError:
            return
        if self.estado == "esperando" and texto:
            self.continuou = True
        if not ABAIXAR_MUSICA or self.so_ouvir or self.abaixados or self.estado != "parado":
            return
        if texto.split()[:1] == [WAKE]:
            self.abaixados = musica.abaixar(FATOR_ABAIXAR, self.presos)
            self.abaixou_em = self.t
            programas = {a[2] for a in self.abaixados}  # o devolver deles também conserta o que o PipeWire lembrou
            if any(p[0] in programas for p in self.presos):
                self.presos = [p for p in self.presos if p[0] not in programas]
                self._guardar_presos()

    def som_de_volta(self, fim_da_conversa=False):
        """Devolve o volume quando a conversa acaba, ou depois de 10 s se o 'Orion' foi alarme falso."""
        if self.abaixados and self.estado == "parado" and (fim_da_conversa or self.t - self.abaixou_em > 10):
            self.anotar_presos(musica.devolver(self.abaixados))
            self.abaixados = []
        if self.presos and not self.abaixados and self.t - self.presos_visto >= 2:
            self.presos_visto = self.t
            sobra = musica.consertar(self.presos) if self.relogio.agora() <= self.presos_ate else []
            if sobra != self.presos:
                self.presos = sobra
                self._guardar_presos()

    def conferir_memoria(self):
        """De minuto em minuto, parado e sem nada abaixado: o PipeWire guardou algum programa no volume abaixado?
        Pega o que escapou da vigia (ver musica.curar_memoria). Em segundo plano, pra não atrasar o ouvido."""
        if self.so_ouvir or self.abaixados or self.estado != "parado" or self.t - self.memoria_vista < 60:
            return
        self.memoria_vista = self.t
        if self.cura is None or not self.cura.is_alive():
            self.cura = threading.Thread(target=musica.curar_memoria, args=(FATOR_ABAIXAR,), daemon=True)
            self.cura.start()

    def anotar_presos(self, presos):
        """Som que sumiu abaixado (ver musica.devolver): o PipeWire lembra o volume baixo e o próximo som daquele
        programa nasce baixo. Fica de olho por VIGIAR_PRESOS, guardado no orion-estado.json."""
        if not presos:
            return
        nomes = {p[0] for p in presos}
        self.presos = [tuple(p) for p in presos] + [p for p in self.presos if p[0] not in nomes]
        self.presos_ate = self.relogio.agora() + VIGIAR_PRESOS
        self._guardar_presos()

    def _guardar_presos(self):
        self.relogio.gravar_estado(presos=[list(p) for p in self.presos] or None,
                                   presos_ate=self.presos_ate if self.presos else None)


def desligar_com_calma():
    """O "pkill -f orion.py", fechar o terminal e sair da sessão mandam SIGTERM ou SIGHUP. Sem isto, o Python
    morre na hora e pula o "finally" do main(): a música (e o vídeo) ficava abaixada pra sempre."""
    def sair(sinal, _quadro):
        print(f"\n👋 {NOME} desligado (sinal {signal.Signals(sinal).name}).")
        raise SystemExit(0)
    for sinal in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sinal, sair)


# ------------------------------ ENTRADA DE ÁUDIO ------------------------------
def microfone_limpo_existe():
    """True se o filtro do PipeWire criou a entrada MICROFONE_LIMPO. Qualquer erro = False (microfone padrão)."""
    try:
        r = subprocess.run(["pactl", "list", "short", "sources"], capture_output=True, text=True, timeout=5,
                           env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and any(linha.split()[1:2] == [MICROFONE_LIMPO] for linha in r.stdout.splitlines())


class Microfone:
    """Lê o microfone com parec (PipeWire/PulseAudio) ou arecord. Nada sai do PC.
    Se o filtro do PipeWire existir, o parec lê o Microfone limpo (sem ruído e sem eco)."""

    def __init__(self):
        self.fila = queue.Queue()
        if shutil.which("parec"):
            self.cmd = ["parec", "--format=s16le", f"--rate={TAXA}", "--channels=1", "--latency-msec=100"]
        elif shutil.which("arecord"):
            self.cmd = ["arecord", "-q", "-f", "S16_LE", "-r", str(TAXA), "-c", "1", "-t", "raw"]
        else:
            sys.exit("✗ Não achei 'parec' nem 'arecord' pra ler o microfone.")

    def comando(self):
        """Confere o filtro a cada abertura: no login, ele pode subir depois do Orion."""
        if self.cmd[0] == "parec" and MICROFONE_LIMPO and microfone_limpo_existe():
            print(f"🎤 usando o Microfone limpo ({MICROFONE_LIMPO}): sem ruído e sem eco")
            return self.cmd + [f"--device={MICROFONE_LIMPO}"]
        return self.cmd

    def _abrir(self):
        self.proc = subprocess.Popen(self.comando(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        threading.Thread(target=self._ler, args=(self.proc,), daemon=True).start()

    def _ler(self, proc):
        while dados := proc.stdout.read(BLOCO):
            self.fila.put(dados)
        self.fila.put(None)  # microfone parou

    def __iter__(self):
        self._abrir()
        falhas = 0
        while True:
            dados = self.fila.get()
            if dados is None:  # ex.: o áudio ainda não tinha subido no login
                falhas += 1
                if falhas > 20:
                    sys.exit("✗ O microfone parou de responder.")
                print("⚠ microfone indisponível, tentando de novo em 3 s")
                time.sleep(3)
                self._abrir()
                continue
            falhas = 0
            yield dados

    def descartar(self):
        while True:
            try:
                dados = self.fila.get_nowait()
            except queue.Empty:
                return
            if dados is None:
                self.fila.put(None)
                return

    def pegar(self, espera):
        """Um bloco de áudio, esperando no máximo 'espera' segundos (None se não veio nada)."""
        try:
            dados = self.fila.get(timeout=espera)
        except queue.Empty:
            return None
        if dados is None:  # microfone parou: devolve o aviso pro laço principal
            self.fila.put(None)
        return dados


class Escuta:
    """O ouvido de quando o Orion está falando: só procura as frases de parar ("chega", "já entendi"...)
    no mesmo microfone, com um reconhecedor pequeno (gramatica_parar). Com o Microfone limpo, a voz do
    próprio Orion sai do áudio e ele não se interrompe sozinho."""

    def __init__(self, fonte, rec):
        self.fonte, self.rec = fonte, rec

    def inicio(self):
        self.fonte.descartar()
        self.rec.Reset()

    def ouviu_parar(self):
        dados = self.fonte.pegar(BLOCO / 2 / TAXA)
        if not dados or not self.rec.AcceptWaveform(dados):
            return False
        itens = ler_resultado(self.rec.Result())
        if itens:
            print(f"   (falando, ouvi: {' '.join(f'{p}({c:.2f})' for p, c in itens)})")
        return pede_parar(itens, CONFIANCA_PARAR)


class Arquivo:
    """WAV no lugar do microfone (pra testes). No fim, 12 s de silêncio pros prazos vencerem."""

    def __init__(self, caminho):
        self.w = wave.open(caminho, "rb")
        if (self.w.getnchannels(), self.w.getsampwidth(), self.w.getframerate()) != (1, 2, TAXA):
            sys.exit("✗ O WAV precisa ser 16 kHz, mono, 16 bits. Converta com:\n"
                     "  ffmpeg -i entrada.wav -ar 16000 -ac 1 -sample_fmt s16 saida.wav")

    def __iter__(self):
        while dados := self.w.readframes(BLOCO // 2):
            yield dados
        for _ in range(int(12 * TAXA * 2 / BLOCO)):
            yield b"\0" * BLOCO

    def descartar(self):
        pass


# ----------------------------------- MAIN -----------------------------------
def ouviu_livre(orion, dados):
    """Um pedaço de áudio no ditado ou na tradução. No ditado, a gramática pequena do "parar ditado" ouve junto:
    quando ela pede pra parar, o texto do livre é cortado onde o pedido começou (os dois ouviram o mesmo áudio,
    então os tempos batem) e só o que veio antes é digitado."""
    livre, parar = orion.livre, orion.livre_parar
    fechou = livre.AcceptWaveform(dados)
    pediu = None
    if parar is not None and parar.AcceptWaveform(dados):
        palavras = [w for w in json.loads(parar.Result()).get("result", []) if normalizar(w.get("word", ""))]
        i = fim_de_parar([(normalizar(w["word"]), w.get("conf", 1.0)) for w in palavras], CONFIANCA_PARAR,
                         PARAR_DITADO)
        if i is not None:
            i -= i > 0 and normalizar(palavras[i - 1]["word"]) == WAKE  # o "Orion" antes também não é digitado
            pediu = palavras[i].get("start", 0.0)
    if not fechou and pediu is None:
        return
    r = json.loads(livre.Result() if fechou else livre.FinalResult())
    if pediu is None:
        orion.ouviu_livre(r.get("text", ""))
        return
    antes = [w["word"] for w in r.get("result", []) if w.get("end", 0) <= pediu + 0.05]
    print(f"🛑 ouvi o 'parar ditado' (aos {pediu:.1f} s)")
    orion.ouviu_livre(" ".join(antes), parar=True)


def desde_o_comeco(resultado, ouvido):
    """Segundos de áudio entre a 1ª palavra da fala e agora (pra saber quando a fala COMEÇOU)."""
    palavras = json.loads(resultado).get("result") or []
    return ouvido - palavras[0].get("start", ouvido) if palavras else 0.0


def espera_do_vosk(resultado, ouvido):
    """Segundos de áudio entre o fim da última palavra e o Vosk fechar a fala. 'ouvido' = áudio que ESTE
    reconhecedor já recebeu (o Vosk conta o tempo das palavras desde que ele foi criado, mesmo depois do Reset)."""
    palavras = json.loads(resultado).get("result") or []
    return ouvido - palavras[-1].get("end", ouvido) if palavras else 0.0


def nivel(dados):
    """Volume (RMS) de um pedaço de áudio de 16 bits."""
    amostras = array.array("h", dados[:len(dados) // 2 * 2])
    return math.sqrt(sum(a * a for a in amostras) / len(amostras)) if amostras else 0.0


class FimRapido:
    """Fecha a fala sem esperar o Vosk quando o parcial já é 'orion' + um comando do SEM_FEEDBACK inteiro, não mudou
    por FIM_RAPIDO segundos e o áudio desse tempo todo está quieto (abaixo de QUIETO do pico da fala). Só esses
    comandos: são curtos, calados e é neles que a demora mais aparece. Com barulho, fica tudo como antes."""
    QUIETO = 0.2

    def __init__(self, segundos=FIM_RAPIDO):
        self.segundos = segundos
        self.zerar()

    def pronto(self, parcial, t, dados):
        """parcial = o JSON do PartialResult; t = segundos de áudio até agora (com estes dados). True = pode fechar."""
        volume = nivel(dados)
        self.pico = max(self.pico, volume)
        if not self.pico or volume > self.QUIETO * self.pico:
            self.barulho = t  # ainda tem som: pode ser o resto da frase ("pausar... o contador")
        try:
            texto = normalizar(json.loads(parcial).get("partial", ""))
        except (ValueError, AttributeError):
            return False
        if texto != self.texto:
            self.texto, self.desde = texto, t
            return False
        nome, _, comando = texto.partition(" ")
        rapido = nome == WAKE and (COMANDOS.get(comando) or ("",))[0] in SEM_FEEDBACK
        return bool(self.segundos) and rapido and min(t - self.desde, t - self.barulho) >= self.segundos

    def zerar(self):
        self.texto, self.desde, self.pico, self.barulho = "", 0.0, 0.0, 0.0


def rodar(fonte, rec_comandos, orion, rec_confirma=None):
    """rec_confirma (opcional): o reconhecedor só de sim/não, usado enquanto ele espera a confirmação."""
    rec = rec_comandos
    ouvido = {}  # id do reconhecedor -> segundos de áudio que ele recebeu (pra medição de tempo)
    fim = FimRapido()

    def entregar(resultado):
        """A fala acabou (pelo Vosk ou pelo fim rápido): o Orion trata o que ouviu."""
        fim.zerar()
        if tempos.ligado():
            tempos.comecar(espera_do_vosk(resultado, ouvido[id(rec)]))
        if orion.so_ouvir and json.loads(resultado).get("text") and not ler_resultado(resultado):
            print(f"[{orion.t:7.1f}s] [unk]  → ouviu som, mas não bateu com nenhuma frase da lista")
        orion.comecou_em = orion.t - desde_o_comeco(resultado, ouvido[id(rec)])
        orion.ouviu(ler_resultado(resultado))
        orion.comecou_em = None
        tempos.fechar()
        orion.fala_audio.clear()
        orion.som_de_volta(fim_da_conversa=True)

    for dados in fonte:
        voz.liberar()  # o "chega" vale só pra resposta que estava sendo falada
        orion.t += len(dados) / 2 / TAXA
        if orion.livre is not None:  # ditado ou tradução: só o reconhecedor sem gramática ouve (e o do "parar")
            ouviu_livre(orion, dados)
            orion.passou_tempo()
            continue
        if len(orion.fala_audio) < 30 * TAXA * 2 // BLOCO:  # até 30 s da fala atual
            orion.fala_audio.append(dados)
        certo = rec_confirma if rec_confirma and orion.estado == "confirmando" else rec_comandos
        if certo is not rec:  # mudou de estado: troca de reconhecedor e começa do zero
            rec = certo
            rec.Reset()
        ouvido[id(rec)] = ouvido.get(id(rec), 0.0) + len(dados) / 2 / TAXA
        if rec.AcceptWaveform(dados):
            entregar(rec.Result())
        else:
            parcial = rec.PartialResult()
            orion.parcial(parcial)
            if rec is rec_comandos and orion.estado == "parado" and fim.pronto(parcial, ouvido[id(rec)], dados):
                entregar(rec.FinalResult())  # "Orion, pausar" inteiro e parado: não espera o Vosk
        orion.passou_tempo()
        orion.som_de_volta()
        orion.relogio_bate()
        orion.conferir_memoria()
    if orion.livre is not None:  # o arquivo acabou no meio do ditado
        orion.ouviu_livre(json.loads(orion.livre.FinalResult()).get("text", ""))
    else:
        orion.ouviu(ler_resultado(rec.FinalResult()))


def main():
    ap = argparse.ArgumentParser(description=f"{NOME} — assistente de voz local")
    ap.add_argument("--dry-run", action="store_true",
                    help="simula o desligar e as telas (a barra aparece, mas não desliga)")
    ap.add_argument("--ouvir", action="store_true", help="diagnóstico: mostra o que ouviu e se ativaria; não executa nada")
    ap.add_argument("--arquivo", help="WAV 16 kHz mono 16 bits no lugar do microfone")
    args = ap.parse_args()

    if not args.arquivo:
        if not sys.stdin.isatty():  # iniciado pelo login (sem terminal): escreve no orion.log
            sys.stdout = sys.stderr = open(LOG, "a", buffering=1, encoding="utf-8")
        trava = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "orion.lock"), "w")
        try:
            fcntl.flock(trava, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit(f"✗ O {NOME} já está rodando.")

    try:
        from vosk import KaldiRecognizer, Model, SetLogLevel
    except ImportError:
        sys.exit("✗ Falta o vosk. Rode:  ~/orion/.venv/bin/python -m pip install vosk")
    if not os.path.isdir(MODELO):
        sys.exit(f"✗ Modelo não encontrado em {MODELO}")

    SetLogLevel(-1)
    kokoro = voz.carregar_cedo()  # a voz carrega junto com o Vosk
    cura = threading.Thread(target=musica.curar_memoria, args=(FATOR_ABAIXAR,), daemon=True)
    if not (args.arquivo or args.ouvir):  # programa (ou a voz) preso em 30% na memória do PipeWire: conserta já
        cura.start()
    playlists = musica.carregar_playlists()
    modelo = Model(MODELO)
    if USAR_GRAMATICA:
        rec = KaldiRecognizer(modelo, TAXA, json.dumps(montar_gramatica(modelo, playlists), ensure_ascii=False))
        rec_confirma = KaldiRecognizer(modelo, TAXA, json.dumps(gramatica_confirmacao(modelo), ensure_ascii=False))
        rec_confirma.SetWords(True)
    else:
        rec = KaldiRecognizer(modelo, TAXA)
        rec_confirma = None
    rec.SetWords(True)

    fonte = Arquivo(args.arquivo) if args.arquivo else Microfone()

    def limpar_audio():
        fonte.descartar()
        rec.Reset()
        if rec_confirma:
            rec_confirma.Reset()

    if INTERROMPER and USAR_GRAMATICA and not args.arquivo and not args.ouvir:
        rec_parar = KaldiRecognizer(modelo, TAXA, json.dumps(gramatica_parar(modelo), ensure_ascii=False))
        rec_parar.SetWords(True)
        voz.escuta = Escuta(fonte, rec_parar)  # "chega", "já entendi"... enquanto ele fala

    orion = Orion(playlists, dry_run=args.dry_run, so_ouvir=args.ouvir, limpar_audio=limpar_audio)
    if not args.ouvir:
        def criar_livre(gramatica=None):  # ditado e tradução: sem gramática, ou com uma bem pequena
            r = KaldiRecognizer(modelo, TAXA, json.dumps(gramatica, ensure_ascii=False)) if gramatica \
                else KaldiRecognizer(modelo, TAXA)
            r.SetWords(True)
            return r
        orion.criar_livre = criar_livre
        orion.gramatica_parar_ditado = gramatica_parar(modelo, PARAR_DITADO)
    if not args.ouvir:
        orion.carregar_estado()
    modo = "DIAGNÓSTICO (não executa nada)" if args.ouvir else ("dry-run" if args.dry_run else "normal")
    print(f"🟢 {NOME} pronto ({time.strftime('%d/%m %H:%M')}) | modo: {modo} | playlists: {', '.join(playlists) or 'nenhuma'}")
    kokoro.join(timeout=30)
    if cura.is_alive():
        cura.join(timeout=5)
    falar(f"{NOME} pronto, Senhor.")
    desligar_com_calma()
    try:
        rodar(fonte, rec, orion, rec_confirma)
    except KeyboardInterrupt:
        print(f"\n👋 {NOME} desligado.")
    finally:
        orion.anotar_presos(musica.devolver(orion.abaixados))  # nunca deixa a música abaixada
        orion.encerrar()  # as janelas do contador e do pomodoro
        pc.parar_gravacao(falando=False)  # a gravação de tela é salva direitinho


if __name__ == "__main__":
    main()
