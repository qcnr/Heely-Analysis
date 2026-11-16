"""Makes every figure and table in the final report from the CSVs in results/.

Run from the repo folder, after experiment.py:   python heely/plot.py

Reads  results/queries.csv, results/preprocessing.csv, results/k_sweep.csv
Writes results/fig1_query_time.png       query time vs number of nodes (both algorithms)
       results/fig2_nodes_settled.png    nodes settled vs number of nodes (both algorithms)
       results/fig3_preprocessing.png    ALT setup time vs number of nodes
       results/fig4_k_sweep.png          effect of the number of landmarks k
       results/summary.txt               the exact numbers used in the report's tables

In every plot the solid line is the median and the shaded band is the 25th to
75th percentile. Dashed grey lines are the analysis predictions.
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import statistics
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

#setting colors for graph (blue = Dijkstra, orange = ALT)
BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, MUTED, GRID = "#1f1f1e", "#6b6a66", "#e2e1dd"


#reads a csv into a list of dicts
def read_csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


#groups a column by a key column, e.g. all dijkstra times for each V
def group(rows, key, col):
    out = defaultdict(list)
    for r in rows:
        out[int(r[key])].append(float(r[col]))
    return out


#median and quartiles of each group, in key order
def quartiles(groups):
    keys = sorted(groups)
    q = [statistics.quantiles(groups[k], n=4) if len(groups[k]) > 1 else [groups[k][0]] * 3
         for k in keys]
    return keys, [x[0] for x in q], [x[1] for x in q], [x[2] for x in q]


#shared axis styling
def style(ax, xlabel, ylabel, title, logx=True, logy=True):
    if logx:
        ax.set_xscale("log")
    if logy:
        ax.set_yscale("log")
    ax.set_xlabel(xlabel, color=INK)
    ax.set_ylabel(ylabel, color=INK)
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    ax.grid(True, which="major", color=GRID, linewidth=0.6)
    ax.grid(True, which="minor", color=GRID, linewidth=0.3, alpha=0.6)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)


#median line with quartile band
def band(ax, groups, color, marker, label):
    x, q1, med, q3 = quartiles(groups)
    ax.fill_between(x, q1, q3, color=color, alpha=0.15, linewidth=0, zorder=2)
    ax.plot(x, med, color=color, marker=marker, markersize=5, linewidth=1.6,
            label=label, zorder=3)
    return x, med


#dashed V log V curve, scaled to pass through the given point
def vlogv(ax, x, y_anchor, label=r"prediction $\propto V \log V$"):
    ref = [v * math.log(v) for v in x]
    s = y_anchor / ref[-1]
    ax.plot(x, [r * s for r in ref], linestyle="--", color=MUTED, linewidth=1.0,
            label=label, zorder=2)


def save(fig, out_dir, name):
    fig.tight_layout()
    path = os.path.join(out_dir, name)
    fig.savefig(path, dpi=200)   #overwrites the file if it is already there
    plt.close(fig)
    print(f"wrote {path}")


def make_all(results_dir, out_dir=None):
    out_dir = out_dir or results_dir
    q = read_csv(os.path.join(results_dir, "queries.csv"))
    p = read_csv(os.path.join(results_dir, "preprocessing.csv"))
    ks = read_csv(os.path.join(results_dir, "k_sweep.csv"))

    dt, at = group(q, "V", "dijkstra_time_s"), group(q, "V", "alt_time_s")
    ds, as_ = group(q, "V", "dijkstra_settled"), group(q, "V", "alt_settled")
    pre = group(p, "V", "alt_preprocess_s")

    #fig 1: query time
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    x, dmed = band(ax, dt, BLUE, "o", "Dijkstra")
    band(ax, at, ORANGE, "s", "ALT (k = 4)")
    vlogv(ax, x, dmed[-1])
    style(ax, "nodes V (log scale)", "time per query, seconds (log scale)",
          "Query time vs map size")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    save(fig, out_dir, "fig1_query_time.png")

    #fig 2: nodes settled
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    x, _ = band(ax, ds, BLUE, "o", "Dijkstra")
    band(ax, as_, ORANGE, "s", "ALT (k = 4)")
    ax.plot(x, x, linestyle=":", color=MUTED, linewidth=1.0, label="all V nodes", zorder=2)
    style(ax, "nodes V (log scale)", "nodes settled per query (log scale)",
          "Search effort vs map size")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    save(fig, out_dir, "fig2_nodes_settled.png")

    #fig 3: ALT preprocessing
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    x, pmed = band(ax, pre, ORANGE, "s", "ALT setup (k = 4)")
    vlogv(ax, x, pmed[-1])
    style(ax, "nodes V (log scale)", "setup time per map, seconds (log scale)",
          "ALT setup time vs map size")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    save(fig, out_dir, "fig3_preprocessing.png")

    #fig 4: landmark sweep (two panels, each with its own measure)
    kset = sorted({int(r["k"]) for r in ks})
    k_settled = group(ks, "k", "alt_settled")
    k_time = group(ks, "k", "alt_time_s")
    k_pre = defaultdict(list)
    seen = set()
    for r in ks:   #one setup time per (grid, k)
        key = (r["grid_seed"], r["k"])
        if key not in seen:
            seen.add(key)
            k_pre[int(r["k"])].append(float(r["alt_preprocess_s"]))
    dij_settled_k = statistics.median(float(r["dijkstra_settled"]) for r in ks)
    V_k = int(ks[0]["V"])

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 3.8))
    band(a1, k_settled, ORANGE, "s", "ALT")
    a1.axhline(dij_settled_k, color=BLUE, linewidth=1.4, linestyle="-", label="Dijkstra (median)")
    style(a1, "landmarks k (log scale)", "nodes settled per query", "Search effort vs k",
          logx=True, logy=False)
    a1.set_xticks(kset)
    a1.set_xticklabels([str(k) for k in kset])
    a1.set_ylim(bottom=0)
    a1.legend(frameon=False, fontsize=9)

    band(a2, k_time, ORANGE, "s", "ALT query time")
    band(a2, k_pre, MUTED, "^", "ALT setup time (per map)")
    style(a2, "landmarks k (log scale)", "seconds (log scale)", "Query and setup time vs k")
    a2.set_xticks(kset)
    a2.set_xticklabels([str(k) for k in kset])
    a2.legend(frameon=False, fontsize=9)
    fig.suptitle(f"Effect of the number of landmarks on {V_k:,}-node maps", fontsize=10,
                 color=MUTED, x=0.01, ha="left")
    save(fig, out_dir, "fig4_k_sweep.png")

    #summary table for the report
    lines = []
    lines.append("MAIN COMPARISON (k = 4). Times in ms. med = median, mean = mean over all queries.")
    lines.append(f"{'V':>6} {'n_q':>4} {'dij med':>8} {'alt med':>8} {'dij mean':>9} {'alt mean':>9} "
                 f"{'speedup(mean)':>13} {'dij settled':>11} {'alt settled':>11} {'ratio':>6} "
                 f"{'dij frac':>8} {'alt frac':>8} {'setup s':>8} {'break-even q':>12}")
    for v in sorted(dt):
        dm, am = statistics.mean(dt[v]) * 1000, statistics.mean(at[v]) * 1000
        dsm, asm = statistics.mean(ds[v]), statistics.mean(as_[v])
        pm = statistics.mean(pre[v])
        be = pm * 1000 / (dm - am) if dm > am else float("inf")
        lines.append(f"{v:>6} {len(dt[v]):>4} {statistics.median(dt[v]) * 1000:>8.3f} "
                     f"{statistics.median(at[v]) * 1000:>8.3f} {dm:>9.3f} {am:>9.3f} {dm / am:>13.2f} "
                     f"{dsm:>11.0f} {asm:>11.0f} {dsm / asm:>6.2f} {dsm / v:>8.2f} {asm / v:>8.2f} "
                     f"{pm:>8.3f} {be:>12.1f}")
    cost = group(q, "V", "cost")
    plen = group(q, "V", "path_len")
    lines.append("")
    lines.append("ROUTES: mean pushes and mean steps per query")
    for v in sorted(cost):
        lines.append(f"{v:>6} pushes {statistics.mean(cost[v]):>6.1f}  steps {statistics.mean(plen[v]):>6.1f}")
    lines.append("")
    lines.append(f"LANDMARK SWEEP on V = {V_k}. Dijkstra median settled = {dij_settled_k:.0f}")
    lines.append(f"{'k':>3} {'setup s (mean)':>14} {'settled med':>11} {'settled mean':>12} "
                 f"{'query ms med':>12} {'query ms mean':>13}")
    for k in kset:
        lines.append(f"{k:>3} {statistics.mean(k_pre[k]):>14.3f} {statistics.median(k_settled[k]):>11.0f} "
                     f"{statistics.mean(k_settled[k]):>12.0f} {statistics.median(k_time[k]) * 1000:>12.3f} "
                     f"{statistics.mean(k_time[k]) * 1000:>13.3f}")
    text = "\n".join(lines)
    with open(os.path.join(out_dir, "summary.txt"), "w") as f:
        f.write(text + "\n")
    print(text)


#main to run code
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default=None, help="output dir (default: same as --results)")
    args = ap.parse_args(argv)
    make_all(args.results, args.out)


if __name__ == "__main__":
    main()
