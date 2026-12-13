import json
from pathlib import Path
import tempfile
import unittest

from generer_panel import panel_selection, order_inventory, pack, mm, R02

class SelectionTests(unittest.TestCase):
    def test_presets(self):
        for preset,modules,pcbs in (("stock",12,13),("essentiels",8,9),
                                   ("specialises",4,4),("historique",15,17)):
            with self.subTest(preset=preset):
                s=panel_selection(preset)
                o=order_inventory(s)
                self.assertEqual(o["order_quantity"],5)
                self.assertEqual(o["modules_per_panel"],modules)
                self.assertEqual(o["pcb_per_panel"],pcbs)
                self.assertEqual(o["pcb_per_order"],pcbs*5)
                self.assertEqual(o["modules_per_order"],modules*5)
                self.assertEqual(len(set(i for i,_ in s["boards"])),pcbs)
                for ident,source in s["boards"]:
                    if source is not None: self.assertTrue((R02/source).is_file(),ident)
    def test_stock_distinct(self):
        s=panel_selection()
        self.assertEqual(len(set(p for _,p in s["boards"])),13)
        self.assertIn("ADSR1_BACK",dict(s["boards"]))
        self.assertIn("ADSR1_FRONT",dict(s["boards"]))
        self.assertEqual(s["boards"][-1],("LINE",None))
    def test_historical_order(self):
        self.assertEqual([i for i,_ in panel_selection("historique")["boards"]],
          ["VCO1","VCO2","VCF_MAIN","ADSR1_BACK","ADSR1_FRONT","ADSR2_BACK",
           "ADSR2_FRONT","VCA","MIX_MAIN","LFO_MAIN","MULT_MAIN","ATT1_MAIN",
           "ATT2_MAIN","SEQ_MAIN","SCOPE_MAIN","RING_MAIN","LINE"])
    def test_facades(self):
        s=panel_selection(facades=True)
        self.assertEqual(len(s["boards"]),8)
        self.assertNotIn("ADSR1_FRONT",dict(s["boards"]))
        self.assertEqual(order_inventory(s)["pcb_per_order"],40)
    def test_custom(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"c.json"
            p.write_text(json.dumps({"name":"REASSORT","modules":{"ADSR":3,"VCO":2}}))
            s=panel_selection(config=p)
            self.assertEqual(len(s["boards"]),8)
            self.assertEqual(order_inventory(s)["modules_per_order"],25)
            self.assertIn("ADSR3_FRONT",dict(s["boards"]))
            for invalid in ({"VCO":0},{"VCO":True},{"unknown":1},{"VCO":1.5}):
                p.write_text(json.dumps({"name":"BAD","modules":invalid}))
                with self.assertRaises(ValueError): panel_selection(config=p)
    def test_pack(self):
        dims=[(40,98.806),(38.1,101.6),(18.288,93.98),(18.288,107.442),
              (38.354,100.457),(20,101.6),(29.21,101.6),(38.1,101.6),
              (9.6,102),(68.58,107.315),(27.94,101.6),(29.21,101.6),(40,40)]
        items=[{"id":i,"w":mm(w),"h":mm(h)} for i,(w,h) in enumerate(dims)]
        for width in (160,200,300):
            w,h=pack(items,mm(width),mm(7),mm(7))
            self.assertLessEqual(w,mm(width))
            for i,a in enumerate(items):
                self.assertGreaterEqual(a["x"],mm(7))
                self.assertGreaterEqual(a["y"],mm(7))
                self.assertLessEqual(a["x"]+a["w"],w-mm(7))
                self.assertLessEqual(a["y"]+a["h"],h-mm(7))
                for b in items[:i]:
                    self.assertTrue(a["x"]+a["w"]+mm(7)<=b["x"] or
                                    b["x"]+b["w"]+mm(7)<=a["x"] or
                                    a["y"]+a["h"]+mm(7)<=b["y"] or
                                    b["y"]+b["h"]+mm(7)<=a["y"])

if __name__=="__main__":
    unittest.main()
