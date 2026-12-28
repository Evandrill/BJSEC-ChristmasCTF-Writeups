# Northstar Console

**Catégorie :** Reverse Engineering  
**Points :** 500  
**Auteur du challenge :** th3z0r  
**Fichier :** `northstar_console.exe` (949 760 octets)  
**SHA-256 :** `fb299d075d290cf87cd3c7b87e13bc2bcb5de3e2b42d12208c60fb963d5c7526`  
**MD5 :** `10f6e9c9f93dc35f9cbd8a08d89e1287`  
**État :** résolu, flag produit par le binaire et vérifié

## Ce que demande le challenge

La console de maintenance Northstar demande un ticket valide. Le programme est
un exécutable console Windows : il affiche une bannière, attend un ticket sur
l'entrée standard, puis répond `ticket rejected` ou `ticket accepted` suivi du
flag. Tout se passe en local : le flag est calculé et imprimé par le programme
lui-même. Il faut comprendre ce qui rend un ticket valide.

![Étapes de résolution](northstar-flow.svg)

## Outils utilisés

| Outil | Rôle dans la résolution |
|---|---|
| Python 3 | tout l'outillage d'analyse |
| pefile | lecture du PE : en-têtes, sections, répertoires de données, imports |
| capstone (x86-64) | désassemblage linéaire annoté des fonctions ciblées |
| répertoire `.pdata` | table des fonctions du binaire strippé (bornes BeginAddress/EndAddress) |
| `strings` et regex Python | extraction et tri des chaînes de caractères |
| `solve.py` (livré) | décode la table, vérifie le hash et recalcule le flag |
| le binaire sur ma machine | reproduction finale avec `echo N0RTHSTAR25!` |

Je n'ai pas utilisé IDA ni Ghidra : toute l'analyse est statique, avec pefile
et capstone. Le code utile du challenge est minuscule (environ 0x290 octets)
au milieu d'environ 750 Ko de bibliothèque standard liée statiquement.

## Étape 0 : triage du binaire

1. J'ai lu les en-têtes avec pefile.
2. Le fichier est un PE32+ (x86-64), `Machine = 0x8664`, sous-système console.
3. L'ImageBase vaut `0x140000000` et le point d'entrée RVA vaut `0x1440`.
4. Le compilateur est MinGW-w64 GCC 16.2.0 : la chaîne `GCC: (GNU) 16.2.0` et
   le message `Mingw-w64 runtime failure` figurent dans le fichier.
5. La bibliothèque C++ (libstdc++) est liée statiquement : le fichier fait
   949 Ko pour un programme d'une vingtaine de lignes.
6. Le binaire est strippé (aucun symbole), `TimeDateStamp = 0` (build
   reproductible), pas d'UPX, pas de section à haute entropie suspecte, pas de
   debug directory.
7. Les sections principales sont `.text` (VA `0x140001000`, 0xB85E0 octets,
   entropie 6.17), `.rdata` (VA `0x1400be000`) et `.pdata` (VA `0x1400ce000`).

Conclusion : binaire honnête, sans packer ni anti-débogage. Tout le challenge
est du code applicatif dans `.text`, à retrouver sans symboles.

## Étape 1 : repérage des chaînes

1. J'ai extrait les chaînes ASCII de longueur 5 ou plus, puis filtré sur des
   mots-clés comme `ticket`, `BJSEC` ou `northstar`.
2. Au milieu de près de 2 000 chaînes de la libstdc++, une île isolée
   apparaît dans `.rdata`, aux offsets fichier `0xbbc00` à `0xbbc84`.

   | VA | Contenu |
   |---|---|
   | `0x1400be000` | `Northstar Maintenance Console 4.2\nTicket: ` |
   | `0x1400be02b` | `ticket rejected\n` |
   | `0x1400be03c` | `ticket accepted\nBJSEC{` |
   | `0x1400be053` | `}\n` |
   | `0x1400be060` | blob de 36 octets : `e3a7e9 e3a697 e3a5f5 e3a4f3 e3a3ef e3a2f4 e3a1f3 e3a0e6 e3aff5 e3ae95 e3ad92 e3ac86` |

3. Trois constats se dégagent. D'abord, `ticket accepted\nBJSEC{` et `}\n` sont
   deux fragments séparés : le programme imprime le préfixe, puis une valeur
   calculée, puis l'accolade fermante. Le flag n'est donc stocké nulle part.
   Ensuite, le blob n'est pas une chaîne : ce sont 12 groupes de 3 octets qui
   commencent tous par `0xE3`, ce qui ressemble à une table encodée. Enfin,
   aucune URL et aucun fichier lu : le challenge est entièrement local.

