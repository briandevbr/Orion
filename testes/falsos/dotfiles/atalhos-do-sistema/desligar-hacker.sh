#!/usr/bin/env bash
# FALSO: a barra do Super+End. Só anota e sai com $FAKE_BARRA (0 = foi até o fim, 77 = cancelou).
echo "desligar-hacker $* DRY_RUN=${DRY_RUN:-0}" >> "${ORION_FAKES:?}/log"
exit "${FAKE_BARRA:-0}"
