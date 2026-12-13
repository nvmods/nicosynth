# Import DipTrace et export EAGLE — candidats uniquement

Le test utilisateur a produit un fichier EAGLE XML 7.5 à partir du panneau historique (17 PCB) via DipTrace. Il ne valide pas la parité complète du cuivre ni l'ouverture dans EAGLE 7.7. Refaire le test sur le P00 de 13 PCB distincts.

1. Générer P00 avec `generer_panel.py --out ...` (voir [démarrage](../../DEMARRAGE.md)).
2. Ouvrir le fichier `NicoSynth_R03_P00_STOCK_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb` dans **DipTrace PCB Layout**, par la fonction d'import KiCad. Enregistrer un nouveau `.dip`, sans modifier le PCB KiCad source.
3. Si nécessaire exporter le PCB DipTrace vers EAGLE XML `.brd`. Le format XML 7.5 a été obtenu sur l'essai historique. Conserver source, .dip et .brd ensemble dans `travail/` avec le rapport original.
4. Pour P00, importer les [13 schémas indépendants récupérés V5](P00_schemas_recuperes/README.md) dans DipTrace Schematic, vérifier les bibliothèques et enregistrer `.dch`. Ne pas forcer une nouvelle migration KiCad. L'export .sch EAGLE reste à valider. Ne pas synchroniser automatiquement le PCB panelisé depuis ces schémas.
5. Contrôler les licences/limites de broches DipTrace/EAGLE avant de travailler sur un panneau entier.

Audit des connexions du PCB exporté (exemple PowerShell, adapter le dossier exact) :

```powershell
python eurorack/R02/panel_R03/audit_eagle.py --kicad-board "travail/P00_DATE/NicoSynth_R03_P00_STOCK_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb" --eagle-board "travail/P00_DATE/P00.brd" --out "travail/P00_DATE/audit_eagle.json"
```

Comparer aussi la géométrie des pistes/pastilles/vias, les polygones et freins thermiques (export historique à surveiller), la couche Dimension et Milling, les trous NPTH/mousebites et les distances cuivre-contour. Comparer les Gerbers et fichiers de perçage des deux outils, sans changer arbitrairement la version XML. DRC/ERC et essais restent obligatoires. Les sources de référence restent KiCad ; tout changement dans DipTrace/EAGLE doit être conservé comme dérivé explicitement versionné, pas comme un remplacement silencieux. Aucun export de production n'est validé.
