# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
"""JuniorSea — Sovereign Hydrodynamics, 5-Viewport Stellations & Paper Liquidity."""
from __future__ import annotations

from .paper_liquidity import ATMLDecomposer, KoopmanShiftDMD, TernaryLiquidityManifold, is_in_quant_window_et
from .poseidon_stellations import ICOSA_STELLATIONS, TOP3_TRIAD, compute_poseidon_5viewports
from .protocol import PROTOCOL_ID, RATE, SEA_LEDGERS, SeaReceiptChain, pack_trits_i2s, winsor_p95_pack
from .seacraft_sim import DT, Pose, SeaCraft, VersusShorelineMatch, analytic_terminal_speed, forward, heading_steer, steer_from_keys

__version__ = "0.1.0"
__all__ = [
    "ATMLDecomposer",
    "DT",
    "ICOSA_STELLATIONS",
    "KoopmanShiftDMD",
    "PROTOCOL_ID",
    "Pose",
    "RATE",
    "SEA_LEDGERS",
    "SeaCraft",
    "SeaReceiptChain",
    "TOP3_TRIAD",
    "TernaryLiquidityManifold",
    "VersusShorelineMatch",
    "analytic_terminal_speed",
    "compute_poseidon_5viewports",
    "forward",
    "heading_steer",
    "is_in_quant_window_et",
    "pack_trits_i2s",
    "steer_from_keys",
    "winsor_p95_pack",
]
