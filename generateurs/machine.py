# -*- coding: utf-8 -*-
"""Définition canonique de la machine — V4.4.2 LOOPER TFT + CV I/O.

Source unique de vérité : le firmware, les CSV, la BOM, les schémas KiCad et les
faces avant sont tous générés à partir d'ici. Modifier une tranche ici et tout
relancer, plutôt que de corriger cinq fichiers à la main.

Machine autonome avec surface optionnelle Launchpad Mini MK1/MK2 en USB Host.
Le Launchpad pilote les séquenceurs et paramètres mais ne remplace pas encore
une entrée clavier MIDI : cette extension restera une étape ultérieure.
"""

# -------------------------------------------------------------- matrice patch
# Les câbles ne transportent toujours pas l'audio : la source sélectionnée
# tire la pointe du jack à 0 V via un MOSFET en drain ouvert, et les entrées
# 74HCS165 indiquent quelles destinations voient cet état bas.
PATCH_SOURCE_BYTES = 16      # RC4: un registre local / tranche; 4 sorties cablées / carte
PATCH_DEST_BYTES = 16        # RC4: un registre local / tranche; 4 entrées + D4 USB OC sur TR15
PATCH_SETTLE_US = 250

# --------------------------------------------------------------------- sources
# (id, enum firmware, libellé façade, type de signal)
SOURCES = [
    (1,  "Vco1Saw",     "Saw",       "Audio"),
    (2,  "Vco1Pulse",   "Pulse",     "Audio"),
    (3,  "Vco2Saw",     "Saw",       "Audio"),
    (4,  "Vco2Pulse",   "Pulse",     "Audio"),
    (5,  "Noise",       "Noise",     "Audio"),
    (6,  "VcfOut",      "VCF",       "Audio"),
    (7,  "VcaOut",      "VCA",       "Audio"),
    (8,  "DriveOut",    "Drive",     "Audio"),
    (9,  "FxOut",       "FX",        "Audio"),
    (10, "EnvVcf",      "Env VCF",   "Modulation"),
    (11, "EnvVca",      "Env VCA",   "Modulation"),
    (12, "Lfo1",        "LFO 1",     "Modulation"),
    (13, "Lfo2",        "LFO 2",     "Modulation"),
    (14, "SeqCv",       "Seq CV",    "Modulation"),
    (15, "SeqGate",     "Seq Gate",  "Gate"),
    (16, "Velocity",    "Velocity",  "Modulation"),
    (17, "Vco1Sub",     "Sub",       "Audio"),
    (18, "MixOut",      "Mix",       "Audio"),
    (19, "SampleHold",  "S&H",       "Modulation"),
    (20, "RandomOut",   "Random",    "Modulation"),
    (21, "SlewOut",     "Slew",      "Modulation"),
    (22, "AttenAOut",   "Att A",     "Modulation"),
    (23, "AttenBOut",   "Att B",     "Modulation"),
    (24, "CvMixOut",    "CV Mix",    "Modulation"),
    (25, "SeqCv2",      "CV 2",      "Modulation"),
    (26, "SeqGate2",    "Gate 2",    "Gate"),
    (27, "SeqAccent",   "Accent",    "Gate"),
    (28, "ClockOut",    "Clock",     "Gate"),
    (29, "KickOut",     "Kick",      "Audio"),
    (30, "SnareOut",    "Snare",     "Audio"),
    (31, "HatsOut",     "Hats",      "Audio"),
    (32, "PercOut",     "Perc",      "Audio"),
    (33, "CvInA",       "CV In A",   "Modulation"),
    (34, "CvInB",       "CV In B",   "Modulation"),
    (35, "CvInC",       "CV In C",   "Modulation"),
    (36, "CvInD",       "CV In D",   "Modulation"),
]

