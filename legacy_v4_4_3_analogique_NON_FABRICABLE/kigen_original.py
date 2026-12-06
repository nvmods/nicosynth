# -*- coding: utf-8 -*-
"""Générateur de schémas KiCad pour le synthé modulaire à patch matriciel V4.4.3.

Les symboles sont définis ici et EMBARQUÉS dans chaque .kicad_sch : les fichiers
s'ouvrent sur n'importe quelle installation KiCad sans bibliothèque externe.

Style : chaque broche porte un moignon de fil de 2,54 mm terminé par une
étiquette de net. Aucun fil long entre symboles. C'est le style habituel des
cartes numériques denses, et c'est ce qui rend la génération fiable.
"""
import uuid as _uuid
from kiutils.schematic import Schematic
from kiutils.symbol import Symbol, SymbolPin
from kiutils.items.schitems import (SchematicSymbol, LocalLabel, Connection,
                                    NoConnect, SymbolInstance, Text)
from kiutils.items.common import (Position, Property, Effects, Font, Stroke, Justify,
                                  PageSettings, TitleBlock)
from kiutils.items.syitems import SyRect, Fill

MM = 2.54
def U(): return str(_uuid.uuid4())
def eff(size=1.27, justify=None, hide=False):
    e = Effects(font=Font(height=size, width=size))
    if justify: e.justify = Justify(horizontally=justify)
    e.hide = hide
    return e

# ---------------------------------------------------------------- bibliothèque
# side: 'L' (broche à gauche du corps), 'R', 'T' (haut), 'B' (bas)
# etype: input output bidirectional power_in power_out passive open_collector
#        tri_state unspecified no_connect
PARTS = {}
def part(name, ref, desc, fp, pins, width=None, datasheet=""):
    PARTS[name] = dict(ref=ref, desc=desc, fp=fp, pins=pins, width=width, ds=datasheet)

part("CD74HC4067", "U", "MUX/DEMUX analogique 16 vers 1", "Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm", [
    (1,"COM","passive","L"),
    (10,"S0","input","L"),(11,"S1","input","L"),(14,"S2","input","L"),(13,"S3","input","L"),
    (15,"~{E}","input","L"),
    (9,"I0","passive","R"),(8,"I1","passive","R"),(7,"I2","passive","R"),(6,"I3","passive","R"),
    (5,"I4","passive","R"),(4,"I5","passive","R"),(3,"I6","passive","R"),(2,"I7","passive","R"),
    (23,"I8","passive","R"),(22,"I9","passive","R"),(21,"I10","passive","R"),(20,"I11","passive","R"),
    (19,"I12","passive","R"),(18,"I13","passive","R"),(17,"I14","passive","R"),(16,"I15","passive","R"),
    (24,"VCC","power_in","T"),(12,"GND","power_in","B")], width=15.24)

part("MCP3208", "U", "ADC SPI 12 bits 8 canaux", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", [
    (1,"CH0","passive","L"),(2,"CH1","passive","L"),(3,"CH2","passive","L"),(4,"CH3","passive","L"),
    (5,"CH4","passive","L"),(6,"CH5","passive","L"),(7,"CH6","passive","L"),(8,"CH7","passive","L"),
    (10,"~{CS}/SHDN","input","R"),(11,"DIN","input","R"),(12,"DOUT","output","R"),(13,"CLK","input","R"),
    (15,"VREF","passive","R"),
    (16,"VDD","power_in","T"),(9,"DGND","power_in","B"),(14,"AGND","power_in","B")], width=17.78)

part("74HC165", "U", "Registre à décalage parallèle -> série", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", [
    (11,"D0","input","L"),(12,"D1","input","L"),(13,"D2","input","L"),(14,"D3","input","L"),
    (3,"D4","input","L"),(4,"D5","input","L"),(5,"D6","input","L"),(6,"D7","input","L"),
    (10,"DS","input","L"),(1,"~{PL}","input","L"),(2,"CP","input","L"),(15,"~{CE}","input","L"),
    (9,"Q7","output","R"),(7,"~{Q7}","output","R"),
    (16,"VCC","power_in","T"),(8,"GND","power_in","B")], width=15.24)

