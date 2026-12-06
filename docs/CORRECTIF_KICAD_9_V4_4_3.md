# Correctif KiCad 9 — V4.4.3

## Symptôme

KiCad 9 refusait les schémas avec l’erreur `Invalid symbol unit name suffix`.
Le premier cas visible était `Conn_01x12_0_1_0_1`.

## Cause

Dans KiUtils 1.4.8, `Symbol.libId` construit lui-même le nom d’une sous-unité
en ajoutant `_<unitId>_<styleId>` à `entryName`. Le générateur fournissait déjà
`Conn_01x12_0_1` comme `entryName`, d’où un second suffixe.

## Correction

```python
body = Symbol(libraryNickname=None, entryName=name, unitId=0, styleId=1)
unit = Symbol(libraryNickname=None, entryName=name, unitId=1, styleId=1)
```

Les sept schémas ont été réémis et les 214 identifiants incorrects ont été
remplacés. Le validateur vérifie aussi :

- l’équilibrage complet des S-expressions ;
- la présence d’une seule section `lib_symbols` ;
- les sous-unités `Nom_0_1` et `Nom_1_1` ;
- la correspondance entre les `lib_id` placés et les symboles embarqués ;
- l’unicité des UUID des symboles ;
- la correspondance entre les symboles et `symbol_instances`.

## Fichiers contrôlés

- backplane ;
- carte analogique ;
- façade patch ;
- face maître ;
- séquenceur ;
- tranche ;
- USB Launchpad.
