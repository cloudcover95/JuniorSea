# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
"""CLI & End-to-End Self-Test for `JuniorSea`."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from .paper_liquidity import evaluate_paper_liquidity_cycle
from .poseidon_stellations import compute_poseidon_5viewports
from .protocol import PROTOCOL_ID, RATE, SEA_LEDGERS, canonical_close
from .seacraft_sim import DT, SeaCraft, VersusShorelineMatch, analytic_terminal_speed, forward, steer_from_keys


def selftest() -> Dict[str, Any]:
    # 1. Buoyancy settle (0.5m drop -> |y| < 0.01m) & quadratic drag analytic root (7.8802 m/s)
    c_buoy = SeaCraft()
    c_buoy.pose.y = 0.5
    for _ in range(600):
        c_buoy.step(0, 0, DT)
    assert abs(c_buoy.pose.y) < 0.01, c_buoy.pose.y

    c_drag = SeaCraft()
    for _ in range(3600):
        c_drag.step(1, 0, DT)
    v_analytic = analytic_terminal_speed()
    assert abs(c_drag.speed - v_analytic) < 0.05, (c_drag.speed, v_analytic)

    # 2. Control law: KeyA = +1 yaw = screen-left (-X forward)
    c_turn = SeaCraft()
    c_turn.speed = 4.0
    for _ in range(60):
        c_turn.step(1, steer_from_keys(True, False), DT)
    assert c_turn.pose.yaw > 0.0 and forward(c_turn.pose.yaw)[0] < 0.0

    # 3. Shoreline versus/co-op race + 10 stellations + paper-only ATML/Koopman
    match = VersusShorelineMatch().run()
    assert match["ok"] and match["coop_complete"]
    stell = compute_poseidon_5viewports([])
    assert stell["ok"] and stell["stellation_count"] == 10 and stell["svd_removed"] is True
    liq = evaluate_paper_liquidity_cycle(et_hhmm="10:30", scheduled_sidecar=True)
    assert liq["ok"] and liq["paper_only"] is True and liq["mint"] is False
    liq_blocked = evaluate_paper_liquidity_cycle(et_hhmm="07:45", scheduled_sidecar=True)
    assert liq_blocked["ok"] is False and "quant_window" in liq_blocked["blocked_reason"]

    note = (
        f"receipt: juniorsea_cli selftest | ledgers={len(SEA_LEDGERS)} "
        f"| terminal_v={c_drag.speed:.4f} | match_tip={match['chain_tip']} | rate={RATE}"
    )
    return {
        "protocol": PROTOCOL_ID,
        "selftest": "PASS",
        "kingdom": "Sea",
        "ledgers_registered": len(SEA_LEDGERS),
        "terminal_speed_m_s": round(c_drag.speed, 4),
        "analytic_speed_m_s": round(v_analytic, 4),
        "versus_winner": match["winner"],
        "versus_tip": match["chain_tip"],
        "stellations_close": stell["close"],
        "paper_liquidity_close": liq["close"],
        "close": canonical_close(match["chain_tip"], bytes.fromhex(stell["viewports"]["dash-viewport"]), note),
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="JuniorSea — Sovereign Hydrodynamics, Stellations & Paper Liquidity")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--versus", action="store_true")
    ap.add_argument("--stellations", action="store_true")
    args = ap.parse_args(argv)
    if args.versus:
        out: Dict[str, Any] = VersusShorelineMatch().run()
    elif args.stellations:
        out = compute_poseidon_5viewports([])
    else:
        out = selftest()
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
