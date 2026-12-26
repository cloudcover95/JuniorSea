# SPDX-License-Identifier: MIT
# Copyright (c) 2026 JuniorCloud LLC (cloudcover95).
# Protocol: goldend-osai-omega/1
"""Deterministic 1/60 Hydrodynamics (`SeaCraft`) & Shoreline Versus/Co-op Capture Race.

Controls basis (mandatory):
  yaw=0 faces world -Z, +yaw is CCW about +Y, forward = (-sin(yaw), 0, -cos(yaw)).
  KeyA -> steer +1 -> yaw increases -> forward.x goes negative -> nose turns screen-left.
  Signed speed factor ensures rudder authority follows flow direction in reverse too.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .protocol import SeaReceiptChain, pack_trits_i2s

DT = 1.0 / 60.0
DT_CAP = 0.1
DEADBAND = 0.03
ZONE = (0.0, -60.0)
ZONE_RADIUS = 4.0
LAND_START = (-20.0, 0.0)
SEA_START = (20.0, 0.0)
SEA_CURRENT = (0.3, 0.0)


def forward(yaw: float) -> Tuple[float, float, float]:
    return (-math.sin(yaw), 0.0, -math.cos(yaw))


def steer_from_keys(key_a: bool, key_d: bool) -> int:
    return (1 if key_a else 0) - (1 if key_d else 0)


def _wrap(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


@dataclass
class Pose:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    yaw: float = 0.0

    def as_dict(self) -> Dict[str, float]:
        return {"x": round(self.x, 6), "y": round(self.y, 6), "z": round(self.z, 6), "yaw": round(self.yaw, 6)}


def heading_steer(pose: Pose, target_xz: Tuple[float, float], deadband: float = DEADBAND) -> int:
    dx = target_xz[0] - pose.x
    dz = target_xz[1] - pose.z
    err = _wrap(math.atan2(-dx, -dz) - pose.yaw)
    if err > deadband:
        return 1
    if err < -deadband:
        return -1
    return 0


def analytic_terminal_speed(thrust: float = 4.0, lin_drag: float = 0.35, quad_drag: float = 0.02) -> float:
    """Positive root of `quad_drag * v^2 + lin_drag * v - thrust = 0` (`7.8802 m/s` default)."""
    return (-lin_drag + math.sqrt(lin_drag * lin_drag + 4.0 * quad_drag * thrust)) / (2.0 * quad_drag)


@dataclass
class SeaCraft:
    pose: Pose = field(default_factory=Pose)
    speed: float = 0.0
    vy: float = 0.0
    max_speed: float = 10.0
    thrust: float = 4.0
    drag: float = 0.35
    quad_drag: float = 0.02
    buoyancy_k: float = 18.0
    buoyancy_c: float = 6.0
    turn_rate: float = 1.1
    current: Tuple[float, float] = (0.0, 0.0)
    step_count: int = 0

    def step(self, throttle: int, steer: int, dt: float = DT) -> Pose:
        if throttle not in (-1, 0, 1) or steer not in (-1, 0, 1):
            raise ValueError("SeaCraft accepts trit inputs in {-1, 0, +1} only")
        dt = min(dt, DT_CAP)
        self.speed += (
            throttle * self.thrust
            - self.drag * self.speed
            - self.quad_drag * self.speed * abs(self.speed)
        ) * dt
        self.speed = max(-self.max_speed / 2.0, min(self.max_speed, self.speed))
        speed_factor = max(-1.0, min(1.0, self.speed / 2.5))
        self.pose.yaw += steer * self.turn_rate * speed_factor * dt
        fx, _, fz = forward(self.pose.yaw)
        self.pose.x += (fx * self.speed + self.current[0]) * dt
        self.pose.z += (fz * self.speed + self.current[1]) * dt

        # Semi-implicit Euler waterline buoyancy spring-damper (y=0 waterline)
        ay = -self.buoyancy_k * self.pose.y - self.buoyancy_c * self.vy
        self.vy += ay * dt
        self.pose.y += self.vy * dt
        self.step_count += 1
        return self.pose

    def hydro_state(self) -> Dict[str, Any]:
        return {
            "pose": self.pose.as_dict(),
            "speed": round(self.speed, 6),
            "vy": round(self.vy, 6),
            "current": [self.current[0], self.current[1]],
            "buoyancy_offset": round(self.pose.y, 6),
        }


@dataclass
class _MirroredTouringPeer:
    """Lightweight overland Touring peer for deterministic shoreline versus/co-op match."""
    pose: Pose = field(default_factory=Pose)
    speed: float = 0.0

    def step(self, throttle: int, steer: int, dt: float = DT) -> Pose:
        dt = min(dt, DT_CAP)
        self.speed = max(-4.0, min(8.0, self.speed + throttle * 6.0 * dt))
        if throttle == 0:
            self.speed *= max(0.0, 1.0 - 1.5 * dt)
        sf = max(-1.0, min(1.0, self.speed / 2.0))
        self.pose.yaw += steer * 1.6 * sf * dt
        fx, _, fz = forward(self.pose.yaw)
        self.pose.x += fx * self.speed * dt
        self.pose.z += fz * self.speed * dt
        return self.pose


def _cross_track(pose: Pose, start: Tuple[float, float]) -> float:
    ax, az = ZONE[0] - start[0], ZONE[1] - start[1]
    norm = math.hypot(ax, az)
    return abs((pose.x - start[0]) * az - (pose.z - start[1]) * ax) / norm


class VersusShorelineMatch:
    """Deterministic mirrored shoreline capture race (versus winner + co-op composite handoff)."""

    def __init__(self, max_ticks: int = 3600) -> None:
        self.max_ticks = max_ticks
        self.touring = _MirroredTouringPeer(pose=Pose(x=LAND_START[0], z=LAND_START[1]))
        self.craft = SeaCraft(pose=Pose(x=SEA_START[0], z=SEA_START[1]), current=SEA_CURRENT)
        self.land_proxy_chain = SeaReceiptChain("hermes_shoreline")
        self.sea_chain = SeaReceiptChain("poseidon_hydro")
        self.coord_chain = SeaReceiptChain("pontus_currents")

    def run(self) -> Dict[str, Any]:
        land_cap: Optional[int] = None
        sea_cap: Optional[int] = None
        land_ct: List[float] = []
        sea_ct: List[float] = []
        tick = 0

        while tick < self.max_ticks and (land_cap is None or sea_cap is None):
            tick += 1
            if land_cap is None:
                ls = heading_steer(self.touring.pose, ZONE)
                self.touring.step(1, ls, DT)
                land_ct.append(_cross_track(self.touring.pose, LAND_START))
                if tick % 60 == 0 or math.hypot(self.touring.pose.x - ZONE[0], self.touring.pose.z - ZONE[1]) <= ZONE_RADIUS:
                    self.land_proxy_chain.emit(
                        "land_segment",
                        {"tick": tick, "steer": ls, "pose": self.touring.pose.as_dict(), "trit_hex": pack_trits_i2s([1, ls])},
                    )
                if math.hypot(self.touring.pose.x - ZONE[0], self.touring.pose.z - ZONE[1]) <= ZONE_RADIUS:
                    land_cap = tick

            if sea_cap is None:
                ss = heading_steer(self.craft.pose, ZONE)
                self.craft.step(1, ss, DT)
                sea_ct.append(_cross_track(self.craft.pose, SEA_START))
                if tick % 60 == 0 or math.hypot(self.craft.pose.x - ZONE[0], self.craft.pose.z - ZONE[1]) <= ZONE_RADIUS:
                    self.sea_chain.emit(
                        "sea_throttle",
                        {"tick": tick, "steer": ss, "pose": self.craft.pose.as_dict(), "trit_hex": pack_trits_i2s([1, ss])},
                    )
                if math.hypot(self.craft.pose.x - ZONE[0], self.craft.pose.z - ZONE[1]) <= ZONE_RADIUS:
                    sea_cap = tick

        coop = (land_cap is not None) and (sea_cap is not None)
        if land_cap is not None and sea_cap is not None:
            winner = "land" if land_cap < sea_cap else ("sea" if sea_cap < land_cap else "draw")
        else:
            winner = "land" if land_cap is not None else ("sea" if sea_cap is not None else "none")

        composite = self.coord_chain.emit(
            "coord_handoff_composite",
            {
                "winner": winner,
                "coop_complete": coop,
                "land_capture_tick": land_cap,
                "sea_capture_tick": sea_cap,
                "land_tip": self.land_proxy_chain.tip,
                "sea_tip": self.sea_chain.tip,
                "trit_hex": pack_trits_i2s([1, 1 if coop else 0]),
            },
        )
        return {
            "ok": coop and self.land_proxy_chain.verify() and self.sea_chain.verify() and self.coord_chain.verify(),
            "winner": winner,
            "coop_complete": coop,
            "ticks": tick,
            "land": {
                "capture_tick": land_cap,
                "mean_cross_track": round(sum(land_ct) / max(1, len(land_ct)), 4),
                "max_cross_track": round(max(land_ct, default=0.0), 4),
                "receipts": len(self.land_proxy_chain.entries),
                "tip": self.land_proxy_chain.tip,
            },
            "sea": {
                "capture_tick": sea_cap,
                "mean_cross_track": round(sum(sea_ct) / max(1, len(sea_ct)), 4),
                "max_cross_track": round(max(sea_ct, default=0.0), 4),
                "receipts": len(self.sea_chain.entries),
                "tip": self.sea_chain.tip,
            },
            "chain_tip": composite["close"],
        }
