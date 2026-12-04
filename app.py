"""CourtPulse Analytics — Streamlit + Plotly UI Layer (talks to API Gateway via HTTP / REST JSON).

Run the whole system with:
    python run.py
"""

from __future__ import annotations

from datetime import date
from typing import Any

import httpx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="CourtPulse Analytics", page_icon="🏀", layout="wide")


def api_call(
    method: str,
    path: str,
    params: dict[str, Any] | None = None,
    body: dict[str, Any] | None = None,
) -> Any:
    """Send an HTTP / REST JSON request to the FastAPI API Gateway."""
    headers: dict[str, str] = {}
    token = st.session_state.get("token")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    clean_params = {k: v for k, v in (params or {}).items() if v is not None}
    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.request(
                method, f"{API_URL}{path}", headers=headers, params=clean_params, json=body
            )
    except httpx.RequestError as exc:
        st.error(f"Cannot connect to API Gateway at `{API_URL}`. Run `python run.py` first. ({exc})")
        st.stop()

    if resp.status_code == 401 and path not in ("/auth/login", "/auth/register"):
        st.session_state.pop("token", None)
        st.session_state.pop("user", None)
        st.warning("Session expired. Please sign in again.")
        st.rerun()
    if resp.status_code >= 400:
        detail = resp.json().get("detail", resp.text)
        raise RuntimeError(str(detail))
    return resp.json()


def render_login_screen() -> None:
    st.markdown("<h1 style='text-align:center;'>🏀 CourtPulse Analytics</h1>", unsafe_allow_html=True)
    st.caption(
        "Basketball Sports Analytics & Scheduling App (COMP50065) — "
        "Streamlit UI → HTTP/REST JSON → FastAPI API Gateway → Core DSA & PostgreSQL"
    )

    _, mid, _ = st.columns([1, 1.3, 1])
    with mid:
        tab_in, tab_reg = st.tabs(["Sign In", "Register"])

        with tab_in:
            with st.form("login_form"):
                username = st.text_input("Username", value="coach")
                password = st.text_input("Password", value="coach123", type="password")
                if st.form_submit_button("Sign In via API Gateway", type="primary", use_container_width=True):
                    try:
                        data = api_call("POST", "/auth/login", body={"username": username, "password": password})
                        st.session_state["token"] = data["access_token"]
                        st.session_state["user"] = data["user"]
                        st.rerun()
                    except RuntimeError as exc:
                        st.error(str(exc))

            st.caption("Demo accounts: `coach / coach123` or `admin / admin123`")
            b1, b2 = st.columns(2)
            if b1.button("Quick Coach Login", use_container_width=True):
                data = api_call("POST", "/auth/login", body={"username": "coach", "password": "coach123"})
                st.session_state["token"] = data["access_token"]
                st.session_state["user"] = data["user"]
                st.rerun()
            if b2.button("Quick Admin Login", use_container_width=True):
                data = api_call("POST", "/auth/login", body={"username": "admin", "password": "admin123"})
                st.session_state["token"] = data["access_token"]
                st.session_state["user"] = data["user"]
                st.rerun()

        with tab_reg:
            with st.form("register_form"):
                new_user = st.text_input("New Username")
                new_pass = st.text_input("New Password", type="password")
                role = st.selectbox("Role", ["COACH", "ANALYST", "ADMIN"])
                if st.form_submit_button("Create Account", type="primary", use_container_width=True):
                    try:
                        data = api_call(
                            "POST", "/auth/register", body={"username": new_user, "password": new_pass, "role": role}
                        )
                        st.session_state["token"] = data["access_token"]
                        st.session_state["user"] = data["user"]
                        st.rerun()
                    except RuntimeError as exc:
                        st.error(str(exc))


