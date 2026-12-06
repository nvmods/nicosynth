# Évolutions V4.3.1 → V4.3.2

## Surface Launchpad

- ajout d'un hôte USB-MIDI ESP32-S3 spécialisé Launchpad Mini MK1/MK2 ;
- détection Novation + nom produit/PID Legacy + interface MIDIStreaming Bulk ou Interrupt ;
- pilote du protocole Legacy X-Y et retour LED ;
- pages DRUM, RHYTHM, SEQ et MIX ;
- grille DRUM 4 × 16 pas avec accents ;
- édition des paramètres euclidiens ;
- édition du séquenceur mélodique ;
- huit faders virtuels de mixage/performance.

## Coexistence avec les commandes physiques

- overrides logiciels tri-état `Follow/Off/On` pour les switches ;
- reprise douce à 2,5 % pour les paramètres continus pilotés par la grille ;
- retour automatique à la façade au débranchement ;
- `Clear` + commande permet de revenir manuellement à `Follow` ;
- aucune modification directe du moteur audio depuis les callbacks USB.

## Matériel

- USB D-/D+ sur GPIO19/20 ;
- petite carte USB-A Host dédiée, protégée par TPS2051B et USBLC6-2SC6 ;
- résistances 22 Ω implantées sur le fond de panier près de GPIO19/20 ;
- liaison D-/D+ courte et appairée entre fond de panier et carte USB ;
- alimentation VBUS commandée par AUX3 du 74HC595 ;
- `/OE` matériel commun aux registres `/CS`, AUX et patch pendant le démarrage ;
- surintensité lue sur bit libre 49 du 74HCS165 de patch ;
- GPIO42 conservé pour une future entrée MIDI UART ;
- programmation/console maintenue sur UART0 via un connecteur 1×4 ;
- générateur KiCad étendu à sept cartes, avec `usb_launchpad.kicad_sch`.

## Hors périmètre

Le support d'un clavier MIDI USB, MIDI DIN/TRS et les entrées CV/Gate réelles restent prévus pour une fabrication ultérieure.