# ------------------------------------------------------------------- tranches
# pots / faders  -> (libellé façade, enum Param)
# switches       -> libellé façade
# ins            -> (libellé façade, enum DestinationId, type accepté)
# outs           -> id de source
TRANCHES = [
 dict(key="VCO1", name="VCO 1", sub="Oscillateur 1", hp=15,
      pots=[("Tune","Vco1Tune"),("Fine","Vco1Fine"),("Wave","Vco1Wave"),("PWM","Vco1Pwm"),
            ("FM","Vco1Fm"),("Sync","Vco1Sync"),("Glide","Vco1Glide")],
      switches=["Oct -","Oct +","Ring","Sub"],
      ins=[("Pitch","Vco1PitchMod","Modulation"),("PWM","Vco1PwmMod","Modulation"),
           ("FM","Vco1FmMod","AnySignal"),("Sync","Vco1SyncIn","GateOrAudio")],
      outs=[1,2,17]),
 dict(key="VCO2", name="VCO 2", sub="Oscillateur 2", hp=15,
      pots=[("Tune","Vco2Tune"),("Fine","Vco2Fine"),("Wave","Vco2Wave"),("PWM","Vco2Pwm"),
            ("FM","Vco2Fm"),("Ring","Vco2Ring"),("Detune","Vco2Detune")],
      switches=["Oct -","Oct +","Ring","Sync"],
      ins=[("Pitch","Vco2PitchMod","Modulation"),("PWM","Vco2PwmMod","Modulation"),
           ("FM","Vco2FmMod","AnySignal"),("Sync","Vco2SyncIn","GateOrAudio")],
      outs=[3,4]),
 dict(key="VCF", name="VCF", sub="Filtre", hp=15,
      pots=[("Cutoff","Cutoff"),("Reso","Resonance"),("Env Amt","FilterEnvAmount"),
            ("Drive","Drive"),("Keytrack","Keytrack"),("Morph","FilterMorph")],
      switches=["LP / BP","HP","3 poles","Analog"],
      ins=[("Audio","VcfAudioIn","Audio"),("Cutoff","VcfCutoffMod","Modulation"),
           ("Reso","VcfResonanceMod","Modulation"),("Drive","VcfDriveMod","Modulation")],
      outs=[6,8]),
 dict(key="ENV", name="ENV", sub="Enveloppes VCF / VCA", hp=28,
      cols=[(96, ["faders","pots"]), (46, ["switches","jacks"])],
      faders=[("VCF A","VcfA"),("VCF D","VcfD"),("VCF S","VcfS"),("VCF R","VcfR"),
              ("VCA A","VcaA"),("VCA D","VcaD"),("VCA S","VcaS"),("VCA R","VcaR")],
      pots=[("Vel VCF","VelToVcf"),("Vel VCA","VelToVca")],
      switches=["Loop","Retrig","Expo"],
      ins=[("Gate","EnvGateIn","Gate"),("Retrig","EnvRetrigIn","Gate"),
           ("Velocity","EnvVelocityIn","Modulation")],
      outs=[10,11,16]),
 dict(key="LFO", name="LFO", sub="Modulations", hp=15,
      pots=[("L1 Rate","Lfo1Rate"),("L1 Pitch","Lfo1ToPitch"),("L1 Filter","Lfo1ToFilter"),
            ("L2 Rate","Lfo2Rate"),("L2 Pitch","Lfo2ToPitch"),("L2 Filter","Lfo2ToFilter")],
      switches=["L1 Wave","L1 Sync","L2 Wave","L2 Sync"],
      ins=[("L1 Rate","Lfo1RateMod","Modulation"),("L2 Rate","Lfo2RateMod","Modulation"),
           ("Reset","LfoResetIn","Gate"),("Clock","LfoClockIn","Gate")],
      outs=[12,13]),
 dict(key="MIX", name="MIX", sub="Mélangeur", hp=15,
      pots=[("VCO 1","MixVco1Level"),("VCO 2","MixVco2Level"),("Noise","NoiseLevel"),
            ("Ext","ExtLevel"),("Master","Master"),("Chorus","ChorusAmount"),("Delay","DelayMix")],
      switches=["Noise Col","Ext Gain","Mono"],
      ins=[("Mix A","MixInputA","Audio"),("Mix B","MixInputB","Audio"),
           ("Mix C","MixInputC","Audio")],
      outs=[5,18]),
 dict(key="VCA", name="VCA", sub="Amplificateur", hp=12,
      pots=[("Gain","VcaGain"),("CV Amt","VcaCvAmount"),("Offset","VcaOffset")],
      switches=["Lin / Exp","Drive","Bypass"],
      ins=[("Audio","VcaAudioIn","Audio"),("CV","VcaCvIn","Modulation"),
           ("Gain CV","VcaGainCv","Modulation")],
      outs=[7]),
 dict(key="SEQA", name="SEQ A", sub="Séquenceur pas 1 à 8", hp=30,
      steps=[("%d" % k, "SeqStep%d" % k) for k in range(1, 9)],
      pots=[("Tempo","Tempo"),("Swing","Swing"),("Gate Len","GateLength")],
      switches=["1","2","3","4","5","6","7","8"],
      ins=[("Clock","SeqClockIn","Gate"),("Reset","SeqResetIn","Gate"),
           ("Transp.","SeqTransposeIn","Modulation")],
      outs=[14,15,28]),
 dict(key="SEQB", name="SEQ B", sub="Séquenceur pas 9 à 16", hp=30,
      steps=[("%d" % k, "SeqStep%d" % k) for k in range(9, 17)],
      pots=[("Length","SeqLength"),("Dir","SeqDirection"),("Slide","SeqSlide")],
      switches=["9","10","11","12","13","14","15","16"],
      ins=[("Len CV","SeqLenCv","Modulation"),("Slide","SeqSlideCv","Modulation"),
           ("Transp. 2","SeqTranspose2In","Modulation")],
      outs=[25,26,27]),
 dict(key="FX", name="FX", sub="Delay / Chorus", hp=12,
      pots=[("Time","DelayTime"),("Feedback","DelayFeedback"),
            ("Ch Rate","ChorusRate"),("Ch Depth","ChorusDepth")],
      switches=["Sync","Ping","Bypass"],
      ins=[("Audio","FxAudioIn","Audio"),("Time","DelayTimeMod","Modulation"),
           ("Fdbk","DelayFeedbackMod","Modulation"),("Depth","ChorusDepthMod","Modulation")],
      outs=[9]),
 dict(key="RND", name="RANDOM", sub="S&H / Aléatoire", hp=15,
      pots=[("Rate","RndRate"),("Range","RndRange"),("Slew","RndSlew"),("Prob","RndProbability")],
      switches=["Source","Quantize","Loop"],
      ins=[("Trig","RndTrigIn","Gate"),("S&H In","RndSampleIn","AnySignal"),
           ("Slew In","RndSlewIn","Modulation")],
      outs=[19,20,21]),
 dict(key="DRUM", name="DRUM", sub="Percussions", hp=15,
      pots=[("Kick Tune","DrumKickTune"),("Kick Dec","DrumKickDecay"),("Kick Drive","DrumKickDrive"),
            ("Snr Tune","DrumSnareTune"),("Snr Snap","DrumSnareSnap"),("Snr Dec","DrumSnareDecay"),
            ("Hat Tone","DrumHatTone"),("Hat Cl","DrumHatClosed"),("Hat Op","DrumHatOpen"),
            ("Perc Tone","DrumPercTone"),("Perc Dec","DrumPercDecay"),("Perc Type","DrumPercType")],
      # Accent renforce les coups externes et les temps 1/5/9/13 du RHYTHM ;
      # sur les hats, un coup accentué utilise l'enveloppe ouverte.
      switches=["Kick 909","Snr Noise","Hat Choke","Perc Alt","Accent","Mute K","Mute S","Mute H"],
      ins=[("Kick","DrumKickTrig","Gate"),("Snare","DrumSnareTrig","Gate"),
           ("Hats","DrumHatTrig","Gate"),("Perc","DrumPercTrig","Gate")],
      outs=[29,30,31,32]),
 dict(key="RHYTHM", name="RHYTHM", sub="Rythmes euclidiens", hp=15,
      pots=[("K Len","EucKickLength"),("K Fill","EucKickFill"),("K Rot","EucKickRotate"),
            ("S Len","EucSnareLength"),("S Fill","EucSnareFill"),("S Rot","EucSnareRotate"),
            ("H Len","EucHatLength"),("H Fill","EucHatFill"),("H Rot","EucHatRotate"),
            ("P Len","EucPercLength"),("P Fill","EucPercFill"),("P Rot","EucPercRotate")],
      # x2 et /2 sont de vrais rapports d'horloge ; ensemble ils donnent x1.
      # Swing applique un retard alterné, y compris avec une horloge externe.
      switches=["Run","x2","/2","Swing","Mute K","Mute S","Mute H","Mute P"],
      ins=[("Clock","EucClockIn","Gate"),("Reset","EucResetIn","Gate"),
           ("Fill CV","EucFillCv","Modulation")],
      outs=[]),
 dict(key="LOOP", name="LOOPER", sub="4 pistes · RP2350B · TFT 3,5 pouces", hp=36,
      faders=[("Piste 1","LoopLevel1"),("Piste 2","LoopLevel2"),
              ("Piste 3","LoopLevel3"),("Piste 4","LoopLevel4")],
      pots=[("Longueur","LoopLength"),("Entree","LoopInput"),
            ("Fondu","LoopFade"),("Vitesse","LoopSpeed")],
      switches=["Piste 1","Piste 2","Piste 3","Piste 4",
                "Sync","Inverse","Demi-vitesse","Sauver"],
      ins=[("Rec","LoopRecTrig","Gate"),("Play","LoopPlayTrig","Gate"),
           ("Overdub","LoopOverdubTrig","Gate"),("Clear","LoopClearTrig","Gate")],
      outs=[]),
 dict(key="CVIO", name="CV I/O", sub="4 CV réels +/-5 V · patch logique séparé", hp=32,
      pots=[("Out A","CvOutOffsetA"),("Out B","CvOutOffsetB"),
            ("Out C","CvOutOffsetC"),("Out D","CvOutOffsetD"),
            ("In A","CvInGainA"),("In B","CvInGainB"),
            ("In C","CvInGainC"),("In D","CvInGainD")],
      switches=["A uni/bi","B uni/bi","C uni/bi","D uni/bi",
                "In A att","In B att","In C att","Quantize"],
      # Les huit prises vertes ci-dessous transportent de vraies tensions CV.
      # Elles sont physiquement et électriquement hors matrice 74HC595/165.
      physical_cv_inputs=["A", "B", "C", "D"],
      physical_cv_outputs=["A", "B", "C", "D"],
      # Les quatre entrées CV physiques sont mises à l'échelle par ampli-op
      # puis lues directement sur CH1..CH4 du MCP3208 de la tranche : le MCP3208 est
      # déjà là, aucun convertisseur supplémentaire n'est nécessaire.
      adc_inputs=[("CV In A","CvInRawA"),("CV In B","CvInRawB"),
                  ("CV In C","CvInRawC"),("CV In D","CvInRawD")],
      # Les prises BLEUES de patch logique choisissent ce qui alimente les
      # quatre vraies sorties CV. Les prises JAUNES exposent les CV entrants
      # comme sources internes. Aucun signal analogique ne traverse ces huit
      # prises de matrice.
      ins=[("Vers Out A","CvOutSrcA","AnySignal"),("Vers Out B","CvOutSrcB","AnySignal"),
           ("Vers Out C","CvOutSrcC","AnySignal"),("Vers Out D","CvOutSrcD","AnySignal")],
      outs=[33, 34, 35, 36]),
 dict(key="UTIL", name="UTIL", sub="Atténuverseurs / Offset", hp=15,
      pots=[("Att A","UtilAttenA"),("Att B","UtilAttenB"),
            ("Offset","UtilOffset"),("CV Mix","UtilCvMix")],
      switches=["Inv A","Inv B","DC"],
      ins=[("Att A","UtilAttenAIn","AnySignal"),("Att B","UtilAttenBIn","AnySignal"),
           ("Mix A","UtilMixAIn","Modulation"),("Mix B","UtilMixBIn","Modulation")],
      outs=[22,23,24]),
]

