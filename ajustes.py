"""
Ajustes do Orion: tudo o que dá pra mudar sem mexer no resto do código.
"""

import os

# ------------------------------ ARQUIVOS ------------------------------
PASTA = os.path.dirname(os.path.abspath(__file__))
MODELO = os.environ.get("ORION_MODELO", os.path.join(PASTA, "modelo"))  # vosk-model-small-pt-0.3
PLAYLISTS = os.path.join(PASTA, "playlists.json")
LOG = os.environ.get("ORION_LOG", os.path.join(PASTA, "orion.log"))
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
# Comandos que rodam SEM pedir "sim" (os outros perigosos, no CONFIRMAR do orion.py, continuam perguntando).
# Pra segurança, eles só valem com o "Orion" bem ouvido (CONFIANCA_MINIMA) e cada palavra do comando com
# CONFIANCA_DO_COMANDO (senão: "Não tenho certeza, Senhor. Repete?"); nunca pelo "Orion" fraco nem pela janela de
# continuação; um por fala, sempre o último a rodar. Tirar um daqui = ele volta a pedir o "sim".
# O "sair" ("já volto") entra porque agora ele suspende (SAIR_SUSPENDE); tirar ele daqui = roda sem essa proteção.
SEM_CONFIRMAR = ["desligar", "reiniciar", "suspender", "fechar_tudo", "sair"]
TRAVA_SEM_CONFIRMAR = 10.0  # segundos: logo depois de um deles, pedir de novo é ignorado
# Comandos rápidos que, quando dão certo, não falam nada (o erro continua falando). Emendados: o resumo só
# cita o que não está aqui; se tudo estiver, ele fica calado.
SEM_FEEDBACK = ["pausar", "continuar", "proxima", "anterior", "volume", "volume_passo", "mudo", "tirar_mudo",
                "brilho", "brilho_passo"]
# Fim rápido: com eles, o Orion não espera o Vosk decidir que a fala acabou. Se o parcial já é "Orion" + um deles
# inteiro, parado e com o microfone quieto por FIM_RAPIDO segundos, ele fecha a fala na hora. Medido: o Vosk
# esperava até 1,6 s depois de "volume trinta" (achava que ainda vinha "minutos"); assim, 0,75 s. 0 = desligado.
FIM_RAPIDO = 0.5
# Janela de continuação: logo depois de um comando que rodou, a próxima fala SEM o "Orion" ainda vale, se for uma
# lista de comandos completos com cada palavra bem ouvida (CONFIANCA_DO_COMANDO). Nunca os do SEM_CONFIRMAR, nunca
# no ditado nem na tradução. 0 = desligada. "Orion, abre o youtube [pausa] abre o github [pausa] e pausa a música".
JANELA_CONTINUACAO = 2.5  # segundos, contados do fim do comando até o COMEÇO da próxima fala
# Perguntas e conversa não valem na janela (sem o "Orion"): medido, eram 14 dos 25 falsos disparos dela
# ("que música é essa", "que dia é hoje", "tudo bem com você", "obrigado" no meio da conversa).
FORA_DA_JANELA = ["que_musica", "qual_volume", "resumo", "obrigado", "repetir", "ajuda", "tudo_bem", "quem_sou",
                  "esquece", "horas", "data", "clima", "chover", "agenda", "qual_despertador", "quanto_falta",
                  "como_esta_pc", "status_projetos", "onde_parei", "palavra_do_dia", "outra_palavra", "repetir_palavra",
                  "quanto_falta_contador"]
MAX_EMENDADOS = 8         # comandos numa fala só: acima disso, faz os primeiros e avisa
ABAIXAR_MUSICA = True     # abaixa a música (e vídeos) assim que ouve "Orion", e devolve no fim da conversa
FATOR_ABAIXAR = 0.3       # 0.3 = a música fica em 30% do volume dela enquanto o Orion ouve e fala

# Medição de tempo por comando: fim da fala -> comando -> ação -> efeito -> fala começa -> fala termina, uma linha
# por comando no orion.log (ver tempos.py). Liga com True aqui ou com ORION_TEMPOS=1 antes do comando.
TEMPOS = os.environ.get("ORION_TEMPOS") == "1"

# --------------------------------- VOZ ---------------------------------
VOZ = None                # ex.: "mb-br4" ou "pt-br+f3". None = a melhor voz feminina instalada
VELOCIDADE_VOZ = 160      # palavras por minuto
VOZ_KOKORO = "pm_alex"    # voz neural masculina da Kokoro (a feminina é "pf_dora"). None = não usar a Kokoro
VELOCIDADE_KOKORO = 1.0   # 1.0 = normal; 1.2 = mais rápida
# Fala já gerada fica guardada (WAV em ~/.cache/orion/falas): da 2ª vez em diante a frase sai na hora,
# sem esperar a Kokoro (medido: 0,6 a 1 s a menos por frase).
CACHE_FALAS = 300  # quantas frases guardar (as mais antigas saem). 0 = não guardar
CACHE_ATE = 120    # só frases curtas, até tantas letras (texto lido e longo não entra)

