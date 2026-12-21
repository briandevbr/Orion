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
# Interromper: enquanto ele fala, "chega", "já entendi", "tá bom"... calam a voz (a ação continua).
# Não precisa do "Orion" antes. A frase de parar precisa ter pelo menos esta confiança.
INTERROMPER = True
CONFIANCA_PARAR = 0.60  # medido: 0,75 perdia mais "ok" e "tá bom"; 0,60 não fez ele se interromper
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
# "Orion, abrir X", "abre o X", "entra no X", "vai no X". O endereço e o programa ficam FIXOS aqui: o que você
# fala só escolhe um item desta lista. "nome" = como o Orion fala ("Abrindo o Instagram"); "falado" = como o
# Vosk escreve o nome. O modelo não conhece a maioria dos nomes em inglês, então alguns viram palavras que soam
# parecido (medido com vozes de teste): "zape" = zap, "no chão" = Notion, "quite rabi" = GitHub,
# "suporte" = Spotify, "vê esse code" = VS Code. "artigo" = o "o" de "abre o X" ("as" configurações...).
SITES = {
    "instagram": {"nome": "o Instagram", "url": "https://www.instagram.com/", "falado": ["instagram"]},
    "youtube": {"nome": "o YouTube", "url": "https://www.youtube.com/", "falado": ["youtube"]},
    "gmail": {"nome": "o Gmail", "url": "https://mail.google.com/", "falado": ["email", "gmail", "meu email"]},
    "chatgpt": {"nome": "o ChatGPT", "url": "https://chatgpt.com/", "falado": ["chat", "chat dê pê tê", "chat pê tê"]},
    "gemini": {"nome": "o Gemini", "url": "https://gemini.google.com/", "falado": ["gemini"]},
    "freecodecamp": {"nome": "o freeCodeCamp", "url": "https://www.freecodecamp.org/learn", "falado": ["free code camp"]},
    "whatsapp": {"nome": "o WhatsApp", "url": "https://web.whatsapp.com/", "falado": ["zape"]},
    "notion": {"nome": "o Notion", "url": "https://www.notion.so/", "falado": ["no chão"]},
    "claude": {"nome": "o Claude", "url": "https://claude.ai/", "falado": ["claude"]},
    "gocine": {"nome": "o Gocine", "url": SITE_FILMES, "falado": ["go cine"]},
    "github": {"nome": "o seu GitHub", "url": "https://github.com/briandevbr", "falado": ["quite rabi"]},
    "linkedin": {"nome": "o seu LinkedIn", "url": "https://www.linkedin.com/in/briandevbr", "falado": ["link", "link dine"]},
    "diario": {"nome": "o seu diário", "url": "https://claude.ai/artifact/58cmKCqHrffWQxMtoMQA41",
               "falado": ["meu diário"]},
}
# Apps: "cmd" = o programa (se estiver no PATH); "flatpak" = o ID, se for Flatpak. VS Code, Spotify e Minecraft
# são achados sozinhos (CODE_CMD, SPOTIFY_CMD e MINECRAFT_CMD). OBS pelo nome não deu (1 de 10 nas medições):
# diga "abre o gravador".
APPS = {
    "vscode": {"nome": "o VS Code", "falado": ["vê esse code"]},
    "minecraft": {"nome": "o Minecraft", "falado": ["maine craft"]},
    "spotify": {"nome": "o Spotify", "falado": ["suporte", "esportivo", "esporte"]},
    "terminal": {"nome": "o terminal", "cmd": ["cosmic-term"], "falado": ["terminal"]},
    "configuracoes": {"nome": "as configurações", "cmd": ["cosmic-settings"], "falado": ["configurações"], "artigo": "as"},
    "arquivos": {"nome": "os arquivos", "cmd": ["cosmic-files"], "falado": ["arquivos"], "artigo": "os"},
    "obs": {"nome": "o OBS", "cmd": ["obs"], "flatpak": "com.obsproject.Studio", "falado": ["ó bê esse", "gravador"]},
}

# ------------------------------- ESTUDO -------------------------------
CODE_CMD = None           # ex.: ["code"]. None = detecta o VS Code sozinho (code, Flatpak ou codium)
# Modo estudo: estende as telas, toca PLAYLIST_ESTUDO (sempre esta, mesmo com "estudo" no playlists.json)
# e abre o Notion e o freeCodeCamp. Não abre o VS Code.
SITE_ESTUDO = "https://www.freecodecamp.org/learn"
SITE_NOTION = "https://www.notion.so/"
PLAYLIST_ESTUDO = "spotify:playlist:64GNvwaAr0YcwYna3jHRgw"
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
# "Orion, fecha tudo" (pede o "sim"): manda SIGTERM (fechar com calma, nunca kill -9) pra estes.
# O terminal, o próprio Orion e a sessão NUNCA fecham, mesmo se você colocar aqui (ver PROTEGIDOS no rotina.py).
FECHAR_TUDO = {           # como o Orion fala -> nome do processo
    "o VS Code": "code",
    "o Chrome": "chrome",
    "o Firefox": "firefox",
    "o Spotify": "spotify",
    "o OBS": "obs",
    "o Discord": "Discord",
    "os Arquivos": "cosmic-files",
    "as Configurações": "cosmic-settings",
}

# ------------------------------ MODO NOITE ------------------------------
BRILHO_NOITE = 30         # % do brilho do monitor externo no "modo noite" (ddcutil)
VOLUME_NOITE = 20         # % do volume no "modo noite"
BRILHO_DIA = 80           # % do brilho no "modo dia"
MONITOR_DDC = None        # ex.: "2" (ddcutil --display 2). None = o primeiro monitor externo

# ------------------------- FASE 3: COMANDOS NOVOS -------------------------
# Ditado: "Orion, modo ditado" -> o que você fala é digitado onde estiver o cursor. Nada vira comando;
# só "parar ditado" sai. Digita com o wtype (sudo apt install wtype). Desliga sozinho depois de tanto silêncio:
DITADO_SILENCIO = 120     # segundos
# Tradução offline pt -> en ("Orion, como se diz bom dia em inglês"): modelo do Argos Translate (pt_en),
# rodado com o ctranslate2 + sentencepiece (pip, dentro da .venv). Pasta com o "model" e o "sentencepiece.model":
TRADUCAO = os.path.join(PASTA, "traducao", "translate-pt_en-1_9")
# Gravar a tela: GPU Screen Recorder (Flatpak com.dec05eba.gpu_screen_recorder ou o programa no PATH), pelo
# portal do COSMIC (na 1ª vez ele pergunta qual tela; depois lembra). Salva na pasta Vídeos com data e hora.
GRAVAR_OPCOES = ["-w", "portal", "-restore-portal-session", "yes", "-f", "30"]
APT_HISTORICO = "/var/log/apt/history.log"  # pra contar os pacotes que o "atualiza o sistema" atualizou

# ----------------------------- DESPERTADOR -----------------------------
PLAYLIST_DESPERTADOR = None  # nome de uma playlist do playlists.json. None = a primeira da lista
VOLUME_DESPERTADOR = 40      # se o som estiver no mudo ou abaixo disso, o despertador sobe pra esse volume

# ------------------------- ÁUDIO (não precisa mudar) -------------------------
TAXA = 16000              # 16 kHz, mono, 16 bits
BLOCO = 4000              # bytes lidos por vez (0,125 s de áudio)
