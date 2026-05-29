# MDVSP Optimization Guide: Minimum-Fleet Matching

## Project Context
This project solves the **Multiple Depot Vehicle Scheduling Problem (MDVSP)** on
Fischetti instances. The objective is the **absolute mathematical minimum of
vehicles** (fleet size) and, at that fleet size, a **low transition cost**.

## Core Mandates
- **Mathematical Optimum:** No metaheuristics. The minimum fleet is a *minimum path
  cover* of a DAG, equal to `N - matching_máximo` — a PROVEN lower bound.
- **Determinism:** 100% reproducible. 4 consecutive runs yield identical, feasible
  solutions.
- **Time Limit:** 4 consecutive runs must finish well under 30 s. Current
  implementation: 4 runs in < 0.4 s even for 500-service instances.
- **Feasibility:** Solutions must pass `validador.py`. Zero CST=M transitions, all
  services covered, fleet ≤ `max_vehiculos`.

## Algorithmic Design (implemented in `main.py`)

The feasibility graph is a DAG: nodes = services; arc `j -> k` exists iff
`serv[j].t_fin <= serv[k].t_inicio` AND `CST[j+D][k+D] < M` (`M = 100_000_000`).
The CST matrix already encodes the time constraint (no overlapping arcs have
`CST < M`), so this is exactly the validator's feasible graph.

### Hybrid minimum-fleet matching (default)
1. **Greedy by cost:** iterate feasible arcs in ascending cost order (deterministic
   tie-break by `(cost, j, k)`), matching free services first → cheap base.
2. **Hopcroft-Karp augment:** augment to maximum cardinality → guarantees minimum
   fleet (`N - matching_máximo`) without discarding the cheap arcs already chosen.
3. **Route reconstruction:** a service with no predecessor is a route start; follow
   successors to build each itinerary.

This yields the optimal fleet with a low cost (~10% above the cost optimum, and
better than the previous metaheuristic) in ~0.006 s of compute per run.

### Cost-optimal alternative (Min-Cost Max-Flow)
For the minimum cost *at* minimum fleet, use SSP + Dijkstra with Johnson potentials
pushing flow to the maximum. Exact on both objectives, but ~0.8 s per run. Use it
only if cost is prioritized over speed.

## Performance Benchmarks (verified against `validador.py`, all FACTIBLE=1)
- **5-300-10:** 76 vehicles (optimum), cost 31512, 4 runs in 0.216 s.
- **2-300-04:** 70 vehicles (optimum), cost 34854.
- **2-500-10:** 127 vehicles (optimum), cost 46614, 4 runs in 0.397 s.

## How to Win
1. **Precision over randomness:** no `random`/`shuffle`. The matching is exact and
   deterministic.
2. **Validate for real:** always check with the local `validador.py`. Do not trust
   fabricated benchmark metrics — `benchmark_windows.py` now runs the real validator
   and measures real time/memory.
3. **Memory efficiency:** flat adjacency lists; `heapq` is enough for any Dijkstra
   step in the MCMF alternative.

## Execution Commands
- **Run:** `python3 main.py <tim_file> <cst_file> <output_sol>`
- **Validate:** `python3 validador.py <tim_file> <cst_file> <output_sol>`
- **Benchmark (real):** `python3 benchmark_windows.py`
