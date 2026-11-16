"""Draws one query on one map: elevation, the nodes each algorithm settled, and
the route. Makes results/fig5_search_area.png for the final report.

Run from the repo folder:   python heely/visualize.py
"""

from __future__ import annotations

import argparse
import heapq
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from alt import ALT
from dijkstra import INF, reconstruct
from graph import make_grid

BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, MUTED = "#1f1f1e", "#6b6a66"
TERRAIN = LinearSegmentedColormap.from_list("terrain_gray", ["#f4f3ef", "#9a978f"])  #light = low, dark = high


#same search as dijkstra.py / alt.py, but also keeps the list of settled nodes so we can draw them
def search(adj, s, t, h=None):
    n = len(adj)
    dist = [INF] * n
    parent = [-1] * n
    done = [False] * n
    dist[s] = 0
    heap = [((h(s) if h else 0), 0, s)]
    settled = []
    while heap:
        _, d, u = heapq.heappop(heap)
        if done[u]:
            continue
        done[u] = True
        settled.append(u)
        if u == t:
            break
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(heap, (nd + (h(v) if h else 0), nd, v))
    return dist[t], reconstruct(parent, s, t), settled


def draw(n=60, seed=5, k=4, out="results/fig5_search_area.png"):
    g = make_grid(n, seed)
    s, t = g.node(n - 3, 2), g.node(2, n - 3)   #bottom-left corner to top-right corner
    alt = ALT(g, k=k, seed=seed)
    cost_d, path_d, set_d = search(g.adj, s, t)
    cost_a, path_a, set_a = search(g.adj, s, t, alt.heuristic(t))
    assert cost_d == cost_a

    elev = [[g.elev[g.node(r, c)] for c in range(n)] for r in range(n)]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.9))
    for ax, name, settled, path, color in [
        (axes[0], "Dijkstra", set_d, path_d, BLUE),
        (axes[1], f"ALT (k = {k})", set_a, path_a, ORANGE),
    ]:
        ax.imshow(elev, cmap=TERRAIN, origin="upper", interpolation="nearest")
        rs, cs = zip(*(g.rc(u) for u in settled))
        ax.scatter(cs, rs, s=6, color=color, alpha=0.35, linewidths=0, zorder=2)
        pr, pc = zip(*(g.rc(u) for u in path))
        ax.plot(pc, pr, color=color, linewidth=2.0, zorder=3)
        for node, label, dy in ((s, "start", 6), (t, "goal", -10)):
            r, c = g.rc(node)
            ax.scatter([c], [r], s=60, facecolor="white", edgecolor=INK, linewidths=1.2, zorder=4)
            ax.annotate(label, (c, r), xytext=(6, dy), textcoords="offset points", fontsize=8, color=INK)
        title = f"{name}: settled {len(settled)} of {g.V} nodes\n"
        if color == ORANGE:
            lr, lc = zip(*(g.rc(L) for L in alt.landmarks))
            ax.scatter(lc, lr, marker="^", s=55, facecolor="white", edgecolor=INK,
                       linewidths=1.0, zorder=4)
            title += "(triangles = landmarks)"
        ax.set_title(title, fontsize=10, loc="left", color=INK)
        ax.set_xlim(-1.5, n + 0.5)
        ax.set_ylim(n + 0.5, -1.5)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color(MUTED)
    fig.suptitle(f"One query on a {n}x{n} map. Shading = elevation (dark = high). "
                 f"Both routes cost {cost_d} pushes.", fontsize=10, color=MUTED, x=0.01, ha="left")
    fig.tight_layout()
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print(f"wrote {out}: dijkstra settled {len(set_d)}, alt settled {len(set_a)}, cost {cost_d}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--out", default="results/fig5_search_area.png")
    a = ap.parse_args(argv)
    draw(a.n, a.seed, a.k, a.out)


if __name__ == "__main__":
    main()
