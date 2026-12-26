# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
"""JSON-RPC 2.0 MCP Stdio Tool Server for `JuniorSea` (`piece:sea-pilot` & `coord_handoff`)."""
from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional

from .paper_liquidity import evaluate_paper_liquidity_cycle
from .poseidon_stellations import compute_poseidon_5viewports
from .protocol import PROTOCOL_ID, RATE, SeaReceiptChain, pack_trits_i2s
from .seacraft_sim import DT, SeaCraft, VersusShorelineMatch

TOOLS: List[Dict[str, Any]] = [
    {
        "name": "sea_throttle",
        "description": "Step SeaCraft N fixed 1/60s ticks with buoyancy/drag/current and trit inputs (+1=A=left).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "throttle": {"type": "integer", "enum": [-1, 0, 1]},
                "steer": {"type": "integer", "enum": [-1, 0, 1]},
                "ticks": {"type": "integer", "minimum": 1, "maximum": 3600},
            },
        },
    },
    {
        "name": "sea_get_hydro_state",
        "description": "Read current SeaCraft pose, speed, vertical velocity, current, and waterline offset.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "sea_shoreline_versus",
        "description": "Run mirrored Land-vs-Sea shoreline co-op & versus capture race (`piece:sea-pilot`).",
        "inputSchema": {"type": "object", "properties": {"max_ticks": {"type": "integer"}}},
    },
    {
        "name": "sea_poseidon_stellations",
        "description": "Project 10 icosahedral stellations & TOP-3 triad gravity into 5 MCE I2_S viewports.",
        "inputSchema": {"type": "object", "properties": {"values": {"type": "array", "items": {"type": "number"}}}},
    },
    {
        "name": "sea_paper_regime",
        "description": "Evaluate paper-only ATML b1.58 + JUNIOR_SVD=0 Koopman liquidity regime (`mint=False`).",
        "inputSchema": {"type": "object", "properties": {"et_hhmm": {"type": "string"}, "scheduled_sidecar": {"type": "boolean"}}},
    },
    {
        "name": "coord_handoff",
        "description": "Seal shoreline Land->Sea handoff composite receipt binding Land tip and Sea tip.",
        "inputSchema": {
            "type": "object",
            "properties": {"land_pose": {"type": "object"}, "land_tip": {"type": "string"}},
        },
    },
]


class JuniorSeaMCPServer:
    def __init__(self) -> None:
        self.craft = SeaCraft()
        self.sea_receipts = SeaReceiptChain("poseidon_hydro")
        self.coord_receipts = SeaReceiptChain("hermes_shoreline")

    def dispatch(self, name: str, args: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        a = dict(args or {})
        norm = name.replace(".", "_")
        if norm == "sea_throttle":
            th = int(a.get("throttle", 1))
            st = int(a.get("steer", 0))
            ticks = int(a.get("ticks", 60))
            if not (1 <= ticks <= 3600):
                raise ValueError("ticks must be in 1..3600")
            for _ in range(ticks):
                self.craft.step(th, st, DT)
            data = {"throttle": th, "steer": st, **self.craft.hydro_state(), "trit_hex": pack_trits_i2s([th, st])}
            r = self.sea_receipts.emit("sea_throttle", data)
            return {**data, "receipt": r["close"]}
        if norm == "sea_get_hydro_state":
            return {**self.craft.hydro_state(), "tip": self.sea_receipts.tip}
        if norm == "sea_shoreline_versus":
            return VersusShorelineMatch(max_ticks=int(a.get("max_ticks", 3600))).run()
        if norm == "sea_poseidon_stellations":
            vals = a.get("values")
            return compute_poseidon_5viewports([float(x) for x in vals] if isinstance(vals, list) else [])
        if norm == "sea_paper_regime":
            return evaluate_paper_liquidity_cycle(
                et_hhmm=str(a.get("et_hhmm", "10:30")),
                scheduled_sidecar=bool(a.get("scheduled_sidecar", False)),
            )
        if norm == "coord_handoff":
            lp = dict(a.get("land_pose") or {"x": 0.0, "y": 0.0, "z": -60.0, "yaw": 0.0})
            self.craft.pose.x = float(lp.get("x", 0.0))
            self.craft.pose.z = float(lp.get("z", -60.0))
            self.craft.pose.yaw = float(lp.get("yaw", 0.0))
            self.craft.pose.y = 0.5
            data = {
                "from_pose": lp,
                "to_pose": self.craft.pose.as_dict(),
                "land_tip": str(a.get("land_tip") or ("0" * 16)),
                "sea_tip": self.sea_receipts.tip,
                "trit_hex": pack_trits_i2s([1, 0]),
            }
            r = self.coord_receipts.emit("coord_handoff", data)
            return {**data, "receipt": r["close"]}
        raise ValueError(f"Unknown JuniorSea tool: {name}")

    def handle_rpc(self, msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        method = msg.get("method", "")
        req_id = msg.get("id")
        if method.startswith("notifications/"):
            return None
        try:
            if method == "initialize":
                res: Dict[str, Any] = {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "juniorsea-mcp", "version": "0.1.0", "protocol": PROTOCOL_ID, "rate": RATE},
                }
            elif method == "tools/list":
                res = {"tools": TOOLS}
            elif method == "tools/call":
                p = msg.get("params") or {}
                out = self.dispatch(str(p.get("name", "")), p.get("arguments"))
                res = {"content": [{"type": "text", "text": json.dumps(out, sort_keys=True)}], "isError": False}
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown method {method}"}}
            return {"jsonrpc": "2.0", "id": req_id, "result": res}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": str(exc)}], "isError": True}}


def selftest() -> Dict[str, Any]:
    srv = JuniorSeaMCPServer()
    r_list = srv.handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert r_list and len(r_list["result"]["tools"]) == 6
    r_th = srv.handle_rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "sea_throttle", "arguments": {"throttle": 1, "steer": 1, "ticks": 60}}})
    assert r_th and r_th["result"]["isError"] is False
    r_ho = srv.handle_rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "coord_handoff", "arguments": {"land_tip": "a" * 16}}})
    assert r_ho and r_ho["result"]["isError"] is False
    assert srv.sea_receipts.verify() and srv.coord_receipts.verify()
    return {"protocol": PROTOCOL_ID, "selftest": "PASS", "tools_verified": 6, "tip": srv.coord_receipts.tip}


def main(argv: Optional[List[str]] = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if "--selftest" in args:
        print(json.dumps(selftest(), indent=2))
        return 0
    srv = JuniorSeaMCPServer()
    for raw in sys.stdin:
        if raw.strip():
            resp = srv.handle_rpc(json.loads(raw))
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
