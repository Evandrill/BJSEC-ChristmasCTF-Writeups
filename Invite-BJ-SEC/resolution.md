# L'invité de BJ SEC

**Catégorie :** OSINT  
**Points :** 100  
**Auteur du challenge :** 4k4sh1  
**État :** non résolu, piste identifiée mais flag non trouvé

## Ce que demande le challenge

Un membre de la communauté BJ SEC a publié un article invité sur le blog. Il y
parle de cybersécurité, d'IA et de jeux. Le but est de remonter sa piste et de
retrouver un flag laissé dans l'une de ses traces.

## Ce que j'ai établi

1. Le blog public de `bjsec.xyz` expose deux articles via son API interne.
   L'un est signé « Chez BJ SEC ». L'autre, publié le 25 décembre 2026, est
   l'article invité : son slug mentionne le pseudo `grincheux77`.
2. L'article est signé « Grincheux_77 ». Le contenu parle de Discord, de
   cybersécurité et de jeux, ce qui correspond aux thèmes annoncés.
3. Les traces publiques du pseudo convergent vers un même profil : avis
   produits, forums, comptes de jeux. Le pseudo se retrouve sur plusieurs
   plateformes (avis Boulanger, avis Cdiscount, forum AutoPlus, Whatnot,
   Twitch, Xbox).
4. Le profil Whatnot associé au pseudo affiche un nom complet. Les autres
   traces restent cohérentes avec ce profil.
5. Je n'ai trouvé aucun flag `BJSEC{...}` dans les articles, les avis ou les
   profils accessibles publiquement. Les emplacements restants, comme le
   serveur Discord, demandent un compte.

## Outils

- Windows et Linux : navigateur, moteur de recherche et notes locales.

## Résultat

La piste de l'auteur est établie, mais aucun flag n'a été retrouvé dans les
sources publiques consultées. Aucun solveur n'est fourni.
