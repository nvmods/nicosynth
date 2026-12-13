import tempfile
import unittest
from pathlib import Path
from collections import Counter
import power_design as p

class PowerTests(unittest.TestCase):
    def test_bus_pinout(self):
        d=p.bus()
        self.assertEqual(len(d["parts"]),13)
        for j in d["parts"][1:]:
            self.assertEqual(tuple(j["nets"].values()),p.BUS_PINS)
            self.assertEqual([j["nets"][str(i)] for i in range(13,17)],[None]*4)
        self.assertEqual(Counter(p.BUS_PINS),
                         {"-12V":2,"GND":6,"+12V":2,"+5V":2,None:4})
    def test_hybrid(self):
        parts={c["ref"]:c for c in p.psu()["parts"]}
        self.assertEqual(parts["U1"]["nets"],dict(zip(map(str,range(1,6)),["VIN","SW_P","GND","FB_P","GND"])))
        self.assertEqual(parts["U2"]["nets"],dict(zip(map(str,range(1,6)),["VIN","SW_N","PRE_N","FB_N","PRE_N"])))
        self.assertEqual(parts["L2"]["nets"],{"1":"SW_N","2":"GND"})
        self.assertEqual(parts["D5"]["nets"],{"1":"SW_N","2":"PRE_N"})
        self.assertEqual(parts["C10"]["nets"],{"1":"GND","2":"PRE_N"})
        self.assertEqual(parts["U5"]["nets"],{"1":"GND","2":"PRE_N","3":"RAW_N"})
        self.assertEqual(parts["D1"]["nets"],{"1":"VIN","2":"FUSED_IN"})
        self.assertEqual(parts["F1"]["nets"],{"1":"DC_IN","2":"FUSED_IN"})
        for ref,rail in (("F2","+12V"),("F3","-12V"),("F4","+5V")):
            self.assertEqual(parts[ref]["nets"]["2"],rail)
        self.assertEqual(sum(abs(float(k[:-1]))*v for k,v in p.RAILS.items()),23)
        self.assertEqual(len(parts),len(p.psu()["parts"]))
        for d in (p.psu(),p.bus()):
            self.assertTrue(all(len(g)>1 for g in p.net_groups(d)))
    def test_schematic_generation(self):
        for d in (p.psu(),p.bus()):
            with tempfile.TemporaryDirectory() as path:
                folder=Path(path)
                p.write_custom_footprints(folder)
                p.write_tables(folder,d)
                sch=p.write_schematic(folder,d).read_text(encoding="utf-8")
                # Structural sanity only, not a KiCad native parser.
                self.assertEqual(sch.count("("),sch.count(")"))
                expected_paper = "A2" if d["name"] == "NS_PSU90" else "A3"
                self.assertIn(f'(paper "{expected_paper}")', sch)
                self.assertGreater(sch.count("(wire "), len(d["parts"]))
                if d["name"] == "NS_PSU90":
                    for text in ("Entree DC et protection", "Inverseur -15,5 V", "Regulation lineaire +12 V", "Filtre LC amorti"):
                        self.assertIn(text, sch)
                    self.assertIn("(junction ", sch)
                    self.assertIn("(polyline ", sch)
                self.assertEqual(sch.count("(no_connect "),sum(v is None for c in d["parts"] for v in c["nets"].values()))
                self.assertTrue((folder/"NicoPower.pretty/FuseHolder_5x20_P22.5.kicad_mod").is_file())
                self.assertIn("${KIPRJMOD}",(folder/"fp-lib-table").read_text())
                self.assertGreaterEqual(len(p.net_groups(d)),4)
if __name__=="__main__":unittest.main()