## Étape 2 : localiser le code sans symboles

Le point d'entrée `0x140001440` est dans la bibliothèque d'exécution C. Plutôt
que de lire 750 Ko d'assembleur, je pars des chaînes et je remonte les
références.

1. Je convertis chaque offset fichier en adresse virtuelle à partir des
   sections.
2. Je désassemble `.text` en entier avec capstone et je repère chaque
   instruction `lea reg, [rip+disp]` ou chaque accès RIP-relatif qui vise une
   chaîne ou un octet du blob.
3. Pour rattacher chaque instruction à sa fonction, j'utilise `.pdata` : sur
   x86-64, ce répertoire contient les entrées `RUNTIME_FUNCTION` (BeginAddress,
   EndAddress, UnwindInfo). Pour ce binaire, cela représente environ 3 800
   fonctions avec leurs bornes exactes, ce qui remplace la table des symboles
   retirée par le stripping.

Résultat : une seule fonction référence à la fois la bannière, les messages et
le blob. C'est `main`, de `0x1400b8320` à `0x1400b8530`. Toute la logique du
challenge tient dans cette fonction d'environ 0x210 octets, plus une fonction
de hash appelée depuis elle.

## Étape 3 : analyse de main

Le désassemblage de `main` montre le déroulement suivant.

1. Le programme affiche la bannière et lit un seul mot sur l'entrée standard.
   Si le ticket est vide, il saute directement au rejet.
