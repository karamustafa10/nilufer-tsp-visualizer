"""Karınca Koloni Algoritması – ağırlıklı graf üzerinde en kısa yol (A → E)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


NODES = ["A", "B", "C", "D", "E"]
NODE_INDEX = {name: i for i, name in enumerate(NODES)}

# Ödev grafı (yönsüz kenarlar)
EDGES: list[tuple[str, str, float]] = [
    ("A", "B", 2),
    ("A", "C", 4),
    ("B", "C", 1),
    ("B", "D", 7),
    ("C", "D", 3),
    ("C", "E", 5),
    ("D", "E", 2),
]


@dataclass
class AntResult:
    ant_id: int
    path: list[str]
    cost: float


@dataclass
class IterationLog:
    iteration: int
    ants: list[AntResult]
    best_path: list[str]
    best_cost: float
    pheromone: np.ndarray


@dataclass
class ShortestPathGraph:
    """Ödevdeki A–E grafı."""

    nodes: list[str] = field(default_factory=lambda: NODES.copy())
    edges: list[tuple[str, str, float]] = field(default_factory=lambda: EDGES.copy())

    def __post_init__(self) -> None:
        n = len(self.nodes)
        self.dist = np.full((n, n), np.inf, dtype=float)
        np.fill_diagonal(self.dist, 0.0)
        self.neighbors: list[list[int]] = [[] for _ in range(n)]

        for u, v, w in self.edges:
            i, j = NODE_INDEX[u], NODE_INDEX[v]
            self.dist[i, j] = w
            self.dist[j, i] = w
            self.neighbors[i].append(j)
            self.neighbors[j].append(i)

    @property
    def n(self) -> int:
        return len(self.nodes)

    def path_cost(self, path: list[str]) -> float:
        total = 0.0
        for a, b in zip(path, path[1:]):
            total += float(self.dist[NODE_INDEX[a], NODE_INDEX[b]])
        return total

    def format_path(self, path: list[str]) -> str:
        return " → ".join(path)

    def to_dict(self) -> dict[str, Any]:
        # Canvas yerleşimi (normalize 0–1; JS ölçekler)
        layout = {
            "A": [0.14, 0.22],
            "B": [0.50, 0.22],
            "C": [0.14, 0.72],
            "D": [0.50, 0.72],
            "E": [0.86, 0.47],
        }
        return {
            "nodes": self.nodes.copy(),
            "edges": [
                {"from": u, "to": v, "distance": float(w)} for u, v, w in self.edges
            ],
            "layout": layout,
            "start": "A",
            "goal": "E",
        }


def ant_colony_shortest_path(
    graph: ShortestPathGraph | None = None,
    start: str = "A",
    goal: str = "E",
    n_ants: int = 3,
    n_iterations: int = 5,
    alpha: float = 1.0,
    beta: float = 2.0,
    rho: float = 0.5,
    tau0: float = 1.0,
    q: float = 1.0,
    seed: int = 42,
) -> tuple[list[str], float, list[IterationLog]]:
    """
    ACO ile start → goal en kısa yolu bul.

    Sezgisel bilgi: η_ij = 1 / d_ij
    Feromon güncelleme (Ant System):
      τ ← (1 − ρ) τ
      Δτ = Q / L  (yolu kullanan her karınca için)
    """
    graph = graph or ShortestPathGraph()
    rng = np.random.default_rng(seed)
    n = graph.n
    start_i = NODE_INDEX[start]
    goal_i = NODE_INDEX[goal]

    pheromone = np.zeros((n, n), dtype=float)
    heuristic = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in graph.neighbors[i]:
            pheromone[i, j] = tau0
            d = graph.dist[i, j]
            heuristic[i, j] = 1.0 / d if d > 0 else 0.0

    best_path: list[str] = []
    best_cost = float("inf")
    logs: list[IterationLog] = []

    for iteration in range(1, n_iterations + 1):
        ant_results: list[AntResult] = []
        tours: list[list[int]] = []
        costs: list[float] = []

        for ant_id in range(1, n_ants + 1):
            tour = _construct_path(
                graph, pheromone, heuristic, start_i, goal_i, alpha, beta, rng
            )
            path = [NODES[i] for i in tour]
            cost = graph.path_cost(path)
            ant_results.append(AntResult(ant_id=ant_id, path=path, cost=cost))
            tours.append(tour)
            costs.append(cost)

            if cost < best_cost:
                best_cost = cost
                best_path = path.copy()

        # Buharlaşma
        pheromone *= 1.0 - rho

        # Biriktirme
        for tour, cost in zip(tours, costs):
            if cost <= 0 or not np.isfinite(cost):
                continue
            deposit = q / cost
            for a, b in zip(tour, tour[1:]):
                pheromone[a, b] += deposit
                pheromone[b, a] += deposit

        logs.append(
            IterationLog(
                iteration=iteration,
                ants=ant_results,
                best_path=best_path.copy(),
                best_cost=best_cost,
                pheromone=pheromone.copy(),
            )
        )

    return best_path, best_cost, logs


def _construct_path(
    graph: ShortestPathGraph,
    pheromone: np.ndarray,
    heuristic: np.ndarray,
    start: int,
    goal: int,
    alpha: float,
    beta: float,
    rng: np.random.Generator,
) -> list[int]:
    """Hedefe ulaşana kadar olasılıksal yürüyüş (düğüm tekrarı yok)."""
    path = [start]
    visited = {start}
    current = start

    while current != goal:
        candidates = [j for j in graph.neighbors[current] if j not in visited]
        if not candidates:
            # çıkmaz sokak – başarısız tur; yüksek maliyet için start'ta bırak
            return path

        probs = np.array(
            [
                (pheromone[current, j] ** alpha) * (heuristic[current, j] ** beta)
                for j in candidates
            ],
            dtype=float,
        )
        total = probs.sum()
        if total <= 0 or not np.isfinite(total):
            probs = np.ones(len(candidates)) / len(candidates)
        else:
            probs = probs / total

        nxt = int(rng.choice(candidates, p=probs))
        path.append(nxt)
        visited.add(nxt)
        current = nxt

    return path


def pheromone_table(pheromone: np.ndarray, graph: ShortestPathGraph) -> dict[str, float]:
    """Yalnızca mevcut kenarların feromon değerlerini döndür."""
    table: dict[str, float] = {}
    for u, v, _ in graph.edges:
        i, j = NODE_INDEX[u], NODE_INDEX[v]
        table[f"{u}-{v}"] = float(pheromone[i, j])
    return table


def run_homework_report(seed: int = 42) -> dict[str, Any]:
    """Ödev parametreleriyle çalıştırıp konsol raporu bas."""
    graph = ShortestPathGraph()
    params = {
        "start": "A",
        "goal": "E",
        "n_ants": 3,
        "n_iterations": 5,
        "alpha": 1.0,
        "beta": 2.0,
        "rho": 0.5,
        "tau0": 1.0,
        "q": 1.0,
        "seed": seed,
    }

    print("=" * 64)
    print("  Ödev 4 – ACO ile En Kısa Yol (A → E)")
    print("=" * 64)
    print("\nGraf kenarları:")
    for u, v, w in graph.edges:
        print(f"  {u} – {v}: {w}")
    print("\nParametreler:")
    print(f"  τ₀={params['tau0']}, α={params['alpha']}, β={params['beta']}, ρ={params['rho']}")
    print(f"  Karınca={params['n_ants']}, İterasyon={params['n_iterations']}, Q={params['q']}")
    print(f"  Sezgisel: η_ij = 1 / d_ij")
    print(f"  seed={seed}")

    best_path, best_cost, logs = ant_colony_shortest_path(graph=graph, **params)

    for log in logs:
        print(f"\n{'─' * 64}")
        print(f"İterasyon {log.iteration}")
        for ant in log.ants:
            path_str = graph.format_path(ant.path)
            if ant.path[-1] != "E":
                print(f"  Karınca {ant.ant_id}: {path_str}  (çıkmaz / hedefe ulaşamadı)")
            else:
                print(f"  Karınca {ant.ant_id}: {path_str}  (maliyet: {ant.cost:.0f})")
        print(f"  En iyi şimdiye kadar: {graph.format_path(log.best_path)}  (maliyet: {log.best_cost:.0f})")
        print("  Feromon (kenar):")
        for edge, tau in pheromone_table(log.pheromone, graph).items():
            print(f"    {edge}: {tau:.4f}")

    print(f"\n{'=' * 64}")
    print("  SONUÇ (5 iterasyon)")
    print(f"  En kısa yol     : {graph.format_path(best_path)}")
    print(f"  Toplam maliyet  : {best_cost:.0f}")
    print("=" * 64)

    # Referans: gerçek optimum (Dijkstra / tam sayım)
    optima = [
        (["A", "B", "C", "D", "E"], 8),
        (["A", "B", "C", "E"], 8),
    ]
    print("\nReferans (grafın gerçek en kısa yolları):")
    for p, c in optima:
        print(f"  {graph.format_path(p)}  → maliyet {c}")

    return {
        "best_path": best_path,
        "best_cost": best_cost,
        "params": params,
        "logs": logs,
    }


if __name__ == "__main__":
    run_homework_report(seed=42)
