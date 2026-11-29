"""
Mini-Courier Planner
Integrated algorithms: Merge Sort, 0/1 Knapsack DP, Dijkstra, Nearest-Neighbour TSP.
Python 3.10+
"""
from __future__ import annotations
import argparse
import json
import math
import time
from pathlib import Path
from typing import Any

def merge_sort_parcels(parcels: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Stable Merge Sort: priority descending, deadline ascending."""
    if len(parcels) <= 1:
        return parcels[:]
    mid = len(parcels) // 2
    left = merge_sort_parcels(parcels[:mid])
    right = merge_sort_parcels(parcels[mid:])
    result, i, j = [], 0, 0

    def key(p):
        # Earlier deadlines are preferred when priorities are equal.
        return (-int(p["priority"]), int(p["deadline_hours"]))

    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result

def knapsack_dp(parcels: list[dict[str, Any]], capacity: int):
    """Return maximum-value 0/1 packing plan and its DP table."""
    if capacity < 0:
        raise ValueError("Capacity cannot be negative.")
    if any(int(p["weight"]) <= 0 for p in parcels):
        raise ValueError("Every parcel must have a positive weight.")
    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i, parcel in enumerate(parcels, start=1):
        weight, value = int(parcel["weight"]), int(parcel["value"])
        for c in range(capacity + 1):
            dp[i][c] = dp[i-1][c]
            if weight <= c:
                dp[i][c] = max(dp[i][c], value + dp[i-1][c-weight])
    selected = []
    c = capacity
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i-1][c]:
            selected.append(parcels[i-1])
            c -= int(parcels[i-1]["weight"])
    selected.reverse()
    return selected, dp[n][capacity], dp

def dijkstra(graph: dict[str, dict[str, float]], source: str):
    """Single-source shortest paths using a simple O(V^2) implementation."""
    if source not in graph:
        raise ValueError(f"Unknown source node: {source}")
    if not isinstance(graph, dict) or not graph:
        raise ValueError("Graph must be a non-empty adjacency dictionary.")
    # Validate the complete graph, including components unreachable from source.
    for node, edges in graph.items():
        if not isinstance(edges, dict):
            raise ValueError(f"Adjacency list for {node!r} must be a dictionary.")
        for neighbour, raw_weight in edges.items():
            if neighbour not in graph:
                raise ValueError(f"Graph references unknown node: {neighbour}")
            try:
                weight = float(raw_weight)
            except (TypeError, ValueError):
                raise ValueError(f"Invalid edge weight for {node!r} -> {neighbour!r}.") from None
            if not math.isfinite(weight) or weight < 0:
                raise ValueError("Dijkstra requires finite, non-negative edge weights.")
    nodes = list(graph)
    distances = {node: float("inf") for node in nodes}
    previous = {node: None for node in nodes}
    visited = set()
    distances[source] = 0.0
    while len(visited) < len(nodes):
        candidates = [node for node in nodes if node not in visited]
        current = min(candidates, key=lambda node: distances[node])
        if distances[current] == float("inf"):
            break
        visited.add(current)
        for neighbour, weight in graph[current].items():
            weight = float(weight)
            if neighbour not in visited and distances[current] + weight < distances[neighbour]:
                distances[neighbour] = distances[current] + weight
                previous[neighbour] = current
    return distances, previous

def reconstruct_path(previous: dict[str, str | None], destination: str):
    path = []
    current = destination
    while current is not None:
        path.append(current)
        current = previous[current]
    return list(reversed(path))

def nearest_neighbour_tour(graph, start, destinations):
    """Approximate a closed TSP tour using nearest unvisited destination."""
    if start not in graph:
        raise ValueError(f"Unknown tour start node: {start}")
    unknown = set(destinations) - set(graph)
    if unknown:
        raise ValueError(f"Unknown destination nodes: {sorted(unknown)}")
    remaining = set(destinations)
    remaining.discard(start)
    route = [start]
    total = 0.0
    current = start
    while remaining:
        distances, _ = dijkstra(graph, current)
        reachable = [node for node in remaining if distances[node] != float("inf")]
        if not reachable:
            raise ValueError("Some delivery points are unreachable from the current location.")
        nxt = min(reachable, key=lambda node: distances[node])
        total += distances[nxt]
        route.append(nxt)
        remaining.remove(nxt)
        current = nxt
    if len(route) > 1:
        distances, _ = dijkstra(graph, current)
        if distances[start] == float("inf"):
            raise ValueError("The route cannot return to the depot.")
        total += distances[start]
        route.append(start)
    return route, total

def load_data(path: Path):
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("Dataset root must be a JSON object.")
    required = {"depot", "capacity", "parcels", "graph"}
    missing = required - data.keys()
    if missing:
        raise ValueError(f"Dataset missing required fields: {sorted(missing)}")
    if not isinstance(data["parcels"], list):
        raise ValueError("Dataset field 'parcels' must be a list.")
    if not isinstance(data["graph"], dict):
        raise ValueError("Dataset field 'graph' must be an adjacency dictionary.")
    if data["depot"] not in data["graph"]:
        raise ValueError("Dataset depot must exist in the graph.")
    try:
        capacity = int(data["capacity"])
    except (TypeError, ValueError):
        raise ValueError("Dataset capacity must be an integer.") from None
    if capacity < 0:
        raise ValueError("Dataset capacity cannot be negative.")
    for index, parcel in enumerate(data["parcels"]):
        if not isinstance(parcel, dict):
            raise ValueError(f"Parcel at index {index} must be an object.")
        for field in ("id", "weight", "value", "priority", "deadline_hours", "destination"):
            if field not in parcel:
                raise ValueError(f"Parcel at index {index} is missing '{field}'.")
    return data

def run_planner(data):
    parcels = data["parcels"]
    sorted_parcels = merge_sort_parcels(parcels)
    selected, total_value, dp_table = knapsack_dp(sorted_parcels, int(data["capacity"]))
    graph = data["graph"]
    depot = data["depot"]
    distances, previous = dijkstra(graph, depot)
    destinations = list(dict.fromkeys(p["destination"] for p in selected))
    for destination in destinations:
        if destination not in graph:
            raise ValueError(f"Unknown parcel destination: {destination}")
    route, route_distance = nearest_neighbour_tour(graph, depot, destinations)
    return {
        "sorted_parcels": sorted_parcels,
        "selected_parcels": selected,
        "total_value": total_value,
        "total_weight": sum(int(p["weight"]) for p in selected),
        "dp_table": dp_table,
        "shortest_paths": {node: {"distance": distances[node],
                                  "path": reconstruct_path(previous, node) if distances[node] != float("inf") else []}
                           for node in graph},
        "route": route,
        "route_distance": route_distance,
    }

def print_report(result, capacity):
    print("\n" + "=" * 62)
    print("                 MINI-COURIER PLANNER")
    print("=" * 62)
    print("\n1. PARCEL PRIORITISATION (MERGE SORT)")
    for p in result["sorted_parcels"]:
        print(f"  {p['id']:<7} priority={p['priority']:<2} deadline={p['deadline_hours']}h")
    print("\n2. OPTIMAL PACKING (0/1 KNAPSACK - DYNAMIC PROGRAMMING)")
    print(f"  Capacity: {capacity} kg")
    print(f"  Selected: {', '.join(p['id'] for p in result['selected_parcels']) or 'None'}")
    print(f"  Weight:   {result['total_weight']} kg")
    print(f"  Value:    {result['total_value']}")
    print("\n3. SHORTEST PATHS FROM DEPOT (DIJKSTRA)")
    for node, info in result["shortest_paths"].items():
        print(f"  {node:<8} distance={info['distance']:>6.1f} km  path={' -> '.join(info['path'])}")
    print("\n4. DELIVERY TOUR (NEAREST-NEIGHBOUR TSP APPROXIMATION)")
    print("  Route: " + " -> ".join(result["route"]))
    print(f"  Total route distance: {result['route_distance']:.1f} km")
    print("\nNote: nearest-neighbour is a heuristic; it does not guarantee the optimal TSP tour.")
    print("=" * 62)

def main():
    parser = argparse.ArgumentParser(description="Mini-Courier Planner")
    parser.add_argument("--data", default="data/sample_small.json", help="Path to input JSON dataset")
    parser.add_argument("--output", default=None, help="Optional path to save JSON results")
    args = parser.parse_args()
    data = load_data(Path(args.data))
    result = run_planner(data)
    print_report(result, data["capacity"])
    if args.output:
        serialisable = dict(result)
        serialisable.pop("dp_table", None)
        Path(args.output).write_text(json.dumps(serialisable, indent=2), encoding="utf-8")
        print(f"\nJSON results saved to {args.output}")

if __name__ == "__main__":
    main()
