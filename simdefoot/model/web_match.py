"""Connect the browser form to the existing match simulator."""

import json
import math
from secrets import randbits

from conversions.ef_opta import opta_to_ef
from fsim import match_probabilities
from simulate_match import calculate_elo_changes, simulate_score


def parse_rating(value, side):
    try:
        rating = float(value.strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"Enter a number for the {side} rating.") from None
    if not math.isfinite(rating):
        raise ValueError(f"Enter a finite {side} rating.")
    return rating


def parse_seed(value):
    value = value.strip()
    if not value:
        return randbits(32)
    if not value.isdecimal():
        raise ValueError("Enter a whole number of zero or more for the seed.")
    try:
        return int(value)
    except ValueError:
        raise ValueError("The random seed is too long.") from None


def team_result(goals, xg, ef, change):
    return {
        "goals": goals,
        "xg": xg,
        "ef": ef,
        "change": change,
        "newEf": ef + change,
    }


def simulate_fixture(fixture):
    home = parse_rating(fixture["home"], "home")
    away = parse_rating(fixture["away"], "away")
    seed = parse_seed(fixture["seed"])
    if fixture["scale"] == "opta":
        home, away = opta_to_ef(home), opta_to_ef(away)
    if not all(map(math.isfinite, (home, away, home - away))):
        raise ValueError("These ratings are too far outside the model’s range.")

    try:
        hg, ag, hxg, axg, matrix = simulate_score(
            home, away, seed=seed, return_score_matrix=True,
        )
    except (OverflowError, ValueError):
        raise ValueError("These ratings are too far outside the model’s range.") from None

    home_change, away_change = calculate_elo_changes(home, away, hg, ag, matrix)
    home_win, draw, away_win = match_probabilities(matrix)
    return {
        "home": team_result(hg, hxg, home, home_change),
        "away": team_result(ag, axg, away, away_change),
        "probabilities": {"home": home_win, "draw": draw, "away": away_win},
        "seed": str(seed),
    }


def simulate_json(payload):
    try:
        result = simulate_fixture(json.loads(payload))
    except ValueError as error:
        result = {"error": str(error)}
    return json.dumps(result, allow_nan=False)
