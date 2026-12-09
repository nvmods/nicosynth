# NicoSynth Eurorack R02 — schémas de travail

Base: 5e1bb708b15085a47fc6e00fcd76702b9246bb1f. R01 et les sources d'origine restent intacts. Les PCB originaux disponibles sont réintégrés dans R02 (voir PCB_ORIGINAUX.md). Aucun routage automatique ni Gerber généré.

## Première voix
- VCO analogique : [AS3340 de mohoyt](modules/OSC_AS3340/3340_vco.kicad_sch), CERN-OHL-P-2.0. Alternative au Polivoks, pas sa transcription. Projet original annoncé construit et accordable par son auteur. Vérifier choix des empreintes, rails, gamme 1 V/oct et amplitude avant raccordement au CM1A.
- ADSR : [AS3310](modules/analog_rafaelmartins/modules/as3310-adsr/pcb/back/as3310-adsr_back.kicad_sch) + [façade électrique](modules/analog_rafaelmartins/modules/as3310-adsr/pcb/front/as3310-adsr_front.kicad_sch). Deux cartes appariées, ne pas supprimer la liaison sans revoir le schéma.
- VCA : [AS3360](modules/analog_rafaelmartins/modules/as3360-vca/pcb/as3360-vca.kicad_sch).
- VCF : HAGIWO Diode Ladder Filter (KiCad moderne, dossier modules/importes/hagiwo_cats/Modules/HAGIWO/VCF Diode Ladder Filter).
- VCO numérique : HagiwoVCO.kicad_sch dans modules/importes/hagiwo_vco_smd/kicad, firmware associé dans code/ ; vérifier provenance et licence avant redistribution hors de ce dépôt, ainsi que l'adaptation CV et l'accordage.
- LFO : HAGIWO Sync LFO ; S&H, clock divider, multiples actifs, enveloppe suiveuse, EuroPi et autres références dans modules/importes.

Les circuits analogiques de Rafael Martins sont inchangés, issus de https://github.com/rafaelmartins/eurorack (arbre 0da3d7d3128ad855f97179a8e1185ff3641fa1fd), matériel CERN-OHL-S-2.0. Les sources correspondantes complètes restent accessibles à cette URL et dans l'arbre indiqué ; les PCB des modules sélectionnés sont également recopiés ici. Le VCO est issu de https://github.com/mohoyt/as3340_vco (arbre 6a99a37a1d5c187e6c8ac0f35fed1b12cf958e5d). Les fichiers LICENSE et README amont sont conservés. Les sources CATs conservent leurs licences propres (matériel CC BY-NC-SA 4.0 sauf indication contraire) et la provenance dans R01. Pas de changement de licence implicite.

## État
15 feuilles .kicad_sch natives copiées à l'identique ; 39 feuilles .sch historiques sélectionnées (non converties ici). Les tables locales CATs sont ajoutées selon les alias documentés par l'amont ; vérifier les éventuels alias supplémentaires. Les modèles 3D ne sont pas systématiquement copiés ; les cartes de façade disponibles ont été réintégrées avec les PCB originaux. Ne pas traiter les variantes comme des modules validés et ne pas fabriquer sur le seul statut natif.

Lancer CONVERTIR_ET_VERIFIER.bat sur un poste KiCad 9 ou 10. Sous KiCad 9, la commande sch upgrade n'est pas disponible : les anciens .sch sont signalés MIGRATION_GUI_REQUISE ; les ouvrir et enregistrer dans l'éditeur de schéma sur les copies de recette. ERC et exports sont tentés. Les anciens .sch restent intacts ; l'outil travaille sur une copie de modules/importes dans un nouveau dossier de recette et appelle la migration native si disponible, puis lance ERC et les exports de parité pour les conversions effectuées. Aucun auto-routage, aucun commit automatique. Examiner les erreurs de librairie et les résultats de parité avant de reprendre une conversion. Les schémas déjà natifs peuvent être ouverts directement dans KiCad ; le script les inclut aussi dans la recette.

## PDF Erica
Les PDF sont présents dans R01. Leur conversion exige une transcription des composants et de la connectivité suivie d'une comparaison point par point avec les originaux. Ils ne sont PAS transcrits par ce commit. inventaire.json liste les PDF candidats. Priorité : VCO3, Dual VCA, Envelope, Polivoks VCF, Output, Modulator ; les alternatives modernes permettent d'avancer sur le rack indépendamment. Aucun ERC natif n'a été exécuté dans l'environnement ChatGPT (KiCad indisponible). Aucun circuit n'est libéré pour fabrication.

## PCB originaux restaurés
Consulter [PCB_ORIGINAUX.md](PCB_ORIGINAUX.md) et [inventaire_pcb.json](inventaire_pcb.json) pour les sources et les limites. Les pistes, vias et zones amont sont conservés. Le schéma AS3340 conserve les corrections KiCad 9 : contrôler la parité avant toute utilisation du PCB amont. Aucun DRC/ERC natif effectué.
