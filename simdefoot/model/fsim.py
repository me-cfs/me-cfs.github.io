import math

from scipy.stats import poisson
import config  # HOME_ADVANTAGE, ELO_SCALE, MAX_GOALS; optional RHO and DELTA_SCALE


def dixon_coles_tau(x, y, lambda_home, lambda_away, RHO):
    """
    Dixon-Coles correction factor for 0 and 1 goal outcomes.
    """
    if x == 0 and y == 0:
        return 1.0 - (lambda_home * lambda_away * RHO)
    elif x == 0 and y == 1:
        return 1.0 + (lambda_home * RHO)
    elif x == 1 and y == 0:
        return 1.0 + (lambda_away * RHO)
    elif x == 1 and y == 1:
        return 1.0 - RHO
    return 1.0


def elo_to_lambda(
    home_elo,
    away_elo,
    home_advantage=config.HOME_ADVANTAGE,
    elo_scale=config.ELO_SCALE,
):
    """Calculate expected goals, optionally correcting large Elo differences.

    DELTA_SCALE in config enables asinh; absent or None disables it.
    Home advantage is applied before the correction.
    """
    delta = home_elo - away_elo + home_advantage
    delta_scale = getattr(config, "DELTA_SCALE", None)

    if delta_scale is not None:
        if not math.isfinite(delta_scale) or delta_scale <= 0:
            raise ValueError("DELTA_SCALE must be a finite, positive number")
        delta = delta_scale * math.asinh(delta / delta_scale)

    lambda_home = 10 ** (delta / elo_scale)
    lambda_away = 10 ** (-delta / elo_scale)
    return lambda_home, lambda_away


def score_probability(home_goals, away_goals, lambda_home, lambda_away, RHO=0.0):
    """
    Probability of an exact scoreline including Dixon-Coles adjustment.
    """
    raw_prob = (
        poisson.pmf(home_goals, lambda_home)
        * poisson.pmf(away_goals, lambda_away)
    )
    tau = dixon_coles_tau(home_goals, away_goals, lambda_home, lambda_away, RHO)

    # Clamp at 0 to avoid negative probabilities if parameter estimates fluctuate
    return max(0.0, raw_prob * tau)


def build_score_matrix(lambda_home, lambda_away, RHO=0.0):
    """
    Calculate probability of every scoreline.
    """
    matrix = {}
    for h in range(config.MAX_GOALS + 1):
        for a in range(config.MAX_GOALS + 1):
            matrix[(h, a)] = score_probability(
                h, a, lambda_home, lambda_away, RHO
            )

    # Normalise so the finite grid sums to 1
    total = sum(matrix.values())
    if total > 0:
        for key in matrix:
            matrix[key] /= total

    return matrix


def match_probabilities(score_matrix):
    home = sum(p for (h, a), p in score_matrix.items() if h > a)
    draw = sum(p for (h, a), p in score_matrix.items() if h == a)
    away = sum(p for (h, a), p in score_matrix.items() if h < a)
    return home, draw, away


def print_results(lambda_home, lambda_away, score_matrix, home, draw, away, RHO):
    print(f"Home λ : {lambda_home:.3f}")
    print(f"Away λ : {lambda_away:.3f}")
    print(f"RHO    : {RHO:.3f}")

    print("\nScore probabilities")
    for (h, a), p in sorted(score_matrix.items()):
        print(f"{h}-{a}: {p:.4%}")

    print("\nMatch probabilities")
    print(f"Home win : {home:.2%}")
    print(f"Draw     : {draw:.2%}")
    print(f"Away win : {away:.2%}")


def main():
    home_elo = int(input("Home ELO: "))
    away_elo = int(input("Away ELO: "))

    # Pull RHO from config if defined, else default to 0.0
    RHO = getattr(config, "RHO", 0.0)

    lambda_home, lambda_away = elo_to_lambda(home_elo, away_elo)
    score_matrix = build_score_matrix(lambda_home, lambda_away, RHO=RHO)
    home, draw, away = match_probabilities(score_matrix)

    delta_scale = getattr(config, "DELTA_SCALE", None)
    if delta_scale is not None:
        print(f"Asinh D : {delta_scale:g}")
    print_results(lambda_home, lambda_away, score_matrix, home, draw, away, RHO)


if __name__ == "__main__":
    main()
