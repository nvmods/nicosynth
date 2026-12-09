# PCB originaux — R02

93 fichiers .kicad_pcb récupérés depuis les révisions amont sélectionnées (85 CATs/HAGIWO, 1 AS3340 mohoyt, 3 Rafael Martins ADSR/VCA, 2 VCO HAGIWO, 2 EuroPi). 54 cartes possèdent un schéma de même nom dans R02 ; les autres peuvent être des façades, des cartes complémentaires ou des variantes, et ne doivent pas être supposées associées à un schéma absent. Chaque empreinte Git a été vérifiée contre le blob amont. Aucun schéma existant modifié par cette réintégration.

## Utilisation dans KiCad 9
- Ouvrir le projet .kicad_pro correspondant quand disponible, puis son PCB. Un PCB seul peut être ouvert dans pcbnew.
- Routage, placement, vias, zones, perçages et contours d'origine conservés. Si tu veux refaire le routage, enregistrer une copie et supprimer seulement les pistes/vias souhaités, vérifier les zones et conserver l'implantation mécanique utile.
- Le VCO AS3340 d'origine contient les anciens noms d'empreintes pour J1/SW1/SW2 ; le schéma NicoSynth a des affectations corrigées. Contrôler F8, les remplacements d'empreintes, la correspondance des pads, le détrompage et la connectivité avant de fabriquer. Un remplacement peut nécessiter un ajustement du placement et du routage existants.
- Les autres PCB sont des références amont, pas des designs qualifiés par NicoSynth. Les versions de fichiers, bibliothèques personnalisées, modèles 3D et compatibilité KiCad 9 ne sont pas garantis. ERC, DRC, parité schéma/PCB, contrôles mécaniques et tests électriques obligatoires. Respecter les licences et notices amont.

## Exception
La façade alternative SCOPE modulove (14 245 562 octets) n'a pas pu être transférée (erreur HTTP/2). [Source originale](https://github.com/mzuelch/CATs-Eurosynth/blob/ee70506817f1fb5fa16a87c3e2a54a6ded8ee441/Modules/HAGIWO/Display/Electronics/Front%20by%20modulove/SCOPE-Panel.kicad_pcb). La façade standard HAGIWO Display Front est présente. Les archives de sauvegarde et les panneaux aveugles mécaniques sont hors périmètre. Les modules Erica livrés uniquement en PDF/Gerber ne sont pas convertis en PCB éditables.

## Inventaire
[inventaire_pcb.json](inventaire_pcb.json) fournit le chemin, la source, la révision, le hash Git et la présence éventuelle d'un schéma homonyme pour chaque carte.
