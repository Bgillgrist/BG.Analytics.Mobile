# BG.Analytics.Mobile

A one-page Streamlit app for college football power rankings.

```sh
python -m pip install -r requirements.txt
streamlit run app.py
```

Without credentials, the app shows fictional results and spreads. For live data,
set `NEON_DATABASE_URL` in the server environment or Streamlit secrets. The
database role needs read access to `public.game_data` and `public.betting_odds`.

The ratings compare FBS teams using completed game scores and the median of
the current provider spreads saved for each unfinished game. Spreads use the
home-team convention, so a home spread of −10 implies a 10-point home win.
Unfinished games without a spread and games flagged as canceled are excluded.

The slider sets the weight per completed game. Each spread gets the complementary
weight. At 0%, the app uses only spreads. At 50%, games in both groups carry the
same weight. At 100%, the app uses only final scores. The optional conference
filter limits the fit to conference matchups.

The rating fits the difference between the home and away teams using weighted
least squares. Nonzero margins are limited to 7–24 points, and zero stays zero.
The ratings center around zero within each connected set of teams.
