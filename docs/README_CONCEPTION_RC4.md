# PATCHCORE V4.5-RC4 — standardisation / candidats NON LIBÉRÉS

**Version active : RC4.** 13 modèles de PCB, 49 PCB physiques, aucun six couches. Tous les schémas et PCB actifs se trouvent dans `kicad/`. Ne pas fabriquer ni commander en série avant levée des blocages détaillés dans `docs/CONSOLIDATION_V4_5_RC4.md`.

## Lecture du dossier
- `docs/INVENTAIRE_PCB_RC4.csv` : tailles, quantités, couches, lots indicatifs.
- `docs/PEUPLEMENT_RC4.csv` : affectation des organes et jacks aux 16 modules.
- `docs/CABLAGE_RC4.csv` : brochage exact des liaisons modifiées, par instance, y compris distributions, patch, façade, faders, séquenceurs et CV.
- `docs/PATCH_MAPPING_RC4.csv` et `firmware/main/patch_layout_rc4.h` : mapping logiciel distribué.
- `docs/PLACEMENTS_FACADES_RC4.csv` : positions candidates, à adapter aux pièces mécaniques réelles.
- `bom/BOM_RC4_*` : nouvelles BOM détaillées et compléments, distincts des anciens fichiers.
- `rapports/rc4/` : résultats réellement obtenus, essais de routage et état du contrôle natif.
- `archive_rc3/` et autres fichiers RC1–RC3 : historique NON FABRICABLE dans RC4. Les anciennes matrices, anciens câblages et anciennes façades ne doivent pas être mélangés avec la RC4. Le jumeau numérique et les dessins graphiques de façades restent des références fonctionnelles, pas les perçages mécaniques de RC4.

## Contrôle local
Ouvrir les projets KiCad 9 dans `kicad/`, comparer les empreintes exactes, vérifier les rails et protections, les longueurs de bus, le positionnement, les fixations, remplir les zones, puis exécuter `CONTROLER_KICAD_RC4.bat`. Sans approbation par carte et ERC/DRC natifs sans violations, l'export est bloqué. Aucune approbation préremplie, aucun Gerber. Le contrôle Python n'est pas le DRC natif.

## Développement
`generateurs/standardiser_rc4.py` reconstruit les sept schémas modifiés depuis `archive_rc3/` et régénère les tables de patch du firmware. ATTENTION : opération destructive pour ces sept PCB candidats, ne pas lancer après une correction manuelle sans sauvegarde. `generateurs/router_nouvelles_cartes_rc4.sh` recrée les candidats et lance les contrôles de structure et de géométrie. Les scripts historiques `generer_v4_*`, `boards.py` en mode principal, `prepare_rc3.py`, `audit.py`, les anciens scripts de matrice et les anciens fichiers CSV de brochage compact ne sont PAS les générateurs de la version active. Les six cartes électroniques héritées ne sont pas reroutées par le script RC4.
