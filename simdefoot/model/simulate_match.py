"""
Simulate a single football match from two Elo Football (EF) ratings.

Uses fsim.elo_to_lambda to get expected goals, then samples a
Dixon-Coles-adjusted scoreline and calculates expected-performance-centred,
goal-margin-weighted EF rating changes.
Pass --opta to convert Opta scores to EF before simulating.
The optional asinh correction is configured through DELTA_SCALE in config.py.

Usage:
    python simulate_match.py -h 1500 -a 1450
    python simulate_match.py -h 97.5 -a 94.9 --opta
    python simulate_match.py --home 1500 --away 1450 --seed 42
"""

import argparse
import math

import numpy as np

from config import ALPHA, K_FACTOR, RHO, T
from conversions.ef_opta import opta_to_ef
from fsim import build_score_matrix, elo_to_lambda


def simulate_score(home_elo, away_elo, seed=None, return_score_matrix=False):
    """
    Simulate one match score.

    Returns
    -------
    home_goals : int
    away_goals : int
    lambda_home : float
    lambda_away : float
    score_matrix : dict, optional
        Also returned when return_score_matrix=True, for reusing the
        exact probabilities when calculating Elo changes.
    """
    lambda_home, lambda_away = elo_to_lambda(home_elo, away_elo)

    # Sample the same Dixon-Coles-adjusted probabilities used by fsim.
    score_matrix = build_score_matrix(lambda_home, lambda_away, RHO=RHO)
    scorelines = list(score_matrix)
    probabilities = list(score_matrix.values())

    rng = np.random.default_rng(seed)
    index = rng.choice(len(scorelines), p=probabilities)
    home_goals, away_goals = scorelines[index]

    if return_score_matrix:
        return home_goals, away_goals, lambda_home, lambda_away, score_matrix
    return home_goals, away_goals, lambda_home, lambda_away


def goal_margin_multiplier(home_goals, away_goals):
    """Reward larger margins, while discounting high-scoring matches."""
    margin = abs(home_goals - away_goals)
    total_goals = home_goals + away_goals
    return 1 + ALPHA * math.log1p(margin) / math.sqrt(1 + total_goals / T)


def scoreline_performance(home_goals, away_goals):
    """Centred match performance: win +M/2, draw 0, loss -M/2."""
    if home_goals == away_goals:
        return 0.0
    sign = 1.0 if home_goals > away_goals else -1.0
    return sign * goal_margin_multiplier(home_goals, away_goals) / 2


def calculate_elo_changes(
    home_elo, away_elo, home_goals, away_goals, score_matrix=None
):
    """Zero-sum, probability-centred Elo updates.

    E[change] = 0 when scorelines are drawn from the same normalised
    probability matrix. The matrix includes home advantage, asinh and RHO.
    Supplying the sampled match's matrix avoids recomputing probabilities.
    """
    if score_matrix is None:
        lambda_home, lambda_away = elo_to_lambda(home_elo, away_elo)
        score_matrix = build_score_matrix(lambda_home, lambda_away, RHO=RHO)

    expected_performance = math.fsum(
        probability * scoreline_performance(h, a)
        for (h, a), probability in score_matrix.items()
    )
    actual_performance = scoreline_performance(home_goals, away_goals)

    home_change = K_FACTOR * (actual_performance - expected_performance)
    return home_change, -home_change


def main():
    parser = argparse.ArgumentParser(
        description="Simulate a single football match from Elo ratings.",
        add_help=False,
    )
    parser.add_argument("--help", action="help", help="Show this help message and exit.")
    parser.add_argument("-h", "--home", type=float, required=True, help="Home team rating (EF by default)")
    parser.add_argument("-a", "--away", type=float, required=True, help="Away team rating (EF by default)")
    parser.add_argument(
        "--opta",
        action="store_true",
        help="Interpret both ratings as Opta scores and convert them to EF",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducible simulation",
    )
    args = parser.parse_args()

    # The match engine and Elo updates always operate on EF ratings.
    home_ef = opta_to_ef(args.home) if args.opta else args.home
    away_ef = opta_to_ef(args.away) if args.opta else args.away

    home_goals, away_goals, lambda_home, lambda_away, score_matrix = simulate_score(
        home_ef,
        away_ef,
        seed=args.seed,
        return_score_matrix=True,
    )

    home_change, away_change = calculate_elo_changes(
        home_ef,
        away_ef,
        home_goals,
        away_goals,
        score_matrix=score_matrix,
    )

    if args.opta:
        print(f"Home Opta : {args.home:g}")
        print(f"Away Opta : {args.away:g}")
        print(f"Home EF   : {home_ef:.2f}")
        print(f"Away EF   : {away_ef:.2f}")
    else:
        print(f"Home EF : {home_ef:g}")
        print(f"Away EF : {away_ef:g}")

    print(f"Home λ   : {lambda_home:.2f}")
    print(f"Away λ   : {lambda_away:.2f}")
    print(f"Result   : {home_goals} - {away_goals}")
    print(f"Home EF Δ : {home_change:+.2f} → {home_ef + home_change:.2f}")
    print(f"Away EF Δ : {away_change:+.2f} → {away_ef + away_change:.2f}")


if __name__ == "__main__":
    main()