# Security Policy (`JuniorSea` · `goldend-osai-omega/1`)

- **Loopback Only:** `127.0.0.1` (`::1` / `localhost`) strictly enforced. Zero wildcard binds, zero container sockets, zero cloud telemetry.
- **Paper-Only & Treasury Safety:** `paper_only = True`, `mint = False`, `broker = False`, `pool = "held"`, `hid_on_equity = False`, `model_pull = False`, `rate = 0.05`.
- **Quant-Window Non-Interference:** Scheduled mutations respect the `07:05–09:05` `America/Indiana/Indianapolis` (ET) quant-window lock.
- **Tamper-Evident Shoreline Handoffs:** `coord_handoff` seals a composite receipt binding both Land and Sea chain tips (`close = sha256(prev || pack || note)[:16]`).
