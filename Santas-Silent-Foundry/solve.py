#!/usr/bin/env python3
"""Santa's Silent Foundry : protocole SleighTalk v1 (185.194.219.48:7004).

Le solveur déroule le protocole complet en trois étapes :
  1. ouverture de la session TCP et envoi d'une trame HELLO (type 0x01) ;
  2. lecture du HELLO_ACK (type 0x02) qui transporte un nonce de 6 octets
     (4 octets d'identifiant de session SID + 2 octets de numéro de session) ;
  3. attente du délai protocolaire de 500 ms, calcul du jeton de 16 octets
     par SHA-256(nonce + "SLEIGH-APP" + "ROVE-v1-2024"), envoi de la trame
     CONFIG_APPROVE (type 0x20) et lecture de la réponse qui contient le flag.

Le format des trames et l'algorithme du checksum ont été retrouvés dans
l'export de maintenance fourni par le challenge (maintenance-export.bin) :
  trame = "S" | type (1 o) | longueur (2 o, gros-boutiste) | contenu | CRC16
Le CRC est un CRC-16/CCITT-FALSE (polynôme 0x1021, initialisation 0xFFFF)
calculé sur les octets type + longueur + contenu, sans le "S" d'en-tête.

Usage :
    python3 solve.py                 # attaque le service en ligne
    python3 solve.py --check-export ./maintenance-export.bin
"""

import argparse
import hashlib
import socket
import struct
import sys
import time
from pathlib import Path

HOST = "185.194.219.48"
PORT = 7004
HELLO = 0x01
HELLO_ACK = 0x02
CONFIG_APPROVE = 0x20
ACK = 0x21
SALT_APP = b"SLEIGH-APP"
SALT_ROVE = b"ROVE-v1-2024"
DELAY_SECONDS = 0.6


def crc16(data: bytes) -> int:
    """CRC-16/CCITT-FALSE : polynôme 0x1021, initialisation 0xFFFF."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def build_frame(frame_type: int, payload: bytes = b"") -> bytes:
    """Assemble une trame SleighTalk complète avec son CRC."""
    body = bytes([frame_type]) + struct.pack(">H", len(payload)) + payload
    return b"S" + body + struct.pack(">H", crc16(body))


def read_frame(sock: socket.socket):
    """Lit une trame complète sur le socket et retourne (type, contenu, crc)."""
    header = b""
    while len(header) < 4:
        chunk = sock.recv(4 - len(header))
        if not chunk:
            return None
        header += chunk
    if header[0] != 0x53:
        raise ValueError(f"En-tête inattendu : {header!r}")
    frame_type = header[1]
    length = struct.unpack(">H", header[2:4])[0]
    rest = b""
    while len(rest) < length + 2:
        chunk = sock.recv(length + 2 - len(rest))
        if not chunk:
            break
        rest += chunk
    return frame_type, rest[:length], rest[length:]


def derive_token(nonce: bytes) -> bytes:
    """Jeton de 16 octets : SHA-256(nonce + deux sels) tronqué."""
    return hashlib.sha256(nonce + SALT_APP + SALT_ROVE).digest()[:16]


def check_export(path: Path) -> None:
    """Relit l'export de maintenance et vérifie CRC et dérivation du jeton."""
    data = path.read_bytes()
    frames = []
    offset = 0
    while offset < len(data):
        if data[offset] != 0x53:
            raise ValueError(f"Octet non conforme à l'offset {offset}")
        frame_type = data[offset + 1]
        length = struct.unpack(">H", data[offset + 2:offset + 4])[0]
        payload = data[offset + 4:offset + 4 + length]
        crc = data[offset + 4 + length:offset + 6 + length]
        frames.append((frame_type, payload, crc))
        offset += 6 + length
    bad = [i for i, (t, p, c) in enumerate(frames)
           if struct.pack(">H", crc16(bytes([t]) + struct.pack(">H", len(p)) + p)) != c]
    print(f"Export : {len(frames)} trames, CRC invalides : {len(bad)}")
    sessions = 0
    for i, (t, p, _c) in enumerate(frames):
        if t != HELLO_ACK:
            continue
        nonce = p
        # La trame CONFIG_APPROVE suit l'annotation de délai (type 0x05).
        token = next(f[1][4:] for f in frames[i + 1:] if f[0] == CONFIG_APPROVE)
        ok = derive_token(nonce) == token
        sessions += 1
        print(f"  session {int.from_bytes(nonce[4:], 'little')} : jeton dérivé conforme = {ok}")
    print(f"Sessions vérifiées : {sessions}")


def solve(host: str, port: int) -> str:
    """Déroule le handshake SleighTalk et retourne la réponse du gateway."""
    with socket.create_connection((host, port), timeout=15) as sock:
        sock.sendall(build_frame(HELLO))
        reply = read_frame(sock)
        if reply is None or reply[0] != HELLO_ACK:
            raise RuntimeError(f"Réponse inattendue au HELLO : {reply!r}")
        nonce = reply[1]
        print(f"HELLO_ACK reçu : nonce={nonce.hex()}")
        time.sleep(DELAY_SECONDS)
        token = derive_token(nonce)
        sock.sendall(build_frame(CONFIG_APPROVE, nonce[:4] + token))
        answer = read_frame(sock)
        if answer is None:
            raise RuntimeError("Le gateway a fermé la connexion sans répondre.")
        print(f"Réponse type 0x{answer[0]:02x} : {answer[1].decode('utf-8', 'replace')}")
        return answer[1].decode("utf-8", "replace")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--check-export", type=Path,
                        help="vérifie un export de maintenance local")
    args = parser.parse_args()
    if args.check_export:
        check_export(args.check_export)
        return
    text = solve(args.host, args.port)
    if "BJSEC{" not in text:
        print("Aucun flag dans la réponse.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
