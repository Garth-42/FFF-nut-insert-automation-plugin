"""Routine math (heatsetcore.routine) against the spec's worked example and heights table."""

import pytest

from heatsetcore import profile, routine


def test_derived_values_of_the_worked_example():
    d = routine.derived(profile.default_profile())
    assert d["feed"] == pytest.approx(22.5)                  # R - (Li - h + c)
    assert d["push"] == pytest.approx(4.9)                   # Li - g + c
    assert d["stroke"] == pytest.approx(27.4)                # R + h - g
    assert d["feed_ticks"] == 45                             # ceil(22.5 / 0.5)
    assert d["ticks"] == 24                                  # ceil(4.9 / 0.25) + 3 + 1
    assert (d["pad_face_in_push"], d["mouth_in_press"]) == (pytest.approx(1.6),
                                                             pytest.approx(0.4))


@pytest.mark.parametrize(("li", "ready", "h", "g", "c"), [
    (5.7, 26.5, 2.0, 1.1, 0.3), (3.0, 20.0, 1.5, 0.6, 0.0), (5.7, 30.0, 2.5, 1.4, 0.5),
])
def test_the_feed_and_push_make_the_whole_stroke(li, ready, h, g, c):
    """The insert ends g proud: the pin shoulder at g above s, h - g below the mouth."""
    p_ = dict(profile.default_profile(), insert_length=li, pin_ready=ready, mouth_gap=h,
              proud_after_hot=g, seat_gap=c)
    d = routine.derived(p_)
    assert d["feed"] + d["push"] == pytest.approx(ready + h - g)
    assert ready - d["feed"] - d["push"] == pytest.approx(g - h)   # shoulder above the mouth


def test_ticks_round_up_and_add_the_waits():
    p = dict(profile.default_profile(), push_step=0.27, resist_retries=5)
    assert routine.derived(p)["ticks"] == 19 + 5 + 1         # ceil(4.9 / 0.27) = 19
    p = dict(profile.default_profile(), push_step=0.35)      # 4.9 / 0.35 is 14, not 14.000001
    assert routine.derived(p)["ticks"] == 14 + 3 + 1
    p = dict(profile.default_profile(), feed_step=0.45)      # 22.5 / 0.45 is 50
    assert routine.derived(p)["feed_ticks"] == 50


def test_heights_table_of_the_worked_example():
    """The spec's table "Heights above s in the example, for the routine-math tests"."""
    expected = [("5 Line up", 2.0, 1.6, 28.5, None), ("6 Feed", 2.0, 1.6, 6.0, 6.0),
                ("7 Hot push", 2.0, 1.6, 1.1, 1.1), ("8 Withdraw", 2.0, 1.6, 28.5, 1.1),
                ("10 Lift and swap", 2.6, 2.2, 29.1, 1.1),
                ("11 Press trip, flush", 0.4, 0.0, 26.9, 0.0)]
    got = [(row.step, row.mouth, row.pad_face, row.shoulder, row.insert_top)
           for row in routine.heights(profile.default_profile())]
    assert [row[0] for row in got] == [row[0] for row in expected]
    for row, want in zip(got, expected, strict=True):
        assert row[1:4] == pytest.approx(want[1:4], abs=1e-9), row[0]
        assert (row[4] is None) == (want[4] is None), row[0]
        if want[4] is not None:
            assert row[4] == pytest.approx(want[4], abs=1e-9), row[0]


def test_heights_keep_the_spec_s_clearances():
    """Rule 2: the pad clears the placed insert as it moves over it (step 10). Rule 1: the
    insert leaves the guide tube before it reaches the surface, and the pad never touches it
    in the push."""
    p = profile.default_profile()
    rows = {row.step: row for row in routine.heights(p)}
    lift = rows["10 Lift and swap"]
    assert lift.pad_face - lift.insert_top >= 0.3 - 1e-9
    push = rows["7 Hot push"]
    assert push.insert_top < push.mouth and push.pad_face > 0
    assert rows["5 Line up"].shoulder - p["pilot_length"] - push.mouth >= p["drum_top"] + 0.5


def test_positions_of_one_insert_in_the_worked_example():
    p = profile.default_profile()
    moves = routine.insert_moves(p, x=120.0, y=80.0, z_top=12.4)
    assert (moves.pad_over_hole_x, moves.pad_over_hole_y) == (pytest.approx(100.0),
                                                               pytest.approx(80.0))
    assert moves.approach_z == pytest.approx(14.8)            # z_top + probe_start + p
    assert moves.lift_height == pytest.approx(2.6)            # g + travel_lift
    assert routine.z_safe(p, 12.4) == pytest.approx(17.4)
