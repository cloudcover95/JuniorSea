# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
import math
import unittest

from juniorsea.stellations_blackbox_mce import (
    DIHEDRAL_ARC_DEG,
    EXECUTION_LAYER,
    WEB3NODE_VIEWPORTS,
    evaluate_sea_mce_envelope,
    project_stellations_to_web3node_5viewports,
    verify_koopman_atml_blackbox,
    verify_seacraft_blackbox,
)


class TestSeaStellationsBlackBoxMce(unittest.TestCase):
    def test_hydro_and_koopman_atml_blackbox_verifiers(self) -> None:
        hydro = verify_seacraft_blackbox(max_ticks=60)
        self.assertTrue(hydro["ok"])
        self.assertTrue(hydro["deterministic"])
        self.assertTrue(hydro["tamper_rejected"])
        self.assertEqual(hydro["execution_layer"], EXECUTION_LAYER)

        quant = verify_koopman_atml_blackbox()
        self.assertTrue(quant["ok"])
        self.assertTrue(quant["paper_only"])
        self.assertFalse(quant["mint"])
        self.assertFalse(quant["broker"])
        self.assertEqual(quant["junior_svd"], 0)

    def test_poseidon_10_stellations_to_5_web3node_viewports(self) -> None:
        sig = [math.sin((i + 1) * 0.6180339887) for i in range(32)]
        vp1 = project_stellations_to_web3node_5viewports(sig)
        vp2 = project_stellations_to_web3node_5viewports(sig)
        self.assertTrue(vp1["ok"])
        self.assertEqual(vp1["close"], vp2["close"])
        self.assertEqual(vp1["stellation_count"], 10)
        self.assertEqual(tuple(vp1["web3node_viewports"].keys()), WEB3NODE_VIEWPORTS)
        self.assertAlmostEqual(vp1["dihedral_arc_deg"], DIHEDRAL_ARC_DEG, places=4)
        self.assertFalse(vp1["mint"])

        # Tight cavity shear limit must quarantine high-spike signal
        spike = [100.0] + [0.0] * 31
        quar = project_stellations_to_web3node_5viewports(spike, cavity_shear_limit=0.10)
        self.assertTrue(quar["quarantined"])
        self.assertFalse(quar["ok"])

    def test_sea_mce_envelope_nominal_and_veto(self) -> None:
        nom = evaluate_sea_mce_envelope()
        self.assertTrue(nom["ok"])
        self.assertFalse(evaluate_sea_mce_envelope(bind_host="0.0.0.0")["ok"])
        self.assertFalse(evaluate_sea_mce_envelope(mint=True)["ok"])


if __name__ == "__main__":
    unittest.main()
