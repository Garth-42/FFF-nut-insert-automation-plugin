"""The heat-set tool profile (heatsetcore.profile) and settings schemas 2 and 3.

Rules are the spec's (docs/HEATSET_GCODE_SPEC.md, "Validation: export refuses, naming the
rule"); the worked example is its golden-test input.
"""

import copy
import json

import pytest

from heatsetcore import profile
from nutcore import library


def broken(**change):
    p = profile.default_profile()
    p.update(change)
    return profile.validate_profile(p)


def test_defaults_are_valid_and_fresh():
    assert profile.validate_profile(profile.default_profile()) == []
    assert library.validate(library.default_config()) == []
    p = profile.default_profile()
    p["filament_temps"]["PLA"] = 1.0
    p["tbd"].clear()
    assert profile.default_profile()["filament_temps"]["PLA"] == 225.0
    assert "pad_drop" in profile.default_profile()["tbd"]


def test_defaults_follow_the_answers_of_24_nov_and_concept_i():
    p = profile.default_profile()
    assert (p["firmware"], p["timing"], p["insert_temp"]) == ("reprapfirmware", "after_layer",
                                                              None)
    assert (p["name"], p["supply"], p["magazine_capacity"]) == ("Concept I", "drum", 16)
    for name in ("pin_ready", "drum_top", "pin_reach", "body_r", "min_contact_area",
                 "max_height_ratio"):
        assert name in p["tbd"]
    assert "magazine_capacity" not in p["tbd"]               # 16 pockets, by design
    assert {"magazine_capacity", "tool", "firmware", "supply", "pad_drop",
            "pin_ready"} <= set(profile.MACHINE_FIELDS)
    assert "mouth_gap" not in profile.MACHINE_FIELDS        # process, not machine
    assert not set(profile.REMOVED) & set(p)


@pytest.mark.parametrize(("change", "rule"), [
    ({"pad_drop": 2.1}, "rule 1"),                 # pad_drop above mouth_gap
    ({"mouth_gap": 1.0}, "rule 1"),                # mouth_gap below proud_after_hot
    ({"proud_after_hot": 5.7, "mouth_gap": 6.0, "local_clear": 7.0}, "rule 1"),  # g = Li
    ({"seat_gap": -0.1}, "a number, zero or more"),
    ({"travel_lift": 0.6}, "rule 2"),              # below pad_drop + 0.3
    ({"local_clear": 2.05}, "rule 3"),             # below proud_after_hot + 1.0
    ({"local_clear": 1.9, "mouth_gap": 2.0}, "rule 3"),     # below mouth_gap
    ({"push_step": 0.6}, "rule 4"),                # above float_travel / 2
    ({"feed_step": 0.6}, "rule 4"),
    ({"drum_top": 21.0}, "rule 10"),               # the pilot would not clear the drum
    ({"pin_reach": 0.5}, "rule 10"),               # h - g = 0.9 below the mouth
    ({"pin_ready": 3.9}, "rule 10"),               # ready below the feed's end
    ({"insert_temp": 300.0}, "rule 6"),
    ({"filament_temps": {"PC": 310.0}}, "rule 6"),
])
def test_each_rule_broken_refuses_naming_it(change, rule):
    errors = broken(**change)
    assert errors and any(rule in e for e in errors), errors


@pytest.mark.parametrize("change", [
    {"insert_key": "M3 x5.7"}, {"insert_key": "M3..5"}, {"name": ""},
    {"firmware": "rrf"}, {"timing": "now"}, {"mode": "dry run"}, {"on_proud": "stop"},
    {"supply": "tray"},
    {"insert_length": "5.7"}, {"tool": 2.5}, {"tool": True}, {"magazine_capacity": 0},
    {"hole_d_min": 4.3}, {"tbd": ["pad_drop", "warp_factor"]}, {"tbd": "pad_drop"},
    {"insert_temp": 0}, {"filament_temps": {"PLA": "hot"}}, {"pad_dx": float("nan")},
])
def test_bad_values_are_refused(change):
    assert broken(**change)


def test_rule_5_needs_every_tbd_measured_unless_rehearsing_or_dry():
    p = profile.default_profile()
    problem = profile.tbd_problem(p)
    assert "rule 5" in problem and "pad_drop" in problem and "pin_ready" in problem
    assert profile.tbd_problem(dict(p, mode="rehearse")) is None
    assert profile.tbd_problem(dict(p, mode="dry")) is None
    assert profile.tbd_problem(dict(p, tbd=[])) is None


def test_rule_9_drum_capacity():
    p = profile.default_profile()
    assert profile.magazine_problem(p, 16) is None
    problem = profile.magazine_problem(p, 17)
    assert "rule 9" in problem and "17 inserts" in problem and "drum holds 16" in problem
    assert profile.magazine_problem(dict(p, supply="hand"), 40) is None    # one at a time


def test_insert_temperature_order():
    p = profile.default_profile()
    assert profile.insert_temperature(dict(p, insert_temp=232.0), 220.0, "PLA") == (
        232.0, "manual override")
    temp, source = profile.insert_temperature(p, 220.0, "PLA")
    assert temp == 235.0 and "print temperature" in source
    assert profile.insert_temperature(p, None, "petg")[0] == 245.0     # the filament table
    temp, why = profile.insert_temperature(p, None, "TPU")
    assert temp is None and "TPU" in why
    assert profile.temperature_problem(285.0) is None
    assert "rule 6" in profile.temperature_problem(305.0)


