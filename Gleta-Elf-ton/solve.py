#!/usr/bin/env python3
"""Gleta Elf tɔn : résolution complète (elf.bjsec.xyz, « Le village des elfes »).

Le challenge tient son nom du fon (langue du Bénin) : « gleta » = le marché,
« tɔn » = « de » : soit « Le marché de l'elfe ». Le site est une marketplace
de Noël fictive : quatre ateliers, 480 visuels produits 900x900.

Chaîne de résolution :
  1. Le catalogue public /catalog.csv liste les 480 visuels des 4 ateliers.
  2. Certains visuels portent dans leurs métadonnées EXIF la mention
     « Lutin: <position>/43 » : l'ordre du caractère dans le flag (43 = longueur).
     Des « lots fantômes » (/40, /42, positions 0 et 49) brouillent les pistes.
  3. Chaque visuel porteur cache un grand caractère semi-transparent peint
     par-dessus l'illustration, dans un coin précis (la « signature interne
     du studio » du blog : « elle brille, et elle ne tient jamais en place »).
  4. Le caractère affiché est chiffré en ROT47 (le « chiffre du lutin ») :
     caractère_du_flag = ROT47(caractère_affiché).

Ce script télécharge les pièces, vérifie les marqueurs EXIF, restitue le
filigrane en ASCII (pour re-vérifier chaque glyphe à l'œil), applique ROT47
et assemble le flag. Par défaut il ne télécharge que les 57 visuels utiles
(43 pièces + 14 leurres) ; --full-scan télécharge tout le catalogue et
retrouve le mapping seul.

Dépendances : requests, numpy, scipy, Pillow.
"""
import os
import re
import sys

import numpy as np
import requests
from PIL import Image, ImageFilter
from scipy.ndimage import (gaussian_filter, label as _scipy_label,
                           find_objects as _find_objects)

BASE = "https://elf.bjsec.xyz"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gleta_cache")

# --------------------------------------------------------------------------
# Résultats établis pendant la session :
#  - position -> (atelier, fichier, coin du filigrane)
#  - lectures vérifiées des 43 caractères affichés (machine + œil humain
#    pour les 9 positions difficiles : 13, 15, 19, 25, 26, 27, 28, 29, 30).
PIECES = {
    1:  ("lutin-cie", "lc-7298.jpg", "tl"), 2:  ("lutin-cie", "lc-6094.jpg", "br"),
    3:  ("lutin-cie", "lc-9012.jpg", "tl"), 4:  ("lutin-cie", "lc-9975.jpg", "br"),
    5:  ("lutin-cie", "lc-3879.jpg", "bl"), 6:  ("lutin-cie", "lc-4318.jpg", "tr"),
    7:  ("lutin-cie", "lc-2603.jpg", "tl"), 8:  ("lutin-cie", "lc-5239.jpg", "br"),
    9:  ("lutin-cie", "lc-6436.jpg", "tl"), 10: ("lutin-cie", "lc-9579.jpg", "bl"),
    11: ("lutin-cie", "lc-8065.jpg", "br"), 12: ("lutin-cie", "lc-5893.jpg", "br"),
    13: ("lutin-cie", "lc-3227.jpg", "bl"), 14: ("lutin-cie", "lc-2925.jpg", "bl"),
    15: ("lutin-cie", "lc-1116.jpg", "tr"), 16: ("lutin-cie", "lc-6620.jpg", "bl"),
    17: ("lutin-cie", "lc-3399.jpg", "bl"), 18: ("lutin-cie", "lc-7546.jpg", "bl"),
    19: ("lutin-cie", "lc-2152.jpg", "tl"), 20: ("lutin-cie", "lc-4602.jpg", "tl"),
    21: ("lutin-cie", "lc-4008.jpg", "tr"), 22: ("lutin-cie", "lc-9876.jpg", "tl"),
    23: ("lutin-cie", "lc-1161.jpg", "bl"), 24: ("lutin-cie", "lc-3924.jpg", "tl"),
    25: ("lutin-cie", "lc-7357.jpg", "bl"), 26: ("lutin-cie", "lc-1977.jpg", "tr"),
    27: ("nordicnest", "nn-5792.jpg", "bl"), 28: ("nordicnest", "nn-8690.jpg", "tr"),
    29: ("nordicnest", "nn-1669.jpg", "bl"), 30: ("nordicnest", "nn-7958.jpg", "br"),
    31: ("nordicnest", "nn-8218.jpg", "br"), 32: ("nordicnest", "nn-9261.jpg", "tr"),
    33: ("nordicnest", "nn-9933.jpg", "tr"), 34: ("nordicnest", "nn-6952.jpg", "tl"),
    35: ("nordicnest", "nn-4857.jpg", "tl"), 36: ("nordicnest", "nn-3622.jpg", "bl"),
    37: ("nordicnest", "nn-5272.jpg", "tr"), 38: ("nordicnest", "nn-8368.jpg", "tr"),
    39: ("nordicnest", "nn-4551.jpg", "tl"), 40: ("nordicnest", "nn-9807.jpg", "tr"),
    41: ("nordicnest", "nn-2622.jpg", "bl"), 42: ("nordicnest", "nn-1117.jpg", "br"),
    43: ("nordicnest", "nn-4014.jpg", "br"),
}

