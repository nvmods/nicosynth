# -*- coding: utf-8 -*-
"""Tests sans matériel du modèle électrique et du décodage matriciel V4.3."""
import unittest

VCC = 3.3
R_SOURCE = 1_000.0
R_INPUT = 4_700.0
R_PULLUP = 82_000.0
VIL_GUARANTEED = 0.2 * VCC
SPI_HZ = 4_000_000
TRANSFER_BYTES = 22
SETTLE_US = 250


def logic_low_voltage(branches: int) -> float:
    """Tension d'un nœud logique quand N entrées partagent la source active."""
    assert branches >= 1
    r_branch = R_PULLUP + R_INPUT
    tip = VCC * branches * R_SOURCE / (r_branch + branches * R_SOURCE)
    return (VCC * R_INPUT + tip * R_PULLUP) / (R_PULLUP + R_INPUT)


def scan_time_ms() -> float:
    spi_us = TRANSFER_BYTES * 8 / SPI_HZ * 1_000_000
    return 32 * (SETTLE_US + spi_us) / 1000.0


def scan(connections):
    """connections = liste de couples (source 0-based, destination 0-based)."""
    observed = [[] for _ in range(49)]
    for source in range(32):
        for s, destination in connections:
            if s == source:
                observed[destination].append(source)
    routes = {}
    conflicts = set()
    for d, sources in enumerate(observed):
        unique = sorted(set(sources))
        if len(unique) == 1:
            routes[d] = unique[0]
        elif len(unique) > 1:
            conflicts.add(d)
    return routes, conflicts


class MatrixModelTests(unittest.TestCase):
    def test_single_input_low_has_margin(self):
        self.assertLess(logic_low_voltage(1), 0.25)
        self.assertLess(logic_low_voltage(1), VIL_GUARANTEED)

    def test_fanout_15_is_guaranteed(self):
        self.assertLess(logic_low_voltage(15), VIL_GUARANTEED)

    def test_fanout_16_is_not_claimed(self):
        self.assertGreater(logic_low_voltage(16), VIL_GUARANTEED)

    def test_full_scan_is_about_ten_ms(self):
        self.assertGreater(scan_time_ms(), 9.0)
        self.assertLess(scan_time_ms(), 10.5)

    def test_one_source_to_many_destinations(self):
        routes, conflicts = scan([(0, 0), (0, 1), (0, 48)])
        self.assertEqual(routes, {0: 0, 1: 0, 48: 0})
        self.assertFalse(conflicts)

    def test_multi_source_conflict(self):
        routes, conflicts = scan([(2, 7), (3, 7)])
        self.assertNotIn(7, routes)
        self.assertEqual(conflicts, {7})

    def test_no_cable(self):
        self.assertEqual(scan([]), ({}, set()))


if __name__ == "__main__":
    unittest.main()
