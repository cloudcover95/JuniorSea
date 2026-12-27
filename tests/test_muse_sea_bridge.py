# SPDX-License-Identifier: MIT
# Protocol: goldend-osai-omega/1
from __future__ import annotations

import unittest

from juniorsea.muse_sea_bridge import (
    SEA_RUNTIME_BRIDGE,
    SEA_SIBLING_SLOTS,
    PaperProfitOracle,
    build_sea_4b_feature_pack,
    seal_land_sea_muse_handoff,
    selftest,
)
from juniorsea.protocol import PROTOCOL_ID, RATE


class TestMuseSeaBridge(unittest.TestCase):
    def test_paper_profit_oracle_branches(self) -> None:
        oracle = PaperProfitOracle()
        ghost = oracle.evaluate_paper_inference(100.0, 0.0, 0, 0.0, {"velocity": 0, "acceleration": 0})
        self.assertEqual(ghost["short_term_inference"], "GHOSTING")
        self.assertTrue(ghost["paper_only"])
        self.assertFalse(ghost["mint"])

        acc = oracle.evaluate_paper_inference(
            100.0, 0.0, 0, -2.5,
            {"velocity": 0.5, "acceleration": 0.2, "projections": {"7d": {"velocity": 0.4}, "30d": {"velocity": 0.2}}},
        )
        self.assertEqual(acc["tax_strategy_call"], "ACCUMULATE (Deep Value Consensus)")

        tlh = oracle.evaluate_paper_inference(
            90.0, 100.0, 400, -1.0,
            {"velocity": -0.2, "acceleration": -0.1, "projections": {"7d": {"velocity": -0.1}, "30d": {"velocity": -0.2}}},
        )
        self.assertTrue(tlh["tax_strategy_call"].startswith("TAX-LOSS HARVEST"))
        self.assertTrue(tlh["long_term_eligible"])

    def test_sea_pack_and_land_handoff(self) -> None:
        sea = build_sea_4b_feature_pack()
        self.assertEqual(sea["protocol"], PROTOCOL_ID)
        self.assertEqual(sea["rate"], RATE)
        self.assertEqual(sea["bind_host"], "127.0.0.1")
        self.assertFalse(SEA_RUNTIME_BRIDGE["watts_measured"])
        self.assertEqual(len(SEA_SIBLING_SLOTS), 6)

        handoff = seal_land_sea_muse_handoff({"protocol": PROTOCOL_ID, "land_tip": "b" * 16, "land_i2s_hex": "24"})
        self.assertTrue(handoff["ok"])
        self.assertEqual(len(handoff["composite_close"]), 16)

        with self.assertRaises(ValueError):
            seal_land_sea_muse_handoff({"protocol": "wrong/0", "land_tip": "b" * 16, "land_i2s_hex": "24"})

    def test_selftest(self) -> None:
        res = selftest()
        self.assertTrue(res["ok"])
        self.assertEqual(res["selftest"], "PASS")


if __name__ == "__main__":
    unittest.main()
