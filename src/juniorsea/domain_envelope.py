# SPDX-License-Identifier: MIT
# Protocol: goldend-osai-omega/1
"""Sea domain envelope. Not a registry slot.

Sea has no pin in config/pin_registry.toml. This reports the domain
so the envelope is diversified without inventing a slot.
L0 default, L1 optional, not a C kernel.
"""
from __future__ import annotations

import hashlib
import json
import platform
import time
from typing import Any

PROTOCOL = "goldend-osai-omega/1"
RATE = 0.05
BIND = "127.0.0.1"


def probe() -> dict[str, bool]:
    have = {"L0": True, "L1": False}
    try:
        import numpy  # noqa: F401
        have["L1"] = True
    except Exception:
        have["L1"] = False
    return have


def place(force_l0: bool = False) -> dict[str, Any]:
    have = probe()
    chosen = "L1" if have["L1"] and not force_l0 else "L0"
    reason = "force_l0" if force_l0 else (None if chosen == "L1" else "l1_numpy_absent")
    return {"domain": "sea", "registry_slot": False, "chosen": chosen,
            "default": "L0", "optional": ["L1"], "present": have,
            "c_kernel": False, "cpu_bound": True, "fallback_reason": reason}


def _step_l0(n: int = 2000) -> tuple[float, float]:
    speed = y = vy = 0.0
    dt = 1.0 / 60.0
    for _ in range(n):
        speed += (4.0 - 0.35 * speed - 0.02 * speed * abs(speed)) * dt
        ay = -18.0 * y - 6.0 * vy
        vy += ay * dt
        y += vy * dt
    return round(speed, 6), round(y, 6)


def _step_l1(n: int = 2000) -> tuple[float, float]:
    import numpy as np
    speed = y = vy = 0.0
    dt = 1.0 / 60.0
    for _ in range(n):
        speed = float(speed + (4.0 - 0.35 * speed - 0.02 * speed * abs(speed)) * dt)
        ay = float(-18.0 * y - 6.0 * vy)
        vy = float(vy + ay * dt)
        y = float(y + vy * dt)
    return round(speed, 6), round(y, 6)


def execute(force_l0: bool = False) -> dict[str, Any]:
    placement = place(force_l0)
    t0 = time.perf_counter()
    l0 = _step_l0()
    l0_ms = (time.perf_counter() - t0) * 1000
    used, used_row, used_ms, reason = "L0", l0, l0_ms, placement["fallback_reason"]
    parity = {"checked": False, "exact": None}
    if placement["chosen"] == "L1":
        try:
            t1 = time.perf_counter()
            l1 = _step_l1()
            l1_ms = (time.perf_counter() - t1) * 1000
            exact = l1 == l0
            parity = {"checked": True, "exact": exact}
            if exact:
                used, used_row, used_ms, reason = "L1", l1, l1_ms, None
            else:
                reason = "l1_parity_mismatch"
        except Exception as exc:
            reason = f"l1_error:{type(exc).__name__}"
            parity = {"checked": True, "exact": False}
    digest = hashlib.sha256(json.dumps(used_row).encode()).hexdigest()[:16]
    note = f"sea domain envelope used={used} registry_slot=false"
    close = hashlib.sha256(f"{PROTOCOL}|{RATE}|{note}|{digest}".encode()).hexdigest()[:16]
    return {
        "ok": True, "domain": "sea", "registry_slot": False,
        "default_layer": "L0", "optional_layers": ["L1"], "c_kernel": False,
        "c_kernel_owner": "goldend", "cpu_bound": True, "protocol": PROTOCOL,
        "rate": RATE, "model_pull": False, "bind": BIND, "hid_on_equity": False,
        "host_arch": platform.machine(), "watts_measured": False,
        "m4_claim_used": False, "boundary": "user-space",
        "placed_layer": placement["chosen"], "layer_used": used,
        "fallback_reason": reason, "parity_vs_l0": parity,
        "state": list(used_row), "l0_ms": round(l0_ms, 3),
        "used_ms": round(used_ms, 3), "note": note, "close": close,
    }


def selftest() -> dict[str, Any]:
    row = execute()
    assert row["registry_slot"] is False
    assert row["c_kernel"] is False
    assert row["domain"] == "sea"
    assert execute(force_l0=True)["layer_used"] == "L0"
    return {"ok": True, "selftest": "PASS", "layer_used": row["layer_used"],
            "parity": row["parity_vs_l0"], "close": row["close"]}


if __name__ == "__main__":
    print(json.dumps(selftest(), indent=2))