part("74HCS165", "U", "Registre parallèle -> série à entrées Schmitt", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", [
    (11,"D0","input","L"),(12,"D1","input","L"),(13,"D2","input","L"),(14,"D3","input","L"),
    (3,"D4","input","L"),(4,"D5","input","L"),(5,"D6","input","L"),(6,"D7","input","L"),
    (10,"DS","input","L"),(1,"~{PL}","input","L"),(2,"CP","input","L"),(15,"~{CE}","input","L"),
    (9,"Q7","output","R"),(7,"~{Q7}","output","R"),
    (16,"VCC","power_in","T"),(8,"GND","power_in","B")], width=15.24)

part("74HC595", "U", "Registre à décalage série -> parallèle", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", [
    (14,"SER","input","L"),(11,"SRCLK","input","L"),(12,"RCLK","input","L"),
    (10,"~{SRCLR}","input","L"),(13,"~{OE}","input","L"),
    (15,"QA","tri_state","R"),(1,"QB","tri_state","R"),(2,"QC","tri_state","R"),(3,"QD","tri_state","R"),
    (4,"QE","tri_state","R"),(5,"QF","tri_state","R"),(6,"QG","tri_state","R"),(7,"QH","tri_state","R"),
    (9,"QH'","output","R"),
    (16,"VCC","power_in","T"),(8,"GND","power_in","B")], width=15.24)

part("74AHCT125", "U", "Quadruple buffer 3 états, translation 3V3 -> 5V",
     "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", [
    (1,"~{1OE}","input","L"),(2,"1A","input","L"),(4,"~{2OE}","input","L"),(5,"2A","input","L"),
    (10,"~{3OE}","input","L"),(9,"3A","input","L"),(13,"~{4OE}","input","L"),(12,"4A","input","L"),
    (3,"1Y","tri_state","R"),(6,"2Y","tri_state","R"),(8,"3Y","tri_state","R"),(11,"4Y","tri_state","R"),
    (14,"VCC","power_in","T"),(7,"GND","power_in","B")], width=17.78)

part("MAX7219", "U", "Driver 8 digits / 64 LED", "Package_DIP:DIP-24_W7.62mm", [
    (1,"DIN","input","L"),(13,"CLK","input","L"),(12,"LOAD","input","L"),(18,"ISET","passive","L"),
    (24,"DOUT","output","R"),
    (14,"SEG_A","output","R"),(16,"SEG_B","output","R"),(19,"SEG_C","output","R"),(23,"SEG_D","output","R"),
    (21,"SEG_E","output","R"),(15,"SEG_F","output","R"),(17,"SEG_G","output","R"),(22,"SEG_DP","output","R"),
    (2,"DIG0","output","R"),(11,"DIG1","output","R"),(6,"DIG2","output","R"),(7,"DIG3","output","R"),
    (3,"DIG4","output","R"),(10,"DIG5","output","R"),(5,"DIG6","output","R"),(8,"DIG7","output","R"),
    (20,"V+","power_in","T"),(4,"GND","power_in","B"),(9,"GND","power_in","B")], width=20.32)

_S3 = [(1,"GND","power_in","B"),(2,"3V3","power_in","T"),(3,"EN","input","L"),(41,"EPAD","power_in","B"),
       (40,"GND","power_in","B")]
for n,g in [(4,4),(5,5),(6,6),(7,7),(8,15),(9,16),(10,17),(11,18),(12,8),(13,19),(14,20),(15,3),
            (16,46),(17,9),(18,10),(19,11),(20,12),(21,13),(22,14),(23,21),(24,47),(25,48),(26,45),
            (27,0),(28,35),(29,36),(30,37),(31,38),(32,39),(33,40),(34,41),(35,42),(36,44),(37,43),
            (38,2),(39,1)]:
    _S3.append((n, "IO%d" % g, "bidirectional", "L" if n <= 22 else "R"))
