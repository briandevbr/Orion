#!/usr/bin/env bash
# ==========================================
# Testa a Iris com programas FALSOS no lugar de tudo o que mexe no PC:
# Spotify (dbus-send, flatpak), som (paplay), navegador (xdg-open), desligar (systemctl)
# e os scripts do dotfiles (barra de desligar e telas). Nada é desligado, aberto ou
# mudado de verdade, e a pasta pessoal dos testes é uma pasta temporária.
#
# Uso: bash testes/rodar-testes.sh
# ==========================================
AQUI=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
IRIS=$(dirname "$AQUI")
PY="$IRIS/.venv/bin/python"
[ -x "$PY" ] || PY=python3
FAKES=$(mktemp -d)
mkdir -p "$FAKES/bin" "$FAKES/home"
cp "$AQUI"/falsos/bin/* "$FAKES/bin/"
chmod +x "$FAKES"/bin/*
export IRIS_FAKES="$FAKES" XDG_RUNTIME_DIR="$FAKES" HOME="$FAKES/home" \
       IRIS_DOTFILES="$AQUI/falsos/dotfiles" IRIS_ESTADO="$FAKES/estado.json" IRIS_RAIZ="$FAKES/raiz" PATH="$FAKES/bin:/usr/bin:/bin"
"$PY" -I "$AQUI/testar-iris.py"
resultado=$?
rm -rf "$FAKES"
exit $resultado
