import os

import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text
from streamlit.errors import StreamlitSecretNotFoundError

from srs import rank_teams

st.set_page_config(page_title="Power Rankings", layout="centered")
st.title("Power Rankings")

try:
    url = os.getenv("NEON_DATABASE_URL") or st.secrets.get("NEON_DATABASE_URL")
except StreamlitSecretNotFoundError:
    url = None


@st.cache_resource
def engine(database_url):
    return create_engine(database_url, pool_pre_ping=True)


@st.cache_data(ttl=300)
def load(sql, **params):
    with engine(url).connect() as connection:
        return pd.read_sql(text(sql), connection, params=params)


FBS_GAMES = "LOWER(TRIM(homeclassification)) = 'fbs' AND LOWER(TRIM(awayclassification)) = 'fbs'"

try:
    if url:
        seasons = load(f"""
            SELECT DISTINCT season FROM public.game_data
            WHERE {FBS_GAMES} AND season IS NOT NULL ORDER BY season DESC
        """).season.tolist()
        if not seasons:
            st.info("No seasons available.")
            st.stop()
        season = st.selectbox("Season", seasons)
        columns = load("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'game_data'
        """).column_name.tolist()
        conference_flag = "COALESCE(conferencegame, TRUE)" if "conferencegame" in columns else "TRUE"
        games = load(f"""
            SELECT DISTINCT g.id, g.hometeam, g.awayteam, g.homepoints, g.awaypoints,
                   g.completed IS TRUE AS completed, odds.spread,
                   TRIM(homeconference) AS homeconference, TRIM(awayconference) AS awayconference,
                   {conference_flag} AS conferencegame
            FROM public.game_data AS g
            LEFT JOIN LATERAL (
                SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY b."Spread") AS spread
                FROM public.betting_odds b
                WHERE b."Id" = g.id AND g.completed IS NOT TRUE
                  AND b."Spread" IS NOT NULL
            ) odds ON TRUE
            WHERE g.season = :season AND {FBS_GAMES}
              AND (g.completed IS TRUE OR LOWER(TRIM(COALESCE(g.notes, '')))
                   !~ '^(game )?cancel(l)?ed([ .:-]|$)')
              AND hometeam <> awayteam
        """, season=season)
    else:
        st.info("Preview with fictional scores and spreads")
        st.selectbox("Season", [2026])
        games = pd.DataFrame([
            ("Georgia", "Alabama", 31, 24, "SEC", "SEC"),
            ("Alabama", "Georgia", 27, 31, "SEC", "SEC"),
            ("Ohio State", "Michigan", 27, 17, "Big Ten", "Big Ten"),
            ("Michigan", "Ohio State", 20, 24, "Big Ten", "Big Ten"),
            ("Georgia", "Ohio State", 31, 30, "SEC", "Big Ten"),
        ], columns="hometeam awayteam homepoints awaypoints homeconference awayconference".split())
        games["completed"] = True
        games["spread"] = float("nan")
        games.loc[len(games)] = ["Alabama", "Ohio State", None, None, "SEC", "Big Ten", False, -10.5]
        games.loc[len(games)] = ["Georgia", "Alabama", None, None, "SEC", "SEC", False, 3.5]
except Exception:
    st.error("Could not load game results. Check the server’s Neon connection and read permissions.")
    st.stop()

games = games.loc[~games.id.duplicated(keep=False)] if "id" in games else games
conferences = sorted(set(games.loc[games.homeconference.eq(games.awayconference), "homeconference"].dropna()) - {""})
conference = st.selectbox("Conference", [None, *conferences], format_func=lambda value: value or "All conferences")
if conference:
    intraconference = games.homeconference.eq(conference) & games.awayconference.eq(conference)
    games = games[intraconference & games.get("conferencegame", True)]
results_weight = st.slider(
    "Completed game weight", 0, 100, 50, format="%d%%",
    help="Mix completed game results with upcoming game spreads. At 50%, each game counts equally.",
)
st.markdown(
    '<div style="display:flex;justify-content:space-between;gap:1rem">'
    '<small>Upcoming spreads only</small>'
    '<small style="text-align:right">Completed results only</small></div>',
    unsafe_allow_html=True,
)
rankings = rank_teams(games, results_weight / 100)
if rankings.empty:
    st.info("No scored games or available spreads match these settings.")
    st.stop()

st.dataframe(
    rankings, hide_index=True,
    column_config={"Power Rating": st.column_config.NumberColumn(format="%.2f")},
)
