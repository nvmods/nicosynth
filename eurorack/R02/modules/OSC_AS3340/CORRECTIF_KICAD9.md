# Correctif KiCad 9 — VCO AS3340

Source: https://github.com/mohoyt/as3340_vco (arbre 6a99a37a1d5c187e6c8ac0f35fed1b12cf958e5d), licence CERN-OHL-P-2.0, conservée dans ce dossier.

- J1: remplacement du nom d'empreinte personnalisé introuvable par Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical, présent dans KiCad 9.0.2. Les dix positions numérotées correspondent à celles du PCB amont. Vérifier détrompeur, broche 1, liseré rouge (-12 V), et polarité au multimètre avant mise sous tension.
- SW1 et SW2: empreinte locale NicoSynth_AS3340:SW_SPDT_4mm_Slotted, reconstruite d'après la géométrie des pads du PCB amont. Positions x = -4.1148, -0.0508, 3.9624 mm, y = 0 ; pastilles 1.5 x 3 mm ; trous oblongs métallisés 1 x 2.2 mm. Broche 2 = commun. Courtyard et sérigraphie redessinés ; pas de modèle 3D. Ne pas considérer le pas comme universel : mesurer les interrupteurs achetés et confirmer leur brochage et l'encombrement. Le montage original était sur la face arrière ; le placement manuel décidera du côté et de l'orientation.
- Aucun net, symbole ou numéro de broche du schéma modifié. Seulement trois affectations d'empreinte.
- Pas de contrôle DRC/ERC natif dans cet environnement. Vérifier que le fabricant sait réaliser les trous oblongs métallisés, puis tester le circuit sur alimentation limitée en courant.
- Dans KiCad 9, ouvrir 3340_vco.kicad_pro (et non un projet extérieur), ouvrir le schéma et lancer F8. Si un PCB existe, activer le remplacement des empreintes selon le schéma. Ne pas supprimer les autres empreintes ni refaire le routage.