# La face maître n'a pas de carte tranche : ses organes sont sur le fond de
# panier, et le volume est un potentiomètre PASSIF dans le chemin audio.
MASTER = dict(key="MASTER", name="MASTER", sub="Écran, transport, sortie, USB Host", hp=38,
              # 7 poussoirs sur les bits 1..7 du registre 74HC165 "UI" du fond de
              # panier (bit 0 = poussoir de l'encodeur). Le transport a quitté la
              # tranche SEQ : ses 8 entrées 165 sont prises par les pas.
              keys=["Run", "Stop", "Rec", "Page", "Shift", "F1", "F2"])

# ------------------------------------------------------------------ paramètres
PARAMS = [
 "Vco1Tune","Vco1Fine","Vco1Wave","Vco1Pwm","MixVco1Level","Vco1Fm","Vco1Sync","Vco1Glide",
 "Vco2Tune","Vco2Fine","Vco2Wave","Vco2Pwm","MixVco2Level","Vco2Fm","Vco2Ring","Vco2Detune",
 "Cutoff","Resonance","FilterEnvAmount","Drive","Keytrack","FilterMorph",
 "VcfA","VcfD","VcfS","VcfR","VcaA","VcaD","VcaS","VcaR","VelToVcf","VelToVca",
 "Lfo1Rate","Lfo1ToPitch","Lfo1ToFilter","Lfo2Rate","Lfo2ToPitch","Lfo2ToFilter",
 "NoiseLevel","ExtLevel","Master","ChorusAmount","DelayMix",
 "FilterDryWet","ChorusSend","DelaySend",
 "DelayTime","DelayFeedback","ChorusRate","ChorusDepth",
 "Tempo","Swing","GateLength",
 "SeqStep1","SeqStep2","SeqStep3","SeqStep4","SeqStep5","SeqStep6","SeqStep7","SeqStep8",
 "SeqStep9","SeqStep10","SeqStep11","SeqStep12","SeqStep13","SeqStep14","SeqStep15","SeqStep16",
 "SeqLength","SeqDirection","SeqSlide",
 "VcaGain","VcaCvAmount","VcaOffset",
 "RndRate","RndRange","RndSlew","RndProbability",
 "UtilAttenA","UtilAttenB","UtilOffset","UtilCvMix",
 "DrumKickTune","DrumKickDecay","DrumKickDrive",
 "DrumSnareTune","DrumSnareSnap","DrumSnareDecay",
 "DrumHatTone","DrumHatClosed","DrumHatOpen",
 "DrumPercTone","DrumPercDecay","DrumPercType",
 "EucKickLength","EucKickFill","EucKickRotate",
 "EucSnareLength","EucSnareFill","EucSnareRotate",
 "EucHatLength","EucHatFill","EucHatRotate",
 "EucPercLength","EucPercFill","EucPercRotate",
 "LoopLevel1","LoopLevel2","LoopLevel3","LoopLevel4",
 "LoopLength","LoopInput","LoopFade","LoopSpeed",
 "CvOutOffsetA","CvOutOffsetB","CvOutOffsetC","CvOutOffsetD",
 "CvInGainA","CvInGainB","CvInGainC","CvInGainD",
 "CvInRawA","CvInRawB","CvInRawC","CvInRawD",
]