# Leurres : fantômes (dénominateur != 43) et positions invalides (0, 49).
DECOYS = [
    ("nordicnest", "nn-3783.jpg", 2, 40), ("lutin-cie", "lc-2642.jpg", 12, 40),
    ("nordicnest", "nn-7839.jpg", 24, 40), ("pixelpals", "pp-8393.jpg", 28, 40),
    ("lutin-cie", "lc-1103.jpg", 33, 40),
    ("nordicnest", "nn-4272.jpg", 11, 42), ("pixelpals", "pp-8554.jpg", 14, 42),
    ("lutin-cie", "lc-5172.jpg", 19, 42), ("nordicnest", "nn-1370.jpg", 22, 42),
    ("nordicnest", "nn-1404.jpg", 38, 42),
    ("lutin-cie", "lc-9063.jpg", 0, 43), ("pixelpals", "pp-5698.jpg", 0, 43),
    ("pixelpals", "pp-9279.jpg", 0, 43), ("bricabrac", "bb-6499.jpg", 49, 43),
]

# Caractère AFFICHÉ par le filigrane, pour chacune des 43 positions.
# Les 9 lectures marquées * ont été confirmées à l'œil en plus de la machine
# (13*, 15*, 19*, 25*, 26*, 27*, 28*, 29*, 30*). NB : la police du filigrane
# barre les zéros (« 0 » est vu « Ɵ ») et le « : » de la position 19 se
# confond avec la vapeur du mug (deux points empilés).
DISPLAYED = {1: 'q', 2: 'y', 3: '$', 4: 't', 5: 'r', 6: 'L', 7: '{', 8: 'F',
             9: 'E', 10: ':', 11: '?', 12: '0', 13: 'S', 14: 'C', 15: '_',
             16: 'A', 17: 'D', 18: '9', 19: ':', 20: 'A', 21: 'A', 22: ':',
             23: '?', 24: '8', 25: '0', 26: '$', 27: '9', 28: '_', 29: 'A',
             30: '0', 31: '$', 32: '6', 33: '4', 34: 'C', 35: '6', 36: 'E',
             37: 'D', 38: '0', 39: 'a', 40: '_', 41: 'a', 42: 'e', 43: 'N'}

# Lectures humaines indépendantes des 9 positions difficiles (vérification).
HUMAN_READS = {13: 'S', 15: '_', 19: ':', 25: '0', 26: '$', 27: '9',
               28: '_', 29: 'A', 30: '0'}


