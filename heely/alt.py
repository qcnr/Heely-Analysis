from __future__ import annotations
import heapq
import random
from dijkstra import INF, QueryResult, dijkstra, reconstruct
from graph import Graph


#builds the reversed graph: every edge u -> v becomes v -> u, needed to get d(v, L), (distnace from every node to landmark)
def reverse_adj(adj: list[list[tuple[int, int]]]) -> list[list[tuple[int, int]]]:
    radj: list[list[tuple[int, int]]] = [[] for _ in range(len(adj))]
    for u, edges in enumerate(adj):
        for v, w in edges:
            radj[v].append((u, w))
    return radj



#Setup to pick where k landmarks go, by setting up landmarks to be as far from each other as possible
def select_landmarks(g: Graph, k: int, seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    start = rng.randrange(g.V)
    dist = dijkstra(g.adj, start)[0]
    first = max(range(g.V), key=lambda v: (dist[v], v))
    landmarks = [first]
    nearest = dijkstra(g.adj, first)[0]   #distance from each node's closest landmark
    while len(landmarks) < k:
        nxt = max(range(g.V), key=lambda v: (nearest[v], v))
        if nxt in landmarks:   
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
    #Preprocessing, pick landmarks and run Dijkstra twice per landmark
    def __init__(self, g: Graph, k: int = 4, seed: int = 0):
        self.g = g
        self.landmarks = select_landmarks(g, k, seed)
        radj = reverse_adj(g.adj)
        self.d_from = [dijkstra(g.adj, L)[0] for L in self.landmarks]  
        self.d_to = [dijkstra(radj, L)[0] for L in self.landmarks]      

    #returns the function h(v) for a given target t
    def heuristic(self, t: int):
        rows = [(self.d_to[i], self.d_to[i][t], self.d_from[i], self.d_from[i][t])
                for i in range(len(self.landmarks))]

        def h(v: int) -> float:
            best = 0
            for to_L, t_to_L, from_L, L_to_t in rows:
                a = to_L[v] - t_to_L  
                b = L_to_t - from_L[v]   
                if a > best:
                    best = a
                if b > best:
                    best = b
            return best
        return h


    #A*, same as Dijkstra, but heap is ordered. by d + h
    def query(self, s: int, t: int) -> QueryResult:
        h = self.heuristic(t)
        n = self.g.V
        dist = [INF] * n
        parent = [-1] * n
        done = [False] * n
        dist[s] = 0
        heap = [(h(s), 0, s)]
        settled = 0
        relaxed = 0
        while heap:
            _, d, u = heapq.heappop(heap)
            if done[u]:
                continue 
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
