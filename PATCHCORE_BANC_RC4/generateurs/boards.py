# -*- coding: utf-8 -*-
"""Génération des schémas KiCad du synthé modulaire V4.5-RC1 avec LOOPER TFT et CV I/O."""
import os
import machine as M
from kigen import Sheet, MM

NT = len(M.TRANCHES)

OUT = os.environ.get("OUTDIR", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kicad"))

def grid(x0, y0, dx, dy, cols):
    i = 0
    while True:
        yield x0 + dx * (i % cols), y0 + dy * (i // cols)
        i += 1

def powers(sh, nets, x, y):
    """Pose les symboles d'alimentation (drapeaux ERC) alignés."""
    for i, n in enumerate(nets):
        sh.place("PWR_" + n.replace("+", "p"), x + i * 20, y, value=n, nets={1: n})


# ============================================================ 1. CARTE TRANCHE
def tranche():
    sh = Sheet("Carte tranche (x%d) - 16 commandes + E/S numériques" % NT, paper="A1")
    sh.text("CARTE TRANCHE V4.5-RC1 - aucune détection de patch analogique sur cette carte", 20, 18, 3.0, True)
    sh.text("Les 16 voies du CD74HC4067 sont disponibles pour potentiomètres, faders ou extensions.", 20, 26, 1.8)
    sh.text("Le patch est détecté sur la façade centrale par %d x 74HC595 + %d x 74HCS165." % (M.PATCH_SOURCE_BYTES, M.PATCH_DEST_BYTES), 20, 32, 1.8)

    idc = {1: "-", 3: "-", 2: "DGND", 4: "DGND", 5: "SPI_SCLK", 6: "DGND", 7: "SPI_MOSI",
           8: "DGND", 9: "SPI_MISO", 10: "DGND", 11: "ADC_CS_N", 12: "DGND",
           13: "MUX_S0", 14: "MUX_S1", 15: "MUX_S2", 16: "MUX_S3", 17: "DGND",
           18: "RESERVE", 19: "IO_SHIFT_CLK", 20: "SHIFT_PL_N", 21: "IN165_SER_IN",
           22: "IN165_QH_OUT", 23: "DGND", 24: "RESERVE", 25: "SHIFT_LATCH",
           26: "OUT595_SER_IN", 27: "OUT595_QH_OUT", 28: "DGND", 29: "P3V3D_IN",
           30: "DGND", 31: "P3V3A_IN", 32: "AGND", 33: "P3V3A_IN", 34: "AGND"}
    sh.place("Conn_2x17_IDC", 70, 120, value="IDC 2x17 vers fond de panier", nets=idc)

    sh.two_pin("L_Ferrite", 190, 70, "600R@100MHz", "P3V3D_IN", "+3V3_DIGI")
    sh.two_pin("CP", 190, 85, "10uF", "+3V3_DIGI", "DGND")
    sh.two_pin("C", 215, 85, "100nF", "+3V3_DIGI", "DGND")
    sh.two_pin("L_Ferrite", 190, 105, "600R@100MHz", "P3V3A_IN", "+3V3_PATCH")
    sh.two_pin("CP", 190, 120, "10uF", "+3V3_PATCH", "AGND")
    sh.two_pin("C", 215, 120, "100nF", "+3V3_PATCH", "AGND")
    sh.text("+3V3_PATCH conserve son nom historique mais ne sert plus à identifier les câbles.", 175, 140, 1.5)

    mux = {24: "+3V3_PATCH", 12: "AGND", 1: "MUX_COM",
           10: "MUX_S0", 11: "MUX_S1", 14: "MUX_S2", 13: "MUX_S3", 15: "AGND"}
    mux_pins = [9,8,7,6,5,4,3,2,23,22,21,20,19,18,17,16]
    for i, pin in enumerate(mux_pins): mux[pin] = "CTRL%d" % i
    sh.place("CD74HC4067", 330, 110, value="CD74HC4067", nets=mux,
             notes="Canaux 0..15 = commandes analogiques. Plus aucun jack sur le MUX.")
    sh.two_pin("C", 330, 175, "100nF", "+3V3_PATCH", "AGND")

    adc = {16: "+3V3_PATCH", 15: "+3V3_PATCH", 9: "AGND", 14: "AGND",
           1: "MUX_COM", 2: "ADC_CH1", 3: "ADC_CH2", 4: "ADC_CH3", 5: "ADC_CH4", 6: "AGND", 7: "AGND", 8: "AGND",
           10: "ADC_CS_N", 11: "SPI_MOSI", 12: "SPI_MISO", 13: "SPI_SCLK"}
    sh.place("MCP3208", 480, 100, value="MCP3208", nets=adc,
             notes="VREF sur +3V3_PATCH. SPI 1 MHz sous 3,3 V.")
    sh.two_pin("C", 480, 150, "100nF", "+3V3_PATCH", "AGND")
    sh.two_pin("CP", 505, 150, "10uF", "+3V3_PATCH", "AGND")

    sh.place("Conn_01x06",0,0,value="CV directs CH1-4 (CVIO seulement)",nets={1:"ADC_CH1",2:"ADC_CH2",3:"ADC_CH3",4:"ADC_CH4",5:"AGND",6:"+3V3_PATCH"})
    for i in range(1,5): sh.two_pin("R",0,0,"1M","ADC_CH%d"%i,"AGND")
    ctrl = {1: "+3V3_PATCH", 2: "AGND", 19: "+3V3_PATCH", 20: "AGND"}
    for i in range(16): ctrl[3+i] = "CTRL_RAW%d" % i
    sh.place("Conn_01x20", 650, 115, value="Vers 16 potentiomètres / faders", nets=ctrl)
    g = grid(755, 55, 58, 25, 2)
    for i in range(16):
        x,y=next(g)
        sh.two_pin("R", x, y, "2.2k 1%", "CTRL_RAW%d"%i, "CTRL%d"%i)
        sh.two_pin("C", x, y+10, "100nF X7R", "CTRL%d"%i, "AGND")

    n165 = {16: "+3V3_DIGI", 8: "DGND", 2: "IO_SHIFT_CLK", 1: "SHIFT_PL_N", 15: "DGND",
            10: "IN165_SER_IN", 9: "IN165_QH_OUT", 7: None}
    for i,pin in enumerate([11,12,13,14,3,4,5,6]): n165[pin] = "SW%d" % i
    sh.place("74HC165", 300, 410, value="74HC165", nets=n165,
             notes="Chaîne full-duplex commune ; interrupteurs actifs bas.")
    sh.two_pin("C", 300, 465, "100nF", "+3V3_DIGI", "DGND")
    for i in range(8):
        sh.two_pin("R", 180, 390+i*18, "10k", "SW%d"%i, "+3V3_DIGI")
        sh.two_pin("C", 230, 390+i*18, "100nF", "SW%d"%i, "DGND")
    sh.place("Conn_01x10", 70, 420, value="Vers interrupteurs façade",
             nets={i+1:"SW%d"%i for i in range(8)} | {9:"DGND",10:"DGND"})

    n595 = {16: "+3V3_DIGI", 8: "DGND", 14: "OUT595_SER_IN", 11: "IO_SHIFT_CLK",
            12: "SHIFT_LATCH", 10: "+3V3_DIGI", 13: "DGND", 9: "OUT595_QH_OUT"}
    for i,pin in enumerate([15,1,2,3,4,5,6,7]): n595[pin] = "LEDQ%d" % i
    sh.place("74HC595", 560, 410, value="74HC595", nets=n595,
             notes="Sorties LED uniquement ; le scan de patch est sur la façade patch.")
    sh.two_pin("C", 560, 465, "100nF", "+3V3_DIGI", "DGND")
    for i in range(8): sh.two_pin("R", 680, 390+i*18, "1k", "LEDQ%d"%i, "LED%d"%i)
    sh.place("Conn_01x10", 800, 420, value="Vers LED façade",
             nets={i+1:"LED%d"%i for i in range(8)} | {9:"DGND",10:"DGND"})

    powers(sh, ["+3V3_PATCH", "+3V3_DIGI", "AGND", "DGND"], 60, 560)
    sh.save(os.path.join(OUT, "tranche", "tranche.kicad_sch"))
    return sh


# ========================================================== 2. CARTE BACKPLANE
def backplane():
    sh = Sheet("Fond de panier V4.5-RC1 - ESP32-S3, matrice, USB Host et LOOPER", paper="A1")
    sh.text("FOND DE PANIER V4.5-RC1 - PATCH + USB HOST + LOOPER", 20, 18, 3.0, True)
    sh.text("Un seul SPI3 décale simultanément les sorties 74HC595 et lit les entrées 74HC165.", 20, 26, 1.8)
    sh.text("Ordre OUT : CS_L -> CS_H -> AUX -> LED0..%d -> PATCH0..%d. Ordre IN : UI -> TR0..%d -> DST0..%d." %
            (NT - 1, M.PATCH_SOURCE_BYTES - 1, NT - 1, M.PATCH_DEST_BYTES - 1), 20, 32, 1.6)

    esp = {1:"DGND",40:"DGND",41:"DGND",2:"+3V3_DIGI",3:"EN"}
    gpio_net = {5:"I2S_BCLK",6:"I2S_WS",7:"I2S_DOUT",
                11:"SPI_MOSI",12:"SPI_SCLK",13:"SPI_MISO",
                14:"MUX_S0",15:"MUX_S1",16:"MUX_S2",17:"MUX_S3",
                2:"SHIFT_MOSI",10:"SHIFT_MISO",4:"IO_SHIFT_CLK",1:"SHIFT_LATCH",9:"SHIFT_PL_N",8:"PATCH_OE_N",
                18:"ENC_A",21:"ENC_B",38:"MAX_DIN_3V3",39:"MAX_CLK_3V3",40:"MAX_LOAD_3V3",
                41:"CVDAC_CS",42:"LOOPER_UART_TX",47:"UART_TX",48:"UART_RX",
                19:"USB_DM_ESP",20:"USB_DP_ESP"}
    pin_of_gpio={}
    for n,g in [(4,4),(5,5),(6,6),(7,7),(8,15),(9,16),(10,17),(11,18),(12,8),(13,19),(14,20),(15,3),
                (16,46),(17,9),(18,10),(19,11),(20,12),(21,13),(22,14),(23,21),(24,47),(25,48),(26,45),
                (27,0),(28,35),(29,36),(30,37),(31,38),(32,39),(33,40),(34,41),(35,42),(36,44),(37,43),
                (38,2),(39,1)]:
        pin_of_gpio[g]=n; esp[n]=gpio_net.get(g,"-")
    for g,net in gpio_net.items(): esp[pin_of_gpio[g]]=net
    esp[27]="BOOT_N"; esp[36]="UART0_RX"; esp[37]="UART0_TX"
    sh.place("ESP32-S3-WROOM-1", 250, 130, value="ESP32-S3-WROOM-1-N16R8", nets=esp,
             notes="GPIO19/20 = USB Host. GPIO42 = UART vers LOOPER. GPIO8 inhibe les 595 critiques.")
    sh.two_pin("C",160,60,"100nF","+3V3_DIGI","DGND")
    sh.two_pin("CP",185,60,"22uF","+3V3_DIGI","DGND")
    sh.two_pin("R",160,75,"10k","EN","+3V3_DIGI")
    sh.two_pin("C",185,75,"1uF","EN","DGND")
    sh.two_pin("R",0,0,"10k","BOOT_N","+3V3_DIGI")
    sh.two_pin("R",0,0,"10k","PATCH_OE_N","+3V3_DIGI")
    sh.two_pin("R",0,0,"10k","CVDAC_CS","+3V3_DIGI")
    sh.place("SW_Push",0,0,value="BOOT",nets={1:"BOOT_N",2:"DGND"})
    sh.place("SW_Push",0,0,value="RESET",nets={1:"EN",2:"DGND"})
    sh.place("Conn_01x04",0,0,value="UART0 programmation 3V3 (TX/RX croises)",nets={1:"+3V3_DIGI",2:"UART0_TX",3:"UART0_RX",4:"DGND"})
    sh.place("Conn_01x02",0,0,value="Entree 12V protegee depuis face maitre",nets={1:"+12V",2:"DGND"})

    sh.place("Conn_Buck",60,60,value="Module externe buck 12V -> 5V 5A (valider reference)",nets={1:"+12V",2:"GND_IN",3:"+5V",4:"DGND"})
    sh.two_pin("CP",60,100,"220uF","+5V","DGND")
    sh.two_pin("L_Ferrite",60,120,"600R","+5V","V_LDO_D")
    sh.place("Conn_01x03",60,140,value="Module buck 5V -> 3V3 digital 2A",nets={1:"V_LDO_D",2:"DGND",3:"+3V3_DIGI"})
    sh.two_pin("CP",60,170,"10uF","+3V3_DIGI","DGND")
    sh.two_pin("L_Ferrite",60,190,"600R","+5V","V_LDO_A")
    sh.place("Conn_01x03",60,210,value="Module regulateur 3V3 analogique 300mA faible bruit",nets={1:"V_LDO_A",3:"+3V3_PATCH",2:"AGND"},
             notes="Alimente seulement VREF ADC et potentiomètres ; plus aucune R-ID.")
    sh.two_pin("CP",60,245,"10uF","+3V3_PATCH","AGND")

    chain_in="SHIFT_MOSI"
    for k,(name,lo) in enumerate([("CS_L",0),("CS_H",8),("AUX",0)]):
        outs={}
        for b,pin in enumerate([15,1,2,3,4,5,6,7]):
            idx=lo+b
            if name.startswith("CS"):
                outs[pin] = ("ADC_CS%d_N" % idx) if idx < NT else "-"
            else:
                aux_names = ["AUX_SEL0", "AUX_SEL1", "AUX_ENGAGE", "USB_VBUS_EN",
                             "AUX4", "AUX5", "AUX6", "AUX7"]
                outs[pin] = aux_names[b]
        nxt="SR_%s_OUT"%name
        nets={16:"+3V3_DIGI",8:"DGND",14:chain_in,11:"IO_SHIFT_CLK",12:"SHIFT_LATCH",
              10:"+3V3_DIGI",13:"PATCH_OE_N",9:nxt}; nets.update(outs)
        sh.place("74HC595",450+k*130,100,value="74HC595 (%s)"%name,nets=nets,
                 notes="/OE commun PATCH_OE_N : CS, AUX et matrice restent inhibés au démarrage.")
        sh.two_pin("C",450+k*130,155,"100nF","+3V3_DIGI","DGND")
        chain_in=nxt
    for i in range(NT): sh.two_pin("R",450+(i%7)*48,200+(i//7)*16,"10k","ADC_CS%d_N"%i,"+3V3_DIGI")
    for i,nm in enumerate(["AUX_SEL0", "AUX_SEL1", "AUX_ENGAGE", "USB_VBUS_EN"]):
        sh.two_pin("R", 790+i*55, 122, "100k", nm, "DGND")

    for nm in ("AUX5","AUX6"):
        sh.two_pin("R",0,0,"10k",nm,"+3V3_DIGI")
    sh.place("Conn_01x08",0,0,value="CVIO puissance + SPI",nets={1:"+3V3_DIGI",2:None,3:"DGND",4:"SPI_SCLK_B",5:"SPI_MOSI",6:"AUX5",7:"AUX6",8:"+12V"})
    sh.place("Conn_01x04",0,0,value="LOOPER commande / puissance",nets={1:"+5V",2:"DGND",3:"LOOPER_UART_TX",4:"-"})
    # D0 = poussoir d'encodeur, D1..D7 = les sept touches de transport.
    # Auparavant D6 et D7 etaient cables au +3V3 : le firmware lisait pourtant
    # le bit 6 pour basculer le mode paraphonique, qui etait donc INATTEIGNABLE.
    ui={16:"+3V3_DIGI",8:"DGND",2:"IO_SHIFT_CLK",1:"SHIFT_PL_N",15:"DGND",
        10:"TR0_165_QH",9:"SHIFT_MISO",7:None,11:"ENC_SW",12:"KEY1",13:"KEY2",14:"KEY3",
        3:"KEY4",4:"KEY5",5:"KEY6",6:"KEY7"}
    sh.place("74HC165",250,350,value="74HC165 (UI)",nets=ui,notes="Premier octet lu par SPI3.")
    sh.two_pin("C",250,405,"100nF","+3V3_DIGI","DGND")
    # L'encodeur et les touches sont sur la FACE MAITRE, pas ici : un poussoir
    # monte sur le fond de panier serait inaccessible une fois la machine
    # fermee. Seuls les tirages et le filtrage restent cote registre, au plus
    # pres de ses entrees.
    sh.text("Encodeur et touches de transport : voir la face maitre. Ici, tirages et filtrage seulement.",
            60, 318, 1.5)
    for i,nm in enumerate(["ENC_A","ENC_B","ENC_SW"]):
        sh.two_pin("R",150,330+i*12,"10k",nm,"+3V3_DIGI"); sh.two_pin("C",175,330+i*12,"100nF",nm,"DGND")
    for i in range(7):
        sh.two_pin("R",150,375+i*12,"10k","KEY%d"%(i+1),"+3V3_DIGI")
        sh.two_pin("C",175,375+i*12,"100nF","KEY%d"%(i+1),"DGND")
    sh.place("Conn_01x12",60,470,value="Vers face maitre : encodeur et transport",
             nets={1:"ENC_A",2:"ENC_B",3:"ENC_SW",4:"KEY1",5:"KEY2",6:"KEY3",7:"KEY4",
                   8:"KEY5",9:"KEY6",10:"KEY7",11:"+3V3_DIGI",12:"DGND"})

    sh.two_pin("R",900,60,"33R","SPI_SCLK","SPI_SCLK_B")
    sh.two_pin("R",900,76,"33R","IO_SHIFT_CLK","IO_SHIFT_CLK_B")
    sh.text("Horloge commune 595/165 : une seule résistance série 33 ohms.",880,100,1.5)

    sh.place("Conn_PCM5102A",900,150,value="Module PCM5102A",nets={1:"+3V3_DIGI",2:"DGND",3:"I2S_WS",4:"I2S_DOUT",5:"I2S_BCLK",6:"DGND",7:"DGND",8:"DGND",9:"XSMT",10:"DGND",11:"AUDIO_L",12:"AUDIO_R"})
    sh.two_pin("R",900,215,"10k","XSMT","+3V3_DIGI")
    sh.two_pin("R",900,230,"100R","AUDIO_L","OUT_L"); sh.two_pin("R",900,245,"100R","AUDIO_R","OUT_R")
    sh.place("Conn_01x04",990,235,value="Vers face maître",nets={1:"OUT_L",2:"OUT_R",3:"AGND",4:"+5V"})
    sh.place("Conn_UART_Sunton",900,290,value="Vers analyseur Sunton",nets={1:"+5V",2:"UART_TX",3:"UART_RX",4:"DGND"})
    sh.place("Conn_01x05",900,350,value="Vers carte séquenceur",nets={1:"+5V",2:"MAX_DIN_3V3",3:"MAX_CLK_3V3",4:"MAX_LOAD_3V3",5:"DGND"})

    # USB Full-Speed : les 22 ohms doivent être au plus près du module ESP32-S3.
    sh.two_pin("R", 900, 390, "22R 1%", "USB_DM_ESP", "USB_DM_HOST")
    sh.two_pin("R", 900, 408, "22R 1%", "USB_DP_ESP", "USB_DP_HOST")
    sh.two_pin("R",0,0,"10k","USB_OC_N","+3V3_DIGI")
    sh.place("Conn_01x06", 1015, 400, value="Vers carte USB Launchpad",
             nets={1:"+5V", 2:"DGND", 3:"USB_DM_HOST", 4:"USB_DP_HOST",
                   5:"USB_VBUS_EN", 6:"USB_OC_N"},
             notes="D-/D+ à transporter comme paire différentielle courte ou câble USB interne.")
    sh.place("Conn_01x04", 1015, 465, value="RESERVE futur filtre analogique (non monte)",
             nets={1:"AUX_SEL0", 2:"AUX_SEL1", 3:"AUX_ENGAGE", 4:"DGND"})

    for t in range(NT):
        x=50+(t%4)*190; y=470+(t//4)*120
        next_qh=("TR%d_165_QH"%(t+1)) if t<NT-1 else "PATCH165_QH_OUT"
        led_in=chain_in if t==0 else "SR_LED_IN%d"%t
        led_out="SR_LED_IN%d"%(t+1)
        nets={1:"+5V",3:"+5V",2:"DGND",4:"DGND",5:"SPI_SCLK_B",6:"DGND",7:"SPI_MOSI",8:"DGND",9:"SPI_MISO",10:"DGND",
              11:"ADC_CS%d_N"%t,12:"DGND",13:"MUX_S0",14:"MUX_S1",15:"MUX_S2",16:"MUX_S3",17:"DGND",18:"RESERVE",
              19:"IO_SHIFT_CLK_B",20:"SHIFT_PL_N",21:next_qh,22:"TR%d_165_QH"%t,23:"DGND",24:"RESERVE",25:"SHIFT_LATCH",
              26:led_in,27:led_out,28:"DGND",29:"+3V3_DIGI",30:"DGND",31:"+3V3_PATCH",32:"AGND",33:"+3V3_PATCH",34:"AGND"}
        sh.place("Conn_2x17_IDC",x,y,value="Tranche %d - %s"%(t,M.TRANCHES[t]["name"]),nets=nets)
    last_led="SR_LED_IN%d"%NT
    sh.place("Conn_01x12",860,530,value="Vers carte façade patch matricielle",
             nets={1:"+3V3_DIGI",2:"DGND",3:"IO_SHIFT_CLK_B",4:"SHIFT_LATCH",5:"SHIFT_PL_N",
                   6:last_led,7:"PATCH595_QH_OUT",8:"PATCH165_QH_OUT",9:"PATCH_OE_N",
                   10:"DGND",11:"+3V3_DIGI",12:"USB_OC_N"})
    sh.text("Le connecteur patch prolonge les deux chaînes après la dernière tranche.",830,590,1.5)
    powers(sh,["+12V","+5V","+3V3_DIGI","+3V3_PATCH","DGND","AGND"],700,900)
    sh.save(os.path.join(OUT,"backplane","backplane.kicad_sch"))
    return sh


# ======================================================= 3. CARTE FACADE PATCH
def facade():
    nsrc=len(M.SOURCES); ndst=sum(len(t["ins"]) for t in M.TRANCHES)
    sh=Sheet("Façade patch V4.5-RC1 - matrice %d x %d"%(nsrc,ndst),paper="A1")
    sh.text("FAÇADE DE PATCH MATRICIELLE V4.5-RC1",20,18,3.0,True)
    sh.text("Le 74HC595 ne pilote jamais directement un jack : chaque bit commande la gate d'un 2N7002 en drain ouvert.",20,26,1.7)
    sh.text("Les destinations sont tirées au +3,3 V et lues actives bas par %d x 74HCS165 à entrées Schmitt."%M.PATCH_DEST_BYTES,20,32,1.7)
    sh.text("Une source vers plusieurs entrées fonctionne naturellement. Plusieurs sorties sur le même réseau sont signalées comme conflit.",20,38,1.6)

    sh.place("Conn_01x12",1040,55,value="Depuis fond de panier",nets={1:"+3V3_DIGI",2:"PATCH_GND",3:"IO_SHIFT_CLK",4:"SHIFT_LATCH",5:"SHIFT_PL_N",
             6:"PATCH595_SER_IN",7:"PATCH595_QH_OUT",8:"PATCH165_QH_OUT",9:"PATCH_OE_N",
             10:"PATCH_GND",11:"+3V3_DIGI",12:"USB_OC_N"})
    sh.two_pin("CP",1120,55,"22uF","+3V3_DIGI","PATCH_GND"); sh.two_pin("C",1150,55,"100nF","+3V3_DIGI","PATCH_GND")

    # 4 registres de sélection des sources.
    chain="PATCH595_SER_IN"
    # range(4) etait en dur : avec 36 sources il manquait un registre entier,
    # et les quatre dernieres sorties n'avaient aucun pilote.
    for r in range(M.PATCH_SOURCE_BYTES):
        nets={16:"+3V3_DIGI",8:"PATCH_GND",14:chain,11:"IO_SHIFT_CLK",12:"SHIFT_LATCH",10:"+3V3_DIGI",13:"PATCH_OE_N",9:"SRC595_QH%d"%r}
        for b,pin in enumerate([15,1,2,3,4,5,6,7]): nets[pin]="SRC_GATE%d"%(r*8+b)
        sh.place("74HC595",790+r*95,120,value="74HC595 SRC%d"%r,nets=nets)
        sh.two_pin("C",790+r*95,175,"100nF","+3V3_DIGI","PATCH_GND")
        chain="SRC595_QH%d"%r
    sh.two_pin("R",1180,150,"0R",chain,"PATCH595_QH_OUT")
    sh.two_pin("R",1180,170,"100k","PATCH_OE_N","+3V3_DIGI")

    owner={o:t for t in M.TRANCHES for o in t["outs"]}
    sh.text("SORTIES",40,58,2.2,True)
    for k,(sid,enum,label,typ) in enumerate(M.SOURCES):
        idx=sid-1; x=55+(k%4)*180; y=82+(k//4)*48
        tip="SRC%02d_TIP"%sid; drain="SRC_DRAIN%d"%idx; gate="SRC_GATE%d"%idx
        sh.place("Jack_Mono_Switch",x,y,value="%s / %s"%(owner[sid]["name"],label),nets={1:tip,2:"PATCH_GND",3:"-"})
        sh.two_pin("R_1206",x+55,y,"1k 1% 0.25W",tip,drain)
        sh.place("2N7002",x+100,y,value="2N7002 drain ouvert",nets={1:gate,3:drain,2:"PATCH_GND"})
        sh.two_pin("R",x+130,y+10,"100k",gate,"PATCH_GND")
        # LED d'etat : percee en facade depuis le debut, mais elle n'existait
        # dans aucun schema. Elle est pilotee par le 74HC595 de la tranche
        # proprietaire, a travers la resistance de 1 k deja prevue cote tranche.
        sh.place("LED",x+155,y,value="LED %s"%label,
                 nets={2:"LED_S%d"%sid,1:"PATCH_GND"})

    # Un connecteur de LED par tranche possedant des sorties, en vis-a-vis du
    # connecteur "Vers LED facade" de la carte tranche correspondante.
    ly=470
    for t in M.TRANCHES:
        if not t["outs"]: continue
        nets={9:"PATCH_GND",10:"PATCH_GND"}
        for k,sid in enumerate(t["outs"]): nets[k+1]="LED_S%d"%sid
        for k in range(len(t["outs"]),8): nets[k+1]="-"
        sh.place("Conn_01x10",1040,ly,value="LED %s (depuis sa tranche)"%t["name"],nets=nets)
        ly+=95

    # 7 registres d'entrée. Le SPI reçoit D7 en bit 7 : D0 reste le bit logique 0.
    dsts=[]
    for t in M.TRANCHES:
        for label,dest,acc in t["ins"]: dsts.append((t["name"],label,dest,acc))
    ylogic=490
    # range(7) etait en dur : avec 57 destinations il manquait un registre,
    # et les entrees au-dela de la 56e n'etaient lues par personne.
    NDB = M.PATCH_DEST_BYTES
    for r in range(NDB):
        qout="PATCH165_QH_OUT" if r==0 else "DST165_QH%d"%r
        ds=("DST165_QH%d"%(r+1)) if r<NDB-1 else "+3V3_DIGI"
        nets={16:"+3V3_DIGI",8:"PATCH_GND",2:"IO_SHIFT_CLK",1:"SHIFT_PL_N",15:"PATCH_GND",10:ds,9:qout,7:None}
        pins=[11,12,13,14,3,4,5,6] # logique 0..7 -> D0..D7
        for b,pin in enumerate(pins):
            idx = r * 8 + b
            if idx < ndst:
                nets[pin] = "DST_LOGIC%d" % idx
            elif idx == ndst:
                nets[pin] = "USB_OC_N"  # premier bit libre, lu par le pilote USB
            else:
                nets[pin] = "+3V3_DIGI"
        sh.place("74HCS165",820+(r%4)*105,ylogic+(r//4)*105,value="74HCS165 DST%d"%r,nets=nets,
                 notes="Entrées Schmitt recommandées. D0 est le bit logique 0.")
        sh.two_pin("C",820+(r%4)*105,ylogic+55+(r//4)*105,"100nF","+3V3_DIGI","PATCH_GND")

    ybase=82+((nsrc+3)//4)*48+25
    sh.text("ENTRÉES",40,ybase-12,2.2,True)
    for idx,(tr,label,dest,acc) in enumerate(dsts):
        x=55+(idx%4)*180; y=ybase+(idx//4)*42
        tip="DST%02d_TIP"%idx; node="DST_LOGIC%d"%idx
        sh.place("Jack_Mono_Switch",x,y,value="%s / %s"%(tr,label),nets={1:tip,2:"PATCH_GND",3:"-"})
        sh.two_pin("R",x+50,y,"4.7k 1%",tip,node)
        sh.two_pin("R",x+92,y-10,"82k 1%",node,"+3V3_DIGI")
        sh.two_pin("C",x+92,y+10,"220pF C0G",node,"PATCH_GND")
        sh.place("BAT54S",x+130,y,value="BAT54S clamp double",nets={1:"PATCH_GND",3:node,2:"+3V3_DIGI"})

    sh.text("PATCH LOGIQUE SEUL. Les clamps ne garantissent pas la tenue Eurorack ni hors tension. Ne pas connecter de CV reel.",760,850,1.5)
    sh.text("Le premier bit libre du dernier 74HCS165 lit /OC du port USB Launchpad.",760,858,1.5)
    sh.text("Les autres bits libres sont tirés au +3,3 V ; les LED de jack restent indépendantes.",760,866,1.5)
    powers(sh,["+3V3_DIGI"],1040,900)
    sh.place("PWR_DGND",1110,900,value="PATCH_GND",nets={1:"PATCH_GND"})
    sh.save(os.path.join(OUT,"facade_patch","facade_patch.kicad_sch"))
    return sh


# ========================================================== 3bis. FACE MAITRE
def maitre():
    sh = Sheet("Face maitre - ecran, transport, volume passif, casque", paper="A3")
    sh.text("FACE MAITRE", 20, 18, 3.0, True)
    sh.text("Aucune carte tranche derriere : cette face ne porte que l'ecran, l'afficheur, le transport et le chemin audio de sortie.", 20, 26, 1.7)
    sh.text("Le volume est un potentiometre PASSIF dans le chemin audio : aucune conversion, aucune perte de resolution.", 20, 32, 1.7)

    sh.place("Conn_01x04", 40, 60, value="Audio depuis le fond de panier",
             nets={1: "LINE_L", 2: "LINE_R", 3: "AGND", 4: "+5V"})

    sh.place("Potentiometer", 130, 60, value="A10K piste A (volume G)",
             nets={1: "LINE_L", 2: "VOL_L", 3: "AGND"})
    sh.place("Potentiometer", 130, 100, value="A10K piste B (volume D)",
             nets={1: "LINE_R", 2: "VOL_R", 3: "AGND"})
    sh.text("Potentiometre stereo : les deux pistes sont solidaires du meme axe.", 105, 128, 1.5)

    sh.place("Conn_01x08", 250, 70, value="Module ampli casque 5V masse commune, entree AC 10k min (a qualifier)",
             nets={1: "+5V", 2: "AGND", 3: "HP_IN_L", 4: "HP_IN_R",
                   5: "HP_L", 6: "HP_R", 7: "AGND", 8: "-"})
    sh.two_pin("C",0,0,"2.2uF film","VOL_L","HP_IN_L")
    sh.two_pin("C",0,0,"2.2uF film","VOL_R","HP_IN_R")
    sh.two_pin("C", 250, 120, "100nF", "+5V", "AGND")
    sh.two_pin("CP", 275, 120, "10uF", "+5V", "AGND")

    sh.place("Jack_635_Stereo", 380, 60, value="Sortie casque",
             nets={1: "HP_L", 2: "HP_R", 3: "AGND"})
    sh.place("Jack_635_Stereo", 380, 100, value="Sortie ligne L TS (ring non cable)",
             nets={1: "LINE_OUT_L", 2: "-", 3: "AGND"})
    sh.place("Jack_635_Stereo", 380, 140, value="Sortie ligne R TS (ring non cable)",
             nets={1: "LINE_OUT_R", 2: "-", 3: "AGND"})
    for ch in ("L","R"):
        sh.two_pin("C",0,0,"2.2uF film","VOL_"+ch,"LINE_AC_"+ch)
        sh.two_pin("R",0,0,"100R","LINE_AC_"+ch,"LINE_OUT_"+ch)
        sh.two_pin("R",0,0,"100k","LINE_OUT_"+ch,"AGND")
    sh.text("Les sorties ligne sont prises APRES le volume : un seul reglage pour tout.", 355, 168, 1.5)

    # Un net unique nomme SOFT_BUS ne pouvait evidemment pas porter sept
    # poussoirs : chacun a desormais sa ligne vers le registre UI.
    sh.place("Conn_01x12", 40, 180, value="Encodeur et transport vers fond de panier",
             nets={1: "ENC_A", 2: "ENC_B", 3: "ENC_SW", 4: "KEY1", 5: "KEY2", 6: "KEY3",
                   7: "KEY4", 8: "KEY5", 9: "KEY6", 10: "KEY7",
                   11: "+3V3_DIGI", 12: "DGND"},
             notes="Encodeur et soft keys sont lus par le registre 74HC165 UI du fond de panier")
    sh.place("RotaryEncoder_EC11", 40, 250, value="EC11 (Nav)",
             nets={1: "ENC_A", 2: "DGND", 3: "ENC_B", 4: "ENC_SW", 5: "DGND"})
    for i, lab in enumerate(["Run", "Stop", "Rec", "Page", "Shift", "F1", "F2"]):
        sh.place("SW_Push", 140 + (i % 4) * 60, 250 + (i // 4) * 26,
                 value=lab, nets={1: "KEY%d" % (i + 1), 2: "DGND"})
    sh.text("Sept touches sur D1..D7 du registre UI, le poussoir d'encodeur sur D0 : l'octet est plein.",
            40, 305, 1.5)
    sh.text("Tirages et anti-rebond cote fond de panier, au plus pres des entrees du 74HC165.",
            40, 311, 1.5)

    sh.place("Conn_01x12", 40, 330, value="Afficheur 4 digits vers carte sequenceur",
             nets={1: "DIG0", 2: "DIG1", 3: "DIG2", 4: "DIG3", 5: "SEG_A", 6: "SEG_B",
                   7: "SEG_C", 8: "SEG_D", 9: "SEG_E", 10: "SEG_F", 11: "SEG_G", 12: "SEG_DP"})
    sh.place("Conn_UART_Sunton", 250, 200, value="Ecran Sunton 7 pouces",
             nets={1: "+5V", 2: "UART_TX", 3: "UART_RX", 4: "DGND"},
             notes="Decoupe 154,2 x 85,9 mm. Alimentation 5 V dediee, ~0,8 A")

    sh.place("Conn_01x02", 40, 300, value="Entree bloc externe 12V SELV, fuse et anti-inversion externes", nets={1: "V12_IN", 2: "GND_IN"})
    sh.place("SW_Power", 130, 300, value="Interrupteur general",
             nets={1: "V12_IN", 2: "+12V", 3: None, 4: None})
    sh.two_pin("R", 230, 300, "2.2k", "+12V", "PWR_LED_A")
    sh.place("LED", 270, 300, value="LED sous tension", nets={2: "PWR_LED_A", 1: "DGND"})
    sh.place("Conn_01x02", 340, 300, value="Vers buck du fond de panier",
             nets={1: "+12V", 2: "DGND"})

    powers(sh, ["+12V", "+5V", "+3V3_DIGI", "AGND", "DGND"], 60, 350)
    sh.save(os.path.join(OUT, "face_maitre", "face_maitre.kicad_sch"))
    return sh


# ==================================================== 3ter. CARTE USB LAUNCHPAD
def usb_launchpad():
    sh = Sheet("Carte USB Host Launchpad Mini MK1/MK2", paper="A4")
    sh.text("CARTE USB HOST LAUNCHPAD MINI MK1/MK2", 20, 18, 3.0, True)
    sh.text("La paire D-/D+ arrive du fond de panier après les résistances 22 ohms placées près de l'ESP32-S3.", 20, 26, 1.6)
    sh.text("La protection ESD et le réservoir VBUS sont placés au plus près du connecteur USB-A.", 20, 32, 1.6)

    sh.place("Conn_01x06", 45, 85, value="Depuis fond de panier",
             nets={1:"+5V", 2:"DGND", 3:"USB_DM_HOST", 4:"USB_DP_HOST",
                   5:"USB_VBUS_EN", 6:"USB_OC_N"})

    sh.place("TPS2051B", 170, 72, value="TPS2051B",
             nets={5:"+5V", 4:"USB_VBUS_EN", 1:"+5V_USB", 3:"USB_OC_N", 2:"DGND"},
             notes="Limitation nominale 500 mA, coupure thermique et court-circuit.")
    sh.two_pin("R", 125, 112, "100k", "USB_VBUS_EN", "DGND")
    # /OC pull-up on backplane (3.3 V not distributed on this board).
    sh.two_pin("C", 135, 48, "100nF", "+5V", "DGND")
    sh.two_pin("C", 225, 48, "100nF", "+5V_USB", "DGND")
    sh.two_pin("CP", 260, 48, "120uF 10V low-ESR", "+5V_USB", "DGND")

    sh.place("USBLC6-2SC6", 315, 92, value="USBLC6-2SC6",
             nets={1:"USB_DM_PORT", 6:"USB_DM_HOST", 3:"USB_DP_PORT", 4:"USB_DP_HOST",
                   5:"+5V_USB", 2:"DGND"},
             notes="Pinout ST : 1/6 I/O1, 2 GND, 3/4 I/O2, 5 VBUS.")
    sh.place("USB_A_Host", 405, 90, value="USB-A HOST LAUNCHPAD",
             nets={1:"+5V_USB", 2:"USB_DM_PORT", 3:"USB_DP_PORT", 4:"DGND",
                   5:"USB_SHIELD", 6:"USB_SHIELD"},
             notes="Vérifier l'empreinte avec la référence mécanique réellement achetée.")
    sh.two_pin("R", 405, 145, "1M", "USB_SHIELD", "DGND")
    sh.two_pin("C", 445, 145, "1nF", "USB_SHIELD", "DGND")

    sh.text("GPIO42 est câblé vers l UART RX de la carte LOOPER. Aucun GPIO libre.", 40, 220, 1.6)
    sh.text("Ne jamais injecter un VBUS externe : cette prise USB-A est exclusivement hôte.", 40, 228, 1.6)
    powers(sh, ["+5V", "+3V3_DIGI", "DGND"], 300, 220)
    sh.save(os.path.join(OUT, "usb_launchpad", "usb_launchpad.kicad_sch"))
    return sh


# ================================================== 3quater. CARTE ANALOGIQUE
def analogique():
    from filtre_rc2 import build
    return build()

# CV I/O: prototype schematic; no safety certification or PCB approval.
def cvio():
    from kigen import PARTS,part
    # Standard quad op-amp pinout (SOIC-14).
    for name in ("TLV9004IDR","OPA4197IDR"):
        d=PARTS["TL074"];part(name,"U",name,d["fp"],d["pins"],width=20.32)
    part("REF3312","U","Reference 1.25V", "",[(1,"VIN","power_in","L"),(2,"GND","power_in","B"),(3,"VOUT","output","R")],width=12.7)
    sh=Sheet("CV I/O +/-5V - prototype, calibration et protection a qualifier")
    sh.place("Conn_01x08",0,0,value="Backplane CVIO",nets={1:"+3V3_DIGI",2:None,3:"GND",4:"SPI_SCLK",5:"SPI_MOSI",6:"CS0_N",7:"CS1_N",8:"+12V"})
    sh.place("Conn_01x03",0,0,value="Module externe +/-12V 3W minimum (a qualifier)",nets={1:"+12VA",2:"GND",3:"-12VA"})
    sh.place("Conn_01x02",0,0,value="Alimentation entree module symetrique",nets={1:"+12V",2:"GND"})
    sh.place("Conn_01x06",0,0,value="Vers ADC direct CH1-4",nets={1:"CV_ADC0",2:"CV_ADC1",3:"CV_ADC2",4:"CV_ADC3",5:"GND",6:"+3V3_PATCH"})
    for n in ("+12VA","-12VA"):
        sh.two_pin("C",0,0,"100nF 50V",n,"GND")
        sh.two_pin("CP",0,0,"22uF 25V",*( (n,"GND") if n.startswith('+') else ("GND",n)))
    # 1.25V low-impedance reference as connector module; physical IC pinout not assumed.
    sh.place("Conn_01x03",0,0,value="Module reference 1.250V precision (REF3312 candidat)",nets={1:"+3V3_PATCH",2:"GND",3:"REF_1V25"})
    sh.two_pin("C",0,0,"100nF","REF_1V25","GND")
    sh.two_pin("R",0,0,"1k","+3V3_PATCH","GND") # limited shunt current from 4 CV inputs
    for chip in range(2):
        sh.place("MCP4822",0,0,value="MCP4822-E/SN gain x1",nets={1:"+3V3_DIGI",2:"CS%d_N"%chip,3:"SPI_SCLK",4:"SPI_MOSI",5:"GND",7:"GND",8:"DAC%d"%(chip*2),6:"DAC%d"%(chip*2+1)})
        sh.two_pin("R",0,0,"10k","CS%d_N"%chip,"+3V3_DIGI")
        sh.two_pin("C",0,0,"100nF","+3V3_DIGI","GND")
    ip={4:"+3V3_PATCH",11:"GND"};op={4:"+12VA",11:"-12VA"}
    for i,(out,minus,plus) in enumerate([(1,2,3),(7,6,5),(8,9,10),(14,13,12)]):
        j="CV_IN%d"%i;n="CV_SUM%d"%i;a="CV_BUF%d"%i;o="CV_BUFOUT%d"%i;neg="CV_NEG%d"%i
        sh.place("Jack_Mono_Switch",0,0,value="CV IN %s"%"ABCD"[i],nets={1:j,2:"GND",3:"GND"})
        for val,src in [("100k 0.1%",j),("60.0k 0.1%","+3V3_PATCH"),("150k 0.1%","GND")]:sh.two_pin("R",0,0,val,src,n)
        sh.place("BAT54S",0,0,nets={1:"GND",3:n,2:"+3V3_PATCH"})
        sh.two_pin("C",0,0,"1nF C0G",n,"GND")
        ip.update({out:a,minus:a,plus:n});sh.two_pin("R",0,0,"100R",a,"CV_ADC%d"%i);sh.two_pin("C",0,0,"1nF","CV_ADC%d"%i,"GND")
        op.update({out:o,minus:neg,plus:"DAC%d"%i})
        sh.two_pin("R",0,0,"40.0k 0.1%","CV_OUT%d"%i,neg);sh.two_pin("R",0,0,"10.0k 0.1%",neg,"REF_1V25")
        sh.two_pin("C",0,0,"47pF C0G (a qualifier)",o,neg)
        sh.two_pin("R",0,0,"1k",o,"CV_OUT%d"%i)
        sh.place("Jack_Mono_Switch",0,0,value="CV OUT %s"%"ABCD"[i],nets={1:"CV_OUT%d"%i,2:"GND",3:None})
    sh.place("TLV9004IDR",0,0,nets=ip);sh.place("OPA4197IDR",0,0,nets=op);sh.two_pin("C",0,0,"100nF","+3V3_PATCH","GND")
    sh.text("ADC = 0.3*Vin + 1.65V nominal, DAC out = 5*VDAC - 5V. Calibration avec charge reelle. Sorties a deconnecter au boot.",0,0)
    sh.text("Sorties 1k serie avec sense DC au jack; compensation 47pF a verifier sous charge capacitive. Ne pas connecter avant qualification.",0,0)
    sh.save(os.path.join(OUT,"cvio","cvio.kicad_sch"));return sh

# LOOPER: actual signal path and module harness, bench prototype, not a released PCB.
def looper():
    from kigen import part,PARTS,conn
    part("PCM1808PW","U","ADC audio stereo 24-bit", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",[(1,"VREF","passive","L"),(2,"AGND","power_in","B"),(3,"VCC","power_in","T"),(4,"VDD","power_in","T"),(5,"DGND","power_in","B"),(6,"SCKI","input","L"),(7,"LRCK","output","R"),(8,"BCK","output","R"),(9,"DOUT","output","R"),(10,"MD0","input","L"),(11,"MD1","input","L"),(12,"FMT","input","L"),(13,"VINL","passive","L"),(14,"VINR","passive","L")],width=20.32)
    d=PARTS["TL074"];part("OPA4197IDR","U","Quad precision audio mixer",d["fp"],d["pins"],width=20.32)
    sh=Sheet("LOOPER PGA2350 - prototype module clock + audio + mix dry/wet")
    sh.place("Conn_01x04",0,0,value="Depuis backplane commande",nets={1:"+5V",2:"GND",3:"UART_RX",4:None})
    sh.place("Conn_01x04",0,0,value="Depuis DAC principal (dry)",nets={1:"DRY_L",2:"DRY_R",3:"GND",4:"+5V"})
    sh.place("Conn_01x04",0,0,value="Vers face maitre (mix)",nets={1:"MIX_L",2:"MIX_R",3:"GND",4:"+5V"})
    sh.place("Conn_01x03",0,0,value="Alim analogique externe +/-12V",nets={1:"+12VA",2:"GND",3:"-12VA"})
    sh.place("Conn_01x03",0,0,value="Regulateur local 5V -> 3V3 (module)",nets={1:"+5V",2:"GND",3:"+3V3_DIGI"})
    sh.place("Conn_01x04",0,0,value="Oscillateur CMOS 12.288 MHz 3V3 (module)",nets={1:"+3V3_DIGI",2:"GND",3:"MCLK",4:"+3V3_DIGI"})
    sh.two_pin("C",0,0,"100nF","+3V3_DIGI","GND")
    sh.place("PCM1808PW",0,0,nets={1:"ADC_VREF",2:"GND",3:"+5V",4:"+3V3_DIGI",5:"GND",6:"MCLK",7:"LRCK",8:"BCK",9:"ADC_DOUT",10:"MD0",11:"MD1",12:"FMT",13:"ADC_L",14:"ADC_R"})
    for n,r in [("MD0","+3V3_DIGI"),("MD1","+3V3_DIGI"),("FMT","GND")]:sh.two_pin("R",0,0,"10k",n,r)
    for rail in ("+5V","+3V3_DIGI"):
        sh.two_pin("C",0,0,"100nF",rail,"GND");sh.two_pin("CP",0,0,"10uF",rail,"GND")
    sh.two_pin("CP",0,0,"10uF","ADC_VREF","GND")
    sh.two_pin("C",0,0,"100nF","ADC_VREF","GND")
    # stereo input attenuation then digital mono downmix; 22k/18k divider, <=1.34 Vpeak at 2.1 Vrms.
    for ch in ("L","R"):
        sh.two_pin("R",0,0,"22k 1%","DRY_"+ch,"ATT_"+ch);sh.two_pin("R",0,0,"18k 1%","ATT_"+ch,"GND")
        sh.two_pin("C",0,0,"220pF C0G","ATT_"+ch,"GND");sh.two_pin("C",0,0,"2.2uF film","ATT_"+ch,"ADC_"+ch)
    sh.place("Conn_PCM5102A",0,0,value="PCM5102A module wet (VIN exact a qualifier)",nets={1:"+3V3_DIGI",2:"GND",3:"LRCK",4:"DAC_DIN",5:"BCK",6:"GND",7:"GND",8:"GND",9:"DAC_XSMT",10:"GND",11:"WET_L",12:"WET_R"})
    sh.two_pin("R",0,0,"10k","DAC_XSMT","+3V3_DIGI")
    sh.place("Conn_01x08",0,0,value="PGA2350 harness: 5V, GND, GP5, GP16, GP17, GP18, GP19, GND",nets={1:"+5V",2:"GND",3:"UART_RX",4:"BCK",5:"LRCK",6:"ADC_DOUT",7:"DAC_DIN",8:"GND"})
    sh.place("Conn_01x08",0,0,value="PGA2350 TFT: GP24,25,26,27,28,29 + 5V/GND (module)",nets={1:"TFT_DC",2:"TFT_CS",3:"TFT_SCK",4:"TFT_MOSI",5:"TFT_RST",6:"TFT_BL",7:"+5V",8:"GND"})
    sh.place("Conn_01x08",0,0,value="TFT module ST7796S harness",nets={1:"TFT_DC",2:"TFT_CS",3:"TFT_SCK",4:"TFT_MOSI",5:"TFT_RST",6:"TFT_BL",7:"+5V",8:"GND"})
    sh.place("Conn_01x10",0,0,value="PGA2350 LEDs GP6/7/10/11/12/13/14/15",nets={**{i+1:"LED_%d"%i for i in range(8)},9:"GND",10:"GND"})
    for i in range(8):
        sh.two_pin("R",0,0,"1k","LED_%d"%i,"LED_A%d"%i);sh.place("LED",0,0,value="LED piste %d %s"%(i//2+1,"REC" if i%2 else "PLAY"),nets={1:"GND",2:"LED_A%d"%i})
    op={4:"+12VA",11:"-12VA"}
    for ch,(o1,m1,p1,o2,m2,p2) in [("L",(1,2,3,7,6,5)),("R",(8,9,10,14,13,12))]:
        su="SUM_"+ch;iv="INV_"+ch;nn="INV_N_"+ch;mo="MIX_BUF_"+ch
        op.update({o1:iv,m1:su,p1:"GND",o2:mo,m2:nn,p2:"GND"})
        for n in ("DRY_"+ch,"WET_"+ch):sh.two_pin("R",0,0,"22k 1%",n,su)
        sh.two_pin("R",0,0,"11k 1%",iv,su);sh.two_pin("R",0,0,"22k 1%",iv,nn);sh.two_pin("R",0,0,"22k 1%",mo,nn);sh.two_pin("R",0,0,"100R",mo,"MIX_"+ch)
    sh.place("OPA4197IDR",0,0,nets=op)
    for n in ("+12VA","-12VA"):sh.two_pin("C",0,0,"100nF",n,"GND")
    sh.text("PCM1808 master MD0=MD1=1, FMT=0, MCLK=12.288MHz, BCLK=3.072MHz, LRCK=48kHz; 2 slots 32 bits / 24 bits utiles.",0,0)
    sh.text("Mixer sortie = 0.5*dry + 0.5*wet. Bypass materiel: brancher DAC principal directement a face maitre si LOOPER absent.",0,0)
    sh.text("PIO cible non compile dans cet environnement; valider horloges, alimentation, modules et charge au banc avant PCB.",0,0)
    sh.save(os.path.join(OUT,"looper_rp2350","looper_rp2350.kicad_sch"));return sh

# ======================================================== 4. CARTE SEQUENCEUR
def sequenceur():
    sh = Sheet("Sequenceur - MAX7219, afficheur 4 digits, 16 LED de pas", paper="A2")
    sh.text("CARTE SEQUENCEUR / AFFICHEUR", 20, 18, 3.0, True)
    sh.text("Le MAX7219 est alimente en 5 V et exige VIH = 3,5 V : le 74AHCT125 est obligatoire, pas optionnel.", 20, 26, 1.6)

    sh.place("Conn_01x05", 40, 70, value="Depuis fond de panier",
             nets={1: "+5V", 2: "MAX_DIN_3V3", 3: "MAX_CLK_3V3", 4: "MAX_LOAD_3V3", 5: "DGND"})

    sh.place("74AHCT125", 150, 80, value="74AHCT125",
             nets={1: "DGND", 2: "MAX_DIN_3V3", 3: "MAX_DIN_5V",
                   4: "DGND", 5: "MAX_CLK_3V3", 6: "MAX_CLK_5V",
                   10: "DGND", 9: "MAX_LOAD_3V3", 8: "MAX_LOAD_5V",
                   13: "+5V", 12: "DGND", 11: "-",
                   14: "+5V", 7: "DGND"},
             notes="4e canal : entree 4A a la masse et /4OE au +5 V. Jamais flottant.")
    sh.two_pin("C", 150, 140, "100nF", "+5V", "DGND")

    seg = {20: "+5V", 4: "DGND", 9: "DGND",
           1: "MAX_DIN_5V", 13: "MAX_CLK_5V", 12: "MAX_LOAD_5V", 24: "-", 18: "ISET"}
    for i, s in enumerate(["A", "B", "C", "D", "E", "F", "G", "DP"]):
        seg[[14, 16, 19, 23, 21, 15, 17, 22][i]] = "SEG_%s" % s
    for i in range(8):
        seg[[2, 11, 6, 7, 3, 10, 5, 8][i]] = "DIG%d" % i
    sh.place("MAX7219", 300, 100, value="MAX7219", nets=seg,
             notes="DOUT (5 V) non connectee : ne jamais la renvoyer vers l'ESP32")
    sh.two_pin("R", 300, 195, "28.0k 1%", "ISET", "+5V", reference="RSET")
    sh.text("RSET = 28,0 k => ~15 mA crete par segment. Minimum absolu 9,53 k (40 mA).", 265, 210, 1.5)
    sh.text("A recalculer d'apres la tension directe reelle de l'afficheur retenu.", 265, 216, 1.5)
    sh.two_pin("C", 300, 230, "100nF", "+5V", "DGND")
    sh.two_pin("CP", 330, 230, "10uF", "+5V", "DGND")

    # DIG4 et DIG5 pilotent les 16 LED de pas du sequenceur (8 par tranche).
    # Les anodes sont les memes lignes SEG_* que l'afficheur : le MAX7219
    # multiplexe, une seule ligne DIG est active a la fois.
    for k, dg in ((0, "DIG4"), (1, "DIG5")):
        sh.place("Conn_01x10", 470 + k * 130, 260,
                 value="LED de pas %d-%d (vers SEQ %s)" % (k * 8 + 1, k * 8 + 8, "AB"[k]),
                 nets={1: "SEG_A", 2: "SEG_B", 3: "SEG_C", 4: "SEG_D", 5: "SEG_E",
                       6: "SEG_F", 7: "SEG_G", 8: "SEG_DP", 9: dg, 10: dg})
    sh.text("Les LED de pas sont sur le MAX7219, PAS sur les 74HC595 des tranches :", 440, 320, 1.6)
    sh.text("un 74HC595 de tranche est deja entierement pris le 74HC165 de chaque tranche SEQ est entierement pris", 440, 326, 1.5)
    sh.text("par les 8 poussoirs de pas : il ne reste rien pour piloter des LED de ce cote.", 440, 332, 1.5)
    sh.text("DIG6 et DIG7 restent libres : 16 LED supplementaires possibles.", 440, 338, 1.5)

    disp = {1: "DIG0", 2: "DIG1", 3: "DIG2", 4: "DIG3"}
    for i, s in enumerate(["A", "B", "C", "D", "E", "F", "G", "DP"]):
        disp[5 + i] = "SEG_%s" % s
    sh.place("Conn_Display_7Seg", 470, 110, value="Afficheur 4 digits cathode commune", nets=disp,
             notes="VERIFIER le brochage exact de l'afficheur retenu : il varie d'une reference a l'autre.")
    sh.text("DIG0..DIG3 = afficheur, DIG4/DIG5 = 16 LED de pas, DIG6/DIG7 en reserve.", 440, 200, 1.5)

    powers(sh, ["+5V", "DGND"], 60, 250)
    sh.save(os.path.join(OUT, "sequenceur", "sequenceur.kicad_sch"))
    return sh


PRO = """{
  "board": {"design_settings": {}},
  "boards": [],
  "cvpcb": {"equivalence_files": []},
  "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
  "meta": {"filename": "%s.kicad_pro", "version": 1},
  "net_settings": {"classes": [{"bus_width": 12, "clearance": 0.2, "diff_pair_gap": 0.25,
      "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3,
      "microvia_drill": 0.1, "name": "Default", "pcb_color": "rgba(0, 0, 0, 0.000)",
      "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": 0.25, "via_diameter": 0.8,
      "via_drill": 0.4, "wire_width": 6}], "meta": {"version": 3}, "net_colors": null},
  "pcbnew": {"page_layout_descr_file": ""},
  "schematic": {"annotate_start_num": 0, "drawing": {"default_line_thickness": 6.0,
      "default_text_size": 50.0, "field_names": [], "intersheets_ref_show": false,
      "label_size_ratio": 0.375, "pin_symbol_size": 25.0, "text_offset_ratio": 0.15},
    "legacy_lib_dir": "", "legacy_lib_list": [], "meta": {"version": 1},
    "net_format_name": "", "page_layout_descr_file": "", "plot_directory": "",
    "spice_current_sheet_as_root": false, "spice_external_command": "spice \\"%%I\\"",
    "spice_model_current_sheet_as_root": true, "spice_save_all_currents": false,
    "subpart_first_id": 65, "subpart_id_separator": 0},
  "sheets": [], "text_variables": {}
}
"""

if __name__ == "__main__":
    for sub in ["tranche", "backplane", "facade_patch", "face_maitre",
                "usb_launchpad", "carte_analogique", "sequenceur"]:
        os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    for fn, sub in [(tranche, "tranche"), (backplane, "backplane"),
                    (facade, "facade_patch"), (maitre, "face_maitre"),
                    (usb_launchpad, "usb_launchpad"),
                    (analogique, "carte_analogique"), (sequenceur, "sequenceur"), (cvio,"cvio"), (looper,"looper_rp2350")]:
        sh = fn()
        with open(os.path.join(OUT, sub, sub + ".kicad_pro"), "w") as f:
            f.write(PRO % sub)
        print(sub, "->", len(sh.sch.schematicSymbols), "symboles,",
              len(sh.sch.labels), "etiquettes")

    # Validation structurelle obligatoire après la génération.
    import subprocess, sys
    validator = os.path.join(os.path.dirname(__file__), "validate_kicad.py")
    subprocess.run([sys.executable, validator, "--root", os.path.dirname(os.path.dirname(__file__))],
                   check=True)
