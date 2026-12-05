"""Bring-up files for the heat-set tool: its whole routine in the air.

    uv run python -m heatsetcore.bringup --x 150 --y 150 [--z 40] [--count 1]
        [--mode rehearse|dry] [--supply drum|hand] [--index hand|motor] [--firmware klipper]
        [--settings nut_settings.json] [--key M3x5.7] [--out air_test.gcode]

COUNT inserts' routines in a row along X from X, Y, their surface taken Z above the bed,
where nothing is: the tool change, every move and every heat-set command, with no heat and
no probe. In rehearse mode (the default) the pin and the drum stay still too. In dry mode
they move as in a print: each insert's feed, push and withdraw, and with a drum an index
after each, so a printed drum can be run through COUNT pockets: with --index hand the
firmware asks you to turn it one detent click after each, with --index motor its stepper
turns it. A dry
run's feed pushes each loaded insert out of the guide tube: run it with an empty drum, or a
tray under the tool. Both modes keep the pad probe_start or more above Z. Run it on a homed
printer with the bed clear, the first time with a hand near the emergency stop.

--settings takes the JSON the Nut panel's Export button shows, so the routine uses your
profile: tool number, pad offset, heights and speeds. Without it, the default profile. The
firmware is the profile's unless --firmware says otherwise.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from nutcore import __version__, library

from . import emit, profile, routine

MIN_Z = 5.0     # mm: the air test's surface at least this far above the bed


SPACING = 10.0  # mm along X between the air test's inserts
AIR_MODES = ("rehearse", "dry")


def air_test(prof: dict, x: float, y: float, z: float = 40.0, version: str = __version__,
             count: int = 1, mode: str = "rehearse") -> str:
    """The G-code of COUNT inserts' routines from (x, y), surface z, in rehearse or dry mode."""
    if z < MIN_Z:
        raise ValueError(f"Z {z:g} is too low for an air test: use {MIN_Z:g} mm or more")
    if mode not in AIR_MODES:
        raise ValueError(f"an air test runs in rehearse or dry mode, not {mode}")
    if count < 1:
        raise ValueError("an air test needs at least one insert")
    p = {**prof, "mode": mode}
    problems = profile.validate_profile(p)
    if problems:
        raise ValueError("; ".join(problems))
    temp, _ = profile.insert_temperature(p, None, "PLA")          # neither mode heats
    inserts = tuple(emit.Insert(f"air test {i + 1}", x + i * SPACING, y, z)
                    for i in range(count))
    block = emit.Block(1, "end_of_print", routine.z_safe(p, z), inserts)
    moving = ("the pin and the drum move" if p["supply"] == "drum" else "the pin moves")
    still = (f"{moving}: run it with an empty drum or a tray under the tool"
             if mode == "dry" else "no pin or drum move")
    lines = [f"; Heat-set air test: {count} insert(s) from X{emit.length(x)} "
             f"Y{emit.length(y)}, surface Z{emit.length(z)}, in {mode} mode.",
             f"; No heat, no probe, {still}. Home the printer and clear the bed first."]
    if p["firmware"] == "reprapfirmware":
        lines += ["if !move.axes[0].homed || !move.axes[1].homed || !move.axes[2].homed",
                  '  abort "Heat-set air test: home X, Y and Z first"']
    lines += emit.header_lines(p, count, temp, version, "air test")
    lines.append(emit.preheat_line(p, temp))
    lines += emit.block_lines(p, block, temp)
    return "\n".join(lines) + "\n"


def profile_from(settings: str | None, key: str | None) -> dict:
    """The heat-set profile to use: from the panel's exported settings, or the default."""
    if not settings:
        return profile.default_profile()
    config = library.migrate(json.loads(Path(settings).read_text(encoding="utf-8")))
    errors = library.validate(config)
    if errors:
        raise ValueError("the settings are not usable: " + " ".join(errors))
    profiles = config["heatset"]["profiles"]
    if not profiles:
        raise ValueError("the settings hold no heat-set profile")
    if key is None:
        return profiles[0]
    found = profile.profile_for_key(profiles, key)
    if found is None:
        keys = ", ".join(p["insert_key"] for p in profiles)
        raise ValueError(f"no heat-set profile has key {key}; the settings have {keys}")
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="heatsetcore.bringup",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--x", type=float, required=True, help="the insert's X, mm")
    parser.add_argument("--y", type=float, required=True, help="the insert's Y, mm")
    parser.add_argument("--z", type=float, default=40.0,
                        help=f"the surface's height above the bed, mm (default 40, at least "
                             f"{MIN_Z:g})")
    parser.add_argument("--count", type=int, default=1,
                        help=f"inserts in a row, {SPACING:g} mm apart along X (default 1)")
    parser.add_argument("--mode", choices=AIR_MODES, default="rehearse",
                        help="rehearse: nothing moves on the tool; dry: the pin and drum move")
    parser.add_argument("--supply", choices=profile.SUPPLIES,
                        help="the profile's supply when left out")
    parser.add_argument("--index", choices=profile.INDEXES,
                        help="how the drum turns, the profile's when left out")
    parser.add_argument("--firmware", choices=profile.FIRMWARES,
                        help="the profile's firmware when left out")
    parser.add_argument("--settings", help="settings JSON from the Nut panel's Export button")
    parser.add_argument("--key", help="the heat-set profile's insert key; the first when left out")
    parser.add_argument("--out", help="the G-code file to write; the console when left out")
    args = parser.parse_args(argv)
    try:
        prof = profile_from(args.settings, args.key)
        if args.firmware:
            prof = {**prof, "firmware": args.firmware}
        if args.supply:
            prof = {**prof, "supply": args.supply}
        if args.index:
            prof = {**prof, "drum_index": args.index}
        text = air_test(prof, args.x, args.y, args.z, count=args.count, mode=args.mode)
    except (ValueError, OSError) as exc:
        print(f"heatsetcore.bringup: {exc}", file=sys.stderr)
        return 2
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Wrote {args.out}: {prof['firmware']}, {args.mode} mode, {args.count} insert(s) "
              f"from X{args.x:g} Y{args.y:g} Z{args.z:g}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
