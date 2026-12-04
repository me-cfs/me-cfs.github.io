# ==========================================================
# CONFIG
# ==========================================================

HOME_ADVANTAGE = 100  # boost for the home side
ELO_SCALE = 1140  # standard Elo divisor
MAX_GOALS = 10         # ceiling for scoreline matrix
RHO = 0.1 # Dixon-Coles constant
DELTA_SCALE = 527  # asinh correction enabled; set to None to disable

# Provisional Elo update parameters (not yet fitted to historical results).
K_FACTOR = 10
ALPHA = 0.5  # strength of goal-margin weighting
T = 4  # how much total goals discount the same margin