part("ESP32-S3-WROOM-1", "U", "Module ESP32-S3 N16R8 (PSRAM octale)",
     "RF_Module:ESP32-S2-WROVER", _S3, width=27.94)

part("2N7002", "Q", "MOSFET canal N logique", "Package_TO_SOT_SMD:SOT-23", [
    (1,"G","input","L"),(3,"D","passive","T"),(2,"S","passive","B")], width=7.62)

part("D_1N4148W", "D", "Diode de commutation faible fuite", "Diode_SMD:D_SOD-123", [
    (1,"K","passive","R"),(2,"A","passive","L")], width=5.08)

part("BAT54S", "D", "Double diode Schottky série de clamp", "Package_TO_SOT_SMD:SOT-23", [
    (1,"A1","passive","L"),(2,"K2","passive","R"),(3,"K1/A2","passive","L")], width=7.62)

part("R", "R", "Résistance", "Resistor_SMD:R_0805_2012Metric", [
    (1,"~","passive","L"),(2,"~","passive","R")], width=5.08)

part("C", "C", "Condensateur", "Capacitor_SMD:C_0805_2012Metric", [
    (1,"~","passive","L"),(2,"~","passive","R")], width=5.08)

part("CP", "C", "Condensateur polarisé", "Capacitor_SMD:CP_Elec_5x5.8", [
    (1,"+","passive","L"),(2,"-","passive","R")], width=5.08)

part("L_Ferrite", "FB", "Perle de ferrite", "Inductor_SMD:L_0805_2012Metric", [
    (1,"~","passive","L"),(2,"~","passive","R")], width=5.08)

part("LED", "D", "LED", "LED_SMD:LED_0805_2012Metric", [
    (2,"A","passive","L"),(1,"K","passive","R")], width=5.08)

part("LDO_3V3", "U", "Régulateur linéaire faible bruit 3,3 V",
     "Package_TO_SOT_SMD:SOT-223-3_TabPin2", [
    (1,"IN","power_in","L"),(3,"OUT","power_out","R"),(2,"GND","power_in","B")], width=12.7)

part("SW_Push", "SW", "Poussoir", "Button_Switch_SMD:SW_SPST_TL3342", [
    (1,"1","passive","L"),(2,"2","passive","R")], width=5.08)

part("RotaryEncoder_EC11", "SW", "Encodeur rotatif avec poussoir",
     "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm", [
    (1,"A","passive","L"),(2,"C","passive","L"),(3,"B","passive","L"),
    (4,"S1","passive","R"),(5,"S2","passive","R")], width=12.7)

part("Potentiometer", "RV", "Potentiomètre linéaire 10 k", "Potentiometer_THT:Potentiometer_Alps_RK097_Single_Vertical", [
    (1,"1","passive","L"),(3,"3","passive","R"),(2,"2","passive","T")], width=7.62)

part("Jack_Mono_Switch", "J", "Jack 3,5 mm mono à contact de rupture (PJ-301M-12)",
     "Connector_Audio:Jack_3.5mm_CUI_SJ1-3523N_Horizontal", [
    (1,"T","passive","R"),(2,"S","passive","B"),(3,"NORM","passive","R")], width=12.7)

