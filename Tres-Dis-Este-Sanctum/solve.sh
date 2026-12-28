#!/usr/bin/env bash
set -euo pipefail

directory="$(cd "$(dirname "$0")" && pwd)"
output="$(mktemp)"
trap 'rm -f "$output"' EXIT

openssl enc -d -des-ede-ecb \
  -K 4e6f727468506f6c65323032344b6579 \
  -nopad -in "$directory/gifts.enc" -out "$output"
head -c 44 "$output"
printf '\n'
