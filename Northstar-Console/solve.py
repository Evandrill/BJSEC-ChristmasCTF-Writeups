#!/usr/bin/env python3
"""Northstar Console : retrouver le ticket et recalculer le flag depuis le PE.

Le binaire fourni (northstar_console.exe) imprime le flag lui-même :
  1. il lit un ticket de 12 caractères ;
  2. il vérifie ticket[0] == 'N' et 12 triplets (tag 0xE3) qui imposent
     ticket[position ^ 0xA7] = caractere ^ 0xA7 ;
  3. il vérifie hash32(ticket) == 0x41D79528 ;
  4. il XOR le hash avec 0xBADC0FFE, applique 4 tours de
     (v >> 13) ^ (v * 0x9E3779B1), puis affiche le résultat en hexadécimal
     minuscule entre BJSEC{...}.

Ce script relit la table dans le binaire, reconstruit le ticket, vérifie le
hash et calcule le flag. Il n'exécute pas le binaire.

Usage :
    python3 solve.py
    python3 solve.py --binary ./northstar_console.exe
"""

import argparse
from pathlib import Path

TABLE_OFFSET = 0xBBC60
TABLE_SIZE = 36
HASH_EXPECTED = 0x41D79528
TICKET_LENGTH = 12


def rol32(value: int, count: int) -> int:
    return ((value << count) | (value >> (32 - count))) & 0xFFFFFFFF


def hash32(data: bytes) -> int:
    """Hash 32 bits du binaire (fonction 0x1400014c0)."""
    value = 0x9E3779B9
    for byte in data:
        mixed = ((value << 6) + (value >> 2) + 0x7F4A7C15) & 0xFFFFFFFF
        value = rol32(((byte + mixed) & 0xFFFFFFFF) ^ value, 7)
        value ^= 0x1225C0DE
    return value


def scramble(value: int) -> int:
    """Quatre tours de mélange appliqués au hash en cas de succès."""
    result = (value ^ 0xBADC0FFE) & 0xFFFFFFFF
    for _ in range(4):
        result = ((result >> 13) ^ (result * 0x9E3779B1 & 0xFFFFFFFF)) & 0xFFFFFFFF
    return result


def recover(binary: bytes) -> tuple[str, int, str]:
    table = binary[TABLE_OFFSET:TABLE_OFFSET + TABLE_SIZE]
    if len(table) != TABLE_SIZE:
        raise ValueError("Le binaire est trop court pour contenir la table attendue.")

    chars = {}
    for offset in range(0, TABLE_SIZE, 3):
        tag, encoded_position, encoded_char = table[offset:offset + 3]
        if tag != 0xE3:
            raise ValueError(f"Marqueur inattendu à l'offset {TABLE_OFFSET + offset:#x}.")
        chars[encoded_position ^ 0xA7] = encoded_char ^ 0xA7

    if sorted(chars) != list(range(TICKET_LENGTH)):
        raise ValueError("La table ne couvre pas les 12 positions du ticket.")
    ticket = bytes(chars[index] for index in range(TICKET_LENGTH))
    if ticket[0] != ord("N"):
        raise ValueError("Le premier caractère du ticket n'est pas 'N'.")
    if hash32(ticket) != HASH_EXPECTED:
        raise ValueError("Le hash du ticket ne correspond pas à la constante attendue.")

    value = scramble(HASH_EXPECTED)
    return ticket.decode("ascii"), value, f"BJSEC{{{value:x}}}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "binary",
        nargs="?",
        type=Path,
        default=Path(__file__).with_name("northstar_console.exe"),
        help="chemin du binaire fourni par le challenge",
    )
    args = parser.parse_args()
    ticket, value, flag = recover(args.binary.read_bytes())
    print(f"Ticket          : {ticket}")
    print(f"hash32(ticket)  : 0x{HASH_EXPECTED:08x} (attendu 0x{HASH_EXPECTED:08x})")
    print(f"Valeur mélangée : 0x{value:08x}")
    print(f"Flag            : {flag}")


if __name__ == "__main__":
    main()
