# L'Atelier des Cadeaux

**Catégorie :** Web  
**Points :** 100  
**Auteur du challenge :** 4k4sh1  
**État :** non résolu, chaîne de fragments incomplète

## Ce que demande le challenge

Le challenge invite à visiter l'usine `https://factory.bjsec.xyz` et à
retrouver un flag. L'énoncé est un poème qui parle de l'usine et de cadeaux.

![Étapes suivies](atelier-flow.svg)

## Ce que j'ai observé

1. La page d'accueil et le catalogue ne montrent aucun flag apparent.
2. Le fichier `robots.txt` indique `Disallow: /foo`. C'est un indice laissé
   volontairement.
3. La page `/foo/` est un index qui pointe vers un fichier `split_N.txt` d'un
   caractère et vers un niveau suivant. Les niveaux s'imbriquent les uns dans
   les autres.
4. J'ai suivi 19 niveaux et relevé 18 fragments, de `split_11.txt` à
   `split_28.txt` :

   | Niveau | Fichier | Caractère |
   |---|---|---|
   | 1 | split_11.txt | I |
   | 2 | split_176.txt | v |
   | 3 | split_149.txt | N |
   | 4 | split_67.txt | Y |
   | 5 | split_105.txt | O |
   | 6 | split_83.txt | M |
   | 7 | split_147.txt | Q |
   | 8 | split_126.txt | D |
   | 9 | split_112.txt | i |
   | 10 | split_144.txt | 1 |
   | 11 | split_158.txt | T |
   | 12 | split_58.txt | W |
   | 13 | split_38.txt | T |
   | 14 | split_143.txt | E |
   | 15 | split_69.txt | O |
   | 16 | split_97.txt | O |
   | 17 | split_14.txt | j |
   | 18 | split_28.txt | l |

5. Dans l'ordre de parcours, ces fragments donnent
   `IvNYOMQDi1TWTEOOjl`, qui n'est pas lisible. Le niveau suivant propose
   `split_165.txt` et un nouveau sous-dossier, mais je n'ai pas terminé la
   chaîne.

## Outils

- Windows : navigateur, `curl.exe` ou PowerShell `Invoke-WebRequest`.
- Linux : navigateur ou `curl`.

## Résultat

Aucun flag n'a été obtenu. La piste des index imbriqués est identifiée, mais
la chaîne de fragments reste à compléter.
