"""
Confere os ajustes na largada (o ajustes.py chama no fim). Ajuste errado nunca derruba o Orion: vira um aviso
no terminal e o item é tirado (sites, apps, trilhas) ou volta pro valor padrão (números).
Não importa nada do Orion: recebe o dicionário do ajustes.py e corrige ali mesmo.
"""

# Número -> (padrão, mínimo, máximo). Fora disso (ou se não for número), vale o padrão.
LIMITES = {
    "TRAVA_SEM_CONFIRMAR": (10.0, 0, 120),
    "JANELA_CONTINUACAO": (2.5, 0, 10),
    "MAX_EMENDADOS": (8, 1, 30),          # padrão inteiro = só aceita número inteiro
    "MAX_CONTADORES": (3, 1, 9),
    "CACHE_FALAS": (300, 0, 5000),
    "FIM_RAPIDO": (0.5, 0, 3),
    "CACHE_ATE": (120, 10, 1000),
}
# Listas de nomes de ação (o orion.py confere se cada ação existe, porque só ele conhece todas)
LISTAS = ("SEM_CONFIRMAR", "SEM_FEEDBACK", "FORA_DA_JANELA")


def _texto(valor):
    return isinstance(valor, str) and valor.strip() != ""


def _falado_ok(item):
    falado = item.get("falado")
    return isinstance(falado, list) and falado and all(_texto(f) for f in falado)


def _site_ok(item):
    """Site e trilha: nome, endereço http(s) fixo e como o Vosk escreve o nome."""
    url = item.get("url")
    return _texto(item.get("nome")) and _texto(url) and url.startswith(("https://", "http://")) \
        and " " not in url and _falado_ok(item)


def _app_ok(item):
    cmd = item.get("cmd")
    return _texto(item.get("nome")) and _falado_ok(item) \
        and (cmd is None or (isinstance(cmd, list) and cmd and all(_texto(c) for c in cmd))) \
        and (item.get("flatpak") is None or _texto(item.get("flatpak"))) \
        and (item.get("processo") is None or (_texto(item.get("processo")) and " " not in item["processo"]))


def _unidade_ok(item):
    """Unidade de tempo: como se fala (singular e plural), quantos segundos vale e até que número (1 a 100)."""
    falado, segundos, ate = item.get("falado"), item.get("segundos"), item.get("ate")
    return isinstance(falado, list) and len(falado) == 2 and all(_texto(f) for f in falado) \
        and isinstance(segundos, int) and not isinstance(segundos, bool) and segundos > 0 \
        and isinstance(ate, int) and not isinstance(ate, bool) and 1 <= ate <= 100


def _frases_do_contador(ajustes, avisos):
    """Cada jeito de pedir o contador tem um {} só (o lugar do tempo)."""
    frases = ajustes.get("FRASES_CONTADOR")
    if not isinstance(frases, (list, tuple)):
        avisos.append("FRASES_CONTADOR não é uma lista: ficou vazia")
        ajustes["FRASES_CONTADOR"] = []
        return
    boas = [f for f in frases if _texto(f) and f.count("{}") == 1 and f.count("{") == 1 and f.count("}") == 1]
    if len(boas) != len(frases):
        avisos.append("FRASES_CONTADOR: frase sem o {} (ou com mais de um) ficou de fora")
    ajustes["FRASES_CONTADOR"] = boas


def _tabela(ajustes, nome, item_ok, avisos):
    tabela = ajustes.get(nome)
    if not isinstance(tabela, dict):
        avisos.append(f"{nome} não é uma tabela {{nome: {{...}}}}: ficou vazia")
        ajustes[nome] = {}
        return
    for chave in list(tabela):
        item = tabela[chave]
        if not (isinstance(item, dict) and item_ok(item)):
            avisos.append(f"{nome}[{chave!r}] está incompleto ou errado: ficou de fora")
            del tabela[chave]


def conferir_ajustes(ajustes):
    """Corrige o que estiver errado em 'ajustes' (o globals() do ajustes.py) e devolve os avisos."""
    avisos = []
    _tabela(ajustes, "SITES", _site_ok, avisos)
    _tabela(ajustes, "TRILHAS", _site_ok, avisos)
    _tabela(ajustes, "APPS", _app_ok, avisos)
    _tabela(ajustes, "UNIDADES_DE_TEMPO", _unidade_ok, avisos)
    _frases_do_contador(ajustes, avisos)
    if ajustes.get("UNIDADE_SEM_NOME") not in ajustes["UNIDADES_DE_TEMPO"]:
        avisos.append(f"UNIDADE_SEM_NOME = {ajustes.get('UNIDADE_SEM_NOME')!r} não está no UNIDADES_DE_TEMPO: "
                      "o número sozinho ('conta vinte') ficou desligado")
        ajustes["UNIDADE_SEM_NOME"] = None
    for nome in LISTAS:
        lista = ajustes.get(nome)
        if not isinstance(lista, (list, tuple, set)):
            avisos.append(f"{nome} não é uma lista: ficou vazia")
            ajustes[nome] = []
            continue
        bons = [a for a in lista if _texto(a)]
        if len(bons) != len(lista):
            avisos.append(f"{nome}: item que não é nome de ação ficou de fora")
        ajustes[nome] = bons
    for nome, (padrao, minimo, maximo) in LIMITES.items():
        valor = ajustes.get(nome, padrao)
        tipos = int if isinstance(padrao, int) else (int, float)
        if isinstance(valor, bool) or not isinstance(valor, tipos) or not minimo <= valor <= maximo:
            avisos.append(f"{nome} = {valor!r} não vale (de {minimo} a {maximo}): usando {padrao}")
            ajustes[nome] = padrao
    for aviso in avisos:
        print(f"⚠ ajustes.py: {aviso}")
    return avisos
