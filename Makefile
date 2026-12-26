# SPDX-License-Identifier: MIT
# JuniorSea — Sovereign Hydrodynamics, 5-Viewport Stellations & Paper Liquidity Gate

.PHONY: all test bench gate clean

all: gate

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

bench:
	PYTHONPATH=src python3 benchmarks/bench_juniorsea.py

gate:
	PYTHONPATH=src python3 -m juniorsea.cli --selftest
	PYTHONPATH=src python3 -m juniorsea.mcp_stdio --selftest
	PYTHONPATH=src python3 -m unittest discover -s tests -v
	PYTHONPATH=src python3 benchmarks/bench_juniorsea.py --selftest

clean:
	rm -rf build/ dist/ src/*.egg-info