# Brochage verifie sur la fiche technique Sound Semiconductor rev. 3.4 :
# 1 MODE / 2,7,10,15 IIN / 3,6,11,14 VC / 4,5,12,13 IOUT / 8 GND / 9 V- / 16 V+
part("SSI2164", "U", "Quad VCA, coeur du filtre a variable d'etat 3 poles",
     "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", [
    (2,"IIN1","passive","L"),(7,"IIN2","passive","L"),
    (10,"IIN3","passive","L"),(15,"IIN4","passive","L"),
    (3,"VC1","input","L"),(6,"VC2","input","L"),
    (11,"VC3","input","L"),(14,"VC4","input","L"),
    (1,"MODE","passive","L"),
    (4,"IOUT1","passive","R"),(5,"IOUT2","passive","R"),
    (12,"IOUT3","passive","R"),(13,"IOUT4","passive","R"),
    (16,"V+","power_in","T"),(9,"V-","power_in","B"),(8,"GND","power_in","B")], width=20.32)

part("MCP4822", "U", "DAC double 12 bits SPI, reference interne 2,048 V",
     "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", [
    (2,"~{CS}","input","L"),(3,"SCK","input","L"),(4,"SDI","input","L"),
    (5,"~{LDAC}","input","L"),
    (8,"VOUTA","output","R"),(6,"VOUTB","output","R"),
    (1,"VDD","power_in","T"),(7,"AVSS","power_in","B")], width=17.78)

part("TL074", "U", "Quadruple amplificateur operationnel JFET",
     "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", [
    (3,"IN1+","input","L"),(2,"IN1-","input","L"),
    (5,"IN2+","input","L"),(6,"IN2-","input","L"),
    (10,"IN3+","input","L"),(9,"IN3-","input","L"),
    (12,"IN4+","input","L"),(13,"IN4-","input","L"),
    (1,"OUT1","output","R"),(7,"OUT2","output","R"),
    (8,"OUT3","output","R"),(14,"OUT4","output","R"),
    (4,"V+","power_in","T"),(11,"V-","power_in","B")], width=17.78)

part("CD4052", "U", "Double multiplexeur analogique 4 vers 1",
     "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", [
    (10,"A","input","L"),(9,"B","input","L"),(6,"~{INH}","input","L"),
    (12,"X0","passive","L"),(14,"X1","passive","L"),
    (15,"X2","passive","L"),(11,"X3","passive","L"),
    (13,"X","passive","R"),(3,"Y","passive","R"),
    (1,"Y0","passive","L"),(5,"Y1","passive","L"),
    (2,"Y2","passive","L"),(4,"Y3","passive","L"),
    (16,"VDD","power_in","T"),(8,"VSS","power_in","B"),(7,"VEE","power_in","B")], width=17.78)

part("DCDC_pm12", "PS", "Convertisseur 12 V -> +/-12 V isole 1 W",
     "Converter_DCDC:Converter_DCDC_TRACO_TMR-1xxx_SMD", [
    (1,"+VIN","power_in","L"),(2,"-VIN","power_in","L"),
    (3,"-VOUT","power_out","R"),(4,"COM","power_out","R"),(5,"+VOUT","power_out","R")],
     width=20.32)

part("Zener", "D", "Diode Zener", "Diode_SMD:D_SOD-123", [
    (1,"K","passive","R"),(2,"A","passive","L")], width=5.08)

part("Jack_635_Stereo", "J", "Jack 6,35 mm stereo",
     "Connector_Audio:Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal", [
    (1,"T","passive","R"),(2,"R","passive","R"),(3,"S","passive","B")], width=12.7)

part("SW_Power", "SW", "Interrupteur secteur bipolaire", "Button_Switch_THT:SW_PUSH_6mm", [
    (1,"L_IN","passive","L"),(2,"L_OUT","passive","R"),
    (3,"N_IN","passive","L"),(4,"N_OUT","passive","R")], width=15.24)


# Alimentation et protection du port USB Host Launchpad.
# TPS2051B SOT-23-5 : 1 OUT, 2 GND, 3 /OC, 4 EN, 5 IN.
part("TPS2051B", "U", "Interrupteur USB high-side limite a 500 mA",
     "Package_TO_SOT_SMD:SOT-23-5", [
    (5,"IN","power_in","L"),(4,"EN","input","L"),
    (1,"OUT","power_out","R"),(3,"~{OC}","open_collector","R"),
    (2,"GND","power_in","B")], width=12.7,
     datasheet="https://www.ti.com/lit/ds/symlink/tps2051b.pdf")

