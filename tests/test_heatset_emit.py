"""The RepRapFirmware G-code (heatsetcore.emit) against the RRF form of the spec's worked
example, approved on 24 Nov 2026 (docs/heatset-plan.md, "Emitted lines") and reworked for
concept I on 5 Dec 2026 (DECISIONS.md #52).

Worked example: defaults with the placeholder for every TBD; PETG at 245 °C; tool 3; one
insert on object bracket_1 at X 120, Y 80, z_top 12.4; end_of_print; tallest printed
point 12.4.
"""

from pathlib import Path

import pytest

from heatsetcore import emit, profile, routine

GOLDEN = Path(__file__).parent / "data" / "heatset_golden_rrf.gcode"


def example_profile(**change):
    p = profile.default_profile()
    p.update(change)
    assert profile.validate_profile(p) == []
    return p


def example_block(p, inserts=None):
    inserts = inserts or (emit.Insert("bracket_1", 120.0, 80.0, 12.4),)
    return emit.Block(number=1, timing="end_of_print", z_safe=routine.z_safe(p, 12.4),
                      inserts=tuple(inserts))


def test_golden_file_byte_for_byte():
    p = example_profile()
    text = "\n".join(emit.block_lines(p, example_block(p), 245.0)) + "\n"
    assert text == GOLDEN.read_text(encoding="utf-8")


def test_header_commands():
    p = example_profile()
    lines = emit.header_lines(p, total_inserts=1, temp=245.0, version="0.2.6")
    assert lines[0] == '; HEATSET profile "Concept I" heatsetcore 0.2.6'
    assert lines[-2:] == [
        'M98 P"heatset/config.g" K"M3x5.7" H3 D0.400 O0.000 U0.500 W5 Q"warn" B"normal" '
        'L10.000 S"drum" C16 J"hand"',
        'M98 P"heatset/require.g" K"M3x5.7" C1 S245']


def test_header_comments_list_every_profile_value_then_the_derived_ones():
    p = example_profile()
    lines = emit.header_lines(p, 1, 235.0, "0.2.6", temp_source="print temperature 220 °C")
    comments = [line for line in lines if line.startswith("; ")]
    named = {line[2:].split(" = ")[0] for line in comments[1:]}
    variables = {n for group in profile.GROUPS.values() for n in group}
    assert variables | {"name", "tbd", "feed", "push", "stroke", "feed_ticks", "ticks",
                        "insert_temp_used"} <= named
    assert "; insert_temp = auto" in comments and "; push = 4.9" in comments
    assert "; feed = 22.5" in comments and "; ticks = 24" in comments
    assert "; filament_temps = PLA 225, PETG 245, ABS 265, ASA 265" in comments
    assert "; insert_temp_used = 235 (print temperature 220 C)" in comments
    assert all(line.isascii() for line in lines)
    assert all(line.startswith((";", "M98")) for line in lines)


@pytest.mark.parametrize("mode", ["rehearse", "dry"])
def test_rehearse_and_dry_differ_only_in_the_mode(mode):
    def whole(p):
        return emit.header_lines(p, 1, 245.0, "0.2.6") + emit.block_lines(
            p, example_block(p), 245.0)

    normal, other = whole(example_profile()), whole(example_profile(mode=mode))
    changed = [(a, b) for a, b in zip(normal, other, strict=True) if a != b]
    assert len(changed) == 2
    assert changed[0] == ("; mode = normal", f"; mode = {mode}")
    assert changed[1][0].replace('B"normal"', f'B"{mode}"') == changed[1][1]   # config.g


def test_preheat_line():
    assert emit.preheat_line(example_profile(), 245.0) == 'M98 P"heatset/preheat.g" S245'


def test_two_inserts_share_one_visit():
    p = example_profile()
    inserts = (emit.Insert("bracket_1", 120.0, 80.0, 12.4),
               emit.Insert("bracket_1", 140.0, 80.0, 12.4))
    lines = emit.block_lines(p, example_block(p, inserts), 245.0)
    assert lines[1] == 'M98 P"heatset/begin.g" K"M3x5.7" S245 Z17.400 C2'
    assert "; insert 2/2 bracket_1 X140.000 Y80.000 Ztop12.400" in lines
    assert 'M98 P"heatset/insert_start.g" I2 O"bracket_1" X140.000 Y80.000 Z12.400' in lines
    assert [line for line in lines if "begin.g" in line or "end.g" in line] == [lines[1],
                                                                              lines[-1]]
    assert sum("insert_done.g" in line for line in lines) == 2


def test_a_hand_fed_tool_never_indexes():
    p = example_profile(supply="hand")
    lines = emit.block_lines(p, example_block(p), 245.0)
    assert not any("index.g" in line for line in lines)
    drum = emit.block_lines(example_profile(), example_block(p), 245.0)
    assert [x for x in drum if "index.g" not in x] == lines
    assert emit.header_lines(p, 1, 245.0, "0.5.0")[-2].endswith(' S"hand" C16 J"hand"')


def test_the_feed_and_push_follow_the_seat_gap():
    p = example_profile(seat_gap=0.0, seat_dwell=0.0)
    lines = emit.block_lines(p, example_block(p), 245.0)
    assert 'M98 P"heatset/feed.g" D22.800 V5.0 W0.0' in lines        # R - Li + h
    assert 'M98 P"heatset/push.g" D4.600 V0.5 W2.0 C3' in lines        # Li - g


