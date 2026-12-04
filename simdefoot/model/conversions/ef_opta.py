"""Conversions between Elo Football (EF) ratings and Opta scores.

Coefficients are from the linear regression fitted by
calibrations/opta_ef_linreg.py on training_data/opta_ef_data.py.
The reverse conversion is the algebraic inverse of that fitted line.
"""

SLOPE = 33.021931110149005
INTERCEPT = -884.6174254720265


def opta_to_ef(opta: float) -> float:
    """Estimate an EF rating from an Opta score."""
    return SLOPE * opta + INTERCEPT


def ef_to_opta(ef: float) -> float:
    """Estimate an Opta score from an EF rating."""
    return (ef - INTERCEPT) / SLOPE
