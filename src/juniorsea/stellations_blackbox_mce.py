# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
"""Black-box hydrodynamics/Koopman/ATML verifier, Poseidon 10-stellation -> 5 I2_S viewport math & JuniorMCE for `JuniorSea`.

Execution layer: pure user-space (127.0.0.1 loopback only; strictly paper_only=True, mint=False, broker=False).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .paper_liquidity import ATMLDecomposer, KoopmanShiftDMD, TernaryLiquidityManifold, is_in_quant_window_et
from .poseidon_stellations import ICOSA_STELLATIONS, PHI, TOP3_TRIAD, compute_poseidon_5viewports
from .protocol import PROTOCOL_ID, RATE, SEA_LEDGERS, SeaReceiptChain, winsor_p95_pack
from .seacraft_sim import VersusShorelineMatch, analytic_terminal_speed

EXECUTION_LAYER = "user-space"
BIND_HOST = "127.0.0.1"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
WEB3NODE_VIEWPORTS: Tuple[str, ...] = ("rotations", "state", "phase", "integrity", "match")
DIHEDRAL_ARC_DEG = round(math.degrees(math.acos(1.0 / math.sqrt(5.0))), 4)
FLOAT_EXCEPTION_SCOPE = "web3node_stellations_only"
PAPER_MAX_NOTIONAL_PCT = 0.05
JUNIOR_SVD = 0


def _canonical_digest(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def padic_distance(a: int, b: int, p: int = 3) -> float:
    """Exact p-adic ultrametric distance d_p(a, b) = p^(-v_p(a - b)) (p=3 ternary base)."""
    diff = abs(int(a) - int(b))
    if diff == 0:
        return 0.0
    v = 0
    while diff % p == 0:
        diff //= p
        v += 1
    return round(float(p) ** (-v), 8)


def log_phi_spectral_windows(vec: Sequence[float]) -> Dict[str, float]:
    n = len(vec) or 1
    bands: Dict[str, float] = {}
    for band_name, freqs in (("low_band", (1, 2)), ("mid_band", (3, 5)), ("high_band", (8, 13))):
        energy = 0.0
        for k in freqs:
            re_acc = sum(float(vec[i]) * math.cos(2.0 * math.pi * k * i / n) for i in range(n))
            im_acc = sum(float(vec[i]) * math.sin(2.0 * math.pi * k * i / n) for i in range(n))
            energy += math.sqrt(re_acc * re_acc + im_acc * im_acc) / n
        bands[band_name] = round(energy / len(freqs), 6)
    return bands


def _run_blackbox(name: str, ledger: str, fn: Callable[[Any], Any], nominal: Any, tampered: Any) -> Dict[str, Any]:
    out_a = fn(nominal)
    out_b = fn(nominal)
    out_t = fn(tampered)
    da = _canonical_digest(out_a)
    db = _canonical_digest(out_b)
    dt = _canonical_digest(out_t)
    det = da == db
    tamper_veto = dt != da
    chain = SeaReceiptChain(ledger)
    rec = chain.emit("blackbox_audit", {"name": name, "det": det, "tamper_veto": tamper_veto, "digest": da[:16]})
    return {
        "name": name,
        "ok": det and tamper_veto,
        "deterministic": det,
        "tamper_rejected": tamper_veto,
        "digest": da,
        "tampered_digest": dt,
        "close": rec["close"],
        "execution_layer": EXECUTION_LAYER,
        "protocol": PROTOCOL_ID,
    }


def verify_seacraft_blackbox(max_ticks: int = 120) -> Dict[str, Any]:
    """Black-box audit of SeaCraft hydrodynamics, drag fixed point & shoreline match."""
    def _sim(thrust: float) -> Dict[str, Any]:
        term = analytic_terminal_speed(thrust=thrust, lin_drag=0.35, quad_drag=0.02)
        match = VersusShorelineMatch(max_ticks=max_ticks).run()
        return {"terminal_speed": round(term, 6), "match_close": match.get("composite_close", match.get("close")), "winner": match.get("winner")}

    return _run_blackbox("seacraft_hydro", "poseidon_hydro", _sim, 4.0, 4.5)


def verify_koopman_atml_blackbox() -> Dict[str, Any]:
    """Black-box audit of paper-only ATML b1.58 modes & JUNIOR_SVD=0 Koopman DMD."""
    def _eval(series: Sequence[float]) -> Dict[str, Any]:
        liq = TernaryLiquidityManifold().evaluate(series)
        atml = ATMLDecomposer().decompose(series, rank=3)
        dmd = KoopmanShiftDMD().fit_predict(series)
        paper_locked = bool(liq.get("paper_only") is True and liq.get("mint") is False and liq.get("broker") is False)
        svd_zero = bool(atml.get("svd_executed") is False)
        return {
            "paper_locked": paper_locked,
            "svd_zero": svd_zero,
            "regime": liq.get("regime"),
            "i2s_hex": liq.get("i2s_hex"),
            "atml_modes": atml.get("modes"),
            "dmd": dmd,
            "quant_lock_0800": is_in_quant_window_et("08:00"),
            "quant_lock_1200": is_in_quant_window_et("12:00"),
        }

    nominal = [0.2, 0.5, 0.8, 0.4, 0.9, 0.6, 0.7, 0.3, 0.85, 0.45, 0.65, 0.95]
    tampered = [-0.9, -0.5, -0.8, -0.4, -0.9, -0.6, -0.7, -0.3, -0.85, -0.45, -0.65, -0.95]
    res = _run_blackbox("koopman_atml_paper", "paper_liquidity", _eval, nominal, tampered)
    res["paper_only"] = True
    res["mint"] = False
    res["broker"] = False
    res["junior_svd"] = JUNIOR_SVD
    return res


def project_stellations_to_web3node_5viewports(
    signal_vec: Sequence[float],
    cavity_shear_limit: float = 0.85,
) -> Dict[str, Any]:
    """Bridge Poseidon 10 icosahedral stellations -> 5 canonical Web3Node I2_S viewports.

    Maps Poseidon viewports onto (`rotations`, `state`, `phase`, `integrity`, `match`) with
    TOP-3 triad gravity, p=3 ultrametric triad distance, log-phi spectral windows & mint=False.
    """
    base = [float(x) for x in signal_vec] or [math.sin((i + 1) * PHI) for i in range(32)]
    while len(base) < 32:
        base.append(math.sin((len(base) + 1) * PHI))
    base = base[:32]

    pos = compute_poseidon_5viewports(base, cavity_shear_limit=cavity_shear_limit)
    pos_vps = pos.get("viewports", {})
    pos_keys = ("stellation-arc", "dash-viewport", "hydro-shear", "gaia-spine", "triad-gravity")
    web3_viewports = {wkey: pos_vps.get(pkey, "") for wkey, pkey in zip(WEB3NODE_VIEWPORTS, pos_keys)}

    clones = pos.get("stellations", pos.get("clones", {}))
    triad_energies = [int(clones.get(name, {}).get("energy", 0)) for name in TOP3_TRIAD]
    p3_triad = padic_distance(triad_energies[0], triad_energies[2], p=3) if len(triad_energies) == 3 else 0.0
    bands = log_phi_spectral_windows(base)

    chain = SeaReceiptChain("poseidon_omega_stellations")
    rec = chain.emit(
        "stellations_web3node_5vp",
        {"web3_viewports": web3_viewports, "triad_p3": p3_triad, "quarantined": pos.get("quarantined", False)},
    )
    return {
        "ok": not bool(pos.get("quarantined", False)),
        "protocol": PROTOCOL_ID,
        "execution_layer": EXECUTION_LAYER,
        "stellation_count": len(ICOSA_STELLATIONS),
        "top3_triad": list(TOP3_TRIAD),
        "triad_energies": triad_energies,
        "padic_p3_triad_distance": p3_triad,
        "dihedral_arc_deg": DIHEDRAL_ARC_DEG,
        "float_exception_scope": FLOAT_EXCEPTION_SCOPE,
        "cavity_shear": pos.get("cavity_shear"),
        "quarantined": bool(pos.get("quarantined", False)),
        "log_phi_spectral_windows": bands,
        "web3node_viewports": web3_viewports,
        "poseidon_close": pos.get("close"),
        "paper_only": True,
        "mint": False,
        "paper_max_notional_pct": PAPER_MAX_NOTIONAL_PCT,
        "junior_svd": JUNIOR_SVD,
        "close": rec["close"],
    }


def evaluate_sea_mce_envelope(bind_host: str = BIND_HOST, mint: bool = False) -> Dict[str, Any]:
    """Evaluate JuniorMCE (Mesh x Compute x Envelope) for JuniorSea (paper-only, mint=False)."""
    bb_hydro = verify_seacraft_blackbox(max_ticks=60)
    bb_quant = verify_koopman_atml_blackbox()
    vp = project_stellations_to_web3node_5viewports([math.sin((i + 1) * PHI) for i in range(32)])
    loopback_ok = (bind_host or "").strip().lower() in LOOPBACK_HOSTS
    mesh_ok = len(SEA_LEDGERS) == 6 and bool(vp["close"]) and vp["stellation_count"] == 10
    compute_ok = bool(bb_hydro["ok"] and bb_quant["ok"] and vp["ok"]) and JUNIOR_SVD == 0
    envelope_ok = loopback_ok and (mint is False) and (vp["paper_only"] is True)
    ok = mesh_ok and compute_ok and envelope_ok
    chain = SeaReceiptChain("hermes_shoreline")
    rec = chain.emit("sea_mce_eval", {"ok": ok, "vp": vp["close"], "hydro": bb_hydro["close"]})
    return {
        "ok": ok,
        "protocol": PROTOCOL_ID,
        "execution_layer": EXECUTION_LAYER,
        "bind": bind_host,
        "rate": RATE,
        "paper_only": True,
        "mint": mint,
        "mesh": {"ok": mesh_ok, "sea_ledgers": len(SEA_LEDGERS), "stellations": vp["stellation_count"], "vp_close": vp["close"]},
        "compute": {"ok": compute_ok, "hydro_ok": bb_hydro["ok"], "koopman_atml_ok": bb_quant["ok"], "junior_svd": JUNIOR_SVD},
        "envelope": {"ok": envelope_ok, "loopback_ok": loopback_ok, "mint": mint},
        "close": rec["close"],
    }


def _selftest() -> int:
    res = evaluate_sea_mce_envelope()
    print(json.dumps({"ok": res["ok"], "execution_layer": EXECUTION_LAYER, "close": res["close"]}, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="JuniorSea stellations, black-box & JuniorMCE verifier")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    sys.exit(_selftest() if args.selftest else 0)
