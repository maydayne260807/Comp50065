"""Overview & Live LRU Cache / Custom HashMap Telemetry View."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import ApiClientError, CourtPulseApiClient


def render_dashboard(client: CourtPulseApiClient) -> None:
    st.title("CourtPulse Analytics — System Overview & Live Cache Monitor")
    st.caption(
        "Real-time Basketball Analytics Architecture: PostgreSQL 16 + Custom LRU Cache "
        "(HashMap + Doubly Linked List) + O(1) API Gateway Auth"
    )

    try:
        overview = client.get_overview()
        metrics = client.get_system_metrics()
    except ApiClientError as exc:
        st.error(f"Failed to load overview: {exc.message}")
        return

    counts = overview["counts"]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Basketball Teams", counts.get("teams", 0))
    c2.metric("Arenas", counts.get("arenas", 0))
    c3.metric("Active Players", counts.get("players", 0))
    c4.metric("Games Recorded", counts.get("games", 0))
    c5.metric("Box-Score Rows", f"{counts.get('player_game_stats', 0):,}")

    st.divider()

    lru = metrics["lru_cache"]
    auth_m = metrics["auth_service"]
    auth_hm = auth_m["hashmap_metrics"]

    col_left, col_right = st.columns([1.15, 1.0])

    with col_left:
        st.subheader("Live LRU Cache Monitor (Hash Map + Doubly Linked List)")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Cache Usage", f"{lru['size']} / {lru['capacity']}")
        m2.metric("Hit Rate", f"{lru['hit_rate_pct']}%")
        m3.metric("Hits / Misses", f"{lru['hits']} / {lru['misses']}")
        m4.metric("Evictions", lru["evictions"])

        hits = int(lru["hits"])
        misses = int(lru["misses"])
        fig = go.Figure(
            data=[
                go.Pie(
                    labels=["Cache Hits (O(1))", "Cache Misses (DB + DSA)"],
                    values=[hits, misses] if (hits + misses) > 0 else [0, 1],
                    hole=0.58,
                    marker_colors=["#22C55E", "#F97316"],
                    textinfo="label+percent",
                )
            ]
        )
        fig.update_layout(
            template="plotly_dark",
            height=300,
            margin=dict(l=10, r=10, t=20, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=True,
        )
        st.plotly_chart(fig, use_container_width=True)

        if st.button("Flush LRU Cache", type="secondary"):
            client.clear_cache()
            st.toast("LRU Cache flushed!", icon="🧹")
            st.rerun()

    with col_right:
        st.subheader("Authentication Service (Custom Hash Map)")
        a1, a2, a3 = st.columns(3)
        a1.metric("Active Sessions", auth_m["active_sessions"])
        a2.metric("Verify Latency", f"{metrics.get('last_auth_verify_us', 0)} µs")
        a3.metric("Load Factor", f"{auth_hm['load_factor']:.2f}")

        a4, a5, a6 = st.columns(3)
        a4.metric("Bucket Capacity", auth_hm["capacity"])
        a5.metric("Collisions", auth_hm["collision_count"])
        a6.metric("Max Chain Len", auth_hm["max_chain_length"])

        st.markdown("#### LRU Cache Order (`MRU → LRU`)")
        keys = lru.get("mru_to_lru_keys", [])
        if keys:
            df_keys = pd.DataFrame(
                [
                    {
                        "Position": "MRU (Head)" if idx == 0 else ("LRU (Tail)" if idx == len(keys) - 1 else f"#{idx + 1}"),
                        "Cache Key": k,
                    }
                    for idx, k in enumerate(keys)
                ]
            )
            st.dataframe(df_keys, use_container_width=True, hide_index=True, height=225)
        else:
            st.info(
                "Cache is currently empty. Query Rolling Stats, Leaderboard, or Matchup Graph "
                "to watch keys enter the Doubly Linked List in real time!"
            )

    st.divider()
    st.subheader("Tournaments in PostgreSQL")
    tournaments = overview.get("tournaments", [])
    if tournaments:
        st.dataframe(pd.DataFrame(tournaments), use_container_width=True, hide_index=True)
