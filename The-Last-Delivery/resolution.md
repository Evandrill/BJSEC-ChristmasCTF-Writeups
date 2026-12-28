# The Last Delivery

**Catégorie :** Reverse Engineering  
**Points :** 500  
**Auteur du challenge :** th3z0r  
**État :** replay validé par le service en ligne

## Ce que demande le challenge

Le jeu « NORTHSTAR ARCADE 07 » est un boss-rush de cinq combats. Il faut
envoyer un fichier de replay `delivery.e07` au validateur indiqué par
l'énoncé. Le serveur rejoue les commandes et ne renvoie le flag que si les cinq
combats sont gagnés.

![Étapes de résolution](lastdelivery-flow.svg)

## Comment j'ai résolu le challenge

1. J'ai étudié le format du replay : un en-tête `E07`, une route sur quatre
   octets (`0x017F54CF`, soit `25121999`), le nombre de combats, puis pour
   chaque combat le nombre de ticks et les commandes encodées en paires RLE.
   Le second octet de chaque paire est un XOR avec la commande précédente.
2. J'ai reproduit la simulation du jeu dans `tld_a_emu.py`. Les combats sont
   déterministes : un générateur pseudo-aléatoire produit toujours les mêmes
   attaques dans le même ordre une fois la route connue.
3. J'ai planifié les commandes de chaque combat par programmation dynamique
   dans `solve.py`. Le planificateur vise les couloirs sûrs, prépare les sauts
   et les parades, et garde l'attaque active pour réduire la vie des boss.
4. Le validateur exige que le dernier boss tombe exactement au dernier tick du
   budget. Le planificateur tient compte de cette contrainte.
5. Le solveur écrit `delivery.e07`, puis le simulateur local vérifie que les
   cinq combats sont gagnés. J'ai ensuite envoyé le replay au validateur, qui
   a répondu HTTP 200 et renvoyé le flag.

### Windows

```powershell
py -3 .\solve.py
py -3 .\tld_a_emu.py .\delivery.e07
```

### Linux

```sh
python3 ./solve.py
python3 ./tld_a_emu.py ./delivery.e07
```

Le simulateur autonome suffit pour reproduire le replay. Le script
`reference.py` demande en plus `pefile` et `unicorn`, ainsi que le binaire
original du jeu.

## Résultat

**Flag :** `BJSEC{l4st_d3l1v3ry_n0rthst4r}`

## Ce qu'il faut retenir

Une partie gagnée ne suffisait pas : il fallait aussi qu'elle se termine au
bon instant. Cette contrainte expliquait pourquoi les premiers replays
plausibles étaient refusés.
