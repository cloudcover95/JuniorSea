# JuniorSea

**Sovereign Sea-Domain Simulation, Poseidon Stellations & Paper-Only Liquidity Kernel**  
Part of the [JuniorCloud LLC (`cloudcover95`)](https://github.com/cloudcover95) federation under umbrella hub [`JuniorHome`](https://github.com/cloudcover95/JuniorHome).

[![Protocol](https://img.shields.io/badge/protocol-goldend--osai--omega%2F1-8b1d3b.svg)](#protocol-invariants)
[![License: MIT](https://img.shields.io/badge/License-MIT-d4af37.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B%20stdlib-2b6cb0.svg)](#quickstart)
[![MCP](https://img.shields.io/badge/MCP-6--tool%20stdio%20%7C%20127.0.0.1-1f8b4c.svg)](#mcp-surface)
[![Paper Only](https://img.shields.io/badge/execution-paper__only%20%7C%20mint%3Dfalse-4a5568.svg)](#protocol-invariants)

> **Tags:** `proto:goldend-osai-omega-1` · `math:winsor-p95-trit-i2s` · `tier:t0-stdlib` · `net:loopback-127-0-0-1` · `mesh:gaia-jsonl` · `pq:hashlib-now-mlkem-false` · `domain:sea-poseidon`

---

## Overview

`JuniorSea` implements the **Sea** half of the `JuniorHome` Land × Sea federation architecture. Built in zero-dependency Python stdlib (`T0`), it couples deterministic `1/60 s` hydrodynamic `SeaCraft` simulation, 10 Poseidon icosahedral stellations compressed into 5 `I2_S` viewports, and paper-only `b1.58` `ATML` + `JUNIOR_SVD=0` `KoopmanShiftDMD` liquidity analytics—anchored across 6 Sea Gaia ledgers and exposed via a 6-tool stdio MCP server.

---

## Architecture

```mermaid
graph LR
    subgraph Sea["JuniorSea (Sea Domain · 6 Gaia Ledgers)"]
        SC["seacraft_sim.py<br/>1/60 Buoyancy · Quad Drag<br/>Adverse Current · coord_handoff"]
        PS["poseidon_stellations.py<br/>10 Icosahedral Stellations<br/>-> 5 I2_S Viewports (FP32 scoped)"]
        PL["paper_liquidity.py<br/>ATML b1.58 (paper_only=true)<br/>KoopmanShiftDMD (JUNIOR_SVD=0)"]
        MCP["mcp_stdio.py<br/>6-Tool Loopback MCP"]
    end

    JL["JuniorLand (Touring Peer)<br/>_MirroredTouringPeer"] <-->|"VersusShorelineMatch<br/>coord_handoff (484 vs 561 ticks)"| SC
    GD["goldend<br/>I2_S / TQ2_0 Kernel"] --> PL
    SC --> MCP
    PS --> MCP
    PL --> MCP
    MCP -->|"LandxSea MCE Bridge<br/>127.0.0.1"| JH["JuniorHome<br/>GoldendComputeBus & Rail #13"]
Core ModulesPathResponsibilityLocked Boundarysrc/juniorsea/seacraft_sim.pyFixed-step (1/60 s) SeaCraft waterline buoyancy spring-damper, quadratic drag, adverse current, _MirroredTouringPeer, VersusShorelineMatch, and coord_handoff composite proofPure stdlib T0; exact analytic root validationsrc/juniorsea/poseidon_stellations.py10 Poseidon icosahedral stellations projected into 5 I2_S viewports (rotations, state, phase, integrity, match)Sole scoped FP32 float-stellation exception; cavity_shear <= 0.85src/juniorsea/paper_liquidity.pyMultiplier-free b1.58 ATML + JUNIOR_SVD=0 KoopmanShiftDMD liquidity state monitorpaper_only=true, mint=false, layer_one=false, broker=falsesrc/juniorsea/mcp_stdio.py6-tool JSON-RPC MCP stdio server & CLI bridgeStrictly 127.0.0.1 / stdio; zero network fetches6 Sea Gaia LedgersRoutes deterministic hash-chained .jsonl receipts across the 6 canonical Sea ledgers (Poseidon, Pontus, Prometheus, Poseidon+Omega, Hermes—matching JuniorHome/brain/gaia_bus.py Land vs. Sea partition).Verified Test & Benchmark Data (Apple Silicon M4 Air)All figures are observed wall-clock measurements ($0/mo local-first, zero synthetic multipliers):CommitSuite / OperationTierObserved ResultCanonical Close103b5d7make gate + SeaCraft 1/60 steppingT0 Python 3.15 stdlib1,844,913 steps/s (PASS)bed1355761e6e67629eb8dbSeaCraft baseline throughput vs Muse x86T0 Python 3.15 stdlib1,812,920 steps/s (6.12x Muse x86)512930f2c747ce7f103b5d7Quadratic drag terminal velocity checkAnalytic proof7.8802 m/s == 7.8802 m/s exact rootbed1355761e6e676103b5d7VersusShorelineMatch (Touring × SeaCraft)coord_handoff proof484 vs 561 ticks (JuniorHome Rail #13: 9f3c0558c962a813)bed1355761e6e67629eb8db10 Poseidon stellations → 5 I2_S viewportsT0 Python 3.15 stdlib0.528 ms512930f2c747ce7f103b5d7MCP stdio contract6 tools6/6 tools PASSbed1355761e6e676Protocol InvariantsProtocol: goldend-osai-omega/1 · Network: 127.0.0.1 / stdio only (0.0.0.0 rejected, socket=false)Finance & Chain Locks: paper_only=true, mint=false, layer_one=false, rate=0.05, cavity_shear <= 0.85Math & Storage: JUNIOR_SVD=0 default, junior_absmean locked, .jsonl receipts (parquet=false), ml_kem=false in goldens, model_pull=falseHygiene: Trademark-clean _MirroredTouringPeer alignment; JuniorSolana excluded; zero private/vault paths.QuickstartBashgit clone [https://github.com/cloudcover95/JuniorSea.git](https://github.com/cloudcover95/JuniorSea.git)
cd JuniorSea
make gate
Roadmap[x] v0.1 (29eb8db): SeaCraft buoyancy/drag/current physics, 10 Poseidon stellations → 5 I2_S viewports, paper-only ATML + KoopmanShiftDMD, 6 Sea ledgers, 6-tool MCP stdio server, MIT LICENSE.[x] v0.2 (103b5d7): Trademark-clean _MirroredTouringPeer alignment with JuniorLand (Touring) and integration into JuniorHome Engine Rail #13 (federation_touring_sea_rail.py).[ ] v0.3 — Pin-Driven Registry & I2_S Tagging: Add .trit/pin_core.toml declaring i2s_map (ms_i2s/gaia_i2s) for live JuniorHome pin_state.py registration and JuniorGOOS Linux 6.18 standalone closure.[ ] v0.4 — goldend C11/NEON Stellation Batching: Optional T2 ctypes dispatch from poseidon_stellations.py into goldend I2_S bit-plane GEMV for $N \ge 10^5$ viewport batch scoring.[ ] v0.5 — Live Thermal Shedding Hooks: Expose LOW_POWER_SURVIVAL FP32-viewport shedding telemetry to JuniorHome GoldendComputeBus and Activepieces piece:touring-sea-federation.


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
