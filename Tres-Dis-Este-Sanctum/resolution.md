# Tres Dis Este Sanctum

**Catégorie :** Cryptography  
**Points :** 100  
**Auteur du challenge :** 4k4sh1  
**État :** flag déchiffré localement et confirmé

## Ce que demande le challenge

Le challenge fournit un programme `sanctum` et un fichier chiffré `gifts.enc`.
L'énoncé mentionne un chiffrement « EDE (Exa-Decus-Equ) » et une « erreur
fatale ». Le but est de déchiffrer `gifts.enc` pour retrouver le flag.

![Schéma du déchiffrement](sanctum-flow.svg)

## Comment j'ai résolu le challenge

1. Je n'ai pas lancé `sanctum`. J'ai extrait les chaînes du binaire avec un
   outil adapté à mon système. J'y ai trouvé des références à 3DES et une clé
   intégrée : `NorthPole2024Key!`.
2. Le programme utilise les 16 premiers octets de cette chaîne, soit
   `NorthPole2024Key`, comme clé 3DES à deux clés.
3. Le fichier `gifts.enc` contient des blocs de 8 octets, sans vecteur
   d'initialisation : c'est le mode ECB.
4. J'ai déchiffré `gifts.enc` hors ligne avec le script adapté à mon système.
   Les scripts désactivent le retrait automatique du remplissage pour ne pas
   tronquer le flag.
5. Le texte déchiffré contient le flag `BJSEC{...}`, suivi d'octets de
   remplissage qui ne font pas partie de la réponse.

### Windows

```powershell
.\solve.ps1
```

Le script utilise la bibliothèque cryptographique .NET fournie avec
PowerShell. Il ne lance pas le binaire Linux.

### Linux

```sh
bash ./solve.sh
```

Le script utilise `openssl enc` et supprime son fichier temporaire à la fin.

## Vérification

Les fichiers `sanctum` et `tils` étaient identiques (même empreinte SHA-256).
Le texte déchiffré contient 44 octets de flag avant le remplissage.

## Résultat

**Flag :** `BJSEC{#@-S1lEN7_Ni6Ht_3DES_MISTLETOE-+/Xmas}`

## Ce qu'il faut retenir

L'analyse a été faite hors ligne, sans exécuter le binaire. La clé était
directement lisible dans les chaînes du programme, et le mode ECB ne cache pas
la structure des blocs.
