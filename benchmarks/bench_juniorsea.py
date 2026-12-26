#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Throughput & Hydrodynamic Accuracy Benchmark for `JuniorSea`."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from juniorsea.poseidon_stellations import compute_poseidon_5viewports  # noqa: E402
from juniorsea.protocol import PROTOCOL_ID, RATE, canonical_close  # noqa: E402
from juniorsea.seacraft_sim import DT, SeaCraft, VersusShorelineMatch, analytic_terminal_speed  # noqa: E402


def run_bench(steps: int = 200_000) -> Dict[str, Any]:
    c = SeaCraft()
    t0 = time.perf_counter()
    for i in range(steps):
        c.step(1, 1 if (i // 600) % 2 else -1, DT)
    wall = max(time.perf_counter() - t0, 1e-9)

    t_st0 = time.perf_counter()
    stell = compute_poseidon_5viewports([])
    stell_ms = (time.perf_counter() - t_st0) * 1000.0
    match = VersusShorelineMatch().run()
    assert stell["ok"] and match["ok"]

    steps_per_s = int(steps / wall)
    note = f"receipt: bench_juniorsea steps={steps} steps_s={steps_per_s} stell_ms={stell_ms:.3f} rate={RATE}"
    return {
        "protocol": PROTOCOL_ID,
        "selftest": "PASS",
        "kingdom": "Sea",
        "seacraft_steps": steps,
        "seacraft_wall_s": round(wall, 4),
        "seacraft_steps_per_s": steps_per_s,
        "sim_seconds_per_wall_s": round((steps * DT) / wall, 1),
        "analytic_terminal_speed_m_s": round(analytic_terminal_speed(), 4),
        "poseidon_5viewports_ms": round(stell_ms, 3),
        "versus_winner": match["winner"],
        "versus_land_tick": match["land"]["capture_tick"],
        "versus_sea_tick": match["sea"]["capture_tick"],
        "versus_tip": match["chain_tip"],
        "close": canonical_close(match["chain_tip"], bytes.fromhex(stell["viewports"]["dash-viewport"]), note),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Benchmark JuniorSea hydrodynamics & Poseidon stellations")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--steps", type=int, default=200_000)
    args = ap.parse_args(argv)
    n = 50_000 if args.selftest else args.steps
    print(json.dumps(run_bench(steps=n), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