# USBLC6-2SC6 SOT23-6, diagram fonctionnel ST :
# 1/6 = I/O1, 2 = GND, 3/4 = I/O2, 5 = VBUS.
part("USBLC6-2SC6", "U", "Protection ESD faible capacite pour deux lignes USB",
     "Package_TO_SOT_SMD:SOT-23-6", [
    (1,"I/O1_CONN","bidirectional","L"),(3,"I/O2_CONN","bidirectional","L"),
    (6,"I/O1_MCU","bidirectional","R"),(4,"I/O2_MCU","bidirectional","R"),
    (5,"VBUS","power_in","T"),(2,"GND","power_in","B")], width=12.7,
     datasheet="https://www.st.com/resource/en/datasheet/usblc6-2.pdf")

part("USB_A_Host", "J", "Connecteur USB-A femelle Host",
     "Connector_USB:USB_A_Wuerth_614004190021_Horizontal", [
    (1,"VBUS","power_in","L"),(2,"D-","bidirectional","L"),
    (3,"D+","bidirectional","L"),(4,"GND","power_in","L"),
    (5,"SHIELD","passive","R"),(6,"SHIELD","passive","R")], width=15.24)


def conn(name, n, labels=None, fp="Connector_Generic:Conn_01x%02d"):
    pins = []
    for i in range(1, n + 1):
        nm = labels[i - 1] if labels else "Pin_%d" % i
        pins.append((i, nm, "passive", "L" if i <= (n + 1) // 2 else "R"))
    part(name, "J", "Connecteur %d points" % n, fp % n if "%" in fp else fp, pins, width=25.4)

conn("Conn_2x17_IDC", 34, [
    "+5V","DGND","+5V","DGND","SPI_SCLK","DGND","SPI_MOSI","DGND","SPI_MISO","DGND",
    "ADC_CS_N","DGND","MUX_S0","MUX_S1","MUX_S2","MUX_S3","DGND","RESERVE",
    "IO_SHIFT_CLK","SHIFT_PL_N","IN165_SER_IN","IN165_QH_OUT","DGND",
    "RESERVE","SHIFT_LATCH","OUT595_SER_IN","OUT595_QH_OUT","DGND",
    "+3V3_DIGI","DGND","+3V3_ANALOG","AGND","+3V3_ANALOG","AGND"],
    fp="Connector_IDC:IDC-Header_2x17_P2.54mm_Vertical")

conn("Conn_PCM5102A", 12, ["VIN","GND","LRCK","DIN","BCK","SCK","FLT","DEMP","XSMT","FMT","OUTL","OUTR"])
conn("Conn_Buck", 4, ["VIN+","VIN-","VOUT+","VOUT-"])
conn("Conn_UART_Sunton", 4, ["+5V","TX","RX","GND"])
conn("Conn_Display_7Seg", 12, ["DIG1","DIG2","DIG3","DIG4","SEG_A","SEG_B","SEG_C","SEG_D",
                               "SEG_E","SEG_F","SEG_G","SEG_DP"])

for k, n in [("Conn_01x04", 4), ("Conn_01x05", 5), ("Conn_01x06", 6), ("Conn_01x08", 8),
             ("Conn_01x10", 10), ("Conn_01x16", 16), ("Conn_01x18", 18), ("Conn_01x20", 20), ("Conn_01x03", 3), ("Conn_01x02", 2), ("Conn_01x12", 12)]:
    conn(k, n)

# --------------------------------------------------------------- alimentations
POWER = {"+5V": "up", "+3V3_DIGI": "up", "+3V3_PATCH": "up", "+12V": "up",
         "GND": "down", "AGND": "down", "DGND": "down"}
for pname, direction in POWER.items():
    part("PWR_" + pname.replace("+", "p"), "#PWR", "Symbole d'alimentation %s" % pname, "",
         [(1, pname, "power_out", "B" if direction == "up" else "T")], width=0)


def build_lib_symbol(name):
    """Construit le lib_symbol KiCad à partir de la définition PARTS."""
    d = PARTS[name]
    pins = d["pins"]
    left = [p for p in pins if p[3] == "L"]
    right = [p for p in pins if p[3] == "R"]
    top = [p for p in pins if p[3] == "T"]
    bottom = [p for p in pins if p[3] == "B"]
    rows = max(len(left), len(right), 1)
    h = (rows + 1) * MM
    w = d["width"] if d["width"] is not None else 15.24
    is_pwr = name.startswith("PWR_")

    sym = Symbol(libraryNickname="synthe", entryName=name)
    sym.inBom = not is_pwr
    sym.onBoard = not is_pwr
    sym.isPower = is_pwr
    sym.pinNamesOffset = 1.016
    if is_pwr:
        sym.pinNamesHide = True
        sym.hidePinNumbers = True

    for i, (k, v, hide) in enumerate([
            ("Reference", d["ref"], is_pwr), ("Value", name, False),
            ("Footprint", d["fp"], True), ("Datasheet", d["ds"], True),
            ("Description", d["desc"], True)]):
        sym.properties.append(Property(key=k, value=v, id=i,
                                       position=Position(0, h / 2 + MM * (2 + i), 0),
                                       effects=eff(hide=hide)))

    # KiUtils ajoute lui-même le suffixe _<unit>_<style> lors de la sérialisation.
    # entryName doit donc rester le nom de base, sinon on obtient par exemple
    # R_0_1_0_1, que KiCad 9 refuse.
    body = Symbol(libraryNickname=None, entryName=name, unitId=0, styleId=1)
    if not is_pwr:
        body.graphicItems.append(SyRect(
            start=Position(-w / 2, h / 2), end=Position(w / 2, -h / 2),
            stroke=Stroke(width=0.254, type="default"), fill=Fill(type="background")))
    sym.units.append(body)

    unit = Symbol(libraryNickname=None, entryName=name, unitId=1, styleId=1)
    def add(number, pname, etype, x, y, angle):
        unit.pins.append(SymbolPin(
            electricalType=etype, graphicalStyle="line",
            position=Position(x, y, angle), length=MM,
            name=pname, nameEffects=eff(), number=str(number), numberEffects=eff()))
    for i, (num, pname, etype, _) in enumerate(left):
        add(num, pname, etype, -w / 2 - MM, h / 2 - MM * (i + 1), 0)
    for i, (num, pname, etype, _) in enumerate(right):
        add(num, pname, etype, w / 2 + MM, h / 2 - MM * (i + 1), 180)
    for i, (num, pname, etype, _) in enumerate(top):
        add(num, pname, etype, MM * (i * 2 - (len(top) - 1)), h / 2 + MM, 270)
    for i, (num, pname, etype, _) in enumerate(bottom):
        add(num, pname, etype, MM * (i * 2 - (len(bottom) - 1)), -h / 2 - MM, 90)
    sym.units.append(unit)
    return sym, w, h, left, right, top, bottom


class Sheet:
    """Feuille de schéma en construction."""
    def __init__(self, title, rev="V4.4.3", company="Synthé modulaire à patch matriciel",
                 paper="A2"):
        self.sch = Schematic()
        self.sch.version = 20211014          # format KiCad 6, ouvert nativement par KiCad 7
        self.sch.generator = "synthe_v4_4_3_kicad9_generator"
        self.sch.uuid = U()
        self.sch.paper = PageSettings(paperSize=paper)
        self.sch.titleBlock = TitleBlock(title=title, date="", revision=rev, company=company)
        self.used = {}
        self.counters = {}
        self.project = "synthe_v4_4_3_kicad9"

    def _need(self, name):
        if name not in self.used:
            sym, w, h, l, r, t, b = build_lib_symbol(name)
            self.sch.libSymbols.append(sym)
            self.used[name] = (w, h, l, r, t, b)
        return self.used[name]

    def ref(self, prefix):
        self.counters[prefix] = self.counters.get(prefix, 0) + 1
        return "%s%d" % (prefix, self.counters[prefix])

    def place(self, name, x, y, value=None, reference=None, nets=None, notes=None):
        """Pose un symbole et étiquette chaque broche selon `nets` {pin_number: net}."""
        w, h, left, right, top, bottom = self._need(name)
        d = PARTS[name]
        ref = reference or self.ref(d["ref"])
        val = value if value is not None else name
        s = SchematicSymbol(libraryNickname="synthe", entryName=name,
                            position=Position(x, y, 0), unit=1,
                            inBom=not name.startswith("PWR_"),
                            onBoard=not name.startswith("PWR_"),
                            dnp=False, uuid=U())
        for i, (k, v, hide) in enumerate([
                ("Reference", ref, name.startswith("PWR_")), ("Value", val, False),
                ("Footprint", d["fp"], True), ("Datasheet", d["ds"], True),
                ("Description", d["desc"], True)]):
            s.properties.append(Property(key=k, value=v, id=i,
                                         position=Position(x, y - h / 2 - MM * (2 + i), 0),
                                         effects=eff(hide=hide)))
        self.sch.schematicSymbols.append(s)
        self.sch.symbolInstances.append(SymbolInstance(
            path="/" + s.uuid, reference=ref, unit=1, value=val, footprint=d["fp"]))

        # moignons + étiquettes
        nets = nets or {}
        def stub(num, px, py, direction):
            net = nets.get(num) or nets.get(str(num))
            if net == "-":
                net = None   # broche volontairement inutilisée -> drapeau NC
            dx, dy = {"L": (-MM, 0), "R": (MM, 0), "T": (0, -MM), "B": (0, MM)}[direction]
            if net is None:
                self.sch.noConnects.append(NoConnect(position=Position(px, py), uuid=U()))
                return
            ex, ey = px + dx, py + dy
            self.sch.graphicalItems.append(Connection(
                type="wire", points=[Position(px, py), Position(ex, ey)],
                stroke=Stroke(width=0, type="default"), uuid=U()))
            ang = 0 if direction in ("L", "R") else 90
            just = "right" if direction == "L" else ("left" if direction == "R" else "left")
            self.sch.labels.append(LocalLabel(
                text=net, position=Position(ex, ey, ang),
                effects=eff(1.27, justify=just), uuid=U()))
        for i, (num, pn, et, _) in enumerate(left):
            stub(num, x - w / 2 - 2 * MM, y - h / 2 + MM * (i + 1), "L")
        for i, (num, pn, et, _) in enumerate(right):
            stub(num, x + w / 2 + 2 * MM, y - h / 2 + MM * (i + 1), "R")
        for i, (num, pn, et, _) in enumerate(top):
            stub(num, x + MM * (i * 2 - (len(top) - 1)), y - h / 2 - MM, "T")
        for i, (num, pn, et, _) in enumerate(bottom):
            stub(num, x + MM * (i * 2 - (len(bottom) - 1)), y + h / 2 + MM, "B")
        if notes:
            self.text(notes, x, y + h / 2 + 4 * MM, size=1.1)
        return ref

    def two_pin(self, name, x, y, value, a, b, reference=None, horizontal=True):
        """Composant 2 broches entre les nets a et b."""
        return self.place(name, x, y, value=value, reference=reference, nets={1: a, 2: b})

    def text(self, txt, x, y, size=1.6, bold=False):
        t = Text(text=txt, position=Position(x, y, 0), uuid=U())
        t.effects = eff(size, justify="left")
        t.effects.font.bold = bold
        self.sch.texts.append(t)

    def save(self, path):
        self.sch.to_file(path)
