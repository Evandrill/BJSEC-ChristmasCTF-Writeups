#!/usr/bin/env python3
"""Merry Cubing : retrouver la clé d'accès dans le JavaScript puis déverrouiller.

Le site https://cubing.bjsec.xyz/ présente un cube 5x5 (150 autocollants).
Le message affiché une fois le cube résolu n'est pas calculé : il est écrit
en clair dans le fichier public js/maze.js (constante NET_MESSAGE), et la clé
d'accès figure à la fin de ce message : "ACCESS KEY: ORACLE 472951".

La validation côté client (state.allFacesSolved) n'est qu'un verrou visuel :
le serveur ne reçoit que la clé, normalisée (majuscules, espaces et tirets
remplacés par des soulignés, soit "ORACLE_472951"), sur POST /api/unlock.

Usage :
    python3 solve.py                 # télécharge maze.js puis interroge l'API
    python3 solve.py --maze-js ./maze.js   # utilise un fichier local déjà téléchargé
"""

import argparse
import json
import re
import sys
import urllib.request

BASE_URL = "https://cubing.bjsec.xyz"
MAZE_URL = BASE_URL + "/js/maze.js"
UNLOCK_URL = BASE_URL + "/api/unlock"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()


def extract_key(javascript: str) -> str:
    """Relit la clé affichée dans NET_MESSAGE (ex. 'ORACLE 472951')."""
    match = re.search(r"ACCESS KEY:\s*([A-Z0-9]+)\s+(\d{6})", javascript)
    if not match:
        raise SystemExit("Clé d'accès absente du fichier maze.js fourni.")
    return f"{match.group(1)} {match.group(2)}"


def normalize_key(value: str) -> str:
    """Reproduit normalizeKey() de maze.js : ORACLE 472951 -> ORACLE_472951."""
    key = re.sub(r"[\s-]+", "_", value.strip().upper())
    return re.sub(r"_+", "_", key).strip("_")


def unlock(key: str) -> dict:
    body = json.dumps({"key": key}).encode("utf-8")
    request = urllib.request.Request(
        UNLOCK_URL,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maze-js", help="fichier maze.js déjà téléchargé (mode hors ligne)")
    parser.add_argument("--no-submit", action="store_true",
                        help="affiche seulement la clé sans appeler /api/unlock")
    args = parser.parse_args()

    if args.maze_js:
        javascript = open(args.maze_js, encoding="utf-8", errors="replace").read()
    else:
        javascript = fetch(MAZE_URL).decode("utf-8", "replace")

    displayed = extract_key(javascript)
    key = normalize_key(displayed)
    print(f"Clé affichée dans maze.js : {displayed}")
    print(f"Clé envoyée au serveur    : {key}")

    if args.no_submit:
        return

    answer = unlock(key)
    flag = answer.get("flag", "")
    print(f"Réponse de /api/unlock    : {json.dumps(answer, ensure_ascii=False)}")
    if not flag.startswith("BJSEC{"):
        print("Le serveur n'a pas renvoyé de flag.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
