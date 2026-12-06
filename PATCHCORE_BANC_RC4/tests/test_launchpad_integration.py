from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class LaunchpadIntegrationTests(unittest.TestCase):
    def text(self, path): return (ROOT/path).read_text(encoding="utf-8")

    def test_usb_host_sources_are_built(self):
        cmake = self.text("firmware/main/CMakeLists.txt")
        for name in ("performance_control.cpp", "launchpad_legacy.cpp",
                     "usb_midi_host.cpp", "launchpad_surface.cpp"):
            self.assertIn(name, cmake)
        self.assertIn(" usb", cmake)

    def test_usb_filter_and_legacy_endpoint_variants(self):
        usb = self.text("firmware/main/usb_midi_host.cpp")
        self.assertIn("launchpad_legacy::kNovationVendorId", usb)
        self.assertIn("product_is_launchpad", usb)
        self.assertIn("USB_CLASS_AUDIO", usb)
        self.assertIn("bInterfaceSubClass == 0x03", usb)
        self.assertIn("USB_BM_ATTRIBUTES_XFER_BULK", usb)
        self.assertIn("USB_BM_ATTRIBUTES_XFER_INT", usb)
        self.assertIn("pid == 0x0036 || pid == 0x0037", usb)

    def test_safe_vbus_sequence_and_overcurrent(self):
        usb = self.text("firmware/main/usb_midi_host.cpp")
        self.assertIn("hw::AUX_USB_VBUS_EN", usb)
        self.assertIn("g.client_registered.load()", usb)
        self.assertLess(usb.index("shift_bus::update_aux(hw::AUX_USB_VBUS_EN, 0)"),
                        usb.rindex("shift_bus::update_aux(hw::AUX_USB_VBUS_EN, hw::AUX_USB_VBUS_EN)"))
        self.assertIn("hw::USB_OC_PATCH_SPARE_BIT", usb)
        self.assertIn("surintensité USB", usb)

    def test_global_output_enable_is_safe(self):
        boards = self.text("generateurs/boards.py")
        config = self.text("firmware/main/config.h")
        self.assertIn('13:"PATCH_OE_N"', boards)
        self.assertIn("/OE commun CS/AUX/PATCH", config)
        self.assertIn('"100k", nm, "DGND"', boards)

    def test_legacy_protocol_mapping(self):
        proto = self.text("firmware/main/launchpad_legacy.h")
        self.assertIn("0x1235", proto)
        self.assertIn("(row << 4) | col", proto)
        self.assertIn("104 + col", proto)

    def test_parameter_soft_takeover(self):
        params = self.text("firmware/main/parameters.h")
        surface = self.text("firmware/main/launchpad_surface.cpp")
        self.assertIn("set_override", params)
        self.assertIn("kPickupWindow", params)
        self.assertIn("set_virtual", surface)
        self.assertIn("clear_virtual", surface)
        self.assertNotIn("p.set(kEucLength", surface)

    def test_four_pages_and_led_feedback(self):
        surface = self.text("firmware/main/launchpad_surface.cpp")
        for token in ("Page::Drum", "Page::Rhythm", "Page::Seq", "Page::Mix",
                      "refresh_leds", "pattern_bits", "kMixParams"):
            self.assertIn(token, surface)
        self.assertIn("Session/User1/User2/Mixer = pages", surface)
        self.assertIn("if (send_led", surface)
        self.assertIn("std::atomic<Page>", surface)

    def test_generic_keyboard_midi_is_deliberately_absent(self):
        doc = self.text("docs/LAUNCHPAD_MINI_MK1_MK2.md")
        self.assertIn("ne constitue pas encore", doc)
        self.assertIn("future entrée MIDI UART", doc)

    def test_hardware_files_exist(self):
        for rel in ("csv/launchpad_usb_host_wiring.csv",
                    "bom/BOM_RC1_par_carte.csv",
                    "bom/legacy_previous/BOM_synthe_v4_3_2_launchpad.xlsx",
                    "docs/LAUNCHPAD_MINI_MK1_MK2.md",
                    "outils/test_launchpad_web/index.html"):
            self.assertTrue((ROOT/rel).exists(), rel)

if __name__ == "__main__": unittest.main()
