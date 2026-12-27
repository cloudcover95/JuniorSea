# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
"""JuniorSea 4B Muse Sandbox, Paper ProfitOracle & Land->Sea Handoff Bridge.

Bridges JuniorSea's maritime/spectral/paper-liquidity stack (SeaCraft 1/60s hydrodynamics,
Poseidon 10->5 I2_S stellations, paper-only ATML/Koopman DMD with JUNIOR_SVD=0) into:
  - 4B BitNet b1.58 side-training feature packs (Winsor-P95 I2_S + SeaReceiptChain close)
  - Paper-only multi-horizon `PaperProfitOracle` kinematics/consensus evaluator (`mint=False`)
  - Sea-kingdom sibling slots (JuniorStock #10, JuniorQuant #11, stocksnode #12,
    web3node #13, JuniorSOL #14, JuniorPoker #19)
  - Composite Land->Sea shoreline handoff receipt sealing
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from .paper_liquidity import evaluate_paper_liquidity_cycle
from .poseidon_stellations import compute_poseidon_5viewports
from .protocol import (
    BIND_HOST,
    FLAGS,
    PROTOCOL_ID,
    RATE,
    SeaReceiptChain,
    canonical_close,
    winsor_p95_pack,
)
from .seacraft_sim import VersusShorelineMatch, analytic_terminal_speed

EXECUTION_PLANE = "user-space"
MUSE_4B_TARGET = "muse-4b-b158-i2s"

SEA_SIBLING_SLOTS: Dict[str, Dict[str, Any]] = {
    "JuniorStock": {"slot": 10, "plane": "stock", "role": "quant-book", "binding": "kernel/stock/privilege_split.py paper-gate"},
    "JuniorQuant": {"slot": 11, "plane": "stock", "role": "quant", "binding": "kernel/stock/ingest_trit.py atml-45w"},
    "stocksnode": {"slot": 12, "plane": "stock", "role": "quant", "binding": "kernel/stock/consume_research.py telemetry-jsonl"},
    "web3node": {"slot": 13, "plane": "vault", "role": "web3", "binding": "web3node/deck_port.py receipt-chain"},
    "JuniorSOL": {"slot": 14, "plane": "vault", "role": "web3", "binding": "kernel/sol/consensus_vault.py naming-preferred"},
    "JuniorPoker": {"slot": 19, "plane": "notes", "role": "vertical", "binding": "127.0.0.1 sha3-256 holdem"},
}

SEA_RUNTIME_BRIDGE: Dict[str, Any] = {
    "kingdom": "Sea",
    "vessel": "SeaCraft",
    "protocol": PROTOCOL_ID,
    "bind_host": BIND_HOST,
    "execution_plane": EXECUTION_PLANE,
    "watts_measured": False,
    "paper_only": True,
    "runtimes": {
        "python_engine": "juniorsea.seacraft_sim + poseidon_stellations + paper_liquidity",
        "linux_kernel_target": "csrc/goldend_trit.c (x86_64/aarch64-neon, 32KB tile)",
        "metal_runtime_target": "arm64-apple-darwin / asahi-mlx (TQ2_0 export only)",
        "mcp_stdio": "juniorsea.mcp_stdio",
    },
}


class PaperProfitOracle:
    """Paper-only multi-horizon kinematics consensus oracle (mint=False, broker=False).

    Mirrors the audited `jc_omni.profit_oracle.ProfitOracle` contract strictly for
    offline/sandbox research and 4B Muse feature conditioning; never executes trades.
    """

    def __init__(self) -> None:
        self.long_term_days = 365

    def evaluate_paper_inference(
        self,
        current_price: float,
        cost_basis: float,
        days_held: int,
        z_score: float,
        math_status: Dict[str, Any],
    ) -> Dict[str, Any]:
        projections = math_status.get("projections", {})
        short_v = float(math_status.get("velocity", 0.0))
        accel = float(math_status.get("acceleration", 0.0))

        if short_v == 0.0 and accel == 0.0:
            return {
                "paper_only": True,
                "mint": False,
                "broker": False,
                "short_term_inference": "GHOSTING",
                "macro_trend_inference": "INSUFFICIENT DATA",
                "tax_strategy_call": "ENGINE_OFFLINE",
            }

        v7 = float(projections.get("7d", {}).get("velocity", 0.0))
        v30 = float(projections.get("30d", {}).get("velocity", 0.0))

        if short_v > 0 and accel > 0:
            short_trend = "Aggressive Bullish"
        elif short_v > 0 and accel <= 0:
            short_trend = "Exhausted Bullish"
        elif short_v < 0 and accel < 0:
            short_trend = "Aggressive Bearish"
        else:
            short_trend = "Exhausted Bearish"

        if short_v > 0 and v30 > 0:
            cycle = "Macro Expansion"
        elif short_v < 0 and v30 < 0:
            cycle = "Macro Contraction"
        else:
            cycle = "Transition Phase"
        outlook = f"7d: {'Bull' if v7 > 0 else 'Bear'} | 30d: {'Bull' if v30 > 0 else 'Bear'} | {cycle}"

        tax_call = "WATCHING"
        if cost_basis == 0:
            if z_score < -2.0 and accel > 0 and v7 > 0:
                tax_call = "ACCUMULATE (Deep Value Consensus)"
            elif z_score > 2.0 and accel < 0:
                tax_call = "AVOID (Overbought Breakdown)"
        else:
            pnl_raw = current_price - cost_basis
            if pnl_raw < 0 and accel < 0:
                tax_call = f"TAX-LOSS HARVEST (-${abs(pnl_raw):.2f})"
            elif pnl_raw > 0 and accel < 0 and z_score > 1.5:
                tax_call = f"TAKE PROFITS (+${pnl_raw:.2f})"

        return {
            "paper_only": True,
            "mint": False,
            "broker": False,
            "days_held": int(days_held),
            "long_term_eligible": int(days_held) >= self.long_term_days,
            "short_term_inference": short_trend,
            "macro_trend_inference": outlook,
            "tax_strategy_call": tax_call,
        }


def build_sea_4b_feature_pack(
    et_hhmm: str = "10:30",
    prev_close: Optional[str] = None,
) -> Dict[str, Any]:
    """Pack SeaCraft hydrodynamics, Poseidon 5-viewports, and paper ATML/Koopman into a 4B I2_S frame."""
    match = VersusShorelineMatch().run()
    stell = compute_poseidon_5viewports([])
    liq = evaluate_paper_liquidity_cycle(et_hhmm=et_hhmm, scheduled_sidecar=True)
    oracle = PaperProfitOracle().evaluate_paper_inference(
        current_price=100.0,
        cost_basis=0.0,
        days_held=0,
        z_score=-2.25,
        math_status={"velocity": 0.4, "acceleration": 0.15, "projections": {"7d": {"velocity": 0.3}, "30d": {"velocity": 0.2}}},
    )

    v_term = analytic_terminal_speed()
    features: List[float] = [
        v_term / 10.0,
        1.0 if match["coop_complete"] else -1.0,
        float(stell["stellation_count"]) / 10.0,
        1.0 if stell["svd_removed"] else -1.0,
        1.0 if liq["ok"] else -1.0,
        1.0 if oracle["paper_only"] else -1.0,
        0.05,
        -0.5 if oracle["tax_strategy_call"].startswith("AVOID") else 0.5,
    ]
    pk = winsor_p95_pack(features)
    chain = SeaReceiptChain("poseidon_hydro")
    if prev_close:
        chain.prev = prev_close
    entry = chain.emit(
        "muse_sea_4b",
        {
            "target": MUSE_4B_TARGET,
            "vessel": "SeaCraft",
            "winner": match["winner"],
            "paper_only": True,
            "trit_hex": pk["i2s_hex"],
        },
    )
    note = entry["note"]
    return {
        "ok": True,
        "protocol": PROTOCOL_ID,
        "rate": RATE,
        "bind_host": BIND_HOST,
        "execution_plane": EXECUTION_PLANE,
        "kingdom": "Sea",
        "target_4b": MUSE_4B_TARGET,
        "flags": dict(FLAGS),
        "versus_tip": match["chain_tip"],
        "stellations_close": stell["close"],
        "paper_liquidity_ok": liq["ok"],
        "paper_oracle": oracle,
        "i2s_hex": pk["i2s_hex"],
        "sea_slots": sorted(SEA_SIBLING_SLOTS.keys()),
        "runtime_bridge": dict(SEA_RUNTIME_BRIDGE),
        "note": note,
        "close": entry["close"],
    }


def seal_land_sea_muse_handoff(
    land_capsule: Dict[str, Any],
    et_hhmm: str = "10:30",
) -> Dict[str, Any]:
    """Consume a JuniorLand shoreline capsule and seal a Land<->Sea 4B Muse composite receipt."""
    if land_capsule.get("protocol") != PROTOCOL_ID:
        raise ValueError("land_capsule protocol mismatch")
    land_tip = str(land_capsule.get("land_tip", ""))
    land_i2s = str(land_capsule.get("land_i2s_hex", ""))
    if len(land_tip) != 16 or not land_i2s:
        raise ValueError("land_capsule missing valid land_tip or land_i2s_hex")

    sea_pack = build_sea_4b_feature_pack(et_hhmm=et_hhmm, prev_close=land_tip)
    combined_pack = bytes.fromhex(land_i2s) + bytes.fromhex(sea_pack["i2s_hex"])
    note = (
        f"receipt: land_sea_muse_handoff target={MUSE_4B_TARGET} "
        f"land_tip={land_tip} sea_tip={sea_pack['close']} rate={RATE}"
    )
    composite_close = canonical_close(sea_pack["close"], combined_pack, note)
    return {
        "ok": True,
        "protocol": PROTOCOL_ID,
        "rate": RATE,
        "bind_host": BIND_HOST,
        "execution_plane": EXECUTION_PLANE,
        "paper_only": True,
        "flags": dict(FLAGS),
        "land_tip": land_tip,
        "sea_tip": sea_pack["close"],
        "land_i2s_hex": land_i2s,
        "sea_i2s_hex": sea_pack["i2s_hex"],
        "note": note,
        "composite_close": composite_close,
    }


def selftest() -> Dict[str, Any]:
    sea = build_sea_4b_feature_pack()
    synthetic_land = {
        "protocol": PROTOCOL_ID,
        "land_tip": "a" * 16,
        "land_i2s_hex": "24",
    }
    h1 = seal_land_sea_muse_handoff(synthetic_land)
    h2 = seal_land_sea_muse_handoff(synthetic_land)
    assert h1 == h2 and len(h1["composite_close"]) == 16
    assert sea["paper_oracle"]["tax_strategy_call"] == "ACCUMULATE (Deep Value Consensus)"
    return {
        "ok": True,
        "selftest": "PASS",
        "protocol": PROTOCOL_ID,
        "kingdom": "Sea",
        "sea_close": sea["close"],
        "composite_close": h1["composite_close"],
    }


if __name__ == "__main__":
    print(json.dumps(selftest(), indent=2))
