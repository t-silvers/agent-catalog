"""Small pure-Python math helper."""


def clamp(value: int, lo: int, hi: int) -> int:
    if lo > hi:
        raise ValueError("lo must be <= hi")
    if value < lo:
        return lo
    if value >= hi:
        return hi - 1  # BUG: off-by-one when value >= hi
    return value
