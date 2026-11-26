"""Standalone CLI script to run empirical DSA benchmarks and export CSV + Plotly PNGs."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from backend.services.benchmark_service import BenchmarkService

OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent / "docs" / "test-evidence"


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def export_benchmarks(quick: bool = False) -> dict:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    svc = BenchmarkService()
    results = svc.run_all(quick=quick)

    (OUTPUT_DIR / "benchmark_summary.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )
    _write_csv(OUTPUT_DIR / "benchmark_segment_tree.csv", results["segment_tree_vs_linear"])
    _write_csv(OUTPUT_DIR / "benchmark_minmax_heap.csv", results["minmax_heap_vs_sort"])
    _write_csv(OUTPUT_DIR / "benchmark_backtracking.csv", results["backtracking_pruning"])
    _write_csv(OUTPUT_DIR / "benchmark_lru_cache.csv", [results["lru_cache"]])

    # Export 300-DPI Plotly PNGs if plotly + kaleido are installed
    try:
        import plotly.graph_objects as go

        seg = results["segment_tree_vs_linear"]
        fig1 = go.Figure()
        fig1.add_trace(
            go.Scatter(
                x=[r["n"] for r in seg],
                y=[r["segment_tree_ms"] for r in seg],
                mode="lines+markers",
                name="Segment Tree O(log N)",
                line=dict(color="#F97316", width=3),
            )
        )
        fig1.add_trace(
            go.Scatter(
                x=[r["n"] for r in seg],
                y=[r["linear_scan_ms"] for r in seg],
                mode="lines+markers",
                name="Linear Scan O(N)",
                line=dict(color="#38BDF8", width=3, dash="dash"),
            )
        )
        fig1.update_layout(
            title="Range Query Benchmark: Segment Tree vs. Linear Scan",
            xaxis_title="Dataset Size (N games)",
            yaxis_title="Total Query Time (ms)",
            template="plotly_dark",
        )
        fig1.write_image(str(OUTPUT_DIR / "chart_segment_tree_vs_linear.png"), scale=3)

        heap_rows = results["minmax_heap_vs_sort"]
        fig_heap = go.Figure()
        fig_heap.add_trace(
            go.Scatter(
                x=[r["n"] for r in heap_rows],
                y=[r["heap_query_only_ms"] for r in heap_rows],
                mode="lines+markers",
                name="Min-Max Heap Query O(K log N)",
                line=dict(color="#22C55E", width=3),
            )
        )
        fig_heap.add_trace(
            go.Scatter(
                x=[r["n"] for r in heap_rows],
                y=[r["full_sort_ms"] for r in heap_rows],
                mode="lines+markers",
                name="Full Sort O(N log N)",
                line=dict(color="#EF4444", width=3, dash="dash"),
            )
        )
        fig_heap.update_layout(
            title="Top-K & Bottom-K Benchmark: Min-Max Heap vs. Full Sort",
            xaxis_title="Player Pool Size (N)",
            yaxis_title="Query Time (ms)",
            template="plotly_dark",
        )
        fig_heap.write_image(str(OUTPUT_DIR / "chart_minmax_heap_vs_sort.png"), scale=3)

        bt = results["backtracking_pruning"]
        fig2 = go.Figure()
        fig2.add_trace(
            go.Bar(
                x=[f"{r['teams']} Teams" for r in bt],
                y=[r["pruned_nodes"] for r in bt],
                name="MRV + Forward Checking",
                marker_color="#22C55E",
            )
        )
        fig2.add_trace(
            go.Bar(
                x=[f"{r['teams']} Teams" for r in bt],
                y=[r["naive_nodes"] for r in bt],
                name="Naive Backtracking",
                marker_color="#EF4444",
            )
        )
        fig2.update_layout(
            title="Backtracking Search Tree Size: Pruned vs. Naive",
            xaxis_title="Tournament Size",
            yaxis_title="Nodes Explored",
            barmode="group",
            template="plotly_dark",
        )
        fig2.write_image(str(OUTPUT_DIR / "chart_backtracking_pruning.png"), scale=3)
    except Exception as exc:
        print(f"Skipping PNG chart export (optional plotly/kaleido): {exc}")

    return results


if __name__ == "__main__":
    summary = export_benchmarks()
    print(json.dumps(summary, indent=2))
