"""Leaderboard & Top-K / Bottom-K Studio View (Min-Max Heap)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import ApiClientError, CourtPulseApiClient

LEADERBOARD_LABELS = {
    "efficiency": "Player Efficiency (EFF)",
    "points": "Points Per Game (PPG)",
    "assists": "Assists Per Game (APG)",
    "rebounds": "Rebounds Per Game (RPG)",
    "steals": "Steals Per Game (SPG)",
    "blocks": "Blocks Per Game (BPG)",
    "fg_pct": "Field Goal % (FG%)",
    "three_pt_pct": "3-Point % (3P%)",
    "turnovers": "Turnovers Per Game (TOV)",
}


def render_leaderboard(client: CourtPulseApiClient) -> None:
    st.title("Dynamic Leaderboard Studio (Top-K & Bottom-K)")
    st.caption(
        "Algorithm Integration: Custom Min-Max Heap (Double-Ended Priority Queue) — "
        "O(1) Peek Min/Max, O(N) Floyd Build, O(K log N) Dual Extraction"
    )

    c1, c2, c3 = st.columns([1.4, 1, 1])
    metric = c1.selectbox(
        "Ranking Metric",
        list(LEADERBOARD_LABELS.keys()),
        format_func=lambda m: LEADERBOARD_LABELS[m],
    )
    position = c2.selectbox("Position Filter", ["ALL", "PG", "SG", "SF", "PF", "C"])
    k = c3.slider("K Players (Top-K & Bottom-K)", min_value=3, max_value=20, value=10)

    try:
        res = client.get_leaderboard(metric=metric, k=k, position=position)
    except ApiClientError as exc:
        st.error(f"Failed to load leaderboard: {exc.message}")
        return

    cache_status = res.get("cache_status", "MISS")
    badge_color = "#22C55E" if cache_status == "HIT" else "#F97316"
    timing = res["timing_us"]
    st.markdown(
        f"<span style='background:{badge_color};color:#0F172A;padding:4px 10px;border-radius:6px;"
        f"font-weight:700;'>CACHE {cache_status}</span> &nbsp; "
        f"Pool: <b>{res['total_players']} players</b> &nbsp;|&nbsp; "
        f"Min-Max Heap: <b>{timing['minmax_heap_us']} µs</b> &nbsp;|&nbsp; "
        f"Full Sort Baseline: <b>{timing['full_sort_us']} µs</b>",
        unsafe_allow_html=True,
    )

    if res["total_players"] == 0:
        st.info("No players matched this filter.")
        return

    p1, p2 = st.columns(2)
    p_max = res["peek_max"]
    p_min = res["peek_min"]
    p1.success(
        f"**O(1) `peek_max()` Leader:** {p_max['full_name']} ({p_max['team_abbr']} • {p_max['position']}) "
        f"— **{p_max['metric_value']}** {LEADERBOARD_LABELS[metric]}"
    )
    p2.warning(
        f"**O(1) `peek_min()` Lowest:** {p_min['full_name']} ({p_min['team_abbr']} • {p_min['position']}) "
        f"— **{p_min['metric_value']}** {LEADERBOARD_LABELS[metric]}"
    )

    col_top, col_bot = st.columns(2)
    df_top = pd.DataFrame(res["top_k"])
    df_bot = pd.DataFrame(res["bottom_k"])

    with col_top:
        st.subheader(f"Top-{k} MVP Leaders")
        fig_top = px.bar(
            df_top.sort_values("metric_value", ascending=True),
            x="metric_value",
            y="full_name",
            orientation="h",
            color="metric_value",
            color_continuous_scale=["#FB923C", "#F97316", "#22C55E"],
            hover_data=["team_abbr", "position", "points", "rebounds", "assists", "efficiency"],
            labels={"metric_value": LEADERBOARD_LABELS[metric], "full_name": "Player"},
        )
        fig_top.update_layout(
            template="plotly_dark",
            height=380,
            coloraxis_showscale=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(15,23,42,0.5)",
            margin=dict(l=10, r=10, t=20, b=10),
        )
        st.plotly_chart(fig_top, use_container_width=True)
        st.dataframe(
            df_top[["rank", "full_name", "team_abbr", "position", "metric_value", "points", "rebounds", "assists"]],
            use_container_width=True,
            hide_index=True,
        )

    with col_bot:
        st.subheader(f"Bottom-{k} Slump Watch")
        fig_bot = px.bar(
            df_bot.sort_values("metric_value", ascending=False),
            x="metric_value",
            y="full_name",
            orientation="h",
            color="metric_value",
            color_continuous_scale=["#EF4444", "#F59E0B", "#94A3B8"],
            hover_data=["team_abbr", "position", "points", "rebounds", "assists", "efficiency"],
            labels={"metric_value": LEADERBOARD_LABELS[metric], "full_name": "Player"},
        )
        fig_bot.update_layout(
            template="plotly_dark",
            height=380,
            coloraxis_showscale=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(15,23,42,0.5)",
            margin=dict(l=10, r=10, t=20, b=10),
        )
        st.plotly_chart(fig_bot, use_container_width=True)
        st.dataframe(
            df_bot[["rank", "full_name", "team_abbr", "position", "metric_value", "points", "rebounds", "assists"]],
            use_container_width=True,
            hide_index=True,
        )
