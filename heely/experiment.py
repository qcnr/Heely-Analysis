"""Runs every experiment in the final report and writes the results to results/.

Run from the repo folder:   python heely/experiment.py

1. Main comparison (results/queries.csv, results/preprocessing.csv):
   for each grid size, build 3 random worlds, set up ALT on each (k = 4
   landmarks), then run the same 20 random queries with Dijkstra and with ALT.
   Records time, nodes settled and edges relaxed for every query, plus how
   long ALT's setup took on each world.
2. Landmark sweep (results/k_sweep.csv): on the largest size, repeat the ALT
   runs with k = 1, 2, 4, 8, 16 landmarks to see how the number of landmarks
   changes setup time, nodes settled and query time.

Grids and queries are seeded, so the CSVs come out the same every run (only the
timings change from computer to computer).
"""

from __future__ import annotations

import argparse
import csv
import os
import random
import time

from alt import ALT
from dijkstra import shortest_path
from graph import make_grid

DEFAULT_SIZES = "10,14,20,32,50,71,100"   #grid side lengths n, so V = n*n = 100 ... 10,000 nodes
DEFAULT_KS = "1,2,4,8,16"                 #landmark counts for the sweep


#picks `queries` random (start, goal) pairs with start != goal
def make_queries(V: int, queries: int, rng: random.Random) -> list[tuple[int, int]]:
    pairs = []
    for _ in range(queries):
        s = rng.randrange(V)
        t = rng.randrange(V)
        while t == s:
            t = rng.randrange(V)
        pairs.append((s, t))
    return pairs


#main comparison: Dijkstra vs ALT on the same worlds and the same queries
def run_main(sizes: list[int], grids: int, queries: int, k: int, out: str,
             seed: int = 0, verbose: bool = True) -> None:
    os.makedirs(out, exist_ok=True)
    rng = random.Random(seed)
    q_path = os.path.join(out, "queries.csv")
    p_path = os.path.join(out, "preprocessing.csv")

    with open(q_path, "w", newline="") as qf, open(p_path, "w", newline="") as pf:
        qw = csv.writer(qf)
        pw = csv.writer(pf)
        qw.writerow(["n", "V", "E", "grid_seed", "query", "s", "t", "cost", "path_len",
                     "dijkstra_time_s", "dijkstra_settled", "dijkstra_relaxed",
                     "alt_time_s", "alt_settled", "alt_relaxed"])
        pw.writerow(["n", "V", "E", "grid_seed", "k", "alt_preprocess_s"])

        for n in sizes:
            for gi in range(grids):
                gseed = 1000 * n + gi
                g = make_grid(n, seed=gseed)

                t0 = time.perf_counter()
                alt = ALT(g, k=k, seed=gseed)
                pre = time.perf_counter() - t0
                pw.writerow([n, g.V, g.E, gseed, k, f"{pre:.6f}"])

                for qi, (s, t) in enumerate(make_queries(g.V, queries, rng)):
                    t0 = time.perf_counter()
                    rd = shortest_path(g, s, t)
                    td = time.perf_counter() - t0

                    t0 = time.perf_counter()
                    ra = alt.query(s, t)
                    ta = time.perf_counter() - t0

                    #both must find a route with the same number of pushes
                    if rd.cost != ra.cost:
                        raise SystemExit(f"cost mismatch n={n} seed={gseed} s={s} t={t}: "
                                         f"dijkstra {rd.cost}, alt {ra.cost}")

                    qw.writerow([n, g.V, g.E, gseed, qi, s, t, rd.cost, len(rd.path) - 1,
                                 f"{td:.6f}", rd.settled, rd.relaxed,
                                 f"{ta:.6f}", ra.settled, ra.relaxed])
                if verbose:
                    print(f"n={n:4d} V={g.V:6d} grid {gi + 1}/{grids}: ALT setup {pre:.3f} s")

    if verbose:
        print(f"ran {len(sizes) * grids * queries} queries with both algorithms, all costs match")
        print(f"wrote {q_path} and {p_path}")


#landmark sweep: same worlds and queries, different numbers of landmarks
def run_k_sweep(n: int, ks: list[int], grids: int, queries: int, out: str,
                seed: int = 1, verbose: bool = True) -> None:
    os.makedirs(out, exist_ok=True)
    k_path = os.path.join(out, "k_sweep.csv")
    with open(k_path, "w", newline="") as kf:
        kw = csv.writer(kf)
        kw.writerow(["n", "V", "grid_seed", "k", "alt_preprocess_s", "query", "s", "t",
                     "cost", "alt_time_s", "alt_settled", "dijkstra_settled"])
        for gi in range(grids):
            gseed = 1000 * n + gi
            g = make_grid(n, seed=gseed)
            pairs = make_queries(g.V, queries, random.Random(seed + gi))
            base = [shortest_path(g, s, t) for s, t in pairs]
            for k in ks:
                t0 = time.perf_counter()
                alt = ALT(g, k=k, seed=gseed)
                pre = time.perf_counter() - t0
                for qi, (s, t) in enumerate(pairs):
                    t0 = time.perf_counter()
                    ra = alt.query(s, t)
                    ta = time.perf_counter() - t0
                    if ra.cost != base[qi].cost:
                        raise SystemExit(f"cost mismatch in k sweep, k={k}")
                    kw.writerow([n, g.V, gseed, k, f"{pre:.6f}", qi, s, t, ra.cost,
                                 f"{ta:.6f}", ra.settled, base[qi].settled])
            if verbose:
                print(f"k sweep: grid {gi + 1}/{grids} done")
    if verbose:
        print(f"wrote {k_path}")


#grouped by arguments to make life easier
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sizes", default=DEFAULT_SIZES,
                    help="comma-separated grid side lengths n (V = n^2)")
    ap.add_argument("--grids", type=int, default=3, help="worlds per size")
    ap.add_argument("--queries", type=int, default=20, help="queries per world")
    ap.add_argument("--k", type=int, default=4, help="landmarks for the main comparison")
    ap.add_argument("--ks", default=DEFAULT_KS, help="landmark counts for the sweep")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results")
    args = ap.parse_args(argv)
    sizes = [int(x) for x in args.sizes.split(",") if x.strip()]
    ks = [int(x) for x in args.ks.split(",") if x.strip()]
    run_main(sizes, args.grids, args.queries, args.k, args.out, args.seed)
    run_k_sweep(max(sizes), ks, args.grids, args.queries, args.out)


if __name__ == "__main__":
    main()
