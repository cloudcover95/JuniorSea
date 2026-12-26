# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
"""Paper-Only Maritime/Quant Liquidity Manifold, ATML b1.58 Modes & JUNIOR_SVD=0 Koopman DMD."""
from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional, Sequence

from .protocol import SeaReceiptChain, pack_trits_i2s, winsor_p95_pack

QUANT_START_MIN = 7 * 60 + 5   # 07:05 ET
QUANT_END_MIN = 9 * 60 + 5     # 09:05 ET


def is_in_quant_window_et(hhmm: Optional[str] = None) -> bool:
    """Check `07:05–09:05` `America/Indiana/Indianapolis` (ET) quant-window non-interference lock."""
    if hhmm:
        h_s, m_s = hhmm.strip().split(":", 1)
        mins = int(h_s) * 60 + int(m_s)
    else:
        try:
            from zoneinfo import ZoneInfo

            now = datetime.datetime.now(ZoneInfo("America/Indiana/Indianapolis"))
        except Exception:
            now = datetime.datetime.now()
        mins = now.hour * 60 + now.minute
    return QUANT_START_MIN <= mins <= QUANT_END_MIN


class TernaryLiquidityManifold:
    """Quantizes order-flow / tide-flow series into paper-only ternary regimes (`{-1, 0, +1}`)."""

    def evaluate(self, flow_series: Sequence[float]) -> Dict[str, Any]:
        pk = winsor_p95_pack(flow_series)
        net = sum(pk["trits"])
        regime = "ACCUMULATION" if net > 1 else ("DRAWDOWN_GUARD" if net < -1 else "NEUTRAL_EQUILIBRIUM")
        return {
            "paper_only": True,
            "mint": False,
            "broker": False,
            "pool": "held",
            "regime": regime,
            "net_trit_impulse": net,
            "i2s_hex": pk["i2s_hex"],
            "scale": pk["scale"],
        }


class ATMLDecomposer:
    """BitNet b1.58 structural ternary modes with isolated diagonal energy `Sigma` (`JUNIOR_SVD=0`)."""

    def decompose(self, series: Sequence[float], rank: int = 3) -> Dict[str, Any]:
        vals = [float(x) for x in series]
        n = len(vals)
        modes: List[Dict[str, Any]] = []
        residual = list(vals)
        for k in range(rank):
            pk = winsor_p95_pack(residual)
            tr = pk["trits"][:n]
            denom = max(1, sum(abs(t) for t in tr))
            sigma_k = sum(residual[i] * tr[i] for i in range(n)) / float(denom)
            residual = [residual[i] - sigma_k * tr[i] for i in range(n)]
            modes.append({"mode": k, "sigma": round(abs(sigma_k), 6), "sign": 1 if sigma_k >= 0 else -1, "i2s_hex": pk["i2s_hex"]})
        return {"ok": True, "svd_executed": False, "rank": rank, "modes": modes}


class KoopmanShiftDMD:
    """Shift-lagged ternary observable transition estimator (`JUNIOR_SVD=0`, zero dense SVD)."""

    def fit_predict(self, series: Sequence[float]) -> Dict[str, Any]:
        pk = winsor_p95_pack(series)
        tr = pk["trits"]
        if len(tr) < 4:
            return {"ok": True, "svd_executed": False, "next_trit": 0, "eigen_proxy": 0.0}
        num = sum(tr[i] * tr[i + 1] for i in range(len(tr) - 1))
        den = max(1, sum(tr[i] * tr[i] for i in range(len(tr) - 1)))
        lam = max(-1.0, min(1.0, float(num) / float(den)))
        pred = lam * tr[-1]
        nxt = 1 if pred > 0.25 else (-1 if pred < -0.25 else 0)
        return {
            "ok": True,
            "svd_executed": False,
            "eigen_proxy": round(lam, 6),
            "next_trit": nxt,
            "trit_hex": pack_trits_i2s([nxt, tr[-1], tr[-2], tr[-3]]),
        }


def evaluate_paper_liquidity_cycle(
    series: Sequence[float] = (0.4, 0.7, 0.9, 0.3, -0.2, 0.6, 0.85, 0.95),
    et_hhmm: str = "10:30",
    scheduled_sidecar: bool = False,
) -> Dict[str, Any]:
    if scheduled_sidecar and is_in_quant_window_et(et_hhmm):
        return {
            "ok": False,
            "paper_only": True,
            "blocked_reason": "quant_window_non_interference_0705_0905_et",
            "et_hhmm": et_hhmm,
        }
    man = TernaryLiquidityManifold().evaluate(series)
    atml = ATMLDecomposer().decompose(series, rank=3)
    koop = KoopmanShiftDMD().fit_predict(series)
    chain = SeaReceiptChain("paper_liquidity")
    rec = chain.emit(
        "paper_liquidity_eval",
        {"regime": man["regime"], "next_trit": koop["next_trit"], "trit_hex": man["i2s_hex"]},
    )
    return {
        "ok": chain.verify(),
        "paper_only": True,
        "mint": False,
        "broker": False,
        "manifold": man,
        "atml": atml,
        "koopman": koop,
        "close": rec["close"],
    }
