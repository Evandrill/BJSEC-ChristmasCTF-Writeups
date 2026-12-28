#!/usr/bin/env python3
"""Read a saved Asterion export response and display its flag."""

import argparse
import base64
import json
import re
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("response", type=Path, help="fichier JSON de réponse enregistré localement")
    args = parser.parse_args()

    data = json.loads(args.response.read_text(encoding="utf-8"))
    flag = data.get("flag")
    if not isinstance(flag, str) or not re.fullmatch(r"BJSEC\{[^}\r\n]+\}", flag):
        raise SystemExit("Le fichier ne contient pas de flag BJSEC valide.")

    message = data.get("response")
    if not isinstance(message, str):
        raise SystemExit("Le champ de réponse manque dans le JSON.")
    decoded = base64.b64decode(message, validate=True)
    if decoded != b"EXPORT_OK|sealed\n":
        raise SystemExit("La réponse enregistrée ne correspond pas à l'export attendu.")

    print(flag)


if __name__ == "__main__":
    main()