def test_quotes_in_an_object_name_are_doubled_in_the_parameter_only():
    p = example_profile()
    lines = emit.block_lines(p, example_block(p, (emit.Insert('lid "A"', 10, 0, 5),)), 245.0)
    assert 'O"lid ""A"""' in lines[3] and lines[2].startswith('; insert 1/1 lid "A" X10.000')


@pytest.mark.parametrize(("value", "text"), [(0.0, "0.000"), (-1e-12, "0.000"),
                                             (-10.0, "-10.000"), (1e-7, "0.000"),
                                             (123456.7891, "123456.789")])
def test_lengths_never_in_exponent_form_or_negative_zero(value, text):
    assert emit.length(value) == text


def test_temperatures_and_feeds():
    assert (emit.temperature(245.0), emit.temperature(232.5), emit.temperature(5)) == (
        "245", "232.5", "5")
    assert (emit.feed(150), emit.feed(0.5), emit.feed(2.0)) == ("9000", "30", "120")


def test_every_speed_comes_from_the_profile():
    p = example_profile(xy_travel_speed=100.0, z_local_speed=4.0, push_speed=0.7)
    lines = emit.block_lines(p, example_block(p), 245.0)
    assert "G0 X100.000 Y80.000 F6000" in lines and "G0 Z14.800 F240" in lines
    assert 'M98 P"heatset/push.g" D4.900 V0.7 W2.0 C3' in lines


# --- Klipper: the spec's own templates and worked example -----------------------------------

GOLDEN_KLIPPER = Path(__file__).parent / "data" / "heatset_golden_klipper.gcode"


def test_klipper_golden_file_byte_for_byte():
    """The spec's worked example, with _HS_FEED_TICK on its 45 lines and _HS_PUSH_TICK on
    its 24."""
    p = example_profile(firmware="klipper")
    text = "\n".join(emit.block_lines(p, example_block(p), 245.0)) + "\n"
    assert text == GOLDEN_KLIPPER.read_text(encoding="utf-8")
    assert text.count("_HS_FEED_TICK\n") == routine.derived(p)["feed_ticks"] == 45
    assert text.count("_HS_PUSH_TICK\n") == routine.derived(p)["ticks"] == 24


def test_klipper_header_and_preheat():
    p = example_profile(firmware="klipper")
    lines = emit.header_lines(p, total_inserts=1, temp=245.0, version="0.3.0")
    assert lines[-2:] == [
        "HEATSET_CONFIG KEY=M3x5.7 TOOL=3 PAD_DROP=0.400 TRIP_OVERTRAVEL=0.000 "
        "SURFACE_TOL=0.500 TEMP_WINDOW=5 ON_PROUD=warn MODE=normal REHEARSE_LIFT=10.000 "
        "SUPPLY=drum POCKETS=16 INDEX=hand",
        "HEATSET_REQUIRE KEY=M3x5.7 COUNT=1 TEMP=245"]
    assert emit.preheat_line(p, 232.5) == "HEATSET_PREHEAT TEMP=232.5"


def test_klipper_rehearse_differs_only_in_the_mode():
    def whole(p):
        return emit.header_lines(p, 1, 245.0, "0.3.0") + emit.block_lines(
            p, example_block(p), 245.0)

    normal = whole(example_profile(firmware="klipper"))
    rehearse = whole(example_profile(firmware="klipper", mode="rehearse"))
    changed = [(a, b) for a, b in zip(normal, rehearse, strict=True) if a != b]
    assert len(changed) == 2 and changed[0] == ("; mode = normal", "; mode = rehearse")
    config, rehearsed = changed[1]
    assert config.startswith("HEATSET_CONFIG ")
    assert rehearsed == config.replace("MODE=normal", "MODE=rehearse")


def test_klipper_hand_fed_with_two_inserts():
    p = example_profile(firmware="klipper", supply="hand")
    inserts = (emit.Insert("bracket_1", 120.0, 80.0, 12.4),
               emit.Insert("bracket_1", 140.0, 80.0, 12.4))
    lines = emit.block_lines(p, example_block(p, inserts), 245.0)
    assert lines[1] == "HEATSET_BEGIN KEY=M3x5.7 TEMP=245 Z_SAFE=17.400 COUNT=2"
    assert not any(x.startswith("HEATSET_INDEX") for x in lines)
    assert sum(x.startswith("HEATSET_WITHDRAW SPEED=2.0") for x in lines) == 2
    assert sum(x == "HEATSET_INSERT_DONE" for x in lines) == 2 and lines[-1] == "HEATSET_END"


LABEL = "Configuration_1.step_id_0_copy_0"     # an Orca EXCLUDE_OBJECT name


@pytest.mark.parametrize(("name", "value"), [
    ("bracket_1", "bracket_1"), (LABEL, LABEL), ("my part", "'my part'"),
    ("a;b#c*d", "a_b_c_d"), ("it's", "'it'\"'\"'s'"), ("", "")])
def test_klipper_object_names_survive_its_parser(name, value):
    """Klipper reads parameters up to #, * or ;, then splits them with shlex."""
    import shlex

    assert emit.klipper_value(name) == value
    if name:
        line = f"HEATSET_INSERT_START OBJECT={emit.klipper_value(name)} X=1"
        assert dict(a.split("=", 1) for a in shlex.split(line.split(" ", 1)[1]))["OBJECT"] == (
            name.replace(";", "_").replace("#", "_").replace("*", "_"))
