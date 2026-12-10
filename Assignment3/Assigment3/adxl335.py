"""ADXL335 calibration: pyFirmata2 readings -> acceleration in g."""

# Raw ADC counts at -1 g and +1 g for X, Y, Z. Measured with the adxl335_cal sketch
# with 3.3 V on AREF and scaled by 3.3/5 for the 5 V reference, so only approximate.
CAL = [(267, 403), (270, 404), (275, 409)]


def to_g(value, axis):
    """pyFirmata2 reading (0..1, i.e. counts / 1023) of axis 0, 1 or 2 (X, Y, Z) -> g."""
    lo, hi = CAL[axis]
    return (2 * 1023 * value - lo - hi) / (hi - lo)
