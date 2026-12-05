# Heat-set macros for RepRapFirmware

The heat-set G-code the plugin writes calls these macros, one `M98 P"heatset/<name>.g"`
line per command of `docs/HEATSET_GCODE_SPEC.md`. They need RepRapFirmware 3.6 or later
(standalone). They have not run on a printer yet: bring them up in rehearse mode first
(below), then dry mode, with a hand near the emergency stop.

## Install

1. Upload every `.g` file in this folder to `/sys/heatset/` on the printer (Duet Web
   Control, System, make the folder `heatset`). `M98` looks for `heatset/<name>.g` under
   `/sys`. Do not put them in `/sys/` itself: `config.g` here is the heat-set header's
   macro, not the printer's.
2. In `/sys/config.g`, define the heat-set tool, the pin, the drum and the float, then add
   the last line:
   - the tool (`M563`) with the pin heater (`M950`, `M307`, `M143` at or below 290 C),
     and its offsets (`G10`) so that X, Y and Z are the centre of the guide tube mouth;
   - the pin's lead screw as axis A, **linear** (`M584 A... R0`), with `M92`, `M203` and
     `M208` limits covering its stroke. A0 is ready (the pilot just above the drum) and +A
     moves the pin down toward the mouth. Home it so that A0 is ready (`homea.g`);
   - only for a drum with its own index stepper (`drum_index: motor` in the plugin): the
     stepper as axis U, **rotational** (`M584 U... R1`), in degrees, with `M92` steps per
     degree and a homing switch (`homeu.g`). Home it so that a pocket sits over the guide
     tube at U0, and always approach that switch from the same direction. A drum turned by
     hand on its detent (`drum_index: hand`, the default) needs nothing here;
   - the float as a probe (`M558 K<n> P<type> C"<pin>"`, threshold with `G31 K<n> P500`),
     reading triggered when unplugged;
   - `M98 P"heatset/init.g"`.
3. Edit `limits.g`: the float's probe number (`hs_probe`) and anything you want lower.
4. Restart. The console says `heatset: ready`.
5. Load the drum and tell the macros: `M98 P"heatset/refill.g" K"M3x5.7" C16`.

The plugin's Machine settings tab must match: the tool number, firmware RepRapFirmware,
the supply (drum or hand), how the drum turns (hand or motor) and the pockets in the drum.

## What each file does

Called by the print G-code, in this order:

| File | Spec command | Does |
| --- | --- | --- |
| `config.g` | HEATSET_CONFIG | In the header: checks the tool, axes A and U, the float and the values; keeps them for the print. Ends the print if anything is wrong, before anything is printed |
| `require.g` | HEATSET_REQUIRE | In the header: the key, the temperature limit, the pin and drum homed, enough inserts |
| `preheat.g` | HEATSET_PREHEAT | Heats the pin ahead of a block without selecting the tool |
| `begin.g` | HEATSET_BEGIN | Lifts to the safe height, selects the heat-set tool, puts the pin at ready, waits for the pin heater, checks the drum |
| `insert_start.g` | HEATSET_INSERT_START | Skips the insert if its object is cancelled; checks position, drum, temperature, the float open. A hand-fed tool asks you to load one insert |
| `probe.g` | HEATSET_PROBE | Lowers until the float trips and takes the surface from it; refuses a surface off by more than surface_tol |
| `z.g` | HEATSET_Z | Mouth to a height above the probed surface |
| `feed.g` | HEATSET_FEED | Drives the pin down from ready, through the station pocket and down the tube, stopping if the float trips (missed index or a jam); then lets the insert seat |
| `push.g` | HEATSET_PUSH | Drives the hot pin on until the push is done; waits when the insert resists, at most resist_retries times |
| `withdraw.g` | HEATSET_WITHDRAW | Raises the pin back to ready, out of the insert and clear of the drum |
| `index.g` | HEATSET_INDEX | Once the pin is at ready: asks you to turn the drum one click (hand), or turns axis U 360 / pockets (motor). Drum supply only |
| `press.g` | HEATSET_PRESS | Presses with the pad until the float trips, dwells, and checks how proud the insert is |
| `insert_done.g` | HEATSET_INSERT_DONE | Counts the used pocket off the drum and logs the insert |
| `end.g` | HEATSET_END | Lifts to the safe height and gives the print back to the print tool |

Used by the others, or by you:

| File | Does |
| --- | --- |
| `init.g` | Declares the globals, runs `limits.g`, finds axes A and U, reads `count.g`. From `config.g` |
| `limits.g` | Hard limits and wiring: 290 C, 40 mm per feed, 8 mm per push, 10 s waits, 5 mm/s probe and press, the drum's index speed |
| `heat.g` | Waits for the pin heater, up to `hs_temp_settle` seconds |
| `stock.g` | Asks for a refill while the drum is short |
| `fail.g` | Raises the pin to ready, then stops an insert or a block and asks: go on without it, or stop the print |
| `stop.g` | Ends the print: pin heater and print tool heaters off, then `abort` |
| `save.g` | Writes `count.g`: inserts left in the drum and their key |
| `refill.g` | You run it after loading the drum |

Bring-up checks, which you run from the console (below):

