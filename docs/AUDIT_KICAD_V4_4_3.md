# Audit KiCad V4.4.3

## Correctif appliqué

Le générateur préfixait les sous-symboles avec un nom déjà suffixé :

```python
entryName="%s_0_1" % name
entryName="%s_1_1" % name
```

KiUtils ajoutant ensuite lui-même `_<unitId>_<styleId>`, les fichiers
contenaient des identifiants invalides comme `R_0_1_0_1`.

La définition correcte est désormais :

```python
entryName=name, unitId=0, styleId=1
entryName=name, unitId=1, styleId=1
```

## Résultat

- 7 schémas contrôlés ;
- 214 noms d'unités réparés ;
- 802 symboles placés contrôlés ;
- 214 sous-unités de bibliothèques contrôlées ;
- aucun suffixe unité/style dupliqué ;
- tous les `lib_id` placés existent dans `lib_symbols` ;
- tous les UUID de symboles placés sont valides et uniques ;
- toutes les entrées `symbol_instances` correspondent aux symboles placés ;
- structure S-expression équilibrée sur les sept fichiers.

| Schéma | Bibliothèques embarquées | Symboles placés | Sous-unités |
|---|---:|---:|---:|
| Backplane | 22 | 97 | 44 |
| Carte analogique | 17 | 57 | 34 |
| Façade patch | 13 | 512 | 26 |
| Face maître | 19 | 30 | 38 |
| Séquenceur | 10 | 12 | 20 |
| Tranche | 15 | 79 | 30 |
| USB Launchpad | 11 | 15 | 22 |

## Validation automatique

```bat
generateurs\GENERER_V4_4_3_WINDOWS.bat
```

ou uniquement :

```bat
python generateurs\validate_kicad.py --root .
```

Le validateur est désormais lancé automatiquement après `boards.py`.

## Limite de la validation

Le binaire KiCad 9 n'est pas installé dans l'environnement de génération. Les
fichiers ont donc été validés structurellement et par rapport aux conventions
du format, mais l'ouverture graphique finale doit encore être confirmée dans
KiCad 9 sur le poste Windows.
