"""Routine math: the derived values and the heights of the insertion routine.

docs/HEATSET_GCODE_SPEC.md, "Derived, never typed" and "The insertion routine", for
concept I, the raised revolver: a hot pin on axis A spears the insert in the drum's station
pocket, carries it down the guide tube and presses it into the hole, then withdraws. Heights
in the routine after the probe (step 4) are above s, the surface the pad probe finds; the
G-code's own moves before it are bed heights. Every number the emitter writes comes from
the profile, the model, or a function here.

Symbols: Li insert length, p pad drop, h mouth gap, g proud after the hot stage, c seat gap,
R pin ready (the pin shoulder's height above the mouth when it waits over the drum). Axis A
is the pin's travel down from ready: A0 is ready, and +A moves the pin toward the mouth.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

EPS = 1e-9


def derived(profile: dict) -> dict:
    """The spec's derived values. Never typed in; the header prints them."""
    li, ready = profile["insert_length"], profile["pin_ready"]
    p, h, g = profile["pad_drop"], profile["mouth_gap"], profile["proud_after_hot"]
    c = profile["seat_gap"]
    feed = ready - (li - h + c)        # ready to the insert's bottom c above the surface
    push = li - g + c                  # from there to g proud
    assert abs(feed + push - (ready + h - g)) < 1e-9     # the pin's whole stroke
    return {
        "feed": feed, "push": push, "stroke": feed + push,
        "feed_ticks": math.ceil(feed / profile["feed_step"] - EPS),
        "ticks": math.ceil(push / profile["push_step"] - EPS) + profile["resist_retries"] + 1,
        "pad_face_in_push": h - p,     # pad face above the surface, hot push
        "mouth_in_press": p,           # mouth above the surface, cold press
    }


@dataclass(frozen=True)
class Heights:
    """Where things are after a step of the routine, in mm above the probed surface s."""

    step: str
    mouth: float
    pad_face: float
    shoulder: float              # the pin shoulder, which bears on the insert's top
    insert_top: float | None     # the insert being placed; None while it is in the drum


def heights(profile: dict) -> list[Heights]:
    """The spec's heights table: mouth, pad face, pin shoulder and insert top after the
    steps that move them."""
    li, ready = profile["insert_length"], profile["pin_ready"]
    p, h, g = profile["pad_drop"], profile["mouth_gap"], profile["proud_after_hot"]
    c = profile["seat_gap"]
    above = g + profile["travel_lift"]
    return [
        Heights("5 Line up", h, h - p, h + ready, None),
        Heights("6 Feed", h, h - p, li + c, li + c),
        Heights("7 Hot push", h, h - p, g, g),
        Heights("8 Withdraw", h, h - p, h + ready, g),
        Heights("10 Lift and swap", above, above - p, above + ready, g),
        Heights("11 Press trip, flush", p, 0.0, p + ready, 0.0),
    ]


def z_safe(profile: dict, tallest_printed_z: float) -> float:
    """Mouth height for moves between inserts: the tallest printed point so far + clearance."""
    return tallest_printed_z + profile["safe_z_clear"]


@dataclass(frozen=True)
class InsertMoves:
    """The numbers one insert's routine writes, from its hole point and the profile."""

    pad_over_hole_x: float     # steps 2 and 10: the mouth here puts the pad over (x, y)
    pad_over_hole_y: float
    approach_z: float          # step 3: the pad face probe_start above z_top
    lift_height: float         # step 10: mouth above s before the pad moves over the insert


def insert_moves(profile: dict, x: float, y: float, z_top: float) -> InsertMoves:
    return InsertMoves(
        pad_over_hole_x=x - profile["pad_dx"],
        pad_over_hole_y=y - profile["pad_dy"],
        approach_z=z_top + profile["probe_start"] + profile["pad_drop"],
        lift_height=profile["proud_after_hot"] + profile["travel_lift"])
