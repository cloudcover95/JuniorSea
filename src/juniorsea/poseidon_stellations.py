# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
"""Poseidon 10 Icosahedral Stellations, TOP-3 Triad Gravity & 5-Viewport MCE Quantizer."""
from __future__ import annotations

import math
from typing import Any, Dict, Sequence

from .protocol import SeaReceiptChain, winsor_p95_pack

PHI = (1.0 + math.sqrt(5.0)) / 2.0

ICOSA_STELLATIONS = (
    "icosa_core",
    "triakis_first",
    "great_dodeca",
    "small_triambic",
    "compound_five_octa",
    "compound_five_tetra",
    "medial_triambic",
    "great_stellated_dodeca",
    "excavated_dodeca",
    "final_echidnahedron",
)

TOP3_TRIAD = ("icosa_core", "compound_five_tetra", "final_echidnahedron")
VIEWPORT_KEYS = ("dash-viewport", "gaia-spine", "hydro-shear", "triad-gravity", "stellation-arc")


def compute_poseidon_5viewports(
    signal_vec: Sequence[float],
    cavity_shear_limit: float = 0.85,
) -> Dict[str, Any]:
    """Project bounded FP32 icosahedral stellation geometry into 5 quantized 2-bit I2_S viewports."""
    base = [float(x) for x in signal_vec] or [math.sin(i * PHI) for i in range(32)]
    while len(base) < 32:
        base.append(math.sin((len(base) + 1) * PHI))
    base = base[:32]

    clones: Dict[str, Dict[str, Any]] = {}
    for idx, name in enumerate(ICOSA_STELLATIONS):
        phase = (idx + 1) * (math.pi / 10.0)
        rot = [base[i] * math.cos(phase) + base[(i + 1) % 32] * math.sin(phase) * (1.0 / PHI) for i in range(32)]
        pk = winsor_p95_pack(rot)
        clones[name] = {"i2s_hex": pk["i2s_hex"], "energy": pk["active"], "scale": pk["scale"]}

    # Cavity shear safety gate (`<= 0.85` admitted; `> 0.85` quarantined)
    mean_abs = sum(abs(v) for v in base) / float(len(base))
    peak_abs = max(abs(v) for v in base) or 1.0
    cavity_shear = round(min(1.0, (peak_abs - mean_abs) / max(peak_abs, 1e-6) * 0.85), 4)
    quarantined = cavity_shear > cavity_shear_limit

    viewports: Dict[str, str] = {}
    for v_idx, vkey in enumerate(VIEWPORT_KEYS):
        vp_vec = [base[(i + v_idx * 3) % 32] * (PHI if i % 2 == 0 else 1.0) for i in range(16)]
        viewports[vkey] = winsor_p95_pack(vp_vec)["i2s_hex"]

    triad_hex = "".join(clones[t]["i2s_hex"][:4] for t in TOP3_TRIAD)
    chain = SeaReceiptChain("poseidon_omega_stellations")
    rec = chain.emit(
        "poseidon_5viewports",
        {
            "clones": len(clones),
            "cavity_shear": cavity_shear,
            "quarantined": quarantined,
            "trit_hex": viewports["dash-viewport"],
        },
    )
    return {
        "ok": (not quarantined) and chain.verify(),
        "svd_removed": True,
        "fp32_scope": "icosa_stellation_geometry_only",
        "stellation_count": len(clones),
        "top3_triad": list(TOP3_TRIAD),
        "triad_signature": triad_hex,
        "cavity_shear": cavity_shear,
        "quarantined": quarantined,
        "viewports": viewports,
        "close": rec["close"],
    }
