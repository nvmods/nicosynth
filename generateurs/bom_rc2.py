#!/usr/bin/env python3
"""Consolide les exports de schémas, sans réutiliser les anciennes quantités."""
from pathlib import Path
from collections import defaultdict, Counter
import csv
ROOT=Path(__file__).resolve().parents[1]
BOM=ROOT/'bom'
def write(name,header,rows):
    with (BOM/name).open('w',encoding='utf-8-sig',newline='') as h:
        w=csv.writer(h,delimiter=';');w.writerow(header);w.writerows(rows)
def build():
    count=defaultdict(list);detail=[]
    for path in sorted((ROOT/'kicad').glob('*/*_components.csv')):
        board=path.parent.name; mult=16 if board=='tranche' else 1
        for row in csv.DictReader(path.open(encoding='utf-8-sig'),delimiter=';'):
            ref,typ,val,fp=(row[x] for x in ('Reference','Symbol','Value','Footprint'))
            status='PCB candidat / à qualifier' if (path.parent / (board+'.kicad_pcb')).exists() else 'Schéma seulement / à qualifier'
            if not fp and mult: status='Référence mécanique / câblage à choisir'
            detail.append([board,ref,typ,val,fp,mult,status])
            count[board,typ,val,fp,mult,status].append(ref)
    write('BOM_RC2_par_reference.csv',['Carte','Repère','Symbole','Valeur / désignation','Empreinte indicative','Multiplicité machine','Statut'],detail)
    rows=[]
    for (board,typ,val,fp,mult,status),refs in sorted(count.items()):
        rows.append([board,typ,val,fp,len(refs),mult,len(refs)*mult,', '.join(refs),status])
    write('BOM_RC2_par_carte.csv',['Carte','Symbole','Valeur / désignation','Empreinte indicative','Qté / carte','Nb cartes','Qté machine','Repères','Statut'],rows)
    totals=Counter()
    for board,typ,val,fp,mult,status in count:
        if mult: totals[typ]+=len(count[board,typ,val,fp,mult,status])*mult
    write('BOM_RC2_resume_symboles.csv',['Symbole (non équivalent à une référence fabricant)','Qté de symboles machine'],sorted(totals.items()))
    complements=[
    ['Façades','Potentiomètres B10K linéaires','92','hors pas, faders, volume maître et encodeur','physique; à commander après validation axes'],
    ['Séquenceurs','Potentiomètres B10K pas','16','8 par SEQ; inclus dans 108 potars rotatifs','physique'],
    ['ENV / LOOPER','Fader B10K 60 mm','12','8 ADSR + 4 niveaux looper','physique; vérifier entraxes'],
    ['Maître','Potentiomètre stéréo A10K','1','2 pistes sur schéma, un seul composant','physique; doublon à éviter'],
    ['Maître','Encodeur EC11 avec poussoir','1','déjà symbolisé sur schéma','physique'],
    ['Tranches','Organes de commande numériques','82','82 bits; type momentané/bistable/centre OFF à figer par commande; 16 poussoirs SEQ inclus','ne pas prendre 82 interrupteurs identiques'],
    ['Maître','Poussoirs transport','7','déjà symbolisés; hors encodeur','physique'],
    ['Maître','Interrupteur 12V DC','1','calibre DC ≥ courant alimentation; un pôle utilisé','à choisir'],
    ['Séquenceur','LED pas 3mm','16','hors 36 LED sources câblées; MAX7219 DIG4/5','physique'],
    ['Patch','LED source monochrome','36','déjà symbolisées sur façade patch; pas de LED destination','physique'],
    ['LOOPER','LED REC/PLAY','4','bicolore cathode commune; 8 diodes dans schéma','physique'],
    ['Patch','Jacks 3.5mm mono logiques','93','36 sources + 57 destinations; déjà symbolisés','choisir couleur jaune/bleu; aucune CV réelle'],
    ['CV I/O','Jacks 3.5mm mono réels','8','4 IN + 4 OUT; déjà symbolisés','verts; référence avec contact normal IN'],
    ['Maître','Jack 6.35mm TRS casque','1','déjà symbolisé','masse commune'],
    ['Maître','Jack 6.35mm TS ligne','2','déjà symbolisés; ring non câblé','physique'],
    ['LOOPER','Pimoroni PGA2350 A4','1','module représenté par faisceau, pas empreinte PCB','à qualifier'],
    ['LOOPER','TFT ST7796S 3.5 SPI','1','module représenté par faisceau','dimension et tensions réelles à vérifier'],
    ['Maître','Sunton ESP32-8048S070','1','module représenté par faisceau; existant','vérifier courant et révision'],
    ['Séquenceur','Afficheur 4 digits CC','1','représenté par connecteur','vérifier pinout et courant'],
    ['Audio','Module PCM5102A','2','principal + wet looper; représentés par connecteur','VIN 3.3V réel à confirmer; ne pas confondre module et IC'],
    ['Audio','Ampli casque à masse commune','1','module représenté par connecteur; gain et impédance à vérifier','référence à figer'],
    ['Alim','Bloc externe SELV 12V + faisceau fusible/anti-inversion','1','courant à confirmer; cible 5A; protéger avant carte','pas de secteur interne'],
    ['Alim','Buck 12V -> 5V 5A','1','module externe; connectique puissance dédiée','à qualifier bruit / température'],
    ['Alim','Buck 5V -> 3.3V 2A','1','logique numérique; module externe','à qualifier'],
    ['Alim','Régulateur 3.3V faible bruit 300mA','1','référence ratiométrique ADC/potars','à qualifier'],
    ['Alim','Convertisseur +/-12V 3W min','1','CV, LOOPER et VCF; distribution ±12/GND; recalculer la charge totale','à qualifier'],
    ['LOOPER','Régulateur local 3.3V','1','module externe','à qualifier'],
    ['CV','Module référence 1.250 V','1','REF3312 candidat','capacités fabricant + précision à vérifier'],
    ['LOOPER','Oscillateur CMOS 12.288 MHz 3.3V','1','module externe','vérifier brochage EN et jitter'],
    ['Châssis','Nappes IDC 34 voies détrompées','16','2 connecteurs par liaison déjà dans les schémas','longueur à qualifier'],
    ['Châssis','Faisceaux autres connecteurs / fixation / boutons','à définir','voir exports nets, façades et matériel réellement acheté','aucune quantité d achat finale'],
    ['VCF','Module analogique SSI2164 RC2','1','73 symboles déjà comptés dans la BOM carte; faisceau J1/J2/J3 à définir','prototype autonome mono, non libéré'],
    ]
    write('BOM_RC2_complements_physiques.csv',['Sous-ensemble','Désignation','Quantité indicative','Relation schéma / éviter doublon','Statut'],complements)
    print(len(detail),'repères exportés;',len(rows),'groupes BOM;',sum(totals.values()),'symboles machine')
if __name__=='__main__':build()
