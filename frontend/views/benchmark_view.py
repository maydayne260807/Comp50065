"""Algorithm Benchmark Lab View (Empirical Big-O Verification + Export for Slides)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from backend.config import PROJECT_ROOT
from frontend.api_client import ApiClientError, CourtPulseApiClient

EVIDENCE_DIR = PROJECT_ROOT / "docs" / "test-evidence"


def render_benchmark_lab(client: CourtPulseApiClient) -> None:
    st.title("Algorithm Benchmark Lab (COMP50065 Empirical Evaluation)")
    st.caption(
        "Empirical timing benchmarks comparing custom Pure Python DSA implementations against "
        "naive baselines across scaling dataset sizes — with 300-DPI Plotly PNG & CSV export."
    )

    c1, c2, c3 = st.columns([1, 1, 1.5])
    quick_mode = c1.checkbox("Quick Mode (faster for live viva demo)", value=True)
    log_scale = c2.checkbox("Use Log Scale on Y-Axis", value=False)
    run_btn = c3.button("Run Full Empirical Benchmark Suite", type="primary")

    if run_btn:
        with st.spinner("Executing empirical benchmarks on the Analytics Engine..."):
            try:
                st.session_state["benchmark_results"] = client.run_benchmark(quick=quick_mode)
            except ApiClientError as exc:
                st.error(f"Benchmark execution failed: {exc.message}")
                return

    results = st.session_state.get("benchmark_results")
    if not results:
        st.info("Click **Run Full Empirical Benchmark Suite** above to measure Big-O scaling live.")
        return

    y_type = "log" if log_scale else "linear"

    # 1. Segment Tree vs Linear Scan
    seg = results["segment_tree_vs_linear"]
    st.subheader("1. Range Queries: Segment Tree O(log N) vs. Linear Scan O(N)")
    fig_seg = go.Figure()
    fig_seg.add_trace(
        go.Scatter(
            x=[r["n"] for r in seg],
            y=[r["segment_tree_ms"] for r in seg],
            mode="lines+markers",
            name="Segment Tree O(log N)",
            line=dict(color="#F97316", width=3),
        )
    )
    fig_seg.add_trace(
        go.Scatter(
            x=[r["n"] for r in seg],
            y=[r["linear_scan_ms"] for r in seg],
            mode="lines+markers",
            name="Linear Scan O(N)",
            line=dict(color="#38BDF8", width=3, dash="dash"),
        )
    )
    fig_seg.update_layout(
        template="plotly_dark",
        xaxis_title="Dataset Size (N games)",
        yaxis_title="Total Query Time (ms)",
        yaxis_type=y_type,
        height=360,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.5)",
    )
    st.plotly_chart(fig_seg, use_container_width=True)
    st.dataframe(pd.DataFrame(seg), use_container_width=True, hide_index=True)

    # 2. Min-Max Heap vs Full Sort
    heap_rows = results["minmax_heap_vs_sort"]
    st.subheader("2. Top-K & Bottom-K: Min-Max Heap vs. Full Sort O(N log N)")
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
        template="plotly_dark",
        xaxis_title="Player Pool Size (N)",
        yaxis_title="Query Time (ms)",
        yaxis_type=y_type,
        height=360,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.5)",
    )
    st.plotly_chart(fig_heap, use_container_width=True)
    st.dataframe(pd.DataFrame(heap_rows), use_container_width=True, hide_index=True)

    # 3. Backtracking Pruning vs Naive
    bt = results["backtracking_pruning"]
    st.subheader("3. Tournament Scheduling: MRV + Forward Checking vs. Naive Backtracking")
    fig_bt = go.Figure()
    fig_bt.add_trace(
        go.Bar(
            x=[f"{r['teams']} Teams" for r in bt],
            y=[r["pruned_nodes"] for r in bt],
            name="MRV + Forward Checking",
            marker_color="#22C55E",
        )
    )
    fig_bt.add_trace(
        go.Bar(
            x=[f"{r['teams']} Teams" for r in bt],
            y=[r["naive_nodes"] for r in bt],
            name="Naive Backtracking",
            marker_color="#EF4444",
        )
    )
    fig_bt.update_layout(
        template="plotly_dark",
        barmode="group",
        xaxis_title="Tournament Size",
        yaxis_title="Search Nodes Explored",
        yaxis_type=y_type,
        height=350,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.5)",
    )
    st.plotly_chart(fig_bt, use_container_width=True)
    st.dataframe(pd.DataFrame(bt), use_container_width=True, hide_index=True)

    # 4. LRU Cache Workload
    lru = results["lru_cache"]
    st.subheader("4. Cache Service: Custom LRU Cache O(1) vs. Uncached Repeated Queries")
    l1, l2, l3, l4 = st.columns(4)
    l1.metric("Workload Requests", f"{lru['workload_size']:,}")
    l2.metric("LRU Hit Rate", f"{lru['hit_rate_pct']}%")
    l3.metric("Cached vs. Uncached", f"{lru['cached_total_ms']} ms vs {lru['uncached_total_ms']} ms")
    l4.metric("Measured Speedup", f"{lru['speedup_x']}x")

    st.divider()
    if st.button("Export Charts (300 DPI PNG) & CSV Evidence to docs/test-evidence/"):
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        (EVIDENCE_DIR / "benchmark_summary.json").write_text(
            json.dumps(results, indent=2), encoding="utf-8"
        )
        pd.DataFrame(seg).to_csv(EVIDENCE_DIR / "benchmark_segment_tree.csv", index=False)
        pd.DataFrame(heap_rows).to_csv(EVIDENCE_DIR / "benchmark_minmax_heap.csv", index=False)
        pd.DataFrame(bt).to_csv(EVIDENCE_DIR / "benchmark_backtracking.csv", index=False)
        pd.DataFrame([lru]).to_csv(EVIDENCE_DIR / "benchmark_lru_cache.csv", index=False)

        exported_pngs = 0
        for name, fig in [
            ("chart_segment_tree_vs_linear.png", fig_seg),
            ("chart_minmax_heap_vs_sort.png", fig_heap),
            ("chart_backtracking_pruning.png", fig_bt),
        ]:
            try:
                fig.write_image(str(EVIDENCE_DIR / name), scale=3)
                exported_pngs += 1
            except Exception:
                pass
        st.success(
            f"Exported CSV/JSON files and {exported_pngs} PNG charts to `{EVIDENCE_DIR}`!"
        )
