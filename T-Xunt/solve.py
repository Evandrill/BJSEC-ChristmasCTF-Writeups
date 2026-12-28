#!/usr/bin/env python3
"""T. Xunt : relever les champs PE de gift_scheduler.exe et assembler le flag.

Le challenge pose une série de questions sur l'exécutable Windows fourni :
en-têtes DOS et PE, sections, répertoires, imports et ressources. Le script
lit ces valeurs hors ligne (sans lancer le binaire) et assemble le candidat au
format BJSEC{a1_a2_...}.

Le candidat produit n'a pas été validé sur la plateforme. Ce script documente
la méthode de lecture des champs et sert de base pour ajuster la sérialisation.

Usage :
    python3 solve.py
    python3 solve.py --binary ./gift_scheduler.exe
"""

import argparse
import struct
from pathlib import Path


def u16(data: bytes, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def parse_pe(data: bytes) -> dict:
    """Lit les champs utiles d'un fichier PE32."""
    e_magic = data[0:2]
    e_lfanew = u32(data, 0x3C)
    nt_signature = data[e_lfanew:e_lfanew + 4]
    file_header = e_lfanew + 4
    machine = u16(data, file_header)
    num_sections = u16(data, file_header + 2)
    timestamp = u32(data, file_header + 4)
    size_optional = u16(data, file_header + 16)
    optional = file_header + 20
    magic = u16(data, optional)
    entry_point = u32(data, optional + 16)
    image_base = u32(data, optional + 28)
    data_dir = optional + 96
    directories = {}
    names = {0: "export", 1: "import", 2: "resource"}
    for index, name in names.items():
        rva = u32(data, data_dir + index * 8)
        size = u32(data, data_dir + index * 8 + 4)
        directories[name] = (rva, size)

    section_table = optional + size_optional
    sections = []
    for i in range(num_sections):
        base = section_table + i * 40
        name = data[base:base + 8].rstrip(b"\x00").decode("ascii", "replace")
        virtual_size = u32(data, base + 8)
        virtual_address = u32(data, base + 12)
        raw_size = u32(data, base + 16)
        raw_pointer = u32(data, base + 20)
        characteristics = u32(data, base + 36)
        sections.append({
            "name": name,
            "virtual_size": virtual_size,
            "virtual_address": virtual_address,
            "raw_size": raw_size,
            "raw_pointer": raw_pointer,
            "characteristics": characteristics,
        })

    return {
        "e_magic": e_magic,
        "e_lfanew": e_lfanew,
        "nt_signature": nt_signature,
        "machine": machine,
        "num_sections": num_sections,
        "timestamp": timestamp,
        "size_optional": size_optional,
        "magic": magic,
        "entry_point": entry_point,
        "image_base": image_base,
        "directories": directories,
        "sections": sections,
    }


def find_rwx(sections: list) -> dict:
    for section in sections:
        chars = section["characteristics"]
        if chars & 0xE0000000 == 0xE0000000:
            return section
    raise ValueError("Aucune section RWX trouvée.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=Path(__file__).with_name("gift_scheduler.exe"))
    args = parser.parse_args()

    data = args.binary.read_bytes()
    pe = parse_pe(data)
    rwx = find_rwx(pe["sections"])
    export_rva, export_size = pe["directories"]["export"]
    import_rva, import_size = pe["directories"]["import"]
    resource_rva, resource_size = pe["directories"]["resource"]

    print(f"e_magic              : {pe['e_magic'].hex().upper()}")
    print(f"octets a e_lfanew    : {data[pe['e_lfanew']:pe['e_lfanew'] + 4].hex().upper()}")
    print(f"nombre de sections   : {pe['num_sections']}")
    print(f"taille Optional Head : {pe['size_optional']:#X}")
    print(f"timestamp            : {pe['timestamp']:#X}")
    print(f"Magic                : {pe['magic']:#X}")
    print(f"entry point          : {pe['entry_point']:#X}")
    print(f"VA entry point       : {pe['image_base'] + pe['entry_point']:#X}")
    print(f"section RWX          : {rwx['name']} {rwx['characteristics']:#X}")
    print(f"EXPORT               : RVA {export_rva:#X} taille {export_size:#X}")
    print(f"IMPORT               : RVA {import_rva:#X} taille {import_size:#X}")
    print(f"RESOURCE             : RVA {resource_rva:#X} taille {resource_size:#X}")

    fields = [
        pe["e_magic"].hex().upper(),
        data[pe["e_lfanew"]:pe["e_lfanew"] + 4].hex().upper(),
        str(pe["num_sections"]),
        f"{pe['size_optional']:X}",
        f"{pe['timestamp']:X}",
        f"{pe['magic']:X}",
        f"{pe['entry_point']:X}",
        f"{pe['image_base'] + pe['entry_point']:X}",
        rwx["name"],
        f"{rwx['characteristics']:X}",
        f"{import_rva:X}",
        f"{import_size:X}",
        f"{resource_rva:X}",
        f"{resource_size:X}",
        "0" if export_rva == 0 else "1",
        "wininet",
        "NORTHPOLE",
    ]
    print("\nCandidat (non valide) :")
    print("BJSEC{" + "_".join(fields) + "}")


if __name__ == "__main__":
    main()
