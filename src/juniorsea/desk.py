# SPDX-License-Identifier: MIT
# Protocol: goldend-osai-omega/1
"""Research desk: profit-oracle descriptive consensus for JuniorSea.

Descriptive only. No advice, no calls, no broker, no execution.
Paper ledger only, abstentions kept in denominators.
"""
from __future__ import annotations
import hashlib, json

SCHEMA = "research-desk/1"
DOMAIN = "sea"
SLOT = 27
SIGNALS = ('seacraft','liquidity','stellation')
RATE_MILLI = 50
GATE = -320
HORIZON_MZ = 2000
FLAGS = {"mint": False, "socket": False, "fetch": False,
         "model_pull": False, "ue5_launch": False, "ml_kem": False,
         "train": False, "advice": False, "executed": False}
JUNIOR_SVD = 0
GAIA = {0: 0, 1: 1, -1: 2}  # gaia I2_S internal, MS export only

def _trit(v, dead):
    return 1 if v > dead else (-1 if v < -dead else 0)

def consensus(closes_milli):
    """Exact-consensus descriptive gates from integer milli closes."""
    xs = list(closes_milli)
    if any(isinstance(x, bool) or not isinstance(x, int) for x in xs):
        raise ValueError("closes must be int milli")
    if len(xs) < 8 or len(set(xs)) == 1:
        return {"state": "abstain", "reason": "ghosting_or_short",
                "direction_trit": 0, "met": 0, "of": 3}
    vel = xs[-1] - xs[-4]
    acc = (xs[-1] - xs[-2]) - (xs[-4] - xs[-5])
    mean = sum(xs) // len(xs)
    gates = {"momentum": _trit(vel, 0), "accel": _trit(acc, 0),
             "level": _trit(xs[-1] - mean, 0)}
    vals = list(gates.values())
    direction = vals[0] if vals[0] != 0 and all(v == vals[0] for v in vals) else 0
    met = sum(1 for v in vals if direction != 0 and v == direction)
    return {"state": "described" if direction else "abstain",
            "reason": "consensus" if direction else "no_consensus",
            "direction_trit": direction, "met": met, "of": 3, "gates": gates}

def packet(closes_milli, prev_close="0" * 16):
    c = consensus(closes_milli)
    trits = [c["direction_trit"]] * 64 if c["state"] == "described" else [0] * 64
    score = 11 * sum(t * t for t in trits) - 0  # ham vs self = 0
    etched = c["state"] == "described" and score >= GATE
    body = {"schema": SCHEMA, "domain": DOMAIN, "slot": SLOT,
            "signals": list(SIGNALS), "consensus": c,
            "etched": etched, "photon": not etched and c["direction_trit"] == 0,
            "gate": GATE, "horizon_mz": HORIZON_MZ, "rate_milli": RATE_MILLI,
            "flags": dict(FLAGS), "junior_svd": JUNIOR_SVD,
            "descriptive_only": True, "advice": False, "executed": False,
            "weights_absent": True, "prev_close": prev_close,
            "close_formula_id": "sha256_canon_json_excl_close_v1"}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    body["close_256"] = hashlib.sha256(raw).hexdigest()
    body["close"] = body["close_256"][:16]
    return body

class PaperLedger:
    """Paper only. Cap 250/order, 1000 aggregate, kill switch."""
    def __init__(self):
        self.total = 0; self.killed = False; self.records = []
    def add(self, amount_milli):
        if self.killed or not isinstance(amount_milli, int) or isinstance(amount_milli, bool):
            return {"state": "refused", "executed": False}
        if amount_milli <= 0 or amount_milli > 250_000 or self.total + amount_milli > 1_000_000:
            return {"state": "refused_cap", "executed": False}
        self.total += amount_milli
        rec = {"amount_milli": amount_milli, "executed": False, "paper": True}
        self.records.append(rec); return {"state": "paper", **rec}
    def kill(self):
        self.killed = True

def score_outcomes(rows):
    """rows: (direction_trit, outcome_trit). Abstain in denominator."""
    rows = list(rows); scored = [(d, o) for d, o in rows if d != 0 and o != 0]
    hits = sum(1 for d, o in scored if d == o)
    n = len(rows)
    return {"n": n, "scored": len(scored), "hits": hits,
            "hit_rate_milli": (1000 * hits // len(scored)) if scored else 0,
            "coverage_milli": (1000 * len(scored) // n) if n else 0,
            "abstention_milli": (1000 * (n - len(scored)) // n) if n else 0}

def bench(n=400):
    etched = photon = 0; prev = "0" * 16
    for i in range(n):
        base = 100_000 + (i % 50) * 100
        step = 10 if i % 4 else -10
        closes = [base + step * k * k for k in range(12)] if i % 5 else [base] * 12
        p = packet(closes, prev); prev = p["close"]
        etched += bool(p["etched"]); photon += bool(p["photon"])
    return {"n": n, "etched": etched, "photon": photon,
            "passed": n - etched - photon, "close": prev,
            "synthetic": True, "domain": DOMAIN}

if __name__ == "__main__":
    print(json.dumps(bench(), sort_keys=True))
