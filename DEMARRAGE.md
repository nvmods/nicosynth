# Démarrage NicoSynth — la procédure actuelle

Depuis PowerShell à la racine du dépôt. KiCad 10.0.8 et KiKit 1.8.1 sont les versions utilisées pour les essais précédents. Adapter le chemin KiCad si nécessaire.

```powershell
$env:Path = "C:\Program Files\KiCad\10.0\bin;" + $env:Path
python -c "import pcbnew; print(pcbnew.Version())"
python -m pip show kikit
$root = (Get-Location).Path
$work = Join-Path $root "travail"
New-Item -ItemType Directory -Force $work | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
```

## Jumeau numérique (essais sonores indépendants du matériel)

Le jumeau RC4.2 permet de jouer au clavier USB-MIDI avant fabrication : Python 3, Chrome ou Edge, aucun MIDI-to-CV requis pour le logiciel.

```powershell
.\jumeau_numerique\LANCER_JUMEAU_WINDOWS.bat
```

Sous Linux/macOS : `sh jumeau_numerique/lancer_jumeau_linux.sh`. Ouvrir l'adresse locale affichée et cliquer **CONNECTER MIDI**. Sélectionner **Clavier · électro vintage — basse mono** pour le DSP RC4 ou **Clavier · électro vintage — chorus stéréo (exp.)** pour la variante logicielle à graves centrés. Le chargement de ces deux patches active la source Clavier et arrête le séquenceur. Voir [le guide du jumeau](jumeau_numerique/README.md) pour les limites et les tests. Le jumeau n'est pas une validation des modules Eurorack R02.

## 1. P00 : le panneau à utiliser en premier

```powershell
$panel = Join-Path $root "eurorack\R02\panel_R03"
python "$panel\generer_panel.py" --plan-only
python "$panel\generer_panel.py" --out "$work\P00_$stamp"
```

Ouvrir **`travail/P00_<date>/NicoSynth_R03_P00_STOCK_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb`**. Lire `rapport.json`, `generation.log`, `DRC_PANEL.txt` et les rapports des sources. Le code retour 2 signifie candidat non conforme / contrôle à examiner, même si le panneau existe. Ne pas commander avant recette.

P01 et P02 sont facultatifs (réassort) :
```powershell
python "$panel\generer_panel.py" --preset essentiels --out "$work\P01_$stamp"
python "$panel\generer_panel.py" --preset specialises --out "$work\P02_$stamp"
```

L'option `--preset historique` reproduit le panneau de 17 PCB : ne pas l'utiliser pour la première commande optimisée. `--facades` est indépendant.

## 2. Schémas et conversion

Pour le panneau P00 stock de 13 PCB, utiliser les [schémas indépendants récupérés V5](eurorack/R02/P00_schemas_recuperes/README.md), accompagnés de leurs netlists XML et du rapport de recette. Ne pas relancer la migration forcée ni la génération hiérarchique pour P00 : ces copies sont les candidats de référence pour la revue et la conversion DipTrace, sans modification des sources amont.

La recette V5 rapporte 317 réseaux multiples identiques au panneau P00, 4 parités complètes, 8 revues d'inventaire et 1 revue mécanique. Ce résultat n'est pas une qualification de fabrication. Le symbole double du Ringfolder est reconstruit. Les contrôles ERC/DRC, cuivre, perçages et conversion restent nécessaires. Ne pas lancer F8 sur le panneau.

Le [guide DipTrace/EAGLE](eurorack/R02/CONVERSION_DIPTRACE.md) décrit les contrôles à effectuer. Le générateur `generer_schemas.py` est conservé à titre expérimental pour les autres configurations, sans obligation de réunir des cartes indépendantes dans un schéma global.

## 3. Alimentation

```powershell
$power = Join-Path $root "eurorack\R02\power_R03"
python -m unittest discover -s "$power" -p test_power_design.py
python "$power\power_design.py" --out "$work\POWER_$stamp"
```

Le PSU hybride est encore un placement non routé ; le busboard est candidat. Le panneau P03 est volontairement bloqué. Voir [power_R03/README.md](eurorack/R02/power_R03/README.md). Pour une revue uniquement des schémas, utiliser `--design-only` et un dossier neuf.

## 4. Audit indépendant des cartes audio

```powershell
python "$panel\audit_sources.py" --build "$work\P00_$stamp" --out "$work\AUDIT_P00_$stamp"
```

Ce diagnostic ne régénère pas le panneau. Transmettre `Diagnostic_sources.zip` en cas de problème. Les sorties de chaque exécution doivent rester dans un dossier neuf.

## Fichiers locaux existants

Avant mise à jour : `git status --short`. Conserver ailleurs les modifications non commitées et les builds/conversions utiles. `git pull --ff-only` après fusion de la PR de nettoyage. Ne pas utiliser `git clean -fdx` ni `git reset --hard`. Le nettoyage de la branche n'efface pas automatiquement les fichiers non suivis.

Pour ouvrir une copie de travail séparée sans modifier le dossier actuel, depuis le dépôt à jour :
```powershell
git worktree add --detach G:\github_root\nicosynth_propre origin/main
```
Pour retrouver l'ancien projet matériel complet et la version historique du jumeau (dossier séparé) :
```powershell
git fetch origin
git worktree add --detach G:\github_root\nicosynth_archive origin/archive/pre-nettoyage-2026-12-13
```

Ces deux dossiers doivent être inexistants ou vides. Ils peuvent être volumineux si l'archive contient les imports historiques.
