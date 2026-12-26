# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
"""Goldend protocol receipts & 6 canonical Sea Gaia ledgers for `JuniorSea`."""
from __future__ import annotations

import datetime
import hashlib
import json
from typing import Any, Dict, List, Optional, Sequence

PROTOCOL_ID = "goldend-osai-omega/1"
RATE = 0.05
BIND_HOST = "127.0.0.1"
WIRE = "junior://osai/gaia.system"
GENESIS = "0" * 16

SEA_LEDGERS = (
    "poseidon_hydro",
    "pontus_currents",
    "prometheus_forecast",
    "poseidon_omega_stellations",
    "hermes_shoreline",
    "paper_liquidity",
)

FLAGS: Dict[str, bool] = {
    "mint": False,
    "broker": False,
    "socket": False,
    "fetch": False,
    "layer_one": False,
    "model_pull": False,
    "ue5_launch": False,
    "ml_kem": False,
    "train": False,
    "hid_on_equity": False,
}

GAIA_ENC = {0: 0, 1: 1, -1: 2}


def pack_trits_i2s(trits: Sequence[int]) -> str:
    vals = [int(t) for t in trits]
    for v in vals:
        if v not in (-1, 0, 1):
            raise ValueError(f"trit must be in {{-1, 0, +1}}, got {v}")
    pad = (4 - (len(vals) % 4)) % 4
    if pad:
        vals.extend([0] * pad)
    out = bytearray(len(vals) // 4)
    for bi in range(len(out)):
        acc = 0
        for k in range(4):
            acc |= GAIA_ENC[vals[bi * 4 + k]] << (2 * k)
        out[bi] = acc
    return bytes(out).hex()


def winsor_p95_pack(values: Sequence[float]) -> Dict[str, Any]:
    vals = [float(x) for x in values]
    pad = (4 - (len(vals) % 4)) % 4
    if pad:
        vals.extend([0.0] * pad)
    if not vals:
        return {"trits": [], "i2s_hex": "", "scale": 0.0, "active": 0}
    ab = sorted(abs(x) for x in vals)
    cap = ab[int(0.95 * (len(vals) - 1))] or 1.0
    clipped = [max(-cap, min(cap, x)) for x in vals]
    gamma = sum(abs(x) for x in clipped) / float(len(vals))
    if gamma < 1e-12:
        return {"trits": [0] * len(vals), "i2s_hex": "00" * (len(vals) // 4), "scale": 0.0, "active": 0}
    thr = 0.5 * gamma
    trits = [1 if x > thr else (-1 if x < -thr else 0) for x in clipped]
    return {
        "trits": trits,
        "i2s_hex": pack_trits_i2s(trits),
        "scale": round(gamma, 6),
        "active": sum(1 for t in trits if t != 0),
    }


def canonical_close(prev: str, pack_bytes: bytes, note: str) -> str:
    h = hashlib.sha256()
    h.update(prev.encode("utf-8"))
    h.update(pack_bytes)
    h.update(note.encode("utf-8"))
    return h.hexdigest()[:16]


def flagstaff_votes(note: str, prev: str, pack_bytes: bytes, invariants: Optional[Dict[str, Any]] = None) -> Dict[str, bool]:
    inv: Dict[str, Any] = {"protocol": PROTOCOL_ID, "rate": RATE, "bind": BIND_HOST, "paper_only": True, "pool": "held", **FLAGS}
    if invariants:
        inv.update(invariants)
    return {
        "v1_protocol_id": inv["protocol"] == PROTOCOL_ID,
        "v2_rate_005": abs(float(inv["rate"]) - RATE) < 1e-9,
        "v3_safety_and_paper_only": all(inv[k] is False for k in FLAGS) and inv.get("paper_only") is True and inv.get("pool") == "held",
        "v4_loopback_127_only": inv["bind"] == BIND_HOST,
        "v5_pack_bytes_valid": isinstance(pack_bytes, (bytes, bytearray)),
        "v6_structured_note": bool(note and len(note.strip()) >= 12 and len(prev) >= 7),
    }


class SeaReceiptChain:
    def __init__(self, ledger: str = "poseidon_hydro") -> None:
        if ledger not in SEA_LEDGERS:
            raise ValueError(f"Unknown Sea ledger {ledger!r}; expected one of {SEA_LEDGERS}")
        self.ledger = ledger
        self.prev = GENESIS
        self.entries: List[Dict[str, Any]] = []

    @property
    def tip(self) -> str:
        return self.prev

    def emit(self, action: str, data: Dict[str, Any]) -> Dict[str, Any]:
        trit_hex = str(data.get("trit_hex", ""))
        pack = bytes.fromhex(trit_hex) if trit_hex else b""
        note = f"sea:{self.ledger} {action} seq={len(self.entries)} " + json.dumps(data, sort_keys=True, separators=(",", ":"))
        votes = flagstaff_votes(note, self.prev, pack)
        if not all(votes.values()):
            raise ValueError(f"Flagstaff veto: {votes}")
        close = canonical_close(self.prev, pack, note)
        entry = {
            "protocol": PROTOCOL_ID,
            "wire": WIRE,
            "kingdom": "Sea",
            "ledger": self.ledger,
            "runtime": "media" if self.ledger != "paper_liquidity" else "stock",
            "paper_only": True,
            "pool": "held",
            "ts_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "rate": RATE,
            "bind": BIND_HOST,
            "flags": dict(FLAGS),
            "prev": self.prev,
            "pack_hex": pack.hex(),
            "i2s_hex": trit_hex,
            "action": action,
            "data": data,
            "note": note,
            "votes_passed": 6,
            "close": close,
        }
        self.entries.append(entry)
        self.prev = close
        return entry

    def verify(self) -> bool:
        prev = GENESIS
        for seq, e in enumerate(self.entries):
            pack = bytes.fromhex(e["pack_hex"]) if e["pack_hex"] else b""
            note = f"sea:{e['ledger']} {e['action']} seq={seq} " + json.dumps(e["data"], sort_keys=True, separators=(",", ":"))
            if e["prev"] != prev or e["note"] != note:
                return False
            if e["close"] != canonical_close(prev, pack, note):
                return False
            prev = e["close"]
        return True
