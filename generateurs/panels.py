# -*- coding: utf-8 -*-
"""Faces avant du synthé modulaire à patch physique V4.4.2.

Cotes en millimètres, panneau de bureau de 175 mm de haut,
largeurs en HP (1 HP = 5,08 mm). Le SVG est à l'échelle 1:1 : 1 unité = 1 mm.
"""
import os
import re, math

HP = 5.08
H = 175.0                 # hauteur panneau (format bureau, pas Eurorack)
RAIL = 4.0                # marge haute/basse

# --- diamètres de perçage (mm) ---
D_POT = 7.0               # axe potentiomètre WH148
D_JACK = 6.0              # jack 3,5 mm PJ-301M-12
D_SW = 6.0                # interrupteur / poussoir
D_LED = 3.2               # LED 3 mm
FADER_SLOT = (2.5, 60.0)  # fente de fader 60 mm

BG = "#1c2026"
INK = "#e8e6e1"
DIM = "#8a929c"
OUT_C = "#e0a33c"         # sorties (sources)
IN_C = "#4aa3c7"          # entrées (destinations)
CTRL_C = "#cfd4da"
SW_C = "#9aa4b0"
CV_C = "#55c58b"           # prises CV physiques, hors matrice logique


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


class Panel:
    def __init__(self, name, subtitle, hp):
        self.name, self.subtitle, self.hp = name, subtitle, hp
        self.w = hp * HP
        self.el = []
        self.holes = []          # (x, y, diamètre, type)

    # ---------------------------------------------------------------- primitifs
    def _t(self, x, y, txt, size=2.4, fill=INK, anchor="middle", weight="normal", ls=0.0):
        self.el.append(
            '<text x="%.3f" y="%.3f" font-family="DejaVu Sans" font-size="%.2f" '
            'fill="%s" text-anchor="%s" font-weight="%s" letter-spacing="%.2f">%s</text>'
            % (x, y, size, fill, anchor, weight, ls, esc(txt)))

    def _c(self, x, y, r, fill="none", stroke=DIM, sw=0.25, dash=None):
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        self.el.append('<circle cx="%.3f" cy="%.3f" r="%.3f" fill="%s" stroke="%s" '
                       'stroke-width="%.2f"%s/>' % (x, y, r, fill, stroke, sw, d))

    def _r(self, x, y, w, h, rx=0, fill="none", stroke=DIM, sw=0.25):
        self.el.append('<rect x="%.3f" y="%.3f" width="%.3f" height="%.3f" rx="%.2f" '
                       'fill="%s" stroke="%s" stroke-width="%.2f"/>'
                       % (x, y, w, h, rx, fill, stroke, sw))

    def _l(self, x1, y1, x2, y2, stroke=DIM, sw=0.25, dash=None):
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        self.el.append('<line x1="%.3f" y1="%.3f" x2="%.3f" y2="%.3f" stroke="%s" '
                       'stroke-width="%.2f"%s/>' % (x1, y1, x2, y2, stroke, sw, d))

    # ------------------------------------------------------------------ organes
    def pot(self, x, y, label, sub=None):
        self.holes.append((x, y, D_POT, "pot"))
        self._c(x, y, 7.0, fill="#2a3038", stroke=CTRL_C, sw=0.35)      # bouton
        self._c(x, y, D_POT / 2, stroke=DIM, sw=0.2, dash="0.6 0.6")    # perçage
        self._l(x, y - 7.0, x, y - 5.2, CTRL_C, 0.5)                    # repère 12 h
        for a in range(-135, 136, 45):                                   # graduations
            r1, r2 = 8.1, 9.1
            ar = math.radians(a - 90)
            self._l(x + r1 * math.cos(ar), y + r1 * math.sin(ar),
                    x + r2 * math.cos(ar), y + r2 * math.sin(ar), DIM, 0.25)
        self._t(x, y - 10.4, label.upper(), 2.2, CTRL_C, weight="bold", ls=0.15)
        if sub:
            self._t(x, y + 12.6, sub, 1.8, DIM)

    def fader(self, x, y, label):
        w, h = FADER_SLOT
        self.holes.append((x, y, ("slot", w, h), "fader"))
        self._r(x - w / 2, y - h / 2, w, h, rx=w / 2, fill="#12161b", stroke=DIM, sw=0.3)
        self._r(x - 4.5, y + h / 2 - 22, 9.0, 9.0, rx=1.2, fill="#2a3038",
                stroke=CTRL_C, sw=0.35)
        for i in range(5):
            yy = y - h / 2 + i * h / 4
            self._l(x + 4.0, yy, x + 6.0, yy, DIM, 0.25)
        self._t(x, y - h / 2 - 3.2, label.upper(), 2.0, CTRL_C, weight="bold", ls=0.15)

    def switch(self, x, y, label):
        self.holes.append((x, y, D_SW, "switch"))
        self._c(x, y, D_SW / 2 + 0.9, fill="#2a3038", stroke=SW_C, sw=0.35)
        self._c(x, y, D_SW / 2, stroke=DIM, sw=0.2, dash="0.6 0.6")
        self._t(x, y - 5.4, label.upper(), 1.95, SW_C, weight="bold", ls=0.1)

    def jack(self, x, y, label, kind, badge=None):
        col = OUT_C if kind == "out" else IN_C
        self.holes.append((x, y, D_JACK, "jack_" + kind))
        self._c(x, y, 4.7, fill="#15191e", stroke=col, sw=0.45)      # écrou
        self._c(x, y, D_JACK / 2, fill="#05070a", stroke="none")     # perçage
        self._c(x, y, D_JACK / 2, stroke=DIM, sw=0.2, dash="0.6 0.6")
        self._t(x, y + 7.6, label.upper(), 1.95, col, weight="bold", ls=0.1)
        if badge is not None:                                         # numéro d'ID
            self._c(x + 5.9, y - 4.0, 2.3, fill=col, stroke="none")
            self._t(x + 5.9, y - 3.2, str(badge), 2.3, "#15191e", weight="bold")

    def cv_jack(self, x, y, label, direction):
        """Prise qui transporte une vraie tension CV, hors matrice logique."""
        kind = "cv_physical_" + direction
        self.holes.append((x, y, D_JACK, kind))
        self._c(x, y, 4.9, fill="#101a16", stroke=CV_C, sw=0.55)
        self._c(x, y, D_JACK / 2, fill="#030705", stroke="none")
        self._c(x, y, D_JACK / 2, stroke=DIM, sw=0.2, dash="0.6 0.6")
        arrow = "↓" if direction == "in" else "↑"
        self._t(x, y - 6.1, arrow, 2.7, CV_C, weight="bold")
        self._t(x, y + 7.4, label.upper(), 1.75, CV_C, weight="bold", ls=0.08)

    def led(self, x, y):
        self.holes.append((x, y, D_LED, "led"))
        self._c(x, y, D_LED / 2, fill="#3a4450", stroke=DIM, sw=0.2)

    # ------------------------------------------------------------------- rendu
    def render(self):
        w = self.w
        out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%.3fmm" height="%.3fmm" '
               'viewBox="0 0 %.3f %.3f">' % (w, H, w, H)]
        out.append('<rect width="%.3f" height="%.3f" fill="%s"/>' % (w, H, BG))
        # rails + trous de fixation Eurorack
        out.append('<rect x="0.2" y="0.2" width="%.3f" height="%.3f" fill="none" '
                   'stroke="#39414b" stroke-width="0.4"/>' % (w - 0.4, H - 0.4))
        for hy in (4.0, H - 4.0):
            for hx in (7.5, w - 7.5) if w > 25 else (w / 2,):
                self.el.append('<rect x="%.3f" y="%.3f" width="5.5" height="3.2" rx="1.6" '
                               'fill="none" stroke="%s" stroke-width="0.25"/>'
                               % (hx - 2.75, hy - 1.6, DIM))
                self.holes.append((hx, hy, ("oblong", 5.5, 3.2), "mount"))
        out.extend(self.el)
        out.append('</svg>')
        return "\n".join(out)