2. Il prépare la boucle de validation : `rdx` pointe sur le début du blob,
   `r9` sur les données du ticket, `rax` vaut 0 (l'index) et `ecx` reçoit
   `0x4E`, le caractère `N`. La fin des 12 triplets est dans `r10`.
3. La boucle vérifie trois choses :

   - `ticket[0] == 'N'` : le premier caractère est comparé au `0x4E` chargé
     avant la boucle ;
   - chaque triplet `(0xE3, a, b)` impose `ticket[a ^ 0xA7] == b ^ 0xA7` ;
   - `len(ticket) == 12` (`cmp r8, 0xC`).

4. Si les trois contrôles passent, le programme appelle `hash32(ticket)` à
   l'adresse `0x1400014c0` et compare le résultat à `0x41D79528`.
5. Tout rejet converge vers l'affichage de `ticket rejected`.

Un détail de lecture : capstone affiche `xor eax, 0xffffffa7`, mais le
`movzx eax, al` qui suit montre que seule la valeur 8 bits compte. C'est bien
un XOR avec `0xA7`, octet par octet.

## Étape 4 : décoder le blob

Le décodage est direct une fois la boucle lue. Pour chaque triplet
`(0xE3, a, b)`, on pose `ticket[a ^ 0xA7] = b ^ 0xA7`. Sur le blob de
36 octets :

```
e3 a7 e9 -> position 0x00, caractère 0x4E 'N'
e3 a6 97 -> position 0x01, caractère 0x30 '0'   (un zéro, pas la lettre O)
e3 a5 f5 -> position 0x02, caractère 0x52 'R'
e3 a4 f3 -> position 0x03, caractère 0x54 'T'
e3 a3 ef -> position 0x04, caractère 0x48 'H'
e3 a2 f4 -> position 0x05, caractère 0x53 'S'
e3 a1 f3 -> position 0x06, caractère 0x54 'T'
e3 a0 e6 -> position 0x07, caractère 0x41 'A'
e3 af f5 -> position 0x08, caractère 0x52 'R'
e3 ae 95 -> position 0x09, caractère 0x32 '2'
e3 ad 92 -> position 0x0A, caractère 0x35 '5'
e3 ac 86 -> position 0x0B, caractère 0x21 '!'
```

Les 12 positions sont toutes contraintes, sans doublon. Le ticket est donc
`N0RTHSTAR25!` : Northstar 25, avec un zéro à la place du O. Le contrôle
`ticket[0] == 'N'` du code recoupe le premier triplet : le même caractère est
testé deux fois, une fois en clair dans le code, une fois par la table.

## Étape 5 : le hash 32 bits

La fonction de hash, à `0x1400014c0`, fait 0x77 octets. Elle prend les données
dans `rcx` et la longueur dans `rdx`. En Python :

```python
def hash32(data):
    h = 0x9E3779B9
    for b in data:
        t = ((h << 6) + (h >> 2) + 0x7F4A7C15) & 0xFFFFFFFF
        x = (b + t) & 0xFFFFFFFF
        x ^= h
        x = rol32(x, 7)
        x ^= 0x1225C0DE
        h = x
    return h

hash32(b"N0RTHSTAR25!")   # -> 0x41D79528, la constante attendue
```

Les trois contrôles (caractères imposés, longueur, hash) se recoupent : le
ticket valide est unique. La constante de mélange `0x1225C0DE` (« CODE » en
leet) est exactement la même que dans Frostline Ledger, l'autre épreuve de
reverse du même auteur. La graine `0x9E3779B9` et le nombre premier
`0x7F4A7C15` rappellent xxHash, dans une version simplifiée à un octet par
tour.

## Étape 6 : le calcul du flag

En cas de succès, le programme enchaîne.

1. Il imprime `ticket accepted\nBJSEC{` (22 octets, `r8d = 0x16`).
2. Il recalcule le hash du ticket, qui vaut toujours `0x41D79528`.
3. Il force la sortie en hexadécimal en manipulant directement les drapeaux de
   `cout` (`and eax, 0xffffffb5` puis `or eax, 8`), ce qui correspond à
   `std::hex` en minuscules, sans préfixe ni remplissage.
4. Il applique quatre tours de mélange sur le hash :

   ```python
   v = 0x41D79528 ^ 0xBADC0FFE
   for _ in range(4):
       v = ((v >> 13) ^ (v * 0x9E3779B1)) & 0xFFFFFFFF
   format(v, 'x')   # -> '546316c7'
   ```

5. Il imprime la valeur en hexadécimal minuscule, puis `}\n`.

Trace des quatre tours :

```
v0 = 0xFB0B9AD6   (hash XOR 0xBADC0FFE)
v1 = 0x6728EBAA
v2 = 0x383773CD
v3 = 0x7B1C3406
v4 = 0x546316C7   -> BJSEC{546316c7}
```

Le flag fait 8 caractères parce que c'est l'hexadécimal d'un entier 32 bits
sans remplissage. Ici la valeur commence par 5, donc il n'y a pas de piège de
zéro non affiché.

## Étape 7 : validation croisée

J'ai fait trois vérifications indépendantes.

1. Le solveur `solve.py` décode le blob, reconstruit le ticket, recalcule le
   hash (`0x41D79528`) puis le mélange, et affiche `BJSEC{546316c7}`.
2. J'ai réimplémenté le hash et le mélange dans un script séparé, écrit à
   partir du désassemblage, avec le même résultat.
3. J'ai exécuté le binaire sur ma machine :

   ```
   C:\> echo N0RTHSTAR25! | northstar_console.exe
   Northstar Maintenance Console 4.2
   Ticket: ticket accepted
   BJSEC{546316c7}
   ```

## Résumé en cinq points

1. Les chaînes `ticket accepted\nBJSEC{` et `}\n` dans `.rdata` montrent que le
   flag est calculé localement ; il faut trouver le ticket.
2. Les références de chaînes, complétées par les bornes de fonctions lues dans
   `.pdata`, isolent `main` (`0x1400b8320`) et le hash (`0x1400014c0`).
3. `main` impose `ticket[0] == 'N'`, 11 triplets `ticket[b[1] ^ 0xA7] == b[2] ^ 0xA7`
   avec le tag `0xE3`, une longueur de 12, puis `hash32(ticket) == 0x41D79528`.
4. Le blob décodé donne `N0RTHSTAR25!` et son hash vaut la constante attendue.
5. Le flag est le résultat de quatre tours de `(v >> 13) ^ (v * 0x9E3779B1)`
   sur `hash ^ 0xBADC0FFE`, imprimé en hexadécimal minuscule :
   `BJSEC{546316c7}`.

## Lancer le solveur

Le script `solve.py` utilise uniquement la bibliothèque standard de Python.

### Windows

```powershell
py -3 .\solve.py
```

### Linux

```sh
python3 ./solve.py ./northstar_console.exe
```

Le script lit le binaire placé dans le même dossier par défaut.

## Résultat

**Ticket :** `N0RTHSTAR25!`  
**Flag :** `BJSEC{546316c7}`

## Pièges et enseignements

- Le zéro du leet : `N0RTHSTAR25!` contient un `0` en position 1, pas la
  lettre `O`. Un ticket tapé à la main avec un O échoue silencieusement.
- Un binaire strippé n'est pas illisible : les références de chaînes et les
  bornes de fonctions lues dans `.pdata` suffisent à isoler le code utile.
- Le pré-contrôle `'N'` fait croire à un triplet manquant (11 plus 1) : le
  12e caractère est testé en dur avant la boucle.
- `xor eax, 0xffffffa7` est signé-étendu par le désassembleur ; le `movzx al`
  qui suit révèle le XOR 8 bits réel.
- La constante `0x1225C0DE` revient dans Frostline Ledger, ce qui aide à
  reconnaître les constructions d'un même auteur.