| File | Does |
| --- | --- |
| `check_float.g` | Reads the float free, then watches 15 s for you to push it up. Nothing moves |
| `check_pin.g` | Moves the pin (axis A) D mm down and back (default 1 mm), after asking |
| `check_drum.g` | Turns the drum (axis U) C pockets on, K pockets in the drum (default 1 of 16), after asking, with the pin at ready |
| `check_probe.g` | Lowers at most D mm until the float trips, reports the height, goes back up, after asking |

`count.g` and `log.csv` are written on the printer. `log.csv` gets one line per insert:
index, key, X, Y, surface minus z_top, waits, proud, and done, rehearsed, dry run or
skipped.

## When something fails

The spec stops an insert in place, the pin raised to ready and its heater to standby,
with a message. In RepRapFirmware,
`abort` would end the print, and after a pause and resume the print's own moves would
run on with the tool where it stopped, perhaps touching the part. So `fail.g` stays in
place and asks:

- **Go on**: the rest of that insert (or block) does nothing, the tool lifts straight up
  to the block's safe height, and the pin heats again for the next insert.
- **Stop the print**: the pin heater and the print tool's heater are turned off and the
  print ends with `abort`. Check the bed and the part yourself.

Once the feed has started, the station pocket counts as used even if the insert is then
stopped: the drum turns on to the next pocket and the count drops by one. The stopped
insert may be in the part, in the tube or on the pin: look before going on. A feed that
the float stops a few millimetres in means the pilot met the web between pockets (a
missed index) or a jam in the tube: check the drum's homing and steps per degree.
An insert that stays proud by more than flush_tol warns, or with on_proud `pause` asks
the same question. The drum running short asks for a refill: answer Refilled and
type how many are loaded.

## Bring-up, one step at a time

Each step comes before the plugin's G-code touches anything. Keep a hand near the
emergency stop. Note what you see in `docs/manual-test.md`, check H.

1. **Install and restart** as above. The console says `heatset: ready`.
2. **The float.** `M98 P"heatset/check_float.g"`: it must read open, then trip when you
   push it up within 15 seconds. Unplug the float and run it again: it must read tripped.
3. **The pin.** Home axis A, empty the drum, then `M98 P"heatset/check_pin.g" D1 V1`:
   the pin moves 1 mm down toward the mouth and back.
   **The drum.** Turn it by hand through a whole turn: each detent click must put a pocket
   centred over the guide tube. With an index stepper, home axis U, then
   `M98 P"heatset/check_drum.g" C16 K16` does the same turn on the motor.
   Then `M98 P"heatset/check_pin.g" D20 V2` with an empty pocket over the tube: the pilot
   goes into the pocket without touching its sides.
4. **The probe.** Select the heat-set tool (`T3`), put the pad a few mm over a flat plate,
   and run `M98 P"heatset/check_probe.g" D5 V1` a few times: the trip height should repeat
   within a few hundredths of a millimetre.
5. **The air test.** On your computer, with the settings JSON from the Nut panel's Export
   button saved as `nut_settings.json`:

   ```bash
   uv run python -m heatsetcore.bringup --x 150 --y 150 --z 40 \
       --settings nut_settings.json --out air_test.gcode
   ```

   It is one insert's routine in rehearse mode, its surface 40 mm over the bed. Upload it,
   run `M37 P"air_test.gcode"` first (simulation: the macros run, nothing moves, errors
   show in the console), then print it with the bed clear: the tool change and every move
   of the routine, no heat, no pin or drum move, `rehearsed` in `/sys/heatset/log.csv`.
   Pick X and Y so that X - pad_dx is on the bed too.
6. **The dry run.** The same air test with the pin and the drum moving, cold:

   ```bash
   uv run python -m heatsetcore.bringup --x 150 --y 150 --z 40 --count 16 --mode dry \
       --settings nut_settings.json --out dry_run.gcode
   ```

   Sixteen routines 10 mm apart along X: each feeds the pin through the station pocket and
   down the tube, withdraws it and asks you to turn the drum one click (or turns it, with
   `--index motor`), so a printed drum runs a whole turn. Run `refill.g` with C16 first, since the count drops by one per pocket.
   The feed pushes any loaded insert out of the tube: start with an empty drum, then load
   inserts with a tray under the tool to watch them come out. `dry run` in the log.
7. **A coupon, rehearse mode.** Slice `models/heatset_bringup_coupon.3mf` with the profile
   in Rehearse mode (`models/README.md`) and print it: the routine runs above the coupon's
   hole, the pad never closer than probe_start.
8. **Measure every TBD** in the Machine settings tab, as the spec's table says, then normal
   mode with one insert in the bring-up coupon.

`tests/test_rrf_macros.py` already runs these macros on the plugin's G-code in a stand-in
for RepRapFirmware (`tests/rrf_sim.py`): a normal print, rehearse and dry mode, a hand-fed
tool and every failure path. What only the printer can show, so check it along the way:

- `G38.3 K<n> A... F...` stops on axis A when the float trips, as it does on Z;
- the drum on axis U turns 360 / pockets degrees per index and keeps its place over a
  whole print (no lost steps);
- withdrawing the pin leaves the insert in the part, at withdraw_speed;
- the O-ring lets the pin push the insert out of its pocket without tripping the float;
- an object cancelled in Duet Web Control skips its inserts (`insert_start.g` matches the
  object name the G-code passes in `O`);
- the dialogs show in Duet Web Control or on the PanelDue, and the print waits for them;
- "Stop the print" ends the print and turns the heaters named above off, and whether RRF
  also runs `cancel.g` then.
