# Asterion IR

**Catégorie :** Miscellaneous  
**Points :** 308  
**Auteur du challenge :** th3z0r  
**État :** résolu et confirmé en ligne

## Ce que demande le challenge

Le challenge simule une enquête d'incident. Le service
`https://asterion.christmasctf.133713371.xyz/` expose trois routes :
`/api/incident`, `/api/plan` et `/api/run`. Le but est de produire la preuve
acceptée par le système et d'obtenir le flag.

![Étapes de résolution](asterion-flow.svg)

## Comprendre le fonctionnement

1. `GET /api/incident` renvoie l'incident `AST-2026-12-16-042` et les actions
   attendues.
2. `POST /api/plan` renvoie le plan `IR-042`, avec trois actions : collecte,
   mise en sécurité et export.
3. La console impose une limite sur les trames en clair, mais accepte aussi
   une trame encodée en Base64 via le champ `encoding`.
4. Le binaire `runnerd` fourni avec le challenge reçoit une trame `FLW1` :
   le magicien `FLW1`, une longueur sur deux octets, puis le contenu. Le
   premier octet du contenu donne la longueur de l'action.
5. `runnerd` copie l'action dans une structure dont le pointeur de fonction
   se trouve à l'offset 0x20. Au-delà de 0x28 octets, la copie écrase ce
   pointeur. En l'écrasant par l'adresse de `export_emit` (0x401255), la trame
   d'export aboutit alors que l'état du worker ne l'autorise pas normalement.

## Comment j'ai résolu le challenge

1. J'ai interrogé `/api/incident` et `/api/plan` pour récupérer le contexte et
   le plan.
2. J'ai envoyé la trame `collect` encodée en Base64. La réponse est
   `ACK|collect`.
3. J'ai envoyé la trame `export` qui déborde le pointeur de fonction :

   ```
   contenu = [6] "export" + 25 octets "P" + adresse 0x401255 + un octet
   ```

   La réponse est `EXPORT_OK|sealed`, et le champ `flag` contient le flag.
4. J'ai regroupé tout le parcours dans le solveur `solve.py`.

### Windows

```powershell
py -3 .\solve.py
```

### Linux

```sh
python3 ./solve.py
```

Le script `extract_flag.py` reste disponible pour relire une réponse JSON
enregistrée hors ligne.

## Résultat

**Flag :** `BJSEC{4st3r10n_1r_4ut0m4t10n}`

## Ce qu'il faut retenir

La limite affichée sur les trames en clair était un leurre : la console
acceptait aussi une représentation Base64. Le vrai chemin passait par un
débordement mémoire du worker `runnerd`, qui écrasait un pointeur de fonction
pour déclencher l'export.
