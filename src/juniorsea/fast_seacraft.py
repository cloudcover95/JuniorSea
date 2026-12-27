# SPDX-License-Identifier: MIT
# Protocol: goldend-osai-omega/1
"""Fast SeaCraft step. Cached forward when steer is held.

Bit-exact vs SeaCraft.step when the turn path uses the same += math.
"""
from __future__ import annotations

import math
from typing import Any

from .seacraft_sim import DT, DT_CAP, Pose, SeaCraft


class FastSeaCraft(SeaCraft):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._fx = -math.sin(self.pose.yaw)
        self._fz = -math.cos(self.pose.yaw)
        self._yaw_cached = self.pose.yaw

    def _refresh_forward(self) -> None:
        if self.pose.yaw != self._yaw_cached:
            self._fx = -math.sin(self.pose.yaw)
            self._fz = -math.cos(self.pose.yaw)
            self._yaw_cached = self.pose.yaw

    def step(self, throttle: int, steer: int, dt: float = DT) -> Pose:
        if throttle not in (-1, 0, 1) or steer not in (-1, 0, 1):
            raise ValueError("SeaCraft accepts trit inputs in {-1, 0, +1} only")
        dt = min(dt, DT_CAP)
        spd = self.speed
        self.speed += (throttle * self.thrust - self.drag * spd - self.quad_drag * spd * abs(spd)) * dt
        self.speed = max(-self.max_speed / 2.0, min(self.max_speed, self.speed))
        sf = max(-1.0, min(1.0, self.speed / 2.5))
        if steer != 0:
            self.pose.yaw += steer * self.turn_rate * sf * dt
            self._fx = -math.sin(self.pose.yaw)
            self._fz = -math.cos(self.pose.yaw)
            self._yaw_cached = self.pose.yaw
        else:
            self._refresh_forward()
        self.pose.x += (self._fx * self.speed + self.current[0]) * dt
        self.pose.z += (self._fz * self.speed + self.current[1]) * dt
        ay = -self.buoyancy_k * self.pose.y - self.buoyancy_c * self.vy
        self.vy += ay * dt
        self.pose.y += self.vy * dt
        self.step_count += 1
        return self.pose


def selftest() -> dict[str, Any]:
    base = SeaCraft()
    fast = FastSeaCraft()
    for _ in range(600):
        base.step(1, 1)
        fast.step(1, 1)
    dx = abs(base.pose.x - fast.pose.x)
    dz = abs(base.pose.z - fast.pose.z)
    return {"ok": dx < 1e-9 and dz < 1e-9, "dx": dx, "dz": dz}
