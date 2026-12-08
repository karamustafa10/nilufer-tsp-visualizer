"""Algoritma sonucunu web arayuzu icin JSON'a cevir."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from tsp.common import AlgoTrack, resample_steps
from tsp.problem import TSPProblem


def _simplify_polyline(
    lons: np.ndarray,
    lats: np.ndarray,
    max_points: int = 180,
) -> list[list[float]]:
    """Leaflet icin [lat, lon] listesi; fazla noktayi seyrelt."""
    if len(lons) == 0:
        return []
    if len(lons) <= max_points:
        return [[float(lat), float(lon)] for lon, lat in zip(lons, lats)]
    idx = np.linspace(0, len(lons) - 1, max_points).astype(int)
    return [[float(lats[i]), float(lons[i])] for i in idx]


def _route_coords(
    problem: TSPProblem,
    tour: list[int],
    cache: dict[tuple[int, ...], list[list[float]]],
) -> list[list[float]]:
    key = tuple(tour)
    if key in cache:
        return cache[key]
    if problem.road_network is not None and len(tour) >= 2:
        lons, lats = problem.road_network.tour_polyline(tour, closed=True)
    else:
        closed = tour + [tour[0]] if len(tour) > 1 else tour
        pts = problem.cities[closed]
        lons, lats = pts[:, 0], pts[:, 1]
    coords = _simplify_polyline(np.asarray(lons), np.asarray(lats))
    cache[key] = coords
    return coords


def build_payload(
    problem: TSPProblem,
    tracks: list[AlgoTrack],
    n_frames: int = 80,
) -> dict[str, Any]:
    route_cache: dict[tuple[int, ...], list[list[float]]] = {}
    algorithms = []

    for track in tracks:
        aligned = resample_steps(track.steps, n_frames)
        frames = []
        for step in aligned:
            best_tour = step.best_tour if step.best_tour is not None else step.tour
            best_cost = step.best_cost if step.best_cost is not None else step.cost
            frames.append(
                {
                    "iteration": int(step.iteration),
                    "cost": float(step.cost),
                    "best_cost": float(best_cost),
                    "info": step.info,
                    "route": _route_coords(problem, best_tour, route_cache),
                }
            )

        last = track.steps[-1]
        final_tour = last.best_tour if last.best_tour is not None else last.tour
        final_cost = last.best_cost if last.best_cost is not None else last.cost
        algorithms.append(
            {
                "name": track.name,
                "color": track.color,
                "elapsed_sec": float(track.elapsed_sec),
                "final_cost": float(final_cost),
                "final_iterations": int(last.iteration),
                "final_route": _route_coords(problem, final_tour, route_cache),
                "frames": frames,
            }
        )

    points = []
    for i, label in enumerate(problem.labels):
        lon, lat = problem.cities[i]
        points.append({"id": i, "label": label, "lat": float(lat), "lon": float(lon)})

    lats = [p["lat"] for p in points]
    lons = [p["lon"] for p in points]
    return {
        "meta": {
            "region": problem.region_name,
            "unit": problem.unit or "km",
            "n_frames": n_frames,
            "interval_ms": 140,
            "seed": problem.seed,
            "n_points": problem.n_cities,
        },
        "bounds": {
            "south": min(lats) - 0.01,
            "north": max(lats) + 0.01,
            "west": min(lons) - 0.01,
            "east": max(lons) + 0.01,
        },
        "points": points,
        "algorithms": algorithms,
    }


def write_web_data(
    problem: TSPProblem,
    tracks: list[AlgoTrack],
    out_dir: Path,
    n_frames: int = 80,
) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = build_payload(problem, tracks, n_frames=n_frames)
    data_path = out_dir / "data.json"
    data_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return data_path


def write_odev2_data(
    problem: TSPProblem,
    track: AlgoTrack,
    out_dir: Path,
    n_frames: int = 100,
    params: dict[str, Any] | None = None,
) -> Path:
    """Odev 2 sayfasi icin sadece GA animasyon verisi."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    route_cache: dict[tuple[int, ...], list[list[float]]] = {}
    aligned = resample_steps(track.steps, n_frames)
    frames = []
    for step in aligned:
        best_tour = step.best_tour if step.best_tour is not None else step.tour
        best_cost = step.best_cost if step.best_cost is not None else step.cost
        frames.append(
            {
                "iteration": int(step.iteration),
                "cost": float(step.cost),
                "best_cost": float(best_cost),
                "info": step.info,
                "route": _route_coords(problem, best_tour, route_cache),
            }
        )

    last = track.steps[-1]
    final_tour = last.best_tour if last.best_tour is not None else last.tour
    final_cost = last.best_cost if last.best_cost is not None else last.cost
    points = []
    for i, label in enumerate(problem.labels):
        lon, lat = problem.cities[i]
        points.append({"id": i, "label": label, "lat": float(lat), "lon": float(lon)})
    lats = [p["lat"] for p in points]
    lons = [p["lon"] for p in points]

    payload = {
        "unit": problem.unit or "km",
        "region": problem.region_name,
        "seed": problem.seed,
        "interval_ms": 120,
        "params": params
        or {
            "population_size": 50,
            "n_generations": 100,
            "crossover_rate": 0.8,
            "mutation_rate": 0.2,
            "tournament_size": 3,
            "elitism": 2,
        },
        "final_cost": float(final_cost),
        "final_iterations": int(last.iteration),
        "elapsed_sec": float(track.elapsed_sec),
        "final_route": _route_coords(problem, final_tour, route_cache),
        "bounds": {
            "south": min(lats) - 0.01,
            "north": max(lats) + 0.01,
            "west": min(lons) - 0.01,
            "east": max(lons) + 0.01,
        },
        "points": points,
        "frames": frames,
    }
    data_path = out_dir / "odev2-data.json"
    data_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return data_path


