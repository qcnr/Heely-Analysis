"""ALT: A* search with Landmarks and the Triangle inequality (Goldberg & Harrelson, 2005).

Two parts:

Preprocessing. Pick k landmark nodes. For each landmark L run Dijkstra forwards
from L (gives d(L, v) for every v) and backwards from L on the reversed graph
(gives d(v, L) for every v). That is 2k full Dijkstra runs, done once per map.

Query. Run A* from s towards t. A* is Dijkstra, except the heap is ordered by
d[v] + h(v) instead of d[v], where h(v) is a guess of how far v still is from t.
ALT's guess comes from the landmarks and the triangle inequality:

    h(v) = max over landmarks L of  max( d(v, L) - d(t, L),  d(L, t) - d(L, v) )

(and at least 0). Both terms can never be more than the real distance d(v, t),
so A* still finds the true shortest path. See the final report, Section 3.
"""

from __future__ import annotations

import heapq
import random

from dijkstra import INF, QueryResult, dijkstra, reconstruct
from graph import Graph


#builds the reversed graph: every edge u -> v (cost w) becomes v -> u (cost w)
#needed to get d(v, L), the distance from every node TO a landmark
def reverse_adj(adj: list[list[tuple[int, int]]]) -> list[list[tuple[int, int]]]:
    radj: list[list[tuple[int, int]]] = [[] for _ in range(len(adj))]
    for u, edges in enumerate(adj):
        for v, w in edges:
            radj[v].append((u, w))
    return radj


#"farthest" landmark selection from the paper: start at a random node, take the
#node farthest from it as the first landmark, then keep adding the node that is
#farthest from all the landmarks picked so far
def select_landmarks(g: Graph, k: int, seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    start = rng.randrange(g.V)
    dist = dijkstra(g.adj, start)[0]
    first = max(range(g.V), key=lambda v: (dist[v], v))
    landmarks = [first]
    nearest = dijkstra(g.adj, first)[0]   #distance from each node's closest landmark
    while len(landmarks) < k:
        nxt = max(range(g.V), key=lambda v: (nearest[v], v))
        if nxt in landmarks:   #every node is already a landmark or at distance 0 from one (tiny maps)
            unused = [v for v in range(g.V) if v not in landmarks]
            if not unused:
                break
            nxt = rng.choice(unused)
        landmarks.append(nxt)
        d = dijkstra(g.adj, nxt)[0]
        for v in range(g.V):
            if d[v] < nearest[v]:
                nearest[v] = d[v]
    return landmarks


class ALT:
    #preprocessing happens here: pick landmarks, then 2 Dijkstra runs per landmark
    def __init__(self, g: Graph, k: int = 4, seed: int = 0):
        self.g = g
        self.landmarks = select_landmarks(g, k, seed)
        radj = reverse_adj(g.adj)
        self.d_from = [dijkstra(g.adj, L)[0] for L in self.landmarks]   #d_from[i][v] = d(L_i, v)
        self.d_to = [dijkstra(radj, L)[0] for L in self.landmarks]      #d_to[i][v]   = d(v, L_i)

    #returns the function h(v) for a given target t
    def heuristic(self, t: int):
        rows = [(self.d_to[i], self.d_to[i][t], self.d_from[i], self.d_from[i][t])
                for i in range(len(self.landmarks))]

        def h(v: int) -> float:
            best = 0
            for to_L, t_to_L, from_L, L_to_t in rows:
                a = to_L[v] - t_to_L     #d(v, L) - d(t, L)
                b = L_to_t - from_L[v]   #d(L, t) - d(L, v)
                if a > best:
                    best = a
                if b > best:
                    best = b
            return best
        return h

    #A* query: same loop as dijkstra.py, but the heap is ordered by d + h
    def query(self, s: int, t: int) -> QueryResult:
        h = self.heuristic(t)
        n = self.g.V
        dist = [INF] * n
        parent = [-1] * n
        done = [False] * n
        dist[s] = 0
        heap = [(h(s), 0, s)]   #(d + h, d, node)
        settled = 0
        relaxed = 0
        while heap:
            _, d, u = heapq.heappop(heap)
            if done[u]:
                continue #stale copy, u already settled
            done[u] = True
            settled += 1
            if u == t:
                break
            for v, w in self.g.adj[u]:
                relaxed += 1
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    parent[v] = u
                    heapq.heappush(heap, (nd + h(v), nd, v))
        return QueryResult(cost=dist[t], path=reconstruct(parent, s, t),
                           settled=settled, relaxed=relaxed)
