"""
Ajustes do Orion: tudo o que dá pra mudar sem mexer no resto do código.
"""

import os

# ------------------------------ ARQUIVOS ------------------------------
PASTA = os.path.dirname(os.path.abspath(__file__))
MODELO = os.environ.get("ORION_MODELO", os.path.join(PASTA, "modelo"))  # vosk-model-small-pt-0.3
PLAYLISTS = os.path.join(PASTA, "playlists.json")
LOG = os.path.join(PASTA, "orion.log")
ESTADO = os.environ.get("ORION_ESTADO", os.path.join(PASTA, "orion-estado.json"))  # despertador marcado
KOKORO = os.path.join(PASTA, "kokoro")  # kokoro-v1.0.int8.onnx e voices-v1.0.bin

# ---------------------------- RECONHECIMENTO ----------------------------
USAR_GRAMATICA = True     # True = só reconhece as frases da lista (mais leve e erra menos)
# O nome dele, que também é a palavra que ativa. Precisa existir no modelo do Vosk (o programa avisa se não
# existir), e as falas são no masculino ("Orion pronto"). Era "Iris": o Vosk confundia com "isso" e "e".
NOME = "Orion"
CONFIANCA_MINIMA = 0.70   # confiança mínima (0 a 1) da palavra "Orion" pra ativar
CONFIANCA_COM_COMANDO = 0.40  # um "Orion" mais fraco também vale se o resto for um comando completo da lista,
CONFIANCA_DO_COMANDO = 0.80   # com cada palavra do comando ouvida com pelo menos esta confiança
JANELA_NOME_FRACO = 3.0   # "Orion" fraco sozinho (pausa depois dele): um comando claro em até 3 s ainda vale
# Depois de um "Orion" sozinho, espera isto antes do "Pode falar": se você já estiver falando o comando,
# ele não interrompe (e não joga fora o que você disse)
ESPERA_CONTINUAR = 0.8
ESPERA_COMANDO = 5.0      # segundos esperando o comando depois de um "Orion" sozinho
ESPERA_CONFIRMA = 10.0    # segundos esperando "sim" ou "não" nos comandos que pedem confirmação
MICROFONE_LIMPO = "orion-microfone"  # entrada do filtro do PipeWire (sem ruído e sem eco). Sem ela, o padrão
ABAIXAR_MUSICA = True     # abaixa a música (e vídeos) assim que ouve "Orion", e devolve no fim da conversa
FATOR_ABAIXAR = 0.3       # 0.3 = a música fica em 30% do volume dela enquanto o Orion ouve e fala

# --------------------------------- VOZ ---------------------------------
VOZ = None                # ex.: "mb-br4" ou "pt-br+f3". None = a melhor voz feminina instalada
VELOCIDADE_VOZ = 160      # palavras por minuto
VOZ_KOKORO = "pm_alex"    # voz neural masculina da Kokoro (a feminina é "pf_dora"). None = não usar a Kokoro
VELOCIDADE_KOKORO = 1.0   # 1.0 = normal; 1.2 = mais rápida

# ----------------------------- APPS E SITES -----------------------------
SPOTIFY_CMD = None        # ex.: ["flatpak", "run", "com.spotify.Client"]. None = detecta sozinho
DOTFILES = os.path.expanduser(os.environ.get("ORION_DOTFILES", "~/dotfiles"))  # Super+End e Super+P
SITE_FILMES = "https://web.gocine.app/"

# ------------------------------- ESTUDO -------------------------------
CODE_CMD = None           # ex.: ["code"]. None = detecta o VS Code sozinho (code, Flatpak ou codium)
SITE_ESTUDO = "https://www.freecodecamp.org/learn"
# "Lofi para estudos". Se o playlists.json tiver uma playlist "estudo", ela tem preferência.
PLAYLIST_ESTUDO = "spotify:playlist:56bePllyaTBG06tEazV54v"
POMODORO_FOCO = 25        # minutos
POMODORO_PAUSA = 5
POMODORO_PAUSA_LONGA = 15  # depois de 4 focos
PASTA_PROJETOS = os.path.expanduser("~/Documents/projetos")
PROJETOS = {              # nome falado -> pasta dentro de PASTA_PROJETOS (ou caminho completo)
    "organize me": "OrganizeMe",
}
PORTA_SERVIDOR = 5500     # o servidor local dos projetos sem package.json (http://127.0.0.1:5500)
VOZ_KOKORO_INGLES = "af_heart"  # voz da Kokoro pra ler em inglês
PALAVRAS = os.path.join(PASTA, "palavras.json")  # a sua lista de palavras em inglês (pode editar)
LIMITE_LEITURA = 1500     # máximo de letras lidas da área de transferência

# ------------------------------- BOM DIA -------------------------------
CIDADE = ""               # ex.: "Recife". Vazio = o wttr.in descobre pela sua internet
CLIMA_URL = "https://wttr.in/{cidade}?format=j1&lang=pt"  # endereço fixo; só a CIDADE (daqui) entra nele
AGENDA = os.path.join(PASTA, "agenda.json")  # a sua agenda (fica fora do git). Modelo: agenda.exemplo.json

# ------------------------------- MODO JOGO -------------------------------
MINECRAFT_CMD = None      # ex.: ["flatpak", "run", "com.mojang.Minecraft"]. None = detecta sozinho
FECHAR_NO_MODO_JOGO = {   # nome falado -> nome do processo (o que o "pkill -x" procura)
    "VS Code": "code",
    "Chrome": "chrome",
}

# ------------------------------ MODO NOITE ------------------------------
BRILHO_NOITE = 30         # % do brilho do monitor externo no "modo noite" (ddcutil)
VOLUME_NOITE = 20         # % do volume no "modo noite"
BRILHO_DIA = 80           # % do brilho no "modo dia"
MONITOR_DDC = None        # ex.: "2" (ddcutil --display 2). None = o primeiro monitor externo

# ----------------------------- DESPERTADOR -----------------------------
PLAYLIST_DESPERTADOR = None  # nome de uma playlist do playlists.json. None = a primeira da lista
VOLUME_DESPERTADOR = 40      # se o som estiver no mudo ou abaixo disso, o despertador sobe pra esse volume

# ------------------------- ÁUDIO (não precisa mudar) -------------------------
TAXA = 16000              # 16 kHz, mono, 16 bits
BLOCO = 4000              # bytes lidos por vez (0,125 s de áudio)
