"""Basketball Tournament Scheduler & Interactive Matchup Graph View."""

from __future__ import annotations

import math
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import ApiClientError, CourtPulseApiClient


def render_scheduler_and_graph(client: CourtPulseApiClient) -> None:
    st.title("Tournament Scheduler & Matchup Graph")
    st.caption(
        "Algorithm Integration: Backtracking CSP (MRV + Forward Checking) for No-Back-to-Back "
        "Basketball Scheduling + CustomHashMap Adjacency List Matchup Graph & BFS"
    )

    tab_sched, tab_graph = st.tabs(["Tournament Backtracking Scheduler", "Head-to-Head Matchup Graph"])

    with tab_sched:
        _render_scheduler_tab(client)
    with tab_graph:
        _render_matchup_graph_tab(client)


def _render_scheduler_tab(client: CourtPulseApiClient) -> None:
    st.subheader("Configure Basketball Tournament Constraints")
    c1, c2, c3, c4 = st.columns(4)
    team_count = c1.slider("Number of Teams", min_value=4, max_value=10, value=6, step=2)
    min_rest_days = c2.slider("Min Rest Days (1 = No Back-to-Back)", min_value=0, max_value=3, value=1)
    max_streak = c3.slider("Max Home/Away Streak", min_value=1, max_value=4, value=2)
    start_dt = c4.date_input("Start Date", value=date(2026, 4, 1))

    o1, o2, o3, o4 = st.columns(4)
    double_rr = o1.checkbox("Double Round-Robin", value=False)
    use_pruning = o2.checkbox("Enable MRV + Forward Checking", value=True)
    compare_naive = o3.checkbox("Compare vs. Naive Backtracking", value=True)
    save_to_db = o4.checkbox("Persist Schedule to PostgreSQL", value=False)

    t_name = None
    if save_to_db:
        t_name = st.text_input("New Tournament Name", value=f"CourtPulse Invitational ({team_count} Teams)")

    if st.button("Generate Conflict-Free Basketball Schedule", type="primary"):
        with st.spinner("Running Backtracking CSP solver..."):
            try:
                res = client.generate_schedule(
                    {
                        "team_count": int(team_count),
                        "start_date": start_dt.isoformat(),
                        "double_round_robin": double_rr,
                        "min_rest_days": int(min_rest_days),
                        "max_consecutive_home_away": int(max_streak),
                        "use_pruning": use_pruning,
                        "compare_with_naive": compare_naive,
                        "save_to_db": save_to_db,
                        "tournament_name": t_name,
                    }
                )
            except ApiClientError as exc:
                st.error(f"Scheduling failed: {exc.message}")
                return

        if res["success"]:
            st.success(f"{res['message']} | Constraint Violations: **{len(res['constraint_violations'])}**")
        else:
            st.error(res["message"])

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Fixtures Generated", len(res["fixtures"]))
        m2.metric("Nodes Explored", f"{res['nodes_explored']:,}")
        m3.metric("Branches Pruned", f"{res['branches_pruned']:,}")
        m4.metric("Solve Time", f"{res['elapsed_ms']} ms")

        if res.get("saved_tournament"):
            st.info(
                f"Saved to PostgreSQL as Tournament #{res['saved_tournament']['id']} "
                f"({res['saved_tournament']['fixtures_saved']} fixtures)."
            )

        naive = res.get("naive_comparison")
        if naive is not None:
            st.markdown("#### Pruning Efficiency: MRV + Forward Checking vs. Naive Backtracking")
            fig = go.Figure(
                data=[
                    go.Bar(
                        name="MRV + Forward Checking",
                        x=["Nodes Explored", "Elapsed Time (ms)"],
                        y=[res["nodes_explored"], res["elapsed_ms"]],
                        marker_color="#22C55E",
                    ),
                    go.Bar(
                        name="Naive Backtracking",
                        x=["Nodes Explored", "Elapsed Time (ms)"],
                        y=[naive["nodes_explored"], naive["elapsed_ms"]],
                        marker_color="#EF4444",
                    ),
                ]
            )
            fig.update_layout(
                barmode="group",
                template="plotly_dark",
                height=310,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(15,23,42,0.5)",
            )
            st.plotly_chart(fig, use_container_width=True)

        if res["fixtures"]:
            df_fx = pd.DataFrame(res["fixtures"])
            st.dataframe(
                df_fx[["round_number", "game_date", "home_team_abbr", "away_team_abbr", "arena_name"]],
                use_container_width=True,
                hide_index=True,
            )


