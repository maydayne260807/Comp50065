"""Rolling Stats & Range Explorer View (Segment Tree + Binary Search)."""

from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import ApiClientError, CourtPulseApiClient

METRIC_LABELS = {
    "points": "Points (PTS)",
    "efficiency": "Player Efficiency (EFF)",
    "assists": "Assists (AST)",
    "rebounds": "Rebounds (REB)",
    "steals": "Steals (STL)",
    "blocks": "Blocks (BLK)",
    "fg_pct": "Field Goal % (FG%)",
    "three_pt_pct": "3-Point % (3P%)",
    "turnovers": "Turnovers (TOV)",
    "minutes_played": "Minutes Played (MIN)",
}


def render_rolling_stats(client: CourtPulseApiClient) -> None:
    st.title("Rolling Stats & Range Explorer")
    st.caption(
        "Algorithm Integration: DateRangeBinarySearch O(log N) + Iterative StatsSegmentTree O(log N) "
        "with Live LRU Cache & Point Update Synchronization"
    )

    try:
        teams = client.get_teams()
        players = client.get_players()
    except ApiClientError as exc:
        st.error(f"Failed to load roster: {exc.message}")
        return

    if not players:
        st.warning("No players found in database.")
        return

    c_team, c_player, c_metric = st.columns([1, 1.4, 1])
    team_options = {"All Teams": None, **{f"{t['abbreviation']} — {t['name']}": t["id"] for t in teams}}
    selected_team_label = c_team.selectbox("Filter by Team", list(team_options.keys()))
    selected_team_id = team_options[selected_team_label]

    filtered_players = [
        p for p in players if selected_team_id is None or p["team_id"] == selected_team_id
    ]
    player_options = {
        f"{p['full_name']} ({p['team_abbr']} • {p['position']} #{p['jersey_number']})": p["id"]
        for p in filtered_players
    }
    selected_player_label = c_player.selectbox("Select Player", list(player_options.keys()))
    player_id = player_options[selected_player_label]

    metric = c_metric.selectbox(
        "Basketball Metric",
        list(METRIC_LABELS.keys()),
        format_func=lambda m: METRIC_LABELS[m],
    )

    mode = st.radio(
        "Query Mode",
        ["Rolling Window (Last N Games)", "Date Range (Binary Search)", "Full Season"],
        horizontal=True,
    )

    from_date_str: str | None = None
    to_date_str: str | None = None
    last_n: int | None = None
    milestone: float | None = None

    q1, q2, q3 = st.columns([1.2, 1.2, 1])
    if mode == "Rolling Window (Last N Games)":
        last_n = q1.slider("Window Size (W recent games)", min_value=3, max_value=25, value=10)
    elif mode == "Date Range (Binary Search)":
        d_from = q1.date_input("From Date", value=date(2025, 11, 1))
        d_to = q2.date_input("To Date", value=date(2026, 1, 15))
        from_date_str = d_from.isoformat()
        to_date_str = d_to.isoformat()

    milestone_val = q3.number_input(
        "Milestone Search (optional cumulative target)", min_value=0.0, value=0.0, step=50.0
    )
    if milestone_val > 0:
        milestone = float(milestone_val)

    try:
        res = client.get_rolling_stats(
            player_id=player_id,
            metric=metric,
            from_date=from_date_str,
            to_date=to_date_str,
            last_n=last_n,
            milestone_target=milestone,
        )
    except ApiClientError as exc:
        st.error(f"Query failed: {exc.message}")
        return

    cache_status = res.get("cache_status", "MISS")
    badge_color = "#22C55E" if cache_status == "HIT" else "#F97316"
    timing = res["timing_us"]
    st.markdown(
        f"<span style='background:{badge_color};color:#0F172A;padding:4px 10px;border-radius:6px;"
        f"font-weight:700;'>CACHE {cache_status}</span> &nbsp; "
        f"Engine Latency: <b>{res.get('engine_latency_ms', 0)} ms</b> &nbsp;|&nbsp; "
        f"Binary Search: <b>{timing['binary_search_us']} µs</b> &nbsp;|&nbsp; "
        f"Segment Tree: <b>{timing['segment_tree_us']} µs</b> &nbsp;|&nbsp; "
        f"Linear Scan Baseline: <b>{timing['linear_scan_us']} µs</b>",
        unsafe_allow_html=True,
    )

    agg = res["aggregate"]
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Games Matched", agg["count"])
    k2.metric("Range Total", f"{agg['total']:.2f}")
    k3.metric("Range Average", f"{agg['average']:.2f}")
    k4.metric("Peak (Max)", f"{agg['max']:.2f}")
    k5.metric("Low (Min)", f"{agg['min']:.2f}")

    if res.get("milestone_game"):
        mg = res["milestone_game"]
        st.success(
            f"Binary Search Milestone Reached: Game #{mg['game_number']} ({mg['game_date']}, "
            f"{mg['matchup']}) — Cumulative {METRIC_LABELS[metric]} = **{mg['cumulative_value']}**"
        )

    series = res.get("series", [])
    if series:
        df = pd.DataFrame(series)
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=df["game_date"],
                y=df["value"],
                mode="lines+markers",
                name=METRIC_LABELS[metric],
                line=dict(color="#F97316", width=3),
                marker=dict(size=8),
                hovertemplate="<b>%{x}</b><br>%{text}<br>Value: %{y}<extra></extra>",
                text=df["matchup"],
            )
        )
        fig.add_trace(
            go.Scatter(
                x=df["game_date"],
                y=df["running_avg"],
                mode="lines",
                name="Cumulative Window Average",
                line=dict(color="#38BDF8", width=2.5, dash="dash"),
                fill="tozeroy",
                fillcolor="rgba(56, 189, 248, 0.08)",
            )
        )
        # Highlight Max and Min points
        max_row = df.loc[df["value"].idxmax()]
        min_row = df.loc[df["value"].idxmin()]
        fig.add_trace(
            go.Scatter(
                x=[max_row["game_date"]],
                y=[max_row["value"]],
                mode="markers+text",
                name="Peak",
                text=[f"Peak: {max_row['value']}"],
                textposition="top center",
                marker=dict(color="#22C55E", size=13, symbol="star"),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[min_row["game_date"]],
                y=[min_row["value"]],
                mode="markers+text",
                name="Low",
                text=[f"Low: {min_row['value']}"],
                textposition="bottom center",
                marker=dict(color="#EF4444", size=11, symbol="diamond"),
            )
        )
        fig.update_layout(
            template="plotly_dark",
            title=f"{res['player']['full_name']} — {METRIC_LABELS[metric]} Over Selected Window",
            xaxis_title="Game Date",
            yaxis_title=METRIC_LABELS[metric],
            height=420,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(15,23,42,0.5)",
        )
        st.plotly_chart(fig, use_container_width=True)

        with st.expander("View Game-by-Game Box-Score Table"):
            st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No games matched the selected date range.")

    st.divider()
    with st.expander("Record New Game Box-Score (Test PostgreSQL Write + Segment Tree Sync + LRU Invalidation)"):
        player_team_id = res["player"]["team_id"]
        opponents = [t for t in teams if t["id"] != player_team_id]
        opp_map = {f"{t['abbreviation']} — {t['name']}": t["id"] for t in opponents}

        with st.form("record_stat_form"):
            f1, f2, f3 = st.columns(3)
            opp_label = f1.selectbox("Opponent Team", list(opp_map.keys()))
            new_date = f2.date_input("Game Date", value=date(2026, 2, 1))
            mins = f3.number_input("Minutes", min_value=1, max_value=55, value=34)

            s1, s2, s3, s4, s5, s6 = st.columns(6)
            pts = s1.number_input("PTS", 0, 100, 32)
            reb = s2.number_input("REB", 0, 35, 8)
            ast = s3.number_input("AST", 0, 30, 9)
            stl = s4.number_input("STL", 0, 12, 2)
            blk = s5.number_input("BLK", 0, 12, 1)
            tov = s6.number_input("TOV", 0, 15, 2)

            submitted = st.form_submit_button("Save Box-Score to PostgreSQL", type="primary")
            if submitted:
                fgm = max(1, pts // 3)
                fga = fgm + 6
                tpm = min(fgm, 3)
                tpa = min(fga, 7)
                ftm = max(0, pts - (fgm - tpm) * 2 - tpm * 3)
                fta = ftm + 1
                try:
                    out = client.record_game_stat(
                        {
                            "player_id": player_id,
                            "opponent_team_id": opp_map[opp_label],
                            "game_date": new_date.isoformat(),
                            "minutes_played": int(mins),
                            "points": int(pts),
                            "rebounds": int(reb),
                            "assists": int(ast),
                            "steals": int(stl),
                            "blocks": int(blk),
                            "turnovers": int(tov),
                            "fg_made": int(fgm),
                            "fg_attempted": int(fga),
                            "three_pm": int(tpm),
                            "three_pa": int(tpa),
                            "ft_made": int(ftm),
                            "ft_attempted": int(fta),
                        }
                    )
                    inv = out["cache_invalidated"]
                    st.success(
                        f"Saved to PostgreSQL! Efficiency = {out['created_stat']['efficiency']}. "
                        f"LRU Cache invalidated: {inv['rolling_keys_removed']} rolling, "
                        f"{inv['leaderboard_keys_removed']} leaderboard, "
                        f"{inv['matchup_keys_removed']} matchup keys."
                    )
                    st.rerun()
                except ApiClientError as exc:
                    st.error(f"Failed to record box-score: {exc.message}")
