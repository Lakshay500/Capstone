from __future__ import annotations

import csv
import platform
import random
import statistics
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from courier_planner import merge_sort_parcels, knapsack_dp, dijkstra

SIZES = (10, 25, 50, 100, 200, 400)
REPEATS = 5
SEED = 302


def elapsed_ms(function, repeats: int = REPEATS) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        samples.append((time.perf_counter() - start) * 1000)
    return statistics.median(samples)


def make_parcels(n: int, rng: random.Random) -> list[dict]:
    return [
        {"id": f"P{i:04d}", "weight": rng.randint(1, 20),
         "value": rng.randint(1, 100), "priority": rng.randint(1, 5),
         "deadline_hours": rng.randint(1, 72)}
        for i in range(n)
    ]


def make_dense_graph(n: int, rng: random.Random) -> dict[str, dict[str, float]]:
    graph = {f"N{i}": {} for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            weight = float(rng.randint(1, 100))
            graph[f"N{i}"][f"N{j}"] = weight
            graph[f"N{j}"][f"N{i}"] = weight
    return graph


def main() -> None:
    rng = random.Random(SEED)
    rows = []
    for n in SIZES:
        parcels = make_parcels(n, rng)
        graph = make_dense_graph(n, rng)
        rows.append({
            "Input size": n,
            "Merge Sort (ms)": elapsed_ms(lambda: merge_sort_parcels(parcels)),
            "Knapsack DP (ms)": elapsed_ms(lambda: knapsack_dp(parcels, 100)),
            "Dijkstra dense graph (ms)": elapsed_ms(lambda: dijkstra(graph, "N0")),
        })

    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    csv_path = results / "benchmark.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    metadata = [
        "Benchmark environment (generated when benchmarks.py is run)",
        f"Python: {sys.version.split()[0]}",
        f"Platform: {platform.platform()}",
        f"Processor: {platform.processor() or 'Not reported by platform'}",
        f"Input sizes: {', '.join(map(str, SIZES))}",
        f"Knapsack capacity: 100",
        f"Dijkstra graph: undirected dense graph; edge weights 1..100",
        f"Repeats per measurement: {REPEATS}; reported statistic: median",
        f"Random seed: {SEED}",
        "Times are machine-dependent and are not proofs of asymptotic complexity.",
    ]
    (results / "benchmark_metadata.txt").write_text("\n".join(metadata) + "\n", encoding="utf-8")

    plt.figure(figsize=(9, 5.5))
    for key, label in (
        ("Merge Sort (ms)", "Merge Sort"),
        ("Knapsack DP (ms)", "0/1 Knapsack DP (capacity 100)"),
        ("Dijkstra dense graph (ms)", "Dijkstra (dense graph)"),
    ):
        plt.plot([r["Input size"] for r in rows], [r[key] for r in rows], marker="o", label=label)
    plt.xlabel("Input size (n / vertices)")
    plt.ylabel("Median runtime (ms)")
    plt.title("Mini-Courier Planner: Runtime Comparison")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(results / "runtime_comparison.png", dpi=180)
    plt.close()
    print(f"Updated {csv_path.relative_to(ROOT)}")
    print("Updated results/runtime_comparison.png")
    print("Updated results/benchmark_metadata.txt")


if __name__ == "__main__":
    main()
