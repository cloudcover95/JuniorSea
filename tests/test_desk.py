# SPDX-License-Identifier: MIT
import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from juniorsea.desk import consensus, packet, PaperLedger, score_outcomes, bench, FLAGS

class TestDesk(unittest.TestCase):
    def test_up(self):
        c = consensus([100000 + 10*k*k for k in range(12)])
        self.assertEqual(c["direction_trit"], 1)
    def test_ghost_abstains(self):
        self.assertEqual(consensus([100000]*12)["state"], "abstain")
    def test_packet_sealed(self):
        p = packet([100000 + 10*k*k for k in range(12)])
        self.assertFalse(p["advice"]); self.assertFalse(p["executed"])
        self.assertEqual(len(p["close_256"]), 64)
    def test_paper_cap(self):
        led = PaperLedger()
        self.assertEqual(led.add(250000)["state"], "paper")
        self.assertEqual(led.add(250001)["state"], "refused_cap")
    def test_outcomes_denominator(self):
        s = score_outcomes([(1,1),(0,1),(-1,1)])
        self.assertEqual(s["n"], 3); self.assertEqual(s["hits"], 1)
    def test_flags_bench(self):
        self.assertFalse(any(FLAGS.values()))
        b = bench(); self.assertEqual(b["etched"]+b["photon"]+b["passed"], 400)
        self.assertEqual(b, bench())

if __name__ == "__main__":
    unittest.main()