# ----------------------------- APPS E SITES -----------------------------
SPOTIFY_CMD = None        # ex.: ["flatpak", "run", "com.spotify.Client"]. None = detecta sozinho
DOTFILES = os.path.expanduser(os.environ.get("ORION_DOTFILES", "~/dotfiles"))  # Super+End e Super+P
SITE_FILMES = "https://web.gocine.app/"
# "Abrir o Notion" e o modo estudo abrem esta página. Pra separar os dois, troque o "url" do notion no SITES.
SITE_NOTION = "https://app.notion.com/p/Ambiente-Dev-Terminal-Git-33a34cb0f79180c1b8e3f00794c462a1"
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
    "notion": {"nome": "o Notion", "url": SITE_NOTION, "falado": ["no chão"]},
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
# "processo" = o nome exato do processo, pro "fecha o X" (pkill -x, nunca -f). Sem ele, o Orion não fecha o app.
# O terminal não fecha nunca (PROTEGIDOS no rotina.py): é onde o Orion roda.
APPS = {
    "vscode": {"nome": "o VS Code", "falado": ["vê esse code"], "processo": "code"},
    "minecraft": {"nome": "o Minecraft", "falado": ["maine craft"]},
    "spotify": {"nome": "o Spotify", "falado": ["suporte", "esportivo", "esporte"], "processo": "spotify"},
    "terminal": {"nome": "o terminal", "cmd": ["cosmic-term"], "falado": ["terminal"], "processo": "cosmic-term"},
    "configuracoes": {"nome": "as configurações", "cmd": ["cosmic-settings"], "falado": ["configurações"], "artigo": "as",
                      "processo": "cosmic-settings"},
    "arquivos": {"nome": "os arquivos", "cmd": ["cosmic-files"], "falado": ["arquivos"], "artigo": "os",
                 "processo": "cosmic-files"},
    "obs": {"nome": "o OBS", "cmd": ["obs"], "flatpak": "com.obsproject.Studio", "falado": ["ó bê esse", "gravador"],
            "processo": "obs"},
}

# ------------------------------- ESTUDO -------------------------------
CODE_CMD = None           # ex.: ["code"]. None = detecta o VS Code sozinho (code, Flatpak ou codium)
# Modo estudo: estende as telas, toca PLAYLIST_ESTUDO (sempre esta, mesmo com "estudo" no playlists.json)
# e abre o Notion e o freeCodeCamp. Não abre o VS Code.
SITE_ESTUDO = "https://www.freecodecamp.org/learn"
# Trilhas: "Orion, modo estudo java", "estudar java", "vamos estudar java", "bora estudar java". O mesmo modo estudo
# (telas, lo-fi, Notion, sem VS Code), com o freeCodeCamp aberto direto na trilha. Trilha nova = uma linha.
# "falado" = como o Vosk escreve (as duas palavras existem no modelo); "nome" = como o Orion fala.
TRILHAS = {
    "java": {"nome": "JavaScript", "url": "https://www.freecodecamp.org/portuguese/learn/javascript-v9/",
             "falado": ["java"]},
    "design": {"nome": "design responsivo", "url": "https://www.freecodecamp.org/portuguese/learn/responsive-web-design-v9/",
               "falado": ["design"]},
}
PLAYLIST_ESTUDO = "spotify:playlist:64GNvwaAr0YcwYna3jHRgw"
POMODORO_FOCO = 25        # minutos
POMODORO_PAUSA = 5
POMODORO_PAUSA_LONGA = 15  # depois de 4 focos

# ------------------------------- CONTADOR -------------------------------
# "Orion, conta vinte" (número sem unidade = UNIDADE_SEM_NOME), "conta trinta segundos", "me avisa em dez minutos".
# {} = o tempo falado. Outro jeito de pedir = mais uma linha aqui (nada de mexer na lógica).
FRASES_CONTADOR = ["conta {}", "conta {} aí", "cronometra {}", "me avisa em {}"]
# Cada unidade: como se fala (singular e plural), quantos segundos vale, até que número dá pra pedir,
# se o número é feminino ("duas horas") e se aceita "e meia" ("uma hora e meia" e "meia hora").
# Mais números = gramática maior: o "ate" de cada uma foi medido nos falsos disparos.
UNIDADES_DE_TEMPO = {
    "segundo": {"falado": ["segundo", "segundos"], "segundos": 1, "ate": 59},
    "minuto": {"falado": ["minuto", "minutos"], "segundos": 60, "ate": 60},
    "hora": {"falado": ["hora", "horas"], "segundos": 3600, "ate": 12, "feminino": True, "e_meia": True},
}
UNIDADE_SEM_NOME = "minuto"  # "conta vinte" = vinte minutos
MAX_CONTADORES = 3        # contadores ao mesmo tempo (o pomodoro é à parte)
JANELA_CONTADOR = True    # a janela do zenity (cara da barra DESLIGANDO). False = só a voz

# ------------------------------- JÁ VOLTO -------------------------------
# "Orion, já volto": pausa a música, TRANCA a tela e suspende (nessa ordem). False = só tranca.
# Não suspende com o despertador marcado (dormindo, ele não toca), gravando a tela ou atualizando o sistema.
# A voz não acorda o computador: suspenso, o microfone e o Orion param. Acorda com uma tecla ou o mouse.
SAIR_SUSPENDE = True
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

# ------------------- (não precisa mudar) confere os ajustes acima na largada -------------------
# Um ajuste errado vira um aviso no terminal e o Orion segue com o resto (ou com o valor padrão).
from conferir import conferir_ajustes  # noqa: E402

conferir_ajustes(globals())
