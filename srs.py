import numpy as np
import pandas as pd


def rank_teams(games, results_weight):
    homepoints = pd.to_numeric(games.homepoints, errors="coerce")
    awaypoints = pd.to_numeric(games.awaypoints, errors="coerce")
    spreads = pd.to_numeric(games.spread, errors="coerce")
    margins = (homepoints - awaypoints).where(games.completed, -spreads)
    weights = np.where(games.completed, results_weight, 1 - results_weight)
    usable = np.isfinite(margins) & (weights > 0)
    games = games.loc[usable]
    if games.empty:
        return pd.DataFrame(columns=["Rank", "Team", "Power Rating"])

    teams = sorted(set(games.hometeam) | set(games.awayteam))
    index = {team: i for i, team in enumerate(teams)}
    matrix = np.zeros((len(games), len(teams)))
    rows = np.arange(len(games))
    matrix[rows, games.hometeam.map(index)] = 1
    matrix[rows, games.awayteam.map(index)] = -1

    margins = margins.loc[usable]
    margins = np.sign(margins) * margins.abs().clip(7, 24)
    scale = np.sqrt(weights[usable])
    ratings = np.linalg.lstsq(matrix * scale[:, None], margins * scale, rcond=None)[0]
    rankings = pd.DataFrame({"Team": teams, "Power Rating": ratings.round(2)})
    rankings = rankings.sort_values(["Power Rating", "Team"], ascending=[False, True]).reset_index(drop=True)
    rankings.insert(0, "Rank", rankings.index + 1)
    return rankings
