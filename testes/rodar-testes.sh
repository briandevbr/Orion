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
mkdir -p "$FAKES/bin" "$FAKES/home" "$FAKES/basicos"
cp "$AQUI"/falsos/bin/* "$FAKES/bin/"
chmod +x "$FAKES"/bin/*
# PATH fechado: só os programas falsos e estes básicos de verdade. O resto (Minecraft, Spotify,
# wl-paste, ddcutil, pactl...) não existe pros testes, mesmo que esteja instalado no seu PC.
for p in bash sh env cat basename dirname mkdir find wc cp sleep date head tail grep sed tr cut sort git; do
    real=$(type -P "$p") && ln -s "$real" "$FAKES/basicos/$p"
done
export IRIS_FAKES="$FAKES" XDG_RUNTIME_DIR="$FAKES" HOME="$FAKES/home" \
       IRIS_DOTFILES="$AQUI/falsos/dotfiles" IRIS_ESTADO="$FAKES/estado.json" IRIS_RAIZ="$FAKES/raiz"
PATH="$FAKES/bin:$FAKES/basicos" "$PY" -I "$AQUI/testar-iris.py"   # o PATH fechado vale só pros testes
resultado=$?
rm -rf "$FAKES"
exit $resultado