CONTROLS_PER_TRANCHE = 16   # tous les canaux MUX sont disponibles depuis V4.3


def controls(t):
    """Ordre canonique des commandes analogiques d'une tranche (canaux MUX 0..15)."""
    return (list(t.get("faders", [])) + list(t.get("steps", [])) +
            list(t.get("pots", [])) + list(t.get("adc_inputs", [])))


def check():
    n = len(TRANCHES)
    outs = [o for t in TRANCHES for o in t["outs"]]
    dests = [d for t in TRANCHES for d in t["ins"]]
    assert sorted(outs) == list(range(1, len(SOURCES) + 1)), \
        "les %d sources doivent être utilisées une fois" % len(SOURCES)
    assert len(SOURCES) <= PATCH_SOURCE_BYTES * 8, "chaîne 595 de patch saturée"
    assert len(dests) <= PATCH_DEST_BYTES * 8, "chaîne 165 de patch saturée"
    assert n <= 16, "plus de 16 tranches : les deux octets /CS ADC sont saturés"
    bound = {}
    for t in TRANCHES:
        assert len(t["ins"]) <= 4, t["key"] + " : façade prévue pour 4 entrées maximum"
        assert len(t["switches"]) <= 8, t["key"] + " : plus de 8 interrupteurs"
        assert len(controls(t)) <= CONTROLS_PER_TRANCHE, t["key"] + " : trop de commandes"
        for label, par in controls(t):
            assert par in PARAMS, "paramètre inconnu : " + par
            assert par not in bound, ("paramètre physique dupliqué : %s sur %s/%s et %s" %
                                      (par, bound.get(par, "?"), t["name"], label))
            bound[par] = t["name"] + "/" + label
    return dict(tranches=n, sources=len(outs), destinations=len(dests),
                controls=sum(len(controls(t)) for t in TRANCHES),
                steps=sum(len(t.get("steps", [])) for t in TRANCHES),
                switches=sum(len(t["switches"]) for t in TRANCHES),
                source_bytes=PATCH_SOURCE_BYTES, dest_bytes=PATCH_DEST_BYTES)


if __name__ == "__main__":
    for k, v in check().items():
        print("%-14s %s" % (k, v))
