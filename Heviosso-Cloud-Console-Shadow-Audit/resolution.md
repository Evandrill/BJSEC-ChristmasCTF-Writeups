# Hèviosso Cloud Console : Shadow Audit

**Catégorie :** Web  
**Points :** 100  
**Auteur du challenge :** 4k4sh1  
**État :** non résolu, analyse arrêtée faute de route exploitable

## Ce que demande le challenge

La console de pré-production expose un mode diagnostic oublié. Le service
d'administration de l'instance n'est accessible que depuis le réseau interne du
challenge. Le but est d'obtenir le flag `BJSEC{...}` depuis la console.

## Ce que j'ai observé

1. La racine `http://185.194.219.48:7006/` répond `{"error":"not found"}` en
   HTTP 404.
2. La route `/api/v1/status` répond en HTTP 200 :
   `{"ok":true,"service":"console","build":"2024.12.25-rc3"}`.
3. Les chemins sous `/admin/` répondent `{"error":"proxy denied"}` en HTTP 403.
   Un proxy filtre donc l'accès externe aux ressources d'administration.
4. Le build `2024.12.25-rc3`, une version candidate de Noël, suggère un mode
   diagnostic à activer. Les tentatives d'accès direct au service interne ont
   été écartées, conformément à l'énoncé qui le déclare inaccessible depuis
   l'extérieur.

## Piste restante

Le mode diagnostic pourrait s'activer par un en-tête, un paramètre ou un jeton
particulier, puis permettre d'atteindre le service d'administration interne
via le proxy. Cette piste n'a pas été finalisée.

## Outils

- Windows : navigateur ou `curl.exe`.
- Linux : navigateur ou `curl`.

## Résultat

Aucun flag n'a été obtenu et aucun solveur n'est fourni.