def main() -> None:
    if not st.session_state.get("token"):
        render_login_screen()
        return

    user = st.session_state.get("user", {})
    teams = api_call("GET", "/teams")
    players = api_call("GET", "/players")
    metrics = api_call("GET", "/cache/metrics")

    with st.sidebar:
        st.markdown("### 🏀 CourtPulse")
        st.write(f"User: **{user.get('username')}** (`{user.get('role')}`)")
        st.caption(
            f"API Gateway Auth HashMap: {metrics['auth_active_sessions']} session(s) | "
            f"Load Factor: {metrics['auth_load_factor']}"
        )
        if st.button("Sign Out", use_container_width=True):
            try:
                api_call("POST", "/auth/logout")
            except RuntimeError:
                pass
            st.session_state.pop("token", None)
            st.session_state.pop("user", None)
            st.rerun()

    st.title("🏀 CourtPulse Analytics — Basketball DSA App")
    st.caption(
        "UI Layer (Streamlit) ↔ HTTP/REST JSON ↔ API Gateway (FastAPI) ↔ "
        "Core DSA (Hash Map, Segment Tree & Binary Search, Min-Max Heap, Backtracking, LRU Cache) ↔ PostgreSQL 17"
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1. Rolling Stats (Segment Tree)",
            "2. Leaderboard (Min-Max Heap)",
            "3. Schedule (Backtracking)",
            "4. LRU Cache & Speed Test",
        ]
    )

    # ------------------------------------------------------------------
    # TAB 1: ROLLING STATS (SEGMENT TREE + BINARY SEARCH + LRU CACHE)
    # ------------------------------------------------------------------
    with tab1:
        st.subheader("Player Rolling Stats & Date-Range Query")
        c1, c2, c3 = st.columns([2, 1, 1.5])
        player_map = {
            f"{p['full_name']} ({p['team_abbr']} - {p['position']})": p["id"] for p in players
        }
        player_label = c1.selectbox("Select Player", list(player_map.keys()))
        player_id = player_map[player_label]

        metric = c2.selectbox("Metric", ["points", "rebounds", "assists"])
        mode = c3.radio("Query Mode", ["Last N Games", "Date Range (Binary Search)"], horizontal=True)

        params: dict[str, Any] = {"player_id": player_id, "metric": metric}
        if mode == "Last N Games":
            params["window"] = st.slider("Window size (recent games)", 2, 15, 5)
        else:
            d1, d2 = st.columns(2)
            start_d = d1.date_input("From Date", value=date(2025, 10, 20))
            end_d = d2.date_input("To Date", value=date(2025, 12, 31))
            params["start_date"] = start_d.isoformat()
            params["end_date"] = end_d.isoformat()

        res = api_call("GET", "/analytics/rolling-stats", params=params)
        if res["cache_status"] == "HIT":
            st.success(f"CACHE HIT (O(1)) — Key: `{res['cache_key']}`")
        else:
            st.info(f"CACHE MISS — Computed via Segment Tree O(log N) & cached as `{res['cache_key']}`")

        summary = res.get("summary")
        if summary:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Games", summary["count"])
            m2.metric("Total", f"{summary['total']:.0f}")
            m3.metric("Average", f"{summary['average']:.2f}")
            m4.metric("Max / Min", f"{summary['max']:.0f} / {summary['min']:.0f}")

            df_slice = pd.DataFrame(res["series"])
            fig = px.line(
                df_slice,
                x="game_date",
                y=metric,
                markers=True,
                hover_data=["opponent", "points", "rebounds", "assists"],
                title=f"{player_label} — {metric.capitalize()} Over Selected Games",
                template="plotly_dark",
            )
            fig.update_traces(line_color="#F97316", line_width=3, marker_size=9)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No games found in the selected range.")

        with st.expander("Add New Game Stat to PostgreSQL (via POST /games)"):
            with st.form("add_game_form"):
                f1, f2, f3, f4, f5 = st.columns(5)
                new_date = f1.date_input("Date", value=date(2025, 12, 15))
                opp = f2.selectbox("Opponent", [t["abbreviation"] for t in teams])
                pts = f3.number_input("Points", 0, 100, 25)
                reb = f4.number_input("Rebounds", 0, 35, 7)
                ast = f5.number_input("Assists", 0, 30, 6)
                if st.form_submit_button("Save to PostgreSQL", type="primary"):
                    api_call(
                        "POST",
                        "/games",
                        body={
                            "player_id": player_id,
                            "game_date": new_date.isoformat(),
                            "opponent": opp,
                            "points": int(pts),
                            "rebounds": int(reb),
                            "assists": int(ast),
                        },
                    )
                    st.success("Saved to PostgreSQL and cleared stale LRU Cache!")
                    st.rerun()

    # ------------------------------------------------------------------
    # TAB 2: LEADERBOARD (MIN-MAX HEAP)
    # ------------------------------------------------------------------
    with tab2:
        st.subheader("Top-K & Bottom-K Leaderboard (Min-Max Heap)")
        l1, l2, l3 = st.columns(3)
        lb_metric = l1.selectbox("Ranking Metric", ["points", "rebounds", "assists"], key="lb_metric")
        pos_filter = l2.selectbox("Position", ["ALL", "PG", "SG", "SF", "PF", "C"])
        k = l3.slider("K Players", 3, 10, 5)

        lb = api_call(
            "GET", "/analytics/leaderboard", params={"metric": lb_metric, "position": pos_filter, "k": k}
        )
        if lb["cache_status"] == "HIT":
            st.success(f"CACHE HIT (O(1)) — Key: `{lb['cache_key']}`")
        else:
            st.info(f"CACHE MISS — Extracted Top-{k} & Bottom-{k} from Min-Max Heap")

        best_one = lb["peek_max"]
        worst_one = lb["peek_min"]
        if best_one and worst_one:
            s1, s2 = st.columns(2)
            s1.success(f"**O(1) peek_max():** {best_one['full_name']} ({best_one['team_abbr']}) — **{best_one[lb_metric]}** {lb_metric}/game")
            s2.warning(f"**O(1) peek_min():** {worst_one['full_name']} ({worst_one['team_abbr']}) — **{worst_one[lb_metric]}** {lb_metric}/game")

            col_t, col_b = st.columns(2)
            with col_t:
                st.markdown(f"#### Top-{k} Leaders")
                df_top = pd.DataFrame(lb["top_k"])
                fig_top = px.bar(
                    df_top.sort_values(lb_metric, ascending=True),
                    x=lb_metric,
                    y="full_name",
                    orientation="h",
                    color_discrete_sequence=["#22C55E"],
                    template="plotly_dark",
                )
                st.plotly_chart(fig_top, use_container_width=True)
                st.dataframe(df_top[["full_name", "team_abbr", "position", "points", "rebounds", "assists"]], hide_index=True, use_container_width=True)

            with col_b:
                st.markdown(f"#### Bottom-{k} Players")
                df_bot = pd.DataFrame(lb["bottom_k"])
                fig_bot = px.bar(
                    df_bot.sort_values(lb_metric, ascending=False),
                    x=lb_metric,
                    y="full_name",
                    orientation="h",
                    color_discrete_sequence=["#EF4444"],
                    template="plotly_dark",
                )
                st.plotly_chart(fig_bot, use_container_width=True)
                st.dataframe(df_bot[["full_name", "team_abbr", "position", "points", "rebounds", "assists"]], hide_index=True, use_container_width=True)

    # ------------------------------------------------------------------
    # TAB 3: TOURNAMENT SCHEDULER (BACKTRACKING)
    # ------------------------------------------------------------------
    with tab3:
        st.subheader("Round-Robin Basketball Tournament Scheduler (Backtracking)")
        sc1, sc2, sc3 = st.columns(3)
        num_teams = sc1.selectbox("Number of Teams", [4, 6], index=1)
        start_dt = sc2.date_input("Tournament Start Date", value=date(2026, 3, 1))
        rest_days = sc3.slider("Rest Days Between Rounds", 1, 4, 2)

        if st.button("Generate Conflict-Free Schedule", type="primary"):
            res = api_call(
                "POST",
                "/analytics/schedule",
                body={"num_teams": num_teams, "start_date": start_dt.isoformat(), "rest_days": rest_days},
            )
            if res["success"] and res["valid"]:
                st.success(
                    f"Schedule generated! {len(res['fixtures'])} games across {num_teams - 1} rounds | "
                    f"Backtracking nodes explored: **{res['nodes_explored']}** | Conflicts: **0**"
                )
                st.dataframe(pd.DataFrame(res["fixtures"]), hide_index=True, use_container_width=True)
            else:
                st.error("Failed to generate a valid schedule.")

    # ------------------------------------------------------------------
    # TAB 4: LRU CACHE MONITOR & QUICK SPEED TEST
    # ------------------------------------------------------------------
    with tab4:
        st.subheader("LRU Cache Monitor (Hash Map + Doubly Linked List)")
        m = api_call("GET", "/cache/metrics")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Cache Size", f"{m['size']} / {m['capacity']}")
        c2.metric("Hit Rate", f"{m['hit_rate']}%")
        c3.metric("Hits / Misses", f"{m['hits']} / {m['misses']}")
        c4.metric("Evictions", m["evictions"])

        keys = m["keys_mru_to_lru"]
        if keys:
            df_keys = pd.DataFrame(
                [
                    {"Order": "MRU (Newest)" if i == 0 else ("LRU (Oldest)" if i == len(keys) - 1 else f"#{i + 1}"), "Cache Key": k}
                    for i, k in enumerate(keys)
                ]
            )
            st.dataframe(df_keys, hide_index=True, use_container_width=True)
        else:
            st.info("Cache is empty. Open Tab 1 or Tab 2 to populate the LRU Cache.")

        if st.button("Clear LRU Cache"):
            api_call("POST", "/cache/clear")
            st.rerun()

        st.divider()
        st.subheader("Quick Speed Test: Segment Tree O(log N) vs. Linear Scan O(N)")
        if st.button("Run Speed Comparison", type="primary"):
            rows = api_call("GET", "/analytics/speed-test")
            df_bench = pd.DataFrame(rows)
            fig_b = go.Figure()
            fig_b.add_trace(go.Scatter(x=df_bench["Dataset Size (N)"], y=df_bench["Segment Tree (ms)"], mode="lines+markers", name="Segment Tree O(log N)", line=dict(color="#F97316", width=3)))
            fig_b.add_trace(go.Scatter(x=df_bench["Dataset Size (N)"], y=df_bench["Linear Scan (ms)"], mode="lines+markers", name="Linear Scan O(N)", line=dict(color="#38BDF8", width=3, dash="dash")))
            fig_b.update_layout(template="plotly_dark", title="200 Range Queries: Segment Tree vs. Linear Scan", xaxis_title="N Games", yaxis_title="Time (ms)")
            st.plotly_chart(fig_b, use_container_width=True)
            st.dataframe(df_bench, hide_index=True, use_container_width=True)


if __name__ == "__main__":
    main()
