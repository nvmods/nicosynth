# Audit V4.3 matrice

Audit automatisé exécuté le 2 août 2026.

## Résultat

- 32 sources et 49 destinations cohérentes entre `machine.py`, CSV et firmware ;
- 4 octets 74HC595 et 7 octets 74HCS165 ;
- 16 commandes analogiques par tranche ;
- GPIO sans doublon, flash/PSRAM/USB/console et strapping préservés ;
- `/OE` inhibé au démarrage ;
- ordre des bits corrigé : D0 correspond au bit logique 0, sans inversion logicielle ;
- 49 bindings de destinations présents ;
- conflit multi-source et anti-rebond trois trames présents ;
- valeurs électriques finales présentes dans le générateur ;
- continuité de masse de la façade matricielle vérifiée entre les jacks, protections et connecteur ;
- sept tests du modèle matriciel réussis ;
- cinq tests DRUM/RHYTHM réussis : rapports x1/x2//2, swing, priorité externe et enveloppes de hats ;
- test DSP du jumeau réussi, avec groove audible et silence confirmé quand un trigger externe nul remplace RHYTHM ;
- BOM V4.3 et banc de validation présents.

**58 contrôles réussis, aucun échec ; 1 contrôle KiCad ignoré faute de `kiutils`.**

## Point non exécuté dans l'environnement de génération

La dépendance `kiutils` n'était pas disponible dans le bac de génération. Le code de génération KiCad a été vérifié syntaxiquement, mais les nouveaux `.kicad_sch` n'ont pas été produits ici. Les six anciens schémas V4.2 ont été déplacés dans `kicad_legacy_v4_2_resistif` pour qu'ils ne puissent pas être confondus avec la V4.3.

Pour générer les schémas :

```bash
python -m pip install -r generateurs/requirements.txt
cd generateurs
./generer_v4_3.sh
```
