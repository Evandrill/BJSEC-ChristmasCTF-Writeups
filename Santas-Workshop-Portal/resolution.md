# Santa's Workshop Portal

**Catégorie :** Web  
**Points :** 244  
**Auteur du challenge :** 4k4sh1  
**État :** non résolu, route introuvable

## Ce que demande le challenge

L'énoncé est court : « Web master, read the flag on /flag ». La cible est
`http://185.194.219.48:4003`.

## Ce que j'ai observé

1. La racine `/` répond en HTTP 404 avec le corps `{"error":"introuvable"}`.
2. La route `/flag` répond aussi en HTTP 404 avec le même corps.
3. Le service répond toujours en JSON, ce qui indique une application
   Node.js/Express derrière un proxy Caddy.
4. La route `/flag` ne semble pas enregistrée dans l'application : une requête
   `OPTIONS` n'a renvoyé aucun en-tête `Allow`.

## Pistes restantes

Le flag pourrait provenir d'une condition d'acheminement particulière, ou d'une
information absente de l'énoncé comme une pièce jointe ou un code source. Je
n'ai pas finalisé cette piste.

## Outils

- Windows : navigateur et PowerShell.
- Linux : navigateur et `curl`.

## Résultat

Aucun flag n'a été obtenu. Le dossier ne contient pas de solveur.
