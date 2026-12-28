# Santa's Silent Foundry

**Catégorie :** Cryptography  
**Points :** 100  
**Auteur du challenge :** 4k4sh1  
**État :** résolu et confirmé en ligne

## Ce que demande le challenge

Le challenge expose un portail HTTP sur `185.194.219.48:7005`, un export de
maintenance `maintenance-export.bin` et un service TCP brut sur le port 7004
qui parle un protocole maison appelé SleighTalk v1. Le but est de faire
valider une commande de configuration par le gateway et d'obtenir le flag.

![Étapes de résolution](foundry-flow.svg)

## Comment j'ai résolu le challenge

1. J'ai récupéré l'export de maintenance et le plan du convoyeur depuis le
   portail. Le plan indique le format du protocole et un délai obligatoire de
   500 ms après le `HELLO_ACK`.
2. J'ai analysé `maintenance-export.bin` : il contient 27 trames. Chaque trame
   commence par l'octet `S`, suivi d'un type, d'une longueur sur deux octets
   (gros-boutiste), du contenu et de deux octets de contrôle.
3. J'ai retrouvé le checksum : un CRC-16/CCITT-FALSE (polynôme 0x1021,
   initialisation 0xFFFF), calculé sur les octets type + longueur + contenu,
   sans le `S` d'en-tête. Les 27 trames de l'export sont conformes.
4. L'export contient cinq sessions. Chaque session fournit un couple
   (nonce de 6 octets, jeton de 16 octets). J'ai retrouvé la dérivation du
   jeton :

   ```
   jeton = SHA-256(nonce + "SLEIGH-APP" + "ROVE-v1-2024")[:16]
   ```

   Les deux sels viennent des artefacts : `SLEIGH-APP` est le décodage de la
   métadonnée hexadécimale du plan, et `ROVE-v1-2024` est l'inversion de la
   chaîne `4202-1v-EVOR` présente dans l'export.
5. J'ai rejoué le protocole sur le port 7004 : envoi de `HELLO` (type 0x01),
   lecture du `HELLO_ACK` (type 0x02) qui porte le nonce, attente de 500 ms,
   calcul du jeton, envoi de `CONFIG_APPROVE` (type 0x20) avec le SID et le
   jeton. La réponse (type 0x21) contient le flag.
6. Le solveur `solve.py` automatise ce parcours et vérifie aussi l'export
   local avec l'option `--check-export`.

### Windows

```powershell
py -3 .\solve.py
py -3 .\solve.py --check-export .\maintenance-export.bin
```

### Linux

```sh
python3 ./solve.py
python3 ./solve.py --check-export ./maintenance-export.bin
```

Le script utilise uniquement la bibliothèque standard de Python.

## Résultat

**Flag validé :** `BJSEC{SleighTalk_47_l3457_4_g00d_step_70_r3c0v3R_ouR_f4c7orY_675489}`

## Ce qu'il faut retenir

Les constantes cryptographiques se cachaient dans les artefacts du challenge :
une métadonnée hexadécimale du plan et une chaîne volontairement inversée dans
l'export. Le délai de 500 ms faisait partie du protocole et devait être
respecté.
