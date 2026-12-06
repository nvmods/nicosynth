# Import complet PATCHCORE RC4.2 — PR brouillon

Cette branche prépare l'intégration du jumeau MIDI RC4.2 et de la conception RC4. Le dépôt principal n'est pas modifié.

Le code MIDI indépendant est fourni dans `jumeau_numerique/midi-core.js`. L'application complète, le firmware, les PCB KiCad, les BOM, le banc et les deux panneaux restent à transférer à partir du pack préparé `NICOSYNTH_RC4_2_IMPORT.zip`. Ne pas fusionner cette PR avant ce transfert.

Après extraction du pack, exécuter :

```sh
python IMPORTER_RC42.py
```

Le script vérifie SHA-256 de chaque fichier, clone cette branche, ajoute les fichiers sans supprimer les fichiers déjà présents, crée un commit et le pousse vers la PR. Git doit être installé et authentifié avec des droits d'écriture. La branche main reste intacte.

La conception matérielle RC4 est candidate et non libérée pour fabrication. Les tests hôte ne remplacent ni les essais physiques ni les ERC/DRC natifs.
