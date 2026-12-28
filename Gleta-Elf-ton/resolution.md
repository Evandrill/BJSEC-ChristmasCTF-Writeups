# Gleta Elf tɔn

**Catégorie :** Miscellaneous  
**Points :** 100  
**Auteur du challenge :** afrinic  
**État :** résolu localement, flag obtenu

## Ce que demande le challenge

Le titre est en fon, une langue du Bénin : « Gleta » désigne le marché et
« tɔn » le complément « de », soit « Le marché de l'elfe ». Le site
`https://elf.bjsec.xyz/` est une marketplace de Noël fictive : quatre ateliers
et 480 visuels produits. Le but est de retrouver un flag caché dans ces
visuels.

![Étapes de résolution](gleta-flow.svg)

## Comment j'ai résolu le challenge

1. J'ai téléchargé le catalogue public `catalog.csv`, qui liste les 480 visuels
   des quatre ateliers.
2. J'ai lu les métadonnées EXIF des images. Certaines portent un marqueur
   `Lutin: <position>/43`, qui donne la position du caractère dans le flag.
   Des leurres portent un autre total (`/40`, `/42`) ou une position invalide
   (0 ou 49) : je les ai écartés.
3. J'ai retenu les 43 visuels utiles. Chacun cache une lettre semi-transparente
   dans un coin, appelée « signature interne » dans le blog du site.
4. Le script `solve.py` télécharge les images utiles, contrôle les marqueurs,
   isole le filigrane et l'affiche en ASCII pour permettre une relecture à
   l'œil. Neuf positions difficiles ont été vérifiées visuellement.
5. Les 43 glyphes lus forment une chaîne chiffrée. J'ai appliqué ROT47, un
   décalage de 47 positions sur les caractères imprimables, qui est le
   « chiffre du lutin » annoncé par le site.
6. La chaîne déchiffrée donne le flag.

## Lancer le solveur

Le script utilise Python 3 et les bibliothèques listées dans
`requirements.txt` (`numpy`, `Pillow`, `requests`, `scipy`).

### Windows

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -3 -m pip install -r .\requirements.txt
py -3 .\solve.py
```

### Linux

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 ./solve.py
```

Par défaut, le script télécharge les 43 images utiles et les 14 leurres connus.
L'option `--full-scan` examine tout le catalogue public.

## Résultat

**Flag :** `BJSEC{Lutin_$r0pshipping_Sh0p_Secrets_2026}`

## Ce qu'il faut retenir

Le challenge empile plusieurs couches : les métadonnées donnent l'ordre, le
filigrane donne la matière, et ROT47 donne le secret. Chaque couche est doublée
de leurres, comme les faux marqueurs EXIF ou les éléments du produit qui
imitent des lettres.
