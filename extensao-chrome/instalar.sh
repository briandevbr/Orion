#!/usr/bin/env bash
# ==========================================
# Liga a extensão do Orion no Chrome (uma vez só, sem sudo): "Orion, fecha o YouTube" fecha as abas do YouTube.
#
# 1. Registra a ponte (ponte.py) no Chrome: um arquivo .json em ~/.config/google-chrome/NativeMessagingHosts/
#    dizendo que SÓ a extensão do Orion (o ID abaixo) pode abrir a ponte.
# 2. Você carrega a extensão: chrome://extensions > Modo do desenvolvedor > Carregar sem compactação > a pasta
#    extensao-chrome/extensao (o script mostra o caminho).
# Desfazer: remover a extensão em chrome://extensions e apagar o .json que este script criou.
# ==========================================
set -euo pipefail
AQUI=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
NOME="com.briandevbr.orion_abas"
ID="jcghicacjacfbcoejihcabgnfkbakgaa"   # fixo pela "key" do manifest.json
chmod +x "$AQUI/ponte.py"
registrou=0
for pasta in "$HOME/.config/google-chrome" "$HOME/.config/chromium"; do
    [ -d "$pasta" ] || continue
    mkdir -p "$pasta/NativeMessagingHosts"
    cat > "$pasta/NativeMessagingHosts/$NOME.json" <<JSON
{
  "name": "$NOME",
  "description": "Orion: fecha as abas dos sites da lista do Orion",
  "path": "$AQUI/ponte.py",
  "type": "stdio",
  "allowed_origins": ["chrome-extension://$ID/"]
}
JSON
    echo "✓ ponte registrada em $pasta/NativeMessagingHosts/$NOME.json"
    registrou=1
done
if command -v flatpak > /dev/null && flatpak info com.google.Chrome > /dev/null 2>&1; then
    echo "⚠ o seu Chrome é Flatpak: a ponte precisa de passos a mais (a caixa de areia não enxerga o ponte.py)."
fi
if [ "$registrou" = 0 ]; then
    echo "✗ não achei ~/.config/google-chrome nem ~/.config/chromium: abra o Chrome uma vez e rode de novo"
    exit 1
fi
echo
echo "Agora, no Chrome:"
echo "  1. abra chrome://extensions"
echo "  2. ligue o 'Modo do desenvolvedor' (canto de cima, à direita)"
echo "  3. clique em 'Carregar sem compactação' e escolha: $AQUI/extensao"
echo "  4. confira se o ID da extensão é $ID"
