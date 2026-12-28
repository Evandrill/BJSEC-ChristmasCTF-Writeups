# Frostline Ledger

**Catégorie :** Reverse Engineering  
**Points :** 257  
**Auteur du challenge :** th3z0r  
**État :** résolu et validé par le service du challenge

## Ce que demande le challenge

Le binaire Linux `frostline` signe des rapports de tournée. Il lit une route
(`route.txt`), un ticket de 20 caractères et écrit une preuve de 64 octets
(`proof.bin`). Le but est de retrouver le ticket valide, de générer la preuve,
puis de l'envoyer au validateur en ligne.

![Étapes de résolution](frostline-flow.svg)

## Préparer l'environnement

Le binaire fourni est un exécutable Linux. Sous Windows, deux options sont
possibles : lancer le solveur Python pur, qui ne dépend pas du binaire, ou
exécuter le binaire original dans WSL. Sous Linux, le binaire s'exécute
directement.

## Comment j'ai résolu le challenge

1. J'ai ouvert `route.txt`. Il contient la route fournie :
   `7f3a19d4c2e845b1a6d09c44e18f2a73` (16 octets).
2. J'ai analysé le binaire `frostline` hors ligne (sections, chaînes, code).
   Le binaire compare le ticket à une table de 20 octets située dans
   `.rodata`, puis calcule un hash 32 bits et produit la preuve.
3. J'ai retrouvé la formule qui dérive le ticket à partir de la route et de la
   table, en reproduisant la boucle de vérification du binaire. Le ticket
   obtenu est `NORTHSTAR-LEDGER-24!`.
4. J'ai reconstruit la preuve de 64 octets en Python pur, avec le magicien
   `FLP2`, un état 32 bits, la route, 32 octets de masque et un quadword final.
   La preuve produite est identique octet pour octet à celle du binaire.
5. J'ai envoyé la preuve au validateur indiqué dans l'énoncé :

   ```sh
   curl --data-binary @proof.bin https://frostline.christmasctf.133713371.xyz/submit
   ```

   Le validateur renvoie le flag.
6. Le solveur `solve.py` regroupe tout le parcours : lecture de la route,
   lecture de la table dans le binaire, dérivation du ticket, construction de
   la preuve, écriture de `proof.bin` et envoi facultatif au validateur.

### Windows

```powershell
py -3 .\solve.py --submit
```

Le script `solve.ps1` lance le binaire original dans WSL si vous préférez
utiliser l'exécutable fourni.

### Linux

```sh
python3 ./solve.py --submit
```

Le script `solve.sh` lance le binaire original directement.

## Résultat

**Ticket :** `NORTHSTAR-LEDGER-24!`  
**Flag validé :** `BJSEC{fr0stl1n3_pr00f_v4ult}`

## Ce qu'il faut retenir

Le ticket n'était pas à deviner : il se recalcule à partir du binaire et de la
route. La preuve suit une construction déterministe qu'on peut reproduire sans
lancer l'exécutable, ce qui donne un solveur portable.