class Overflow(Exception):
    pass


def _blocks(p, x0, x1, y, spec, keys):
    """Place les blocs demandés entre x0 et x1, renvoie le y final."""
    w = x1 - x0
    if "faders" in keys and spec.get("faders"):
        f = spec["faders"]
        pitch = (w - 6) / len(f)
        for i, lab in enumerate(f):
            p.fader(x0 + 3 + pitch * (i + 0.5), y + 36, lab)
        y += 78
    if "steps" in keys and spec.get("steps"):
        st = spec["steps"]
        pitch = (w - 6) / len(st)
        p._t(x0 + 2, y + 2, "PAS", 2.4, OUT_C, anchor="start", weight="bold", ls=0.3)
        p._l(x0 + 12, y + 1.2, x1 - 1, y + 1.2, OUT_C, 0.25)
        for i, lab in enumerate(st):
            cx = x0 + 3 + pitch * (i + 0.5)
            p.led(cx, y + 8)
            p.pot(cx, y + 22, lab)
            p.switch(cx, y + 38, "")
        p._t(x0 + 2, y + 47, "LED pilotees par le MAX7219 (DIG4 / DIG5), poussoirs sur la chaine 74HC165 de la tranche",
             1.5, DIM, anchor="start")
        y += 52
    if "pots" in keys and spec.get("pots"):
        pots = spec["pots"]
        cols = max(1, min(8, int(round(w / 23.0))))
        pitch = (w - 4) / cols
        for i, lab in enumerate(pots):
            p.pot(x0 + 2 + pitch * (i % cols + 0.5), y + 11 + (i // cols) * 22, lab)
        y += 22 * math.ceil(len(pots) / cols) + 2
    if "switches" in keys and spec.get("switches") and not spec.get("steps"):
        sw = spec["switches"]
        p._l(x0 + 1, y, x1 - 1, y, "#39414b", 0.3)
        cols = max(1, min(8, int(round(w / 16.0))))
        pitch = (w - 4) / cols
        for i, lab in enumerate(sw):
            p.switch(x0 + 2 + pitch * (i % cols + 0.5), y + 9 + (i // cols) * 13, lab)
        y += 13 * math.ceil(len(sw) / cols) + 3
    if "jacks" in keys:
        ins, outs = spec.get("ins", []), spec.get("outs", [])
        cols = max(1, min(6, int(round(w / 30.0))))
        rin = math.ceil(len(ins) / cols) if ins else 0
        rout = math.ceil(len(outs) / cols) if outs else 0
        block = 14 * (rin + rout) + (6 if ins and outs else 0)
        top = H - 7.5 - block
        if y + 4 > top:
            raise Overflow(y + 4 + block + 7.5)
        y = top
        pitch = (w - 4) / cols
        if ins:
            p._t(x0 + 2, y - 1.5, "IN", 2.4, IN_C, anchor="start", weight="bold", ls=0.3)
            p._l(x0 + 9, y - 2.3, x1 - 1, y - 2.3, IN_C, 0.25)
            for i, lab in enumerate(ins):
                p.jack(x0 + 2 + pitch * (i % cols + 0.5), y + 5.5 + (i // cols) * 14, lab, "in")
            y += 14 * rin + (6 if outs else 0)
        if outs:
            p._t(x0 + 2, y - 1.5, "OUT", 2.4, OUT_C, anchor="start", weight="bold", ls=0.3)
            p._l(x0 + 12, y - 2.3, x1 - 1, y - 2.3, OUT_C, 0.25)
            for i, (lab, idn) in enumerate(outs):
                cx = x0 + 2 + pitch * (i % cols + 0.5)
                cy = y + 5.5 + (i // cols) * 14
                p.jack(cx, cy, lab, "out", badge=idn)
                p.led(cx - 6.1, cy - 4.0)
            y += 14 * rout
    return y


def looper_panel(spec):
    """Face LOOPER dédiée : TFT paysage et commandes jouables sans surcharge."""
    p = Panel(spec["name"], spec["subtitle"], spec["hp"])
    w = p.w
    p._t(w / 2, 9.0, spec["name"], 3.6, INK, weight="bold", ls=0.4)
    p._t(w / 2, 13.2, spec["subtitle"], 2.1, DIM, ls=0.2)
    p._l(4, 15.6, w - 4, 15.6, "#39414b", 0.4)

    # Waveshare 3,5 pouces ST7796S : module 92,44 x 61 mm, zone active
    # 73,44 x 48,96 mm. La fenêtre laisse 0,5 mm de jeu tout autour.
    mx, my, mw, mh = 7.0, 20.0, 92.44, 61.0
    vw, vh = 74.5, 50.0
    vx, vy = mx + (mw - vw) / 2, my + (mh - vh) / 2
    p._r(mx, my, mw, mh, rx=1.5, fill="none", stroke=DIM, sw=0.25)
    p._r(vx, vy, vw, vh, rx=1.0, fill="#070a0e", stroke=OUT_C, sw=0.5)
    p.holes.append((vx + vw / 2, vy + vh / 2, ("fenetre", vw, vh), "screen_35"))
    p._t(mx + mw / 2, my + mh / 2 - 2, "TFT 3,5\u2033", 3.0, "#39414b", weight="bold")
    p._t(mx + mw / 2, my + mh / 2 + 3, "480 x 320 · SPI", 2.0, "#39414b")
    p._t(mx, my + mh + 3.2, "Contour module 92,44 x 61 mm · fixation à valider sur le module acheté",
         1.45, DIM, anchor="start")

    # Faders de piste à droite de l'écran.
    fx0 = 109.0
    fpitch = (w - fx0 - 4.0) / 4.0
    for i, lab in enumerate(spec.get("faders", [])):
        p.fader(fx0 + fpitch * (i + 0.5), 51.5, lab)

    # Paramètres globaux sous l'écran/faders.
    pots = spec.get("pots", [])
    for i, lab in enumerate(pots):
        p.pot(25 + i * 43.0, 101.0, lab)

    sw = spec.get("switches", [])
    for i, lab in enumerate(sw):
        p.switch(15 + (i % 4) * 44.0, 124.0 + (i // 4) * 15.0, lab)

    ins = spec.get("ins", [])
    p._t(5, 151.0, "TRIGGERS", 2.3, IN_C, anchor="start", weight="bold", ls=0.2)
    p._l(24, 150.2, w - 4, 150.2, IN_C, 0.25)
    for i, lab in enumerate(ins):
        p.jack(24 + i * 44.5, 160.0, lab, "in")

    p._t(w / 2, H - 2.6, "%d HP  ·  %.1f x %.1f mm" % (spec["hp"], p.w, H),
         1.8, "#5d6670")
    return p


def cvio_panel(spec):
    """Face CV I/O : sépare sans ambiguïté tensions réelles et patch logique."""
    p = Panel(spec["name"], spec["subtitle"], spec["hp"])
    w = p.w
    p._t(w / 2, 9.0, spec["name"], 3.6, INK, weight="bold", ls=0.4)
    p._t(w / 2, 13.2, spec["subtitle"], 1.95, DIM, ls=0.14)
    p._l(4, 15.6, w - 4, 15.6, "#39414b", 0.4)

    # Quatre colonnes A..D. Les commandes de sortie sont en haut, celles
    # d'entrée en dessous, pour suivre visuellement le chemin du signal.
    channels = ["A", "B", "C", "D"]
    margin = 10.0
    pitch = (w - 2 * margin) / 4.0
    xs = [margin + pitch * (i + 0.5) for i in range(4)]
    pots = spec.get("pots", [])
    switches = spec.get("switches", [])
    for i, x in enumerate(xs):
        p.pot(x, 31.0, pots[i])
        p.switch(x, 51.0, switches[i])
        p.pot(x, 70.0, pots[4 + i])
        p.switch(x, 90.0, switches[4 + i])

    # Légende explicite : vert = tension réelle, jaune/bleu = détection de
    # câble et routage numérique uniquement.
    p._t(5, 101.5, "CV RÉELS", 2.1, CV_C, anchor="start", weight="bold", ls=0.2)
    p._t(w - 5, 101.5, "PATCH LOGIQUE", 2.1, DIM, anchor="end", weight="bold", ls=0.2)
    p._l(5, 103.2, w - 5, 103.2, "#39414b", 0.3)

    outs = spec.get("outs", [])
    ins = spec.get("ins", [])
    for i, (x, ch) in enumerate(zip(xs, channels)):
        # vraie entrée analogique -5..+5 V
        p.cv_jack(x, 111.0, "CV IN " + ch, "in")
        # source logique correspondante dans la matrice
        if i < len(outs):
            lab, sid = outs[i]
            p.jack(x, 128.0, "IN %s → PATCH" % ch, "out", badge=sid)
            p.led(x - 6.1, 124.0)
        # destination logique qui choisit la source de la vraie sortie
        if i < len(ins):
            p.jack(x, 145.0, "PATCH → OUT %s" % ch, "in")
        # vraie sortie analogique -5..+5 V / 0..+5 V
        p.cv_jack(x, 162.0, "CV OUT " + ch, "out")

    p._t(w / 2, 174.0, "%d HP  ·  %.1f x %.1f mm  ·  vert = tension réelle"
         % (spec["hp"], p.w, H), 1.6, "#5d6670")
    return p


def build(spec):
    if spec.get("name") == "LOOPER":
        return looper_panel(spec)
    if spec.get("name") == "CV I/O":
        return cvio_panel(spec)
    p = Panel(spec["name"], spec["subtitle"], spec["hp"])
    w = p.w
    p._t(w / 2, 9.0, spec["name"], 3.6, INK, weight="bold", ls=0.4)
    p._t(w / 2, 13.2, spec["subtitle"], 2.1, DIM, ls=0.2)
    p._l(4, 15.6, w - 4, 15.6, "#39414b", 0.4)

    cols = spec.get("cols")
    if cols:
        x = 4.0
        span = (w - 8) - 3.0 * (len(cols) - 1)
        tot = sum(c[0] for c in cols)
        worst = 0
        for i, (share, keys) in enumerate(cols):
            cw = span * share / tot
            if i:
                p._l(x - 1.5, 19, x - 1.5, H - 9, "#2b323b", 0.3)
            worst = max(worst, _blocks(p, x, x + cw, 20.0, spec, keys))
            x += cw + 3.0
        last = worst
    else:
        last = _blocks(p, 4.0, w - 4.0, 20.0, spec,
                       ["faders", "steps", "pots", "switches", "jacks"])

    if last > H - 7.4:
        raise Overflow(last)
    p._t(w / 2, H - 2.6, "%d HP  \u00b7  %.1f x %.1f mm" % (spec["hp"], p.w, H), 1.8, "#5d6670")
    return p


import machine as M

TRANCHES = []
for _t in M.TRANCHES:
    _d = dict(name=_t["name"], subtitle=_t["sub"], hp=_t["hp"],
              pots=[l for l, _ in _t.get("pots", [])],
              switches=list(_t["switches"]),
              ins=[l for l, _, _ in _t["ins"]],
              outs=[(dict((i, lab) for i, e, lab, ty in M.SOURCES)[o], o) for o in _t["outs"]])
    if _t.get("faders"):
        _d["faders"] = [l for l, _ in _t["faders"]]
    if _t.get("steps"):
        _d["steps"] = [l for l, _ in _t["steps"]]
    if _t.get("cols"):
        _d["cols"] = [tuple(c) for c in _t["cols"]]
    for _field in ("physical_cv_inputs", "physical_cv_outputs"):
        if _t.get(_field):
            _d[_field] = list(_t[_field])
    TRANCHES.append(_d)


def master_panel():
    """Face maitre : ecran, transport, sortie. Aucune carte tranche derriere."""
    spec = dict(name=M.MASTER["name"], subtitle=M.MASTER["sub"], hp=M.MASTER["hp"])
    p = Panel(spec["name"], spec["subtitle"], spec["hp"])
    w = p.w
    p._t(w / 2, 9.0, spec["name"], 3.6, INK, weight="bold", ls=0.4)
    p._t(w / 2, 13.2, spec["subtitle"], 2.1, DIM, ls=0.2)
    p._l(4, 15.6, w - 4, 15.6, "#39414b", 0.4)

    # ecran Sunton 7 pouces : zone active 154,2 x 85,9 mm
    sw_, sh_ = 154.2, 85.9
    sx = (w - sw_) / 2
    p._r(sx, 20, sw_, sh_, rx=1.5, fill="#0a0d11", stroke="#4a5361", sw=0.5)
    p._r(sx - 2.5, 17.5, sw_ + 5, sh_ + 5, rx=2.0, fill="none", stroke=DIM, sw=0.3)
    p._t(w / 2, 20 + sh_ / 2, "SUNTON 7\u2033  800 x 480", 3.2, "#39414b", weight="bold", ls=0.5)
    p.holes.append((w / 2, 20 + sh_ / 2, ("fenetre", sw_, sh_), "screen"))
    p._t(sx, 17.0, "Decoupe 154,2 x 85,9 mm", 1.6, DIM, anchor="start")

    # --- sous-rangee A : afficheur, encodeur, transport
    y1 = 20 + sh_ + 8
    dw, dh = 50.0, 19.0
    p._r(6, y1, dw, dh, rx=1.2, fill="#0a0d11", stroke=OUT_C, sw=0.4)
    p.holes.append((6 + dw / 2, y1 + dh / 2, ("fenetre", dw, dh), "display"))
    p._t(6 + dw / 2, y1 + dh / 2 + 2.4, "8.8.8.8.", 7.0, "#3a2a12", weight="bold", ls=0.6)
    p._t(6 + dw / 2, y1 + dh + 4.0, "BPM / PATTERN / PAGE", 1.8, OUT_C, weight="bold", ls=0.1)

    cy1 = y1 + dh / 2
    p.pot(74, cy1, "Nav")
    p._t(74, cy1 + 12.4, "PUSH = VALIDER", 1.6, DIM)
    for i, lab in enumerate(M.MASTER["keys"]):
        p.switch(95 + i * 14, cy1, lab)
    p._t(95, cy1 + 11.0, "Bits 1 a 7 du registre 74HC165 UI du fond de panier",
         1.6, DIM, anchor="start")

    # --- sous-rangee B : volume passif, casque, sorties ligne, secteur
    y2 = y1 + dh + 22
    p.pot(20, y2, "Volume")
    p._t(20, y2 + 12.4, "ATTENUATION PASSIVE", 1.6, DIM)
    for cx, lab, col in ((50, "CASQUE", CTRL_C), (76, "OUT L", OUT_C), (100, "OUT R", OUT_C)):
        p.holes.append((cx, y2, 6.5, "jack_635"))
        p._c(cx, y2, 6.0, fill="#15191e", stroke=col, sw=0.45)
        p._c(cx, y2, 3.25, fill="#05070a", stroke="none")
        p._t(cx, y2 + 9.4, lab, 2.0, col, weight="bold", ls=0.1)
    p._t(76, y2 + 12.8, "Prises APRES le volume", 1.6, DIM)
    p.switch(135, y2, "Power")
    p.led(152, y2)
    p._t(152, y2 + 6.6, "ON", 1.7, DIM)

    # Port USB-A Host sur la petite carte dédiée derrière la face maître.
    usb_x, usb_y, usb_w, usb_h = 177.0, y2, 14.5, 7.2
    p._r(usb_x - usb_w / 2, usb_y - usb_h / 2, usb_w, usb_h,
         rx=0.8, fill="#090c10", stroke=IN_C, sw=0.45)
    p.holes.append((usb_x, usb_y, ("fenetre", usb_w, usb_h), "usb_a"))
    p._t(usb_x, usb_y + 9.4, "LAUNCHPAD", 1.8, IN_C, weight="bold", ls=0.1)

    p._t(w / 2, H - 2.6, "%d HP  \u00b7  %.1f x %.1f mm  \u00b7  aucune carte tranche"
         % (spec["hp"], p.w, H), 1.8, "#5d6670")
    return p


if __name__ == "__main__":
    import cairosvg
    out = os.environ.get("OUTDIR", "/home/claude/out/panneaux")
    os.makedirs(out, exist_ok=True)
    svgs, total_hp = [], 0
    panels_all = []
    for i, spec in enumerate(TRANCHES):
        while True:                      # élargit la tranche jusqu'à ce que tout tienne
            try:
                p = build(spec)
                break
            except Overflow:
                spec["hp"] += 1
                if spec.get("cols"):
                    spec["cols"][0] = (spec["cols"][0][0] + 3, spec["cols"][0][1])
                if spec["hp"] > 60:
                    raise SystemExit("impossible de faire tenir " + spec["name"])
        svg = p.render()
        base = os.path.join(out, "TR%d_%s" % (i, re.sub(r"[^A-Za-z0-9]", "", spec["name"])))
        open(base + ".svg", "w", encoding="utf-8").write(svg)
        cairosvg.svg2png(bytestring=svg.encode(), write_to=base + ".png",
                         output_width=int(p.w * 10), output_height=int(H * 10))
        svgs.append((spec, p, svg))
        total_hp += spec["hp"]
        print("TR%d %-9s %2d HP  %6.1f mm  %3d perçages"
              % (i, spec["name"], spec["hp"], p.w, len(p.holes)))

    mp = master_panel()
    msvg = mp.render()
    base = os.path.join(out, "TR%d_MASTER" % len(TRANCHES))
    open(base + ".svg", "w", encoding="utf-8").write(msvg)
    cairosvg.svg2png(bytestring=msvg.encode(), write_to=base + ".png",
                     output_width=int(mp.w * 10), output_height=int(H * 10))
    svgs.append((dict(name="MASTER", hp=M.MASTER["hp"]), mp, msvg))
    total_hp += M.MASTER["hp"]
    print("MASTER    %2d HP  %6.1f mm  %3d percages" % (M.MASTER["hp"], mp.w, len(mp.holes)))

    # --- vue d'ensemble sur deux rangees (1073 mm sur une seule serait inutilisable)
    gap, vgap = 2.0, 6.0
    rows = [svgs[:6], svgs[6:]]
    rw = [sum(p_.w for _, p_, _ in r) + gap * (len(r) - 1) for r in rows]
    W = max(rw)
    HH = H * 2 + vgap
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%.2fmm" height="%.2fmm" '
             'viewBox="0 0 %.2f %.2f">' % (W, HH, W, HH),
             '<rect width="%.2f" height="%.2f" fill="#0d1014"/>' % (W, HH)]
    for ri, row in enumerate(rows):
        x = (W - rw[ri]) / 2
        for _, p_, svg in row:
            inner = svg.split(">", 1)[1].rsplit("</svg>", 1)[0]
            parts.append('<g transform="translate(%.3f,%.3f)">%s</g>'
                         % (x, ri * (H + vgap), inner))
            x += p_.w + gap
    parts.append("</svg>")
    ov = "\n".join(parts)
    open(os.path.join(out, "vue_ensemble.svg"), "w", encoding="utf-8").write(ov)
    cairosvg.svg2png(bytestring=ov.encode(), write_to=os.path.join(out, "vue_ensemble.png"),
                     output_width=int(W * 6), output_height=int(HH * 6))
    print("Machine : %.1f x %.1f mm sur deux rangees" % (W, HH))

    # --- table de percage
    import csv as _csv
    rows = [("Panneau", "Repere", "Type", "X_mm", "Y_mm", "Percage_mm")]
    for spec, p_, _ in svgs:
        n = {}
        for (x, y, d, kind) in p_.holes:
            n[kind] = n.get(kind, 0) + 1
            dd = ("%s %.1fx%.1f" % (d[0], d[1], d[2])) if isinstance(d, tuple) else ("%.1f" % d)
            rows.append((spec["name"], "%s%d" % (kind[:3].upper(), n[kind]), kind,
                         "%.2f" % x, "%.2f" % y, dd))
    with open(os.path.join(out, "percages_faces_avant.csv"), "w", newline="",
              encoding="utf-8") as f:
        _csv.writer(f, delimiter=";").writerows(rows)
    print("%d percages exportes" % (len(rows) - 1))
    print("Total : %d HP = %.1f mm de large" % (total_hp, W))