def test_schema_1_settings_migrate_and_keep_the_tuned_nut_library():
    old = library.default_config()
    del old["heatset"]
    old["schema"] = 1
    old["nuts"][0]["flat"]["width"] = [5.65, 5.85]          # tuned by test prints
    old["settings"]["on_error"] = "skip"
    before = json.dumps(old, sort_keys=True)
    new = library.migrate(old)
    assert json.dumps(old, sort_keys=True) == before          # the input is not modified
    assert new["schema"] == 3 and library.validate(new) == []
    assert new["nuts"] == old["nuts"] and new["settings"] == old["settings"]
    assert new["heatset"] == profile.default_section()
    assert library.migrate(new) is new                        # schema 3 stays as it is
    assert library.migrate("not settings") == "not settings"


def concept_d_profile() -> dict:
    """A schema-2 profile as wheel 0.4 saved it, measured and tuned on concept D."""
    return {
        "name": "Concept D", "insert_key": "M3x5.7", "insert_length": 5.7, "insert_od": 4.6,
        "rest_recess": 0.2, "pad_dx": 21.5, "pad_dy": -0.4, "pad_drop": 0.45, "pad_d": 10.0,
        "tube_od": 5.5, "block_r": 12.0, "block_clearance": 2.5, "trip_overtravel": 0.05,
        "float_travel": 1.2, "trip_force": 700.0, "proud_after_hot": 1.1, "mouth_gap": 0.8,
        "follower_retract": 0.3, "insert_temp": 240.0, "insert_temp_offset": 15.0,
        "filament_temps": {"PLA": 225.0, "PETG": 245.0, "ABS": 265.0, "ASA": 265.0},
        "temp_window": 5.0, "resist_wait": 2.5, "resist_retries": 3, "press_dwell": 3.0,
        "flush_tol": 0.10, "press_guard": 0.30, "surface_tol": 0.50, "push_step": 0.25,
        "push_speed": 0.5, "unsheath_speed": 1.0, "retract_speed": 2.0, "probe_start": 2.0,
        "probe_speed": 2.0, "press_speed": 1.0, "travel_lift": 1.5, "local_clear": 3.0,
        "safe_z_clear": 5.0, "xy_travel_speed": 150.0, "xy_local_speed": 30.0,
        "z_travel_speed": 10.0, "z_local_speed": 5.0, "tool": 4, "firmware": "klipper",
        "timing": "after_layer", "preheat_lead": 120.0, "preheat_layers": 2,
        "on_proud": "warn", "mode": "normal", "rehearse_lift": 10.0, "hole_d_min": 3.90,
        "hole_d_max": 4.20, "hole_extra_depth": 1.0, "min_wall": 1.6,
        "magazine_capacity": 12, "min_contact_area": 100.0, "max_height_ratio": 3.0,
        "tbd": ["min_contact_area", "max_height_ratio"],
    }


def test_schema_2_profiles_become_concept_i_and_keep_what_still_applies():
    old = library.default_config()
    old["schema"] = 2
    old["heatset"]["profiles"] = [concept_d_profile()]
    before = json.dumps(old, sort_keys=True)
    new = library.migrate(old)
    assert json.dumps(old, sort_keys=True) == before          # the input is not modified
    assert new["schema"] == 3 and library.validate(new) == []
    p = new["heatset"]["profiles"][0]
    assert p["name"] == "Concept I"                            # the default name follows
    for kept in ("pad_dx", "pad_dy", "pad_drop", "trip_overtravel", "float_travel",
                 "trip_force", "insert_temp", "resist_wait", "tool", "firmware"):
        assert p[kept] == concept_d_profile()[kept], kept
    assert (p["mouth_gap"], p["tube_od"], p["magazine_capacity"]) == (2.0, 6.4, 16)
    assert not set(profile.REMOVED) & set(p)
    assert p["tbd"] == ["pin_ready", "drum_top", "pin_reach", "body_r", "body_clearance",
                        "min_contact_area", "max_height_ratio"]
    named = dict(concept_d_profile(), name="Bench tool")
    assert profile.migrate_profile(named)["name"] == "Bench tool"


def test_profiles_are_found_by_insert_key_and_keys_are_unique():
    config = library.default_config()
    second = dict(copy.deepcopy(config["heatset"]["profiles"][0]), name="M4 tool",
                  insert_key="M4x8.1")
    config["heatset"]["profiles"].append(second)
    lib = library.parse(config)
    assert lib.insert_keys() == ["M3x5.7", "M4x8.1"]
    assert lib.heatset_profile("m4X8.1")["name"] == "M4 tool"
    assert lib.heatset_profile("M5x9") is None
    config["heatset"]["profiles"].append(dict(second, name="Copy", insert_key="m4x8.1"))
    assert any("used by another profile" in e for e in library.validate(config))
    config["heatset"]["profiles"][-1] = dict(second)
    assert any("name is used twice" in e for e in library.validate(config))
