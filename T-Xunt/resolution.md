# T. Xunt

**Catégorie :** Forensics  
**Points :** 500  
**Auteur du challenge :** 4k4sh1  
**État :** non résolu, analyse statique complète mais flag non confirmé

## Ce que demande le challenge

Le challenge fournit un exécutable Windows `gift_scheduler.exe` et pose une
série de questions sur ses en-têtes PE : `e_magic`, les octets à `e_lfanew`,
le nombre de sections, la taille de l'Optional Header, le timestamp, le Magic,
l'entry point et sa VA, la section RWX et ses caractéristiques, les
répertoires IMPORT et RESOURCE, la présence de l'EXPORT, la DLL réseau sans
extension et le nom de la ressource ICON. Le flag a la forme
`BJSEC{a1_a2_a3-1_a3-2_a4...aN}`.

![Étapes de résolution](txunt-flow.svg)

## Comment j'ai analysé le binaire

1. J'ai copié `gift_scheduler.exe` et calculé son empreinte SHA-256.
2. J'ai lu les en-têtes DOS et PE hors ligne, sans lancer le binaire.
3. J'ai relevé les valeurs demandées :

   | Question | Valeur |
   |---|---|
   | `e_magic` (premiers octets du fichier) | `4D 5A` |
   | Octets à `e_lfanew` (0x3C) | `50 45 00 00` |
   | Nombre de sections | `4` |
   | Taille de l'Optional Header | `0xE0` |
   | Timestamp | `0x692CDA80` |
   | Magic | `0x010B` (PE32) |
   | Entry point | `0x1000` |
   | VA de l'entry point | `0x401000` |
   | Section RWX | `.mal`, RVA `0x4000`, `VirtualSize` `0x200`, `SizeOfRawData` `0x200`, `PointerToRawData` `0x1000`, caractéristiques `0xE0000020` |
   | EXPORT | absent (RVA et taille nuls, donc `0`) |
   | IMPORT | RVA `0x2000`, taille `0x50` |
   | RESOURCE | RVA `0x3000`, taille `0x400` |
   | DLL réseau | `WININET.dll`, soit `wininet` |
   | Ressource ICON | `NORTHPOLE` |

4. J'ai construit un candidat à partir de ces valeurs. Trois candidats ont été
   rejetés par la plateforme, sans permettre d'isoler le champ fautif.

## Candidat non confirmé

`BJSEC{4D5A_50450000_4_E0_692CDA80_10B_1000_401000_.mal_E0000020_2000_50_3000_400_0_wininet_NORTHPOLE}`

Ce candidat n'a pas été validé. L'indice payant de 300 points n'a pas été
utilisé.

## Outils

- Windows : PE-bear, Detect It Easy ou PowerShell avec `System.IO`.
- Linux : `file`, `objdump -x` et un éditeur hexadécimal.

## Ce qu'il faut retenir

L'analyse statique du PE est complète, mais un détail de sérialisation du flag
(ordre des octets ou un champ mal interprété) reste à clarifier pour valider
la réponse.
