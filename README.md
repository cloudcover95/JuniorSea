# JuniorSea (`goldend-osai-omega/1`)

**Sovereign Hydrodynamics, Poseidon 5-Viewport Icosahedral Stellations, Paper-Only Liquidity Manifolds & Shoreline Versus/Co-op Domain.**

`JuniorSea` is the open-source maritime, geometric stellation, and paper-liquidity domain package of the JuniorCloud sovereign local-first stack (`JuniorHome` × `goldend` × `JuniorLand` × `JuniorSea`). Built on zero external Python dependencies (`Python 3.9–3.15` stdlib, `127.0.0.1` loopback only, `rate = 0.05`).

## Core Capabilities

1. **Deterministic `1/60` Hydrodynamics & Shoreline Versus/Co-op (`juniorsea.seacraft_sim`):**
   - Semi-implicit Euler waterline buoyancy spring-damper (`buoyancy_k = 18.0`, `buoyancy_c = 6.0`), linear + quadratic water drag matching the analytic fixed point (`7.8802 m/s`), external vector currents (`(0.3, 0.0)`), and signed rudder flow authority (`KeyA -> steer = +1` yaws nose screen-left in forward and reverse).
   - `VersusShorelineMatch` & `coord_handoff` composite receipt binding both Land and Sea chain tips (`piece:sea-pilot`).
2. **Poseidon 10 Icosahedral Stellations & 5-Viewport MCE Quantizer (`juniorsea.poseidon_stellations`):**
   - Bounded FP32 icosahedral stellation geometry + TOP-3 Triad Gravity Arbitration (`icosa_core`, `compound_five_tetra`, `final_echidnahedron`) + `cavity_shear <= 0.85` quarantine gate projected into 5 `2-bit I2_S` viewports.
3. **Paper-Only ATML `b1.58` & `JUNIOR_SVD=0` Koopman Liquidity (`juniorsea.paper_liquidity`):**
   - `TernaryLiquidityManifold`, `ATMLDecomposer` (`b1.58` structural modes + isolated `\Sigma`), and `KoopmanShiftDMD` (`JUNIOR_SVD = 0` shift-lagged ternary operator) under hard `paper_only = True, mint = False, broker = False, pool = "held"` and `07:05–09:05 ET` quant-window non-interference locks.
4. **6 Sea Gaia Ledgers & MCP Stdio Server (`juniorsea.mcp_stdio`):**
   - `poseidon_hydro`, `pontus_currents`, `prometheus_forecast`, `poseidon_omega_stellations`, `hermes_shoreline`, `paper_liquidity` — every mutating call passes the 6-vote Flagstaff AND gate and emits `close = sha256(prev || pack || note)[:16]`.

## Quickstart

```bash
make gate     # Run CLI selftest, MCP stdio selftest, unit tests, and benchmark gate
make bench    # Measure 200,000-step SeaCraft throughput, terminal drag accuracy, and stellation latency
```

## License

MIT License — Copyright (c) 2026 JuniorCloud LLC (`cloudcover95`).
