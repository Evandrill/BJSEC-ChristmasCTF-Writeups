# BJSEC ChristmasCTF 2026 : writeups de résolution

![BJSEC ChristmasCTF 2026](writeups-cover.svg)

Ce dépôt rassemble les writeups de résolution du BJSEC ChristmasCTF 2026
(plateforme `christmasctf.bjsec.xyz`, édition de Noël 2026). Chaque challenge
a son dossier à la racine, avec sa procédure de résolution (`resolution.md`)
et son solveur lorsqu'il en existe un.

**Rédaction :** Zodyl / Evandrill  
**Outils d'assistance IA utilisés :** GLM et Claude Code

## Sommaire des challenges

| Challenge | Catégorie | Points | État | Flag |
|---|---|---|---|---|
| [Welcome](./Welcome/) | Bienvenue | 50 | Résolu sur la plateforme (débloque les autres ateliers) | `BJSEC{bienvenue_94e8e350ad35}` |
| [Asterion IR](./Asterion-IR/) | Miscellaneous | 308 | Résolu, confirmé en ligne | `BJSEC{4st3r10n_1r_4ut0m4t10n}` |
| [Frostline Ledger](./Frostline-Ledger/) | Reverse Engineering | 257 | Résolu, validé par le service | `BJSEC{fr0stl1n3_pr00f_v4ult}` |
| [Northstar Console](./Northstar-Console/) | Reverse Engineering | 500 | Résolu, flag produit par le binaire et vérifié | `BJSEC{546316c7}` |
| [The Last Delivery](./The-Last-Delivery/) | Reverse Engineering | 500 | Replay validé en ligne | `BJSEC{l4st_d3l1v3ry_n0rthst4r}` |
| [Santa's Silent Foundry](./Santas-Silent-Foundry/) | Cryptography | 100 | Résolu, confirmé en ligne | `BJSEC{SleighTalk_47_l3457_4_g00d_step_70_r3c0v3R_ouR_f4c7orY_675489}` |
| [Gleta Elf tɔn](./Gleta-Elf-ton/) | Miscellaneous | 100 | Résolu localement | `BJSEC{Lutin_$r0pshipping_Sh0p_Secrets_2026}` |
| [Merry Cubing](./Merry-Cubing/) | Miscellaneous | 100 | Résolu, confirmé en ligne | `BJSEC{y9MeKFwj-w3_w1sh_y0u_4_m3rry_cub1ng!@#QQ}` |
| [Tres Dis Este Sanctum](./Tres-Dis-Este-Sanctum/) | Cryptography | 100 | Flag déchiffré localement | `BJSEC{#@-S1lEN7_Ni6Ht_3DES_MISTLETOE-+/Xmas}` |
| [T. Xunt](./T-Xunt/) | Forensics | 500 | Non résolu | Candidat non validé |
| [Hèviosso Cloud Console](./Heviosso-Cloud-Console-Shadow-Audit/) | Web | 100 | Non résolu | Aucun |
| [L'invité de BJ SEC](./Invite-BJ-SEC/) | OSINT | 100 | Non résolu | Aucun |
| [L'Atelier des Cadeaux](./LAtelier-des-Cadeaux/) | Web | 100 | Non résolu | Aucun |
| [Operation Silent Night](./Operation-Silent-Night-Krampus-Kernel/) | Forensics | 500 | Non résolu | Aucun |
| [Santa's Workshop Portal](./Santas-Workshop-Portal/) | Web | 244 | Non résolu | Aucun |

## Comment lire un writeup

Chaque dossier contient :

- `resolution.md` : la procédure de résolution, expliquée pas à pas, avec les
  commandes pour Windows et pour Linux ;
- le solveur (`solve.py`, `solve.sh`, `solve.ps1`) qui automatise la résolution ;
- les fichiers fournis par le challenge ou utiles à la vérification.

Les commandes sont données pour Windows (PowerShell) et pour Linux (Bash) à
chaque fois que c'est utile. Le dossier du challenge est le point de départ.

## Solveurs principaux

| Challenge | Solveur | Dépendances |
|---|---|---|
| Asterion IR | `Asterion-IR/solve.py` | Python 3 standard |
| Frostline Ledger | `Frostline-Ledger/solve.py` | Python 3 standard |
| Gleta Elf tɔn | `Gleta-Elf-ton/solve.py` | `numpy`, `Pillow`, `requests`, `scipy` |
| Merry Cubing | `Merry-Cubing/solve.py` | Python 3 standard |
| Northstar Console | `Northstar-Console/solve.py` | Python 3 standard |
| Santa's Silent Foundry | `Santas-Silent-Foundry/solve.py` | Python 3 standard |
| The Last Delivery | `The-Last-Delivery/solve.py` | Python 3 standard |
| Tres Dis Este Sanctum | `Tres-Dis-Este-Sanctum/solve.ps1` et `solve.sh` | PowerShell ou OpenSSL |
| T. Xunt | `T-Xunt/solve.py` | Python 3 standard |

## PDF imprimable

Le document `BJSEC_ChristmasCTF_Writeups.pdf` reprend l'ensemble des writeups
dans une mise en page imprimable. Il conserve le design du rapport d'origine
(couverture sombre, en-tête doré, titres de chapitre) et retire les tirets
cadratins.

## Outils selon le système

Les procédures indiquent séparément les commandes Windows et Linux. Sous
Windows, utilisez PowerShell ou WSL selon le binaire à lancer. Sous Linux,
utilisez Bash. Les scripts n'exécutent pas les binaires suspects, sauf quand la
procédure le précise explicitement.

## Règles de rédaction

- Les writeups sont écrits à la voix active, à la première personne, dans
  l'ordre des actions.
- Chaque terme technique est expliqué à sa première apparition.
- Les commandes indiquent le système et l'outil utilisés.
- Les résultats validés sont séparés des pistes non confirmées.
- Aucun tiret cadratin n'est utilisé.
- Le fichier `.gitignore` exclut les binaires fournis, les gros artefacts et
  les sorties temporaires.
