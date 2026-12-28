#!/usr/bin/env python3
"""Reconstruct the locally printed Northstar Diagnostic flag from its PE file."""

import argparse
from pathlib import Path

TABLE_OFFSET = 0xBBC60
HASH_EXPECTED = 0x41D79528


def rol32(value: int, count: int) -> int:
    return ((value << count) | (value >> (32 - count))) & 0xFFFFFFFF


def hash32(data: bytes) -> int:
    value = 0x9E3779B9
    for byte in data:
        mixed = ((value << 6) + (value >> 2) + 0x7F4A7C15) & 0xFFFFFFFF
        value = rol32(((byte + mixed) & 0xFFFFFFFF) ^ value, 7)
        value ^= 0x1225C0DE
    return value


def recover(binary: bytes) -> tuple[str, str, int]:
    table = binary[TABLE_OFFSET:TABLE_OFFSET + 36]
    if len(table) != 36:
        raise ValueError("Le binaire est trop court pour contenir la table attendue.")

    chars = {}
    for offset in range(0, len(table), 3):
        tag, encoded_position, encoded_char = table[offset:offset + 3]
        if tag != 0xE3:
            raise ValueError(f"Marqueur inattendu à l'offset {TABLE_OFFSET + offset:#x}.")
        chars[encoded_position ^ 0xA7] = encoded_char ^ 0xA7

    ticket_bytes = bytes(chars.get(index, 0) for index in range(12))
    if 0 in ticket_bytes or hash32(ticket_bytes) != HASH_EXPECTED:
        raise ValueError("Les contraintes ou le hash ne correspondent pas au binaire attendu.")

    result = hash32(ticket_bytes) ^ 0xBADC0FFE
    for _ in range(4):
        result = ((result >> 13) ^ (result * 0x9E3779B1 & 0xFFFFFFFF)) & 0xFFFFFFFF

    return ticket_bytes.decode("ascii"), f"BJSEC{{{result:x}}}", result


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
    ticket, flag, value = recover(args.binary.read_bytes())
    print(f"Ticket local : {ticket}")
    print(f"Valeur calculée : 0x{value:08x}")
    print(f"Flag local : {flag}")
    print("Note : cette sortie locale ne prouve pas l'acceptation par le serveur CTF.")


if __name__ == "__main__":
    main()