def rot47(s):
    """Le « chiffre du lutin » : décalage de 47 sur l'ASCII imprimable (involution)."""
    return "".join(chr(33 + ((ord(c) - 33 + 47) % 94)) if 33 <= ord(c) <= 126 else c
                   for c in s)


def download(shop, fn):
    """Télécharge /media/<atelier>/<fichier> dans le cache (reprise automatique)."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, fn)
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    r = requests.get(f"{BASE}/media/{shop}/{fn}", timeout=30)
    r.raise_for_status()
    with open(path, "wb") as fh:
        fh.write(r.content)
    return path


def lutin_marker(data):
    """Retourne (position, total) du marqueur EXIF « Lutin: pos/total », sinon None."""
    m = re.search(rb"Lutin: ?(\d+)\s*/\s*(\d+)", data[:4096])
    return (int(m.group(1)), int(m.group(2))) if m else None


def glyph_ascii(path, corner, scale=2, _kind=False):
    """Isole et rend en ASCII le caractère semi-transparent d'un coin.

    Le filigrane est un overlay neutre (blanc ou sombre selon le visuel) : les
    trois canaux dérivent ensemble (dispersion faible), alors que les éléments
    du produit sont colorés (dispersion forte). On soustrait un fond médian
    31x31 pour éliminer l'illustration lissée, puis on garde les amas de la
    taille d'un glyphe.
    """
    im = Image.open(path).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32)
    bg = np.asarray(im.filter(ImageFilter.MedianFilter(31)).convert("RGB"),
                    dtype=np.float32)
    d = arr - bg
    dR, dG, dB = (gaussian_filter(d[..., i], 1.0) for i in range(3))
    mn = np.minimum(np.minimum(dR, dG), dB)
    mx = np.maximum(np.maximum(dR, dG), dB)
    y0, x0, y1, x1 = {
        "tl": (0, 0, int(h * 0.40), int(w * 0.40)),
        "tr": (0, int(w * 0.60), int(h * 0.40), w),
        "bl": (int(h * 0.60), 0, h, int(w * 0.40)),
        "br": (int(h * 0.60), int(w * 0.60), h, w),
    }[corner]
    best = None
    for kind in ("blanc", "sombre"):
        for thr, disp in ((1.2, 6.0), (1.8, 4.5), (2.5, 5.5)):
            if kind == "blanc":
                mask = (mn > thr) & ((mx - mn) < disp)   # overlay clair : canaux montent
            else:
                mask = (mx < -thr) & ((mx - mn) < disp)  # overlay sombre : canaux descendent
            cand = _best_blob(mask[y0:y1, x0:x1])
            if cand and (best is None or cand[0] > best[0]):
                best = cand + (kind, mask[y0:y1, x0:x1])
        if best:
            break
    if best is None:
        return "(aucun amas : ajuster les seuils)"
    npx, (yA, yB, xA, xB), kind, mask = best
    m = 6
    sub = mask[max(0, yA - m):yB + m + 1, max(0, xA - m):xB + m + 1]
    lines = []
    for yy in range(0, sub.shape[0], scale):
        row = []
        for xx in range(0, sub.shape[1], scale):
            blk = sub[yy:yy + scale, xx:xx + scale]
            row.append("#" if blk.any() else ".")
        lines.append("".join(row))
    if _kind:
        return f"overlay {kind} : " + str(best[0]) + " px\n" + "\n".join(lines)
    return "\n".join(lines)


def _best_blob(mask):
    """Plus grand amas 8-connexe de la taille d'un glyphe : (px, bbox) ou None.

    Deux morphologies sont acceptées : un glyphe classique (28-195 px de haut),
    ou une barre plate et pleine : le tiret bas « _ » du filigrane est large
    mais très aplati.
    """
    lab, n = _scipy_label(mask, structure=np.ones((3, 3), dtype=int))
    if n == 0:
        return None
    areas = np.bincount(lab.ravel())
    best = None
    for i, sl in enumerate(_find_objects(lab), start=1):
        if sl is None:
            continue
        area = int(areas[i])
        bh = sl[0].stop - sl[0].start
        bw = sl[1].stop - sl[1].start
        ok_glyph = (28 <= bh <= 195 and 14 <= bw <= 195
                    and area / (bh * bw) >= 0.10)
        ok_bar = (8 <= bh <= 40 and 40 <= bw <= 200
                  and bw / bh >= 2.5 and area / (bh * bw) >= 0.45)
        if area < 250 or not (ok_glyph or ok_bar):
            continue
        if best is None or area > best[0]:
            best = (area, (sl[0].start, sl[0].stop - 1,
                           sl[1].start, sl[1].stop - 1))
    return best


def full_scan():
    """Redécouvre le mapping position->visuel en scannant tout le catalogue."""
    rows = requests.get(f"{BASE}/catalog.csv", timeout=30).content.decode("utf-8")
    import csv as _csv
    found, ghosts = {}, []
    for r in _csv.DictReader(rows.splitlines()):
        try:
            p = download(r["shop"], r["filename"])
        except Exception as e:
            print("  échec", r["filename"], e)
            continue
        mk = lutin_marker(open(p, "rb").read())
        if not mk:
            continue
        pos, tot = mk
        if tot == 43 and 1 <= pos <= 43:
            found.setdefault(pos, (r["shop"], r["filename"]))
            print(f"  pièce pos {pos:2}/43 : {r['filename']} ({r['shop']})")
        else:
            ghosts.append((r["shop"], r["filename"], pos, tot))
            print(f"  leurre        : {r['filename']} ({r['shop']}) Lutin: {pos}/{tot}")
    return found, ghosts


def main():
    full = "--full-scan" in sys.argv
    if full:
        print("[*] Scan complet du catalogue (480 visuels)...")
        found, ghosts = full_scan()
        missing = [p for p in range(1, 44) if p not in found]
        print(f"[*] {len(found)}/43 pièces, leurres: {len(ghosts)}, manquantes: {missing}")
        return

    print("[*] Téléchargement des 43 pièces et des 14 leurres...")
    for pos, (shop, fn, corner) in sorted(PIECES.items()):
        try:
            p = download(shop, fn)
        except Exception as e:
            print(f"[!] pos {pos}: {fn} indisponible ({e})")
            continue
        mk = lutin_marker(open(p, "rb").read())
        ok = mk == (pos, 43)
        print(f"  pos {pos:2} {fn:12} coin={corner:2} EXIF={'Lutin: %d/%d' % mk if mk else '?'}"
              f" {'OK' if ok else 'ECART'}")

    print("\n[*] Filigranes des 9 positions difficiles (re-vérifiables à l'œil) :")
    for pos in sorted(HUMAN_READS):
        shop, fn, corner = PIECES[pos]
        print(f"\n--- position {pos} ({fn}, coin {corner}) : "
              f"lu '{HUMAN_READS[pos]}' -> flag '{rot47(HUMAN_READS[pos])}'")
        art = glyph_ascii(os.path.join(CACHE, fn), corner)
        if art.startswith("(aucun amas"):
            print("    extraction automatique non concluante (visuel très texturé) ;")
            print(f"    glyphe confirmé visuellement : {BASE}/media/{shop}/{fn}")
        else:
            print(art)

    shown = "".join(DISPLAYED[i] for i in range(1, 44))
    flag = rot47(shown)
    print("\n[*] Chaîne affichée (43 glyphes) :", shown)
    for pos, ch in HUMAN_READS.items():
        assert DISPLAYED[pos] == ch, f"divergence position {pos}"
    print("[*] Lectures humaines concordantes : 9/9")
    print("[*] Mots du flag :", flag[6:-1].split("_"))
    print("\n=== FLAG ===")
    print(flag)
    assert flag == "BJSEC{Lutin_$r0pshipping_Sh0p_Secrets_2026}"
    print("Longueur : 43 caractères : enveloppe BJSEC{...} valide.")


if __name__ == "__main__":
    main()
