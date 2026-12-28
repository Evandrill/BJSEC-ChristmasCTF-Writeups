#!/usr/bin/env python3
"""Frostline Ledger : retrouver le ticket, générer proof.bin et le valider.

Le binaire fourni (frostline, ELF x86-64 Linux) signe une tournée : il lit une
route de 16 octets (route.txt), un ticket de 20 caractères et écrit une preuve
de 64 octets (proof.bin). L'énoncé demande de retrouver le ticket valide sans
le binaire, puis de faire valider la preuve par le service en ligne.

Ce solveur ne devine pas le ticket : il le recalcule à partir du binaire.
  1. Dans .rodata, une table de 20 octets (0x20a0) est la cible du ticket
     transformé ; la constante de boucle 0x5a et la graine 0x6a09e667 sont
     dans le code.
  2. Le ticket est dérivé de la route et de la table par le même hash 32 bits
     que la boucle de vérification (0x1640) : rotation, XOR, décalage.
  3. La preuve suit : "FLP2" + un état 32 bits + la route + 32 octets de
     masque + un quadword final calculé par un second hash.
Tout est recalculé ici en Python pur, ce qui donne la même preuve que le
binaire (vérifié octet pour octet). Le script peut ensuite envoyer la preuve
au validateur, ou seulement l'écrire pour vérification manuelle.

Usage :
    python3 solve.py --ticket-only        # affiche le ticket retrouvé
    python3 solve.py                       # écrit proof.bin et affiche le ticket
    python3 solve.py --submit              # écrit proof.bin puis l'envoie au validateur
    python3 solve.py --binary ./frostline --route ./route.txt   # chemins personnalisés
"""

import argparse
import struct
import sys
import urllib.request
from pathlib import Path

EXPECTED_TABLE = 0x20A0
EXPECTED_LEN = 20
ROUTE_LEN = 16
SUBMIT_URL = "https://frostline.christmasctf.133713371.xyz/submit"
FLP_MAGIC = b"FLP2"


def rol32(value: int, count: int) -> int:
    count &= 31
    if count == 0:
        return value & 0xFFFFFFFF
    return ((value << count) | (value >> (32 - count))) & 0xFFFFFFFF


def ror8(value: int, count: int) -> int:
    count &= 7
    if count == 0:
        return value & 0xFF
    return ((value >> count) | (value << (8 - count))) & 0xFF


def hash_step(state: int, byte: int, index: int) -> int:
    """Un tour du hash 32 bits du binaire (fonction 0x1640)."""
    mixed = ((state << 6) + (state >> 2) + 0x9E3779B9 + byte) & 0xFFFFFFFF
    mixed ^= state
    mixed ^= 0x1225C0DE
    return rol32(mixed, (index % 23) + 3)


def hash_bytes(data: bytes, seed: int) -> int:
    state = seed
    for index, byte in enumerate(data):
        state = hash_step(state, byte, index)
    return state


def read_rodata_table(binary_path: Path) -> bytes:
    """Lit la table de 20 octets dans .rodata (0x20a0) ou à défaut à 0x20a0."""
    raw = binary_path.read_bytes()
    try:
        from elftools.elf.elffile import ELFFile  # optionnel
        with open(binary_path, "rb") as handle:
            elf = ELFFile(handle)
            section = elf.get_section_by_name(".rodata")
            if section is not None:
                data = section.data()
                # Le binaire place la table à l'offset 0xa0 de .rodata.
                table = data[0xA0:0xA0 + EXPECTED_LEN]
                if len(table) == EXPECTED_LEN:
                    return table
    except Exception:
        pass
    # Repli : .rodata commence à l'offset 0x2000 dans ce binaire.
    return raw[EXPECTED_TABLE:EXPECTED_TABLE + EXPECTED_LEN]


def recover_ticket(route: bytes, expected: bytes) -> bytes:
    """Retrouve le ticket de 20 octets à partir de la route et de la table."""
    state = hash_bytes(route, 0x6A09E667)
    ticket = bytearray()
    for i in range(EXPECTED_LEN):
        rotated = (route[i % ROUTE_LEN] >> (i % 3)) & 0xFF
        high_byte = (state >> (8 * (i & 3))) & 0xFF
        y = expected[i] ^ high_byte
        char = ror8(y, (i % 5) + 1) ^ ((0x5A + 0x11 * i) & 0xFF) ^ rotated
        ticket.append(char)
        state = hash_step(state, expected[i], 0)
    return bytes(ticket)


def build_proof(route: bytes, expected: bytes) -> bytes:
    """Reconstruit la preuve de 64 octets exactement comme le binaire."""
    state = hash_bytes(route, 0x6A09E667)
    for byte in expected:
        state = hash_step(state, byte, 0)
    state1 = hash_bytes(route, state ^ 0x4B1D5A77)

    body = bytearray(FLP_MAGIC + struct.pack("<I", state1) + route)
    r11 = state1
    counter = 0
    last_edx = 0
    for i in range(32):
        edx = rol32((r11 ^ counter) & 0xFFFFFFFF, 7)
        r11 = (edx ^ 0xA5A55A5A) & 0xFFFFFFFF
        body.append((r11 >> ((i & 3) * 8)) & 0xFF)
        counter = (counter + 0x045D9F3B) & 0xFFFFFFFF
        last_edx = edx

    seed2 = last_edx ^ 0x5B489A84
    state2 = hash_bytes(bytes(body), seed2)

    eax = (state2 ^ r11) & 0xFFFFFFFF
    ecx = r11
    esi = r11
    edx = eax
    edx = rol32(edx, 11)
    ecx ^= edx
    low16 = edx & 0xFFFF
    ecx = rol32(ecx, 11)
    esi ^= ecx
    mid1 = ecx & 0xFFFF
    esi = rol32(esi, 11)
    r11 = (r11 ^ esi) & 0xFFFFFFFF
    mid2 = esi & 0xFFFF
    r11 = rol32(r11, 11)
    high16 = r11 & 0xFFFF
    quad = (high16 << 48) | (mid2 << 32) | (mid1 << 16) | low16
    body += struct.pack("<Q", quad)
    return bytes(body)


def submit_proof(proof: bytes) -> str:
    request = urllib.request.Request(
        SUBMIT_URL,
        data=proof,
        headers={"Content-Type": "application/octet-stream", "User-Agent": "Mozilla/5.0"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "replace")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=Path(__file__).with_name("frostline"))
    parser.add_argument("--route", type=Path, default=Path(__file__).with_name("route.txt"))
    parser.add_argument("--proof", type=Path, default=Path(__file__).with_name("proof.bin"))
    parser.add_argument("--ticket-only", action="store_true")
    parser.add_argument("--submit", action="store_true")
    args = parser.parse_args()

    route = bytes.fromhex(args.route.read_text().strip())
    if len(route) != ROUTE_LEN:
        raise SystemExit(f"La route doit faire {ROUTE_LEN} octets.")
    expected = read_rodata_table(args.binary)
    if len(expected) != EXPECTED_LEN:
        raise SystemExit("Table cible introuvable dans le binaire.")

    ticket = recover_ticket(route, expected)
    print(f"Ticket retrouvé : {ticket.decode('ascii', 'replace')}")
    if args.ticket_only:
        return

    proof = build_proof(route, expected)
    args.proof.write_bytes(proof)
    print(f"Preuve écrite : {args.proof} ({len(proof)} octets)")

    if args.submit:
        print(submit_proof(proof))


if __name__ == "__main__":
    main()
