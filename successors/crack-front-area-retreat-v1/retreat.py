"""Change of variables and last positive allowance on a rational grid."""

from fractions import Fraction as Q


def lower_coordinates(records, shift_area):
    for card in records.values():
        for key in ("ordered", "uncoupled"):
            if card[key] is not None:
                card[key] = tuple(v-shift_area for v in card[key])
    return records


def positive(card):
    limits = card["ordered"]
    return limits is not None and limits[0] > 0


def threshold(card_at, step, ceiling):
    opening = card_at(Q(0))
    if not positive(opening):
        return {"last_positive_mm": None, "first_nonpositive_mm": Q(0),
                "lower_at_nonpositive_mm2": None if opening["ordered"] is None else opening["ordered"][0],
                "right_censored": False}
    lo, hi = 0, ceiling
    while lo < hi:
        mid = (lo+hi+1)//2
        if positive(card_at(mid*step)):
            lo = mid
        else:
            hi = mid-1
    have = card_at(lo*step)
    miss = card_at((lo+1)*step) if lo < ceiling else None
    return {"last_positive_mm": lo*step, "lower_at_positive_mm2": have["ordered"][0],
            "first_nonpositive_mm": (lo+1)*step if miss is not None else None,
            "lower_at_nonpositive_mm2": miss["ordered"][0] if miss is not None else None,
            "right_censored": lo == ceiling}
