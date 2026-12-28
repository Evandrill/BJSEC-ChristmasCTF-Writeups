# Operation Silent Night : Krampus Kernel

**Catégorie :** Forensics  
**Points :** 500  
**Auteur du challenge :** th3z0r  
**État :** non résolu, analyse non commencée

## Ce que demande le challenge

L'épreuve demande de relier une capture réseau à une image mémoire, de
retrouver une clé éphémère, puis de restaurer un fichier SVG contenant le flag.

## Éléments fournis

- `artifacts.zip`, qui contient une image mémoire `sleigh_mem.raw` de plusieurs
  centaines de mégaoctets et une capture réseau `northpole_uplink.pcapng`.
- Le conseil de la fiche est d'analyser l'image mémoire par offsets plutôt que
  de la charger entièrement en mémoire.

## État de l'analyse

Je n'ai pas terminé l'analyse. Le dossier ne contient ni fichier restauré ni
flag confirmé.

## Outils recommandés

- Windows : 7-Zip, Wireshark et Python 3. Prévoir plusieurs gigaoctets d'espace
  libre.
- Linux : `unzip`, Wireshark ou `tshark`, Python 3 et plusieurs gigaoctets
  d'espace.

## Résultat

Aucun flag n'a été obtenu.
