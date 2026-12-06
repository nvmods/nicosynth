# PATCHCORE V4.5-RC4 — banc de qualification minimal, BANC-01

**15 PCB à assembler, 13 designs RC4 inchangés. NON LIBÉRÉ POUR FABRICATION.**
Ce pack réduit la quantité de composants à monter et le nombre de tranches du prototype, sans créer un quatorzième modèle de circuit imprimé. Il conserve tous les modèles de PCB de production, y compris les extensions passives, pour qu'ils puissent être qualifiés avant série. Le firmware machine `firmware/` (16 tranches) reste inchangé. Le fork `firmware_banc/` fonctionne selon une nouvelle logique de chaînes courtes, **testée sur hôte seulement, pas encore compilée ESP-IDF ni validée sur matériel**. Le logiciel de banc est un candidat de mise au point, pas un binaire prêt à flasher.

## Ordre de lecture
1. `bom/PCB_A_COMMANDER.csv` : tailles, couches, quantités. 2 tranches, 2 façades, 1 exemplaire de chacun des 11 autres designs. 12 cartes / 10 designs si les trois extensions passives ne sont pas fabriquées et sont remplacées par fils de banc. Ce dernier choix ne teste pas leurs PCB. Si le fabricant impose 5 exemplaires de chaque design : 65 PCB nus à commander (50 pour le banc électrique), n'en assembler que 15 (12). Il ne s'agit pas d'un devis.
2. `docs/RECETTE_BANC.md` : étapes de qualification et limites. `docs/FICHE_RECETTE.csv` : résultats à renseigner, aucune validation physique précochée.
3. `docs/CABLAGE_BANC_BASE.csv`, `docs/CABLAGE_PERIPHERIQUES.csv`, `docs/CABLAGE_EXTENSIONS_PROFILS.csv` : brochages à contrôler au multimètre. TR0/P0 = A, TR1/P1 = B, quelle que soit la fonction logicielle attribuée.
4. `bom/BOM_BANC_PAR_CARTE.csv`, `bom/BOM_BANC_CONSOLIDEE.csv`, `bom/COMPLEMENTS_BANC.csv` : BOM indicative, à qualifier. Les positions des terminaux ne sont pas les organes mécaniques ; ne pas les commander en double. Les composants des extensions ne doivent pas être montés en parallèle avec des organes déjà présents.
5. `docs/PROFILS_BANC.csv` et `firmware_banc/README_BANC.md` : huit configurations successives pour les seize modules ; un seul jeu de deux tranches physiques.
6. `kicad/` : les 13 dossiers natifs (schéma, projet, PCB, exports de nets/composants et bibliothèque candidate PATCHCORE.pretty). `CONTROLER_KICAD_RC4.bat` / `generateurs/preflight_rc4.py` : contrôles natifs + approbation par carte avant export.

## Contrôles effectués pour ce pack
- Tous les PCB et schémas sont repris à l'identique de la RC4. Vérification SHA256 consignée dans `rapports/identite_pcb.txt`.
- Contrôle géométrique Python des 13 modèles relancé : `rapports/verification_pcb_banc.txt`.
- Tests C++ hôte des trames courtes pour les 8 profils et un profil inversé ; 10 ponts comparés aux netlists : `rapports/tests_banc.txt`.
- Tests hôte historiques (firmware machine, CV mathématique, looper, patch, Launchpad) : `rapports/tests_hote_relances.txt` et `rapports/tests_hardware_heritage.txt`. Ils ne constituent pas une compilation cible ni un essai du firmware de banc complet.
- `outils/choisir_profil.py` ne change que le fichier de sélection, ne flashe rien. USB désactivé par défaut. Ne pas utiliser l'option d'armement avant essai du limiteur matériel et retour OC.

## Conditions de commande
KiCad 9 CLI indisponible sur l'environnement de création ; aucune ERC/DRC native ni simulation analogique effectuée. Empreintes, zones de cuivre, puissance, USB et mécanique restent à qualifier. Les plans et routes génériques ne justifient pas un transport de 5 A : alimentation externe SELV, protections, faisceau de puissance et tests avec courant limité. Le SSI2164 se teste seul (générateur + MCU externe) : son insertion DAC/ADC dans le DSP n'existe pas encore. Le looper nécessite la compilation Pico SDK et validation I²S. Le banc ne qualifie pas les charges et parasites des 16 tranches ni l'ensemble des connexions entre quatre distributeurs. Option deuxième distributeur / deux tranches supplémentaires après recette ; adapter alors le firmware et retirer les ponts correspondants, ne jamais utiliser les trames 2 tranches sur une chaîne différente.

**Pas de Gerbers fournis, pas de commande recommandée avant revue de fabrication.** Ne pas régénérer les schémas depuis `generateurs/boards.py` : cet ancien fichier est conservé uniquement pour les tests historiques. Les fichiers RC4 et la BOM dédiée au banc font foi. Les fichiers `csv/` et les documents RC1/RC3 sont des références historiques ou de brochage : ne pas les substituer au câblage de banc.
