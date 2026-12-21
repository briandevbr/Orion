#!/usr/bin/env bash
# FALSO: o script do Super+P. Só anota (no DRY_RUN=1 conta o que faria, como o de verdade).
echo "escolher-telas $* DRY_RUN=${DRY_RUN:-0}" >> "${ORION_FAKES:?}/log"
[ "${DRY_RUN:-0}" = 1 ] && echo "DRY_RUN=1: rodaria: cosmic-randr ($1)"
exit 0
