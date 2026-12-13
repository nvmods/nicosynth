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
    def test_isolated_negative(self):
        parts={c["ref"]:c for c in p.psu()["parts"]}
        self.assertEqual(parts["U1"]["nets"]["3"],"+12V")
        self.assertEqual(parts["U1"]["nets"]["5"],"GND")
        self.assertEqual(parts["U2"]["nets"]["3"],"GND")
        self.assertEqual(parts["U2"]["nets"]["5"],"-12V")
        self.assertEqual(parts["C4"]["nets"],{"1":"GND","2":"-12V"})
        self.assertEqual(parts["U3"]["nets"],{"1":"VIN","2":"GND","3":"+5V"})
        self.assertEqual(sum(abs(float(k[:-1]))*v for k,v in p.RAILS.items()),47)
    def test_schematic_generation(self):
        for d in (p.psu(),p.bus()):
            with tempfile.TemporaryDirectory() as path:
                folder=Path(path)
                p.write_custom_footprints(folder)
                p.write_tables(folder,d)
                sch=p.write_schematic(folder,d).read_text(encoding="utf-8")
                # Structural sanity only, not a KiCad native parser.
                self.assertEqual(sch.count("("),sch.count(")"))
                self.assertEqual(sch.count("(no_connect "),sum(v is None for c in d["parts"] for v in c["nets"].values()))
                self.assertTrue((folder/"NicoPower.pretty/THL30_1in.kicad_mod").is_file())
                self.assertIn("${KIPRJMOD}",(folder/"fp-lib-table").read_text())
                self.assertEqual(len(p.net_groups(d)),5 if d["name"]=="NS_PSU90" else 4)
if __name__=="__main__":unittest.main()
