"""CourtPulse Analytics — Streamlit + Plotly Main Application Entry Point."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is importable when launched via `streamlit run frontend/app.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from frontend.api_client import ApiClientError, CourtPulseApiClient
from frontend.views.benchmark_view import render_benchmark_lab
from frontend.views.dashboard_view import render_dashboard
from frontend.views.leaderboard_view import render_leaderboard
from frontend.views.rolling_stats_view import render_rolling_stats
from frontend.views.scheduler_view import render_scheduler_and_graph

st.set_page_config(
    page_title="CourtPulse Analytics — Basketball DSA Platform",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _render_auth_gate(client: CourtPulseApiClient) -> None:
    st.markdown(
        """
        <div style="text-align:center; padding: 1.5rem 0 0.5rem 0;">
            <h1 style="margin-bottom:0.25rem;">🏀 CourtPulse Analytics</h1>
            <p style="color:#94A3B8; font-size:1.05rem;">
                Algorithmic Basketball Performance Analytics & Tournament Scheduling Platform (COMP50065)
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center, _ = st.columns([1, 1.4, 1])
    with center:
        try:
            health = client.health()
            st.success(f"API Gateway Connected — {health.get('service')}")
        except ApiClientError as exc:
            st.error(exc.message)

        tab_login, tab_register = st.tabs(["Sign In", "Register"])

        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Username", value="coach")
                password = st.text_input("Password", value="coach123", type="password")
                submitted = st.form_submit_button("Sign In via API Gateway", type="primary", use_container_width=True)
                if submitted:
                    try:
                        auth = client.login(username, password)
                        st.session_state["auth_token"] = auth["access_token"]
                        st.session_state["auth_user"] = auth["user"]
                        st.rerun()
                    except ApiClientError as exc:
                        st.error(f"Login failed: {exc.message}")

            st.caption("Quick Demo Login (verified in O(1) via CustomHashMap):")
            d1, d2, d3 = st.columns(3)
            for col, (u, p, label) in zip(
                [d1, d2, d3],
                [
                    ("coach", "coach123", "Coach Demo"),
                    ("analyst", "analyst123", "Analyst Demo"),
                    ("admin", "admin123", "Admin Demo"),
                ],
            ):
                if col.button(label, use_container_width=True):
                    try:
                        auth = client.login(u, p)
                        st.session_state["auth_token"] = auth["access_token"]
                        st.session_state["auth_user"] = auth["user"]
                        st.rerun()
                    except ApiClientError as exc:
                        st.error(exc.message)

        with tab_register:
            with st.form("register_form"):
                r_user = st.text_input("New Username")
                r_email = st.text_input("Email")
                r_pass = st.text_input("Password (min 6 chars)", type="password")
                r_role = st.selectbox("Role", ["ANALYST", "COACH", "ADMIN"])
                if st.form_submit_button("Create Account", type="primary", use_container_width=True):
                    try:
                        auth = client.register(r_user, r_email, r_pass, r_role)
                        st.session_state["auth_token"] = auth["access_token"]
                        st.session_state["auth_user"] = auth["user"]
                        st.rerun()
                    except ApiClientError as exc:
                        st.error(f"Registration failed: {exc.message}")


def main() -> None:
    token = st.session_state.get("auth_token")
    client = CourtPulseApiClient(token=token)

    if not token:
        _render_auth_gate(client)
        return

    user = st.session_state.get("auth_user", {})
    with st.sidebar:
        st.markdown("## 🏀 CourtPulse")
        st.caption(f"Signed in as **{user.get('username', 'user')}** (`{user.get('role', 'ANALYST')}`)")
        st.divider()
        page = st.radio(
            "Navigation",
            [
                "Overview & Cache Monitor",
                "Rolling Stats (Segment Tree)",
                "Leaderboard (Min-Max Heap)",
                "Scheduler & Matchup Graph",
                "Algorithm Benchmark Lab",
            ],
        )
        st.divider()
        if st.button("Sign Out", use_container_width=True):
            try:
                client.logout()
            except ApiClientError:
                pass
            st.session_state.pop("auth_token", None)
            st.session_state.pop("auth_user", None)
            st.rerun()

    if page == "Overview & Cache Monitor":
        render_dashboard(client)
    elif page == "Rolling Stats (Segment Tree)":
        render_rolling_stats(client)
    elif page == "Leaderboard (Min-Max Heap)":
        render_leaderboard(client)
    elif page == "Scheduler & Matchup Graph":
        render_scheduler_and_graph(client)
    elif page == "Algorithm Benchmark Lab":
        render_benchmark_lab(client)


if __name__ == "__main__":
    main()