def _render_matchup_graph_tab(client: CourtPulseApiClient) -> None:
    try:
        teams = client.get_teams()
        net = client.get_matchup_network()
    except ApiClientError as exc:
        st.error(f"Failed to load matchup graph: {exc.message}")
        return

    team_map = {f"{t['abbreviation']} — {t['name']}": t["id"] for t in teams}
    labels = list(team_map.keys())
    if len(labels) < 2:
        st.warning("Need at least 2 teams to inspect head-to-head matchups.")
        return

    c1, c2 = st.columns(2)
    label_a = c1.selectbox("Team A", labels, index=0)
    label_b = c2.selectbox("Team B", labels, index=1)

    if team_map[label_a] != team_map[label_b]:
        h2h = client.get_head_to_head(team_map[label_a], team_map[label_b])
        dm = h2h["direct_matchup"]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Games Played", dm["games_played"])
        k2.metric(f"{h2h['team_a']['abbreviation']} Wins", dm["team_a_wins"])
        k3.metric(f"{h2h['team_b']['abbreviation']} Wins", dm["team_b_wins"])
        k4.metric("Point Differential", f"{dm['point_diff']:+d}")

        path = h2h.get("transitive_win_path", [])
        if path:
            chain = "  ➜  ".join(f"**{node['abbreviation']}**" for node in path)
            st.success(f"BFS Shortest Transitive Win Path (O(V + E)): {chain}")
        else:
            st.warning("No transitive win path found from Team A to Team B.")
    else:
        st.info("Select two different teams to compare head-to-head.")

    # Interactive Plotly Circular Network Graph
    nodes = net.get("nodes", [])
    edges = net.get("edges", [])
    if nodes:
        n = len(nodes)
        pos = {}
        for idx, node in enumerate(nodes):
            angle = (2 * math.pi * idx) / n
            pos[node["id"]] = (math.cos(angle), math.sin(angle))

        edge_x: list[float | None] = []
        edge_y: list[float | None] = []
        for e in edges:
            if e["source"] in pos and e["target"] in pos:
                x0, y0 = pos[e["source"]]
                x1, y1 = pos[e["target"]]
                edge_x.extend([x0, x1, None])
                edge_y.extend([y0, y1, None])

        edge_trace = go.Scatter(
            x=edge_x,
            y=edge_y,
            mode="lines",
            line=dict(width=1.0, color="rgba(148, 163, 184, 0.35)"),
            hoverinfo="none",
            name="Played Matchups",
        )

        node_trace = go.Scatter(
            x=[pos[nd["id"]][0] for nd in nodes],
            y=[pos[nd["id"]][1] for nd in nodes],
            mode="markers+text",
            text=[nd["abbreviation"] for nd in nodes],
            textposition="top center",
            hovertext=[
                f"<b>{nd['name']}</b> ({nd['conference']})<br>"
                f"Record: {nd['wins']}-{nd['losses']} ({nd['win_pct']}%)"
                for nd in nodes
            ],
            hoverinfo="text",
            marker=dict(
                size=[18 + (float(nd["win_pct"]) * 0.25) for nd in nodes],
                color=[float(nd["win_pct"]) for nd in nodes],
                colorscale="YlOrRd",
                showscale=True,
                colorbar=dict(title="Win %"),
                line=dict(width=2, color="#F8FAFC"),
            ),
            name="Teams",
        )

        fig_net = go.Figure(data=[edge_trace, node_trace])
        fig_net.update_layout(
            title="League Head-to-Head Matchup Network (Interactive Plotly Graph)",
            template="plotly_dark",
            height=480,
            showlegend=False,
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(15,23,42,0.4)",
            margin=dict(l=20, r=20, t=50, b=20),
        )
        st.plotly_chart(fig_net, use_container_width=True)

    sos = net.get("strength_of_schedule", [])
    if sos:
        st.subheader("Strength of Schedule (SOS) Standings")
        st.dataframe(pd.DataFrame(sos), use_container_width=True, hide_index=True)