def write_odev3_data(
    problem: Any,
    steps: list[Any],
    elapsed_sec: float,
    out_dir: Path,
    n_frames: int = 60,
    params: dict[str, Any] | None = None,
) -> Path:
    """Odev 3 sayfasi icin ACO knapsack animasyon verisi."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not steps:
        raise ValueError("Bos adim listesi")
    if len(steps) == 1:
        aligned = steps * n_frames
    else:
        indices = np.linspace(0, len(steps) - 1, n_frames)
        aligned = [steps[int(round(i))] for i in indices]

    frames = []
    for step in aligned:
        selected = step.best_selected if step.best_selected is not None else step.selected
        value = step.best_value if step.best_value is not None else step.total_value
        weight = step.best_weight if step.best_weight is not None else step.total_weight
        pheromone = step.pheromone
        frames.append(
            {
                "iteration": int(step.iteration),
                "selected": [int(i) for i in selected],
                "value": float(value),
                "weight": float(weight),
                "info": step.info,
                "pheromone": [float(x) for x in pheromone] if pheromone is not None else None,
            }
        )

    last = steps[-1]
    final_selected = last.best_selected if last.best_selected is not None else last.selected
    final_value = last.best_value if last.best_value is not None else last.total_value
    final_weight = last.best_weight if last.best_weight is not None else last.total_weight

    payload = {
        "interval_ms": 140,
        "params": params
        or {
            "n_ants": 30,
            "n_iterations": 60,
            "alpha": 1.0,
            "beta": 2.0,
            "rho": 0.15,
            "q": 100.0,
        },
        "problem": problem.to_dict(),
        "final_selected": [int(i) for i in final_selected],
        "final_value": float(final_value),
        "final_weight": float(final_weight),
        "final_iterations": int(last.iteration),
        "elapsed_sec": float(elapsed_sec),
        "frames": frames,
    }
    data_path = out_dir / "odev3-data.json"
    data_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return data_path


def write_odev4_data(
    graph: Any,
    best_path: list[str],
    best_cost: float,
    logs: list[Any],
    elapsed_sec: float,
    out_dir: Path,
    params: dict[str, Any] | None = None,
) -> Path:
    """Odev 4 sayfasi icin ACO en kisa yol animasyon verisi."""
    from algorithms.aco_shortest_path import pheromone_table

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    frames = []
    for log in logs:
        frames.append(
            {
                "iteration": int(log.iteration),
                "best_path": list(log.best_path),
                "best_cost": float(log.best_cost),
                "ants": [
                    {
                        "id": int(ant.ant_id),
                        "path": list(ant.path),
                        "cost": float(ant.cost),
                        "reached": bool(ant.path and ant.path[-1] == "E"),
                    }
                    for ant in log.ants
                ],
                "pheromone": pheromone_table(log.pheromone, graph),
            }
        )

    payload = {
        "interval_ms": 900,
        "params": params
        or {
            "n_ants": 3,
            "n_iterations": 5,
            "alpha": 1.0,
            "beta": 2.0,
            "rho": 0.5,
            "tau0": 1.0,
            "q": 1.0,
            "seed": 42,
        },
        "problem": graph.to_dict(),
        "final_path": list(best_path),
        "final_cost": float(best_cost),
        "final_iterations": int(logs[-1].iteration) if logs else 0,
        "elapsed_sec": float(elapsed_sec),
        "frames": frames,
    }
    data_path = out_dir / "odev4-data.json"
    data_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return data_path
