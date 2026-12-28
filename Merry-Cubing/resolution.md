# Merry Cubing

**Catégorie :** Miscellaneous  
**Points :** 100  
**Auteur du challenge :** afrinic  
**État :** résolu et confirmé en ligne

## Ce que demande le challenge

Le site `https://cubing.bjsec.xyz/` présente « LE LABYRINTHE », un cube de type
Rubik 5x5. Il faut reconstituer les six faces du cube, lire le message
qui apparaît sur le plan déplié, en déduire une clé, puis saisir cette clé pour
obtenir le flag.

![Étapes de résolution](merry-flow.svg)

## Comment j'ai résolu le challenge

1. J'ai ouvert le site dans un navigateur et regardé le code source de la page.
   La page charge un module `./js/main.js`, qui importe notamment `maze.js` et
   `net.js`.
2. J'ai téléchargé le fichier public `js/maze.js` avec `curl`. Le message qui
   doit apparaître une fois le cube résolu n'est pas calculé : il est écrit en
   clair dans ce fichier, dans la constante `NET_MESSAGE` :

   ```
   ACCESS KEY: ORACLE 472951
   ```

3. Dans `main.js`, la fonction `submitKey` montre que la clé saisie est
   nettoyée par `normalizeKey`, puis envoyée en JSON à `POST /api/unlock`.
   La normalisation remplace les espaces par des soulignés, donc la clé
   `ORACLE 472951` devient `ORACLE_472951`.
4. Le serveur ne vérifie que cette clé. La condition « cube résolu » n'existe
   que côté navigateur et n'est donc pas contrôlée par le serveur. Il suffit
   d'envoyer la clé directement à l'API.
5. J'ai lancé le solveur `solve.py`, qui télécharge `maze.js`, extrait la clé,
   l'envoie à `/api/unlock` et affiche le flag.

### Windows

```powershell
py -3 .\solve.py
```

### Linux

```sh
python3 ./solve.py
```

Le script utilise uniquement la bibliothèque standard de Python.

## Résultat

**Flag :** `BJSEC{y9MeKFwj-w3_w1sh_y0u_4_m3rry_cub1ng!@#QQ}`

## Ce qu'il faut retenir

Un secret placé dans le code JavaScript envoyé au navigateur n'est jamais
vraiment secret. Ici, la clé et le message final étaient lisibles dans le
fichier public, et la validation du cube était faite uniquement côté client.
