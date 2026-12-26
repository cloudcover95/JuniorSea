# SPDX-License-Identifier: MIT
"""Unit tests for `JuniorSea` hydrodynamics, shoreline versus race, Poseidon stellations, and paper liquidity."""
from __future__ import annotations

import copy
import unittest

from juniorsea.mcp_stdio import selftest as mcp_selftest
from juniorsea.paper_liquidity import evaluate_paper_liquidity_cycle
from juniorsea.poseidon_stellations import compute_poseidon_5viewports
from juniorsea.protocol import SeaReceiptChain, pack_trits_i2s
from juniorsea.seacraft_sim import DT, SeaCraft, VersusShorelineMatch, analytic_terminal_speed, steer_from_keys


class TestJuniorSea(unittest.TestCase):
    def test_buoyancy_drag_current_and_reverse_rudder(self) -> None:
        c = SeaCraft(current=(0.5, 0.0))
        for _ in range(3600):
            c.step(0, 0, DT)
        self.assertAlmostEqual(c.pose.x, 30.0, delta=0.1)

        d = SeaCraft()
        for _ in range(3600):
            d.step(1, 0, DT)
        self.assertAlmostEqual(d.speed, analytic_terminal_speed(), delta=0.05)

        rev = SeaCraft()
        rev.speed = -2.0
        for _ in range(60):
            rev.step(-1, steer_from_keys(True, False), DT)
        self.assertLess(rev.pose.yaw, 0.0)

    def test_versus_determinism_and_composite_tamper(self) -> None:
        m1 = VersusShorelineMatch().run()
        m2 = VersusShorelineMatch().run()
        self.assertEqual(m1["chain_tip"], m2["chain_tip"])
        self.assertTrue(m1["coop_complete"])

        chain = SeaReceiptChain("poseidon_hydro")
        chain.emit("sea_throttle", {"seq": 1, "trit_hex": pack_trits_i2s([1, -1])})
        self.assertTrue(chain.verify())
        bad = copy.deepcopy(chain)
        bad.entries[0]["data"]["seq"] = 77
        self.assertFalse(bad.verify())

    def test_stellations_paper_quant_lock_and_mcp(self) -> None:
        st = compute_poseidon_5viewports([])
        self.assertTrue(st["ok"])
        self.assertEqual(len(st["viewports"]), 5)

        ok_liq = evaluate_paper_liquidity_cycle(et_hhmm="11:00", scheduled_sidecar=True)
        self.assertTrue(ok_liq["ok"])
        self.assertFalse(ok_liq["atml"]["svd_executed"])
        self.assertFalse(ok_liq["koopman"]["svd_executed"])

        blk_liq = evaluate_paper_liquidity_cycle(et_hhmm="08:15", scheduled_sidecar=True)
        self.assertFalse(blk_liq["ok"])

        self.assertEqual(mcp_selftest()["selftest"], "PASS")


if __name__ == "__main__":
    unittest.main()
