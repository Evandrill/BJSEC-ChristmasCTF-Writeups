#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
./frostline --route route.txt --ticket "NORTHSTAR-LEDGER-24!" --proof proof.bin
test -s proof.bin
printf 'Preuve prête : %s/proof.bin\n' "$PWD"
