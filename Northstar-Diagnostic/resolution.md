# Northstar Diagnostic

**Catégorie :** Binary exploitation  
**Points :** 244  
**Auteur du challenge :** th3z0r  
**État :** flag produit par le binaire local et vérifié

## Ce que demande le challenge

La console de diagnostic de Northstar archive des notes de maintenance. Le
binaire fourni `northstar_console.exe` demande un ticket, vérifie cette note,
puis affiche un résultat au format `BJSEC{...}`. Le but est d'obtenir l'accès au
canal d'audit.

![Étapes de résolution](northstar-flow.svg)

## Comment j'ai résolu le challenge

1. J'ai analysé le binaire hors ligne : en-têtes PE, chaînes, puis
   désassemblage de la fonction principale.
2. Le programme compare le ticket à une table de 12 triplets d'octets. Chaque
   triplet commence par le marqueur `0xE3` ; les deux octets suivants, XORés
   avec `0xA7`, donnent une position et un caractère. La reconstruction donne
   le ticket `N0RTHSTAR25!`.
3. Le programme vérifie aussi un hash 32 bits du ticket. La valeur attendue est
   `0x41D79528`, et le hash du ticket la retrouve exactement.
4. Le programme ne compare pas directement le ticket au hash : en cas de
   succès, il calcule une valeur dérivée. Il XOR le hash avec `0xBADC0FFE`,
   puis applique quatre tours de mélange (décalage et multiplication). La
   valeur obtenue est `0x546316c7`.
5. Le programme affiche `BJSEC{546316c7}`. Le flag n'est donc pas le ticket,
   mais le nombre dérivé du hash.
6. Le solveur `solve.py` relit le binaire, décode la table, vérifie le hash et
   recalcule le nombre affiché.

### Windows

```powershell
py -3 .\solve.py
```

Le script utilise uniquement la bibliothèque standard de Python. Il lit le
binaire placé dans le même dossier.

### Linux

```sh
python3 ./solve.py ./northstar_console.exe
```

## Résultat

**Ticket :** `N0RTHSTAR25!`  
**Flag :** `BJSEC{546316c7}`

## Ce qu'il faut retenir

Le flag n'était pas la note secrète elle-même, mais une valeur calculée à
partir de son hash. Une lecture trop rapide du succès du programme pouvait
laisser croire que le ticket était le flag.
