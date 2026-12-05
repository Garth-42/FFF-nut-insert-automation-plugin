<!-- Converted from the Word file "Heat-set tool G-code: instructions for Claude Code" (Nov 23, 2026) on 24 Nov 2026 with pandoc. The five code blocks were copied exactly from the document's Code paragraphs. -->

# Heat-set tool G-code: instructions for Claude Code

Nov 23, 2026 · @Garth

## How to use this with Claude Code

Export this doc as Markdown and save it as docs/HEATSET_GCODE_SPEC.md in the nut-plugin repository, next to docs/SPEC.md. Start Claude Code in that repository and paste this prompt:

```text
Read docs/SPEC.md (the nut plugin) and docs/HEATSET_GCODE_SPEC.md.
Implement the heat-set insert G-code generator it describes: a pure-Python
package heatsetcore beside nutcore, the Orca glue in the existing plugin,
and the Klipper macros in firmware/klipper/heatset_macros.cfg.
Work through the milestones in "Tests and acceptance" in order.
Every number in the emitted G-code must come from the tool profile,
the model or a formula in the spec. Never invent values marked TBD.
Ask before changing any convention in the spec.
```

Values marked TBD come from the prototype. The code ships with the placeholder defaults shown. Normal export stays blocked until every TBD is set; rehearse and dry mode run without them.

Revised 5 Dec 2026 for concept I, the raised revolver. The first drum turns by hand on a spring ball detent, at a prompt; its own index stepper comes later.

## Goal and scope

Build the export step that writes the complete heat-set insertion routine into the G-code, with every hardware and process number taken from a tool profile set at slice time.

- **The tool (concept I, the raised revolver):** a drum of pockets (16 by default; the count is a setting) sits about 20 mm above the guide tube mouth, each pocket holding one insert by an O-ring. The drum indexes on a spring ball detent: first turned by hand, one click at a firmware prompt after each insert, later by its own index stepper. A hot pin on a lead screw (axis A) comes down through the station pocket, spears the insert on its pilot, carries it down an 11 mm guide tube and presses it into the hole, then withdraws up through the empty pocket so the drum can turn on. The whole tool floats on a preloaded spring and end stop: the float is the probe. A cold pad beside the tube finishes each insert flush.

- **Input:** insert bodies named HEATSET\_\<key\> (same name rule as NUT\_\<key\>), the hole each one sits in, and the tool profile from the plugin settings.

- **Output:** a header, preheat lines and insertion blocks in the exported G-code. Each insert gets the whole routine: pad probe, feed, hot push, withdraw, index, cold press and flush check.

- **Where:** heatsetcore (profile, checks, routine math, emitter; numpy allowed, no Orca imports) beside nutcore. The Orca side adds a profile section to the docked panel, joins the slice gate and writes the blocks in the psGCodePostProcess export step.

- **Firmware:** RepRapFirmware 3.6 first, as macro files under macros/heatset/ called with M98. Klipper as well, as macros in firmware/klipper/heatset_macros.cfg with the same steps. Firmware keeps only what needs live sensor readings, plus hard limits the G-code can't raise.

- **Prototypes first:** the same G-code serves partial tools. Supply `hand` drops the drum: the firmware asks for one insert in the station pocket before each insert and never indexes. Mode `dry` runs the pin and the drum cold, with no probe and no contact, so a printed drum and its index stepper can be run through whole turns.

- **Not now:** more than one insert size per tool; plates after the first; drum swaps mid-print; proof that an insert is on the pin (see Open questions).

Background: the [software and integration plan](https://claude.ai/artifact/Bk6KmnwXEjG2yaLHHiYpEt) and the [nut plugin build brief](https://claude.ai/artifact/X7YaFwZtnkSDpdWhpqLLAU). Concept D (a hot-throat magazine with a follower) was the design before this one; DECISIONS.md #52 records the change.

## Conventions

After the probe, every height is measured from the surface the pad probe finds, not from the model's z_top, so shrink and bed error drop out.

- **Units:** mm, s and °C in the profile. Speeds are mm/s, written to G-code as F in mm/min.

- **Tool point:** the centre of the guide tube mouth. The tool offsets make G-code X, Y and Z refer to the mouth, as they would to a nozzle.

- **Hole point:** (x, y) is the hole axis in bed coordinates, as the nut plugin defines placement points. z_top is the surface the insert ends flush with, snapped to the top of the layer that prints it.

- **Axis A, the pin:** the lead screw's travel down from ready, 1 mm of A per 1 mm of pin travel. A0 is ready: the pin's shoulder R above the mouth, its pilot just above the drum so the drum can turn. +A moves the pin down toward the mouth. It homes to A0.

- **The drum:** with drum_index `hand`, the detent holds a pocket over the tube and the index is a prompt to turn it one click forward. With `motor`, axis U in RepRapFirmware (rotational, degrees) or `[manual_stepper hs_drum]` in Klipper (rotation_distance 360); a homing switch puts a pocket over the tube, always approached from the same direction, and each index turns the drum forward by 360 / pockets degrees: 22.5° for 16 pockets. The G-code never names a drum angle; it passes the pocket count and the index kind and calls the index.

- **Pad offset:** (pad_dx, pad_dy) = pad centre minus mouth centre, in printer axes. To put the pad over (x, y), command X = x - pad_dx, Y = y - pad_dy.

- **Pad drop:** the pad face sits p below the mouth.

- **Probe trip:** z_trip is the G-code Z when the float trips. The surface under the pad is s = z_trip + delta - p, where delta is the travel from first contact to the trip.

- **Klipper frame trap:** PROBE leaves the tool at the trip point, so read printer.gcode_move.gcode_position.z in a macro that runs after it. Don't use printer.probe.last_z_result for moves; with tool offsets active it may not be in the G-code frame.

Symbols used below: Li insert length, p pad drop, h mouth gap, g proud after the hot stage, c seat gap, R pin ready, delta trip overtravel, s probed surface.

## Slice-time variables

The tool profile lives in the plugin settings (get_config / save_config), is edited in the docked panel, and is copied into the G-code header as comments. Keep one named profile per physical tool. Values marked TBD must be measured before normal export; the number in brackets is the placeholder. Settings schema 3 holds concept I profiles; a concept D profile from schema 2 is migrated (DECISIONS.md #52).

**Measured on the prototype**

| Variable | Unit | Default | Meaning and how to get it |
|---|---|---|---|
| insert_key | – | M3x5.7 | Insert this tool carries; must match the HEATSET\_\<key\> bodies. One size per tool. |
| insert_length (Li) | mm | 5.7 | Insert length. M3 short: 3.0. |
| insert_od | mm | 4.6 | Across the knurls. |
| pin_ready (R) | mm | TBD (26.5) | Pin shoulder above the mouth at A0. Home A, then lower it by hand until the shoulder is level with the mouth face: R is the A reading. |
| pilot_length | mm | 5.5 | Pilot below the pin shoulder. |
| drum_top | mm | TBD (20.0) | Drum's top face above the mouth. |
| pin_reach | mm | TBD (3.0) | How far the shoulder can go below the mouth before the pin carriage hits its stop. |
| pad_dx, pad_dy | mm | TBD (20.0, 0.0) | Pad centre minus mouth centre. Ink the mouth, touch it to tape on the bed at X1, Y1, then jog the pad's centre mark over the ring at X2, Y2: pad_dx = X1 - X2, pad_dy = Y1 - Y2. |
| pad_drop (p) | mm | TBD (0.4) | Pad face below the mouth. Cold, probe a flat plate with the pad (Z1), then with the mouth (Z2): p = Z1 - Z2. |
| pad_d | mm | 10.0 | Pad face diameter, for keep-out checks. |
| tube_od | mm | 6.4 | Guide tube outside diameter, for keep-out checks. |
| body_r | mm | TBD (39.0) | Radius around the mouth that covers the drum and its floor plate. |
| body_clearance | mm | TBD (11.0) | Height of the floor plate's underside above the mouth. |
| trip_overtravel (delta) | mm | TBD (0.0) | Travel from first contact to the trip. Jog the pad down onto paper until it drags (Zc), then probe (Zt): delta = Zc - Zt. |
| float_travel | mm | TBD (1.0) | Float lift left after the trip before a hard stop. |
| trip_force | g | TBD (650) | Trip force on a kitchen scale; for the part-stability warning, and the O-ring must let go of an insert well below it. |

**Process, tuned on test coupons**

| Variable | Unit | Default | Meaning |
|---|---|---|---|
| proud_after_hot (g) | mm | 1.1 | How proud the hot stage leaves the insert. Lower toward 0.6 (about 10% of Li) if the cold press stalls. |
| mouth_gap (h) | mm | 2.0 | Mouth height above the surface from line-up to withdraw. Keep it high enough that displaced plastic can't reach the mouth. |
| seat_gap (c) | mm | 0.3 | The feed stops with the insert's lower end this far above the surface. |
| seat_dwell | s | 2.0 | Hold after the feed, the insert on the hot pin just above the hole, so it heats through before the push. |
| insert_temp | °C | PLA 225, PETG 245, ABS/ASA 265 | By filament type from the G-code config, or print temperature + insert_temp_offset; a profile value overrides. |
| temp_window | °C | 5 | Allowed difference from insert_temp before the feed. |
| resist_wait | s | 2.0 | Wait after the float trips during the push, so the plastic can soften. |
| resist_retries | – | 3 | Waits allowed per insert before stopping it. |
| press_dwell | s | 3.0 | Hold after the press trips (2-5 s). |
| flush_tol | mm | 0.10 | Allowed press trip height above the probe trip. |
| press_guard | mm | 0.30 | A press trip further than this below the probe trip counts as overpressed. |
| surface_tol | mm | 0.50 | Allowed difference between the probed surface and z_top. |

**Motion**

| Variable | Unit | Default | Meaning |
|---|---|---|---|
| feed_step | mm | 0.5 | Pin travel between float checks in the feed (Klipper; RepRapFirmware feeds in one G38.3 move). |
| feed_speed | mm/s | 5.0 | Pin speed in the feed. |
| push_step | mm | 0.25 | Pin travel between float checks in the hot push. |
| push_speed | mm/s | 0.5 | Pin speed in the hot push. |
| withdraw_speed | mm/s | 2.0 | Pin speed back up to ready. |
| probe_start | mm | 2.0 | Pad face height above z_top where probing starts. |
| probe_speed | mm/s | 2.0 | Pad probe speed. |
| press_speed | mm/s | 1.0 | Cold press speed. |
| travel_lift | mm | 1.5 | Lift above the placed insert before the pad moves over it. |
| local_clear | mm | 3.0 | Mouth height above the surface for short moves near a hole. |
| safe_z_clear | mm | 5.0 | Clearance above the tallest printed point for moves between inserts. |
| xy_travel_speed | mm/s | 150 | Moves between inserts. |
| xy_local_speed | mm/s | 30 | Short moves near a hole. |
| z_travel_speed | mm/s | 10 | Z moves between inserts. |
| z_local_speed | mm/s | 5 | Z moves near a hole. |

**Behaviour and checks**

| Variable | Values | Default | Meaning |
|---|---|---|---|
| tool | T number | TBD (3) | The heat-set tool's index. |
| firmware | reprapfirmware, klipper | reprapfirmware | Emitter flavour. |
| supply | drum, hand | drum | Where inserts come from. hand: one loaded into the station pocket by hand per insert, at a prompt; no index. |
| drum_index | hand, motor | hand | How the drum turns. hand: one detent click by hand at a prompt after each insert, no drum stepper. motor: its own stepper. |
| magazine_capacity | pockets | 16 | Pockets in the drum. Passed to firmware, which indexes a motor drum by 360 / pockets. |
| timing | end_of_print, after_layer | after_layer | after_layer runs a block right after the layer that prints z_top. |
| preheat_lead | s | 120 | The preheat goes this long before each block, from Orca's time estimates. |
| preheat_layers | layers | 2 | Fallback lead when no time estimates are found. |
| on_proud | warn, pause | warn | Action when the press check fails. |
| mode | normal, rehearse, dry | normal | See "Modes". |
| rehearse_lift | mm | 10.0 | Extra height for every routine move in rehearse and dry mode. |
| hole_d_min, hole_d_max | mm | 3.90, 4.20 | Accepted hole diameters for M3 (nominal 4.0). |
| hole_extra_depth | mm | 1.0 | Blind holes at least this much deeper than Li. |
| min_wall | mm | 1.6 | Minimum wall around the hole. |
| min_contact_area, max_height_ratio | mm², – | TBD (100, 3) | Part-stability warning thresholds. |

**Derived, never typed (print them in the header)**

- feed = R - (Li - h + c): the pin from ready until the insert's lower end is c above the surface.

- push = Li - g + c: from there until the insert is g proud.

- stroke = feed + push = R + h - g: the pin's whole travel; assert it.

- feed_ticks = ceil(feed / feed_step); ticks = ceil(push / push_step) + resist_retries + 1 (Klipper's unrolled lines).

- During the push the pad face sits h - p above the surface; during the press the mouth sits p above it.

With the defaults: feed 22.5, push 4.9, stroke 27.4, feed_ticks 45, ticks 24.

**Validation: export refuses, naming the rule**

1.  0 \< p \< h, 0 \< g \< h and g \< Li.

2.  travel_lift \>= p + 0.3, so the pad clears the insert top as it moves over.

3.  local_clear \>= h, local_clear \>= g + 1.0 and local_clear - p \>= 1.0.

4.  feed_step and push_step \<= float_travel / 2.

5.  Every TBD set, in normal mode only.

6.  insert_temp at or below the firmware limit (290 °C).

7.  Per insert: hole diameter in range, depth at least Li + hole_extra_depth, wall at least min_wall, surface facing +Z within 0.5°, and no plastic in the hole (reuse the nut gate).

8.  Keep-out per insert, heights above z_top. With the mouth over the hole: nothing within body_r of the hole above h + body_clearance, nothing within tube_od / 2 of it above h, and nothing within pad_d / 2 of (x + pad_dx, y + pad_dy) above h - p. During the press: nothing within body_r of (x - pad_dx, y - pad_dy) above p + body_clearance, and nothing within tube_od / 2 of it above p. Report which side is blocked.

9.  With drum supply, inserts in the print at most magazine_capacity. Swapping drums mid-print is out of scope. A hand-fed tool has no limit.

10. The pin fits the tool: R - pilot_length \>= drum_top + 0.5 (the drum turns under the pilot at ready); h - g \<= pin_reach (the push takes the shoulder h - g below the mouth); Li - h + c \< R (the feed goes down, not up).

**Warning, export continues:** a part that may tip or slide under trip_force, judged by its bed contact area against its height.

## Modes

- **normal:** the whole routine, hot, with every TBD measured.

- **rehearse:** no heat, the pin and the drum never move, nothing touches the part. The probe takes s = z_top + rehearse_lift without probing; the press lowers the pad to s and dwells. The count doesn't change. Logged `rehearsed`.

- **dry:** like rehearse for heat, probe and press, but the pin feeds, pushes and withdraws and the drum indexes, all cold and raised by rehearse_lift. The count drops one per pocket used. Logged `dry run`. A dry feed pushes a loaded insert out of the tube: run it with an empty drum, or a tray under the tool.

The routine lines are the same in every mode, so a rehearsal or a dry run tests the real G-code. TBD values are allowed in rehearse and dry mode. `heatsetcore.bringup` writes an air test of COUNT inserts in either mode.

## The insertion routine

Every insert runs the same twelve steps. Bracketed names are the commands the G-code calls (RepRapFirmware macro, then Klipper command); heights after step 4 are above s.

1.  **Start** \[insert_start.g, HEATSET_INSERT_START\]: skip the insert if its object is cancelled or excluded. With drum supply, check stock of at least 1; with hand supply, ask for one insert in the station pocket. Check the pin heater within temp_window and the float reading open.

2.  **Travel:** mouth to z_safe, then XY to (x - pad_dx, y - pad_dy), putting the pad over the hole.

3.  **Approach:** mouth to z_top + probe_start + p, so the pad face is probe_start above z_top.

4.  **Probe** \[probe.g, HEATSET_PROBE\]: lower until the float trips. Store z_trip1 and s = z_trip1 + delta - p; refuse if abs(s - z_top) \> surface_tol.

5.  **Line up:** mouth to local_clear, XY to (x, y), then mouth to h.

6.  **Feed** \[feed.g; \_HS_FEED_START, \_HS_FEED_TICK, \_HS_FEED_END\]: the pin must be at A0. From here the station pocket counts as used. Drive A down by feed; the float must stay open. A trip means the pilot met something: the web between pockets (a missed index), a jam in the tube, or plastic over the hole. Stop the insert, naming how far in. Then hold seat_dwell, the insert c above the hole on the hot pin.

7.  **Hot push** \[push.g; \_HS_PUSH_START, \_HS_PUSH_TICK, \_HS_PUSH_END\]: drive A down by push, checking the float. A trip means the insert resists: wait resist_wait and go on, up to resist_retries times, then stop the insert. The insert ends g proud.

8.  **Withdraw** \[withdraw.g, HEATSET_WITHDRAW\]: A back to 0 at withdraw_speed. The pin comes up out of the insert, through the tube and the empty pocket, clear of the drum.

9.  **Index** \[index.g, HEATSET_INDEX\]: drum supply only, once the feed has started and the pin is at ready. drum_index hand: ask for one click forward and wait (RepRapFirmware: Turned or Stop the print; Klipper: pause, resume once turned). motor: turn the drum forward 360 / pockets. Skipped for hand supply and in rehearse mode.

10. **Lift and swap:** mouth to g + travel_lift, then XY to (x - pad_dx, y - pad_dy), the pad over the insert.

11. **Cold press** \[press.g, HEATSET_PRESS\]: lower until the float trips (z_trip2) and hold press_dwell. proud = z_trip2 - z_trip1; the pad drop and delta cancel. Over flush_tol runs on_proud; under -press_guard logs an overpress warning.

12. **Finish** \[insert_done.g, HEATSET_INSERT_DONE\]: mouth to local_clear; with drum supply and a started feed, count minus 1 and save it; log the index, key, XY, s - z_top, waits, proud and the outcome.

## Emitted G-code

The emitter writes a header after the start G-code, preheat lines, and one block per insertion time; nothing else in the file changes.

**Placement**

- **Header:** right after the slicer's start G-code. Every profile value and derived value as a comment, then the config and require commands.

- **Preheat:** goes preheat_lead seconds before each block, from Orca's per-layer time estimates; otherwise preheat_layers layer changes before.

- **Blocks:** end_of_print goes just before the end G-code. after_layer goes after the layer whose top is z_top, before the next ;LAYER_CHANGE; inserts on the same layer share a block.

- **Order** within a block: nearest neighbour, starting with the insert closest to the last toolhead position.

- **z_safe** for a block: the tallest printed Z so far plus safe_z_clear.

- **Numbers:** X, Y, Z and A with 3 decimals; F as a whole number in mm/min; firmware speeds in mm/s with 1 decimal.

**RepRapFirmware templates**

Value letters avoid G, M, N, T and P. Header:

```gcode
; HEATSET profile "{profile_name}" heatsetcore {version}
; {variable} = {value}   (one line per profile value, then the derived values)
M98 P"heatset/config.g" K"{insert_key}" H{tool} D{p} O{delta} U{surface_tol} W{temp_window} Q"{on_proud}" B"{mode}" L{rehearse_lift} S"{supply}" C{magazine_capacity} J"{drum_index}"
M98 P"heatset/require.g" K"{insert_key}" C{total_inserts} S{temp}
```

Preheat: `M98 P"heatset/preheat.g" S{temp}`. Block, with the insert part repeated for each insert:

```gcode
; HEATSET block {b}: {timing}, inserts={n}, key {insert_key}
M98 P"heatset/begin.g" K"{insert_key}" S{temp} Z{z_safe} C{n}
; insert {i}/{n} {object} X{x} Y{y} Ztop{z_top}
M98 P"heatset/insert_start.g" I{i} O"{object}" X{x} Y{y} Z{z_top}
G90
G0 Z{z_safe} F{z_travel_speed*60}
G0 X{x-pad_dx} Y{y-pad_dy} F{xy_travel_speed*60}
G0 Z{z_top+probe_start+p} F{z_local_speed*60}
M98 P"heatset/probe.g" V{probe_speed}
M98 P"heatset/z.g" H{local_clear} V{z_local_speed}
G0 X{x} Y{y} F{xy_local_speed*60}
M98 P"heatset/z.g" H{h} V{z_local_speed}
M98 P"heatset/feed.g" D{feed} V{feed_speed} W{seat_dwell}
M98 P"heatset/push.g" D{push} V{push_speed} W{resist_wait} C{resist_retries}
M98 P"heatset/withdraw.g" V{withdraw_speed}
M98 P"heatset/index.g"                    ; drum supply only
M98 P"heatset/z.g" H{g+travel_lift} V{z_local_speed}
G0 X{x-pad_dx} Y{y-pad_dy} F{xy_local_speed*60}
M98 P"heatset/press.g" V{press_speed} W{press_dwell} U{flush_tol} L{press_guard}
M98 P"heatset/z.g" H{local_clear} V{z_local_speed}
M98 P"heatset/insert_done.g"
M98 P"heatset/end.g"
```

**Klipper templates**

Header:

```gcode
; HEATSET profile "{profile_name}" heatsetcore {version}
; {variable} = {value}   (one line per profile value, then the derived values)
HEATSET_CONFIG KEY={insert_key} TOOL={tool} PAD_DROP={p} TRIP_OVERTRAVEL={delta} SURFACE_TOL={surface_tol} TEMP_WINDOW={temp_window} ON_PROUD={on_proud} MODE={mode} REHEARSE_LIFT={rehearse_lift} SUPPLY={supply} POCKETS={magazine_capacity} INDEX={drum_index}
HEATSET_REQUIRE KEY={insert_key} COUNT={total_inserts} TEMP={temp}
```

Preheat: `HEATSET_PREHEAT TEMP={temp}`. Block:

```gcode
; HEATSET block {b}: {timing}, inserts={n}, key {insert_key}
HEATSET_BEGIN KEY={insert_key} TEMP={temp} Z_SAFE={z_safe} COUNT={n}
; insert {i}/{n} {object} X{x} Y{y} Ztop{z_top}
HEATSET_INSERT_START INDEX={i} OBJECT={object} X={x} Y={y} Z_TOP={z_top}
G90
G0 Z{z_safe} F{z_travel_speed*60}
G0 X{x-pad_dx} Y{y-pad_dy} F{xy_travel_speed*60}
G0 Z{z_top+probe_start+p} F{z_local_speed*60}
HEATSET_PROBE SPEED={probe_speed}
HEATSET_Z HEIGHT={local_clear} SPEED={z_local_speed}
G0 X{x} Y{y} F{xy_local_speed*60}
HEATSET_Z HEIGHT={h} SPEED={z_local_speed}
_HS_FEED_START TOTAL={feed} STEP={feed_step} SPEED={feed_speed}
_HS_FEED_TICK            ; this line {feed_ticks} times
_HS_FEED_END DWELL={seat_dwell}
_HS_PUSH_START TOTAL={push} STEP={push_step} SPEED={push_speed} WAIT={resist_wait} MAXWAITS={resist_retries}
_HS_PUSH_TICK            ; this line {ticks} times
_HS_PUSH_END
HEATSET_WITHDRAW SPEED={withdraw_speed}
HEATSET_INDEX            ; drum supply only
HEATSET_Z HEIGHT={g+travel_lift} SPEED={z_local_speed}
G0 X{x-pad_dx} Y{y-pad_dy} F{xy_local_speed*60}
HEATSET_PRESS SPEED={press_speed} DWELL={press_dwell} TOL={flush_tol} GUARD={press_guard}
HEATSET_Z HEIGHT={local_clear} SPEED={z_local_speed}
HEATSET_INSERT_DONE
HEATSET_END
```

**Worked example (golden tests)**

Defaults, with the placeholder for every TBD; PETG at 245 °C; tool 3; drum supply, 16 pockets, turned by hand; one insert on object bracket_1 at X 120, Y 80, z_top 12.4; end_of_print; tallest printed point 12.4. Derived: feed 22.5, push 4.9, feed_ticks 45, ticks 24, z_safe 17.4. tests/data/heatset_golden_rrf.gcode:

```gcode
; HEATSET block 1: end_of_print, inserts=1, key M3x5.7
M98 P"heatset/begin.g" K"M3x5.7" S245 Z17.400 C1
; insert 1/1 bracket_1 X120.000 Y80.000 Ztop12.400
M98 P"heatset/insert_start.g" I1 O"bracket_1" X120.000 Y80.000 Z12.400
G90
G0 Z17.400 F600
G0 X100.000 Y80.000 F9000
G0 Z14.800 F300
M98 P"heatset/probe.g" V2.0
M98 P"heatset/z.g" H3.000 V5.0
G0 X120.000 Y80.000 F1800
M98 P"heatset/z.g" H2.000 V5.0
M98 P"heatset/feed.g" D22.500 V5.0 W2.0
M98 P"heatset/push.g" D4.900 V0.5 W2.0 C3
M98 P"heatset/withdraw.g" V2.0
M98 P"heatset/index.g"
M98 P"heatset/z.g" H2.600 V5.0
G0 X100.000 Y80.000 F1800
M98 P"heatset/press.g" V1.0 W3.0 U0.100 L0.300
M98 P"heatset/z.g" H3.000 V5.0
M98 P"heatset/insert_done.g"
M98 P"heatset/end.g"
```

tests/data/heatset_golden_klipper.gcode has the same moves, with \_HS_FEED_TICK on 45 lines and \_HS_PUSH_TICK on 24 lines in a row:

```gcode
HEATSET_Z HEIGHT=2.000 SPEED=5.0
_HS_FEED_START TOTAL=22.500 STEP=0.500 SPEED=5.0
_HS_FEED_TICK
_HS_FEED_END DWELL=2.0
_HS_PUSH_START TOTAL=4.900 STEP=0.250 SPEED=0.5 WAIT=2.0 MAXWAITS=3
_HS_PUSH_TICK
_HS_PUSH_END
HEATSET_WITHDRAW SPEED=2.0
HEATSET_INDEX
HEATSET_Z HEIGHT=2.600 SPEED=5.0
```

Heights above s in the example, for the routine-math tests. The shoulder is the pin's shoulder, the insert's top while it is on the pin:

| After step | Mouth (mm) | Pad face (mm) | Pin shoulder (mm) | Insert top (mm) |
|---|---|---|---|---|
| 5 Line up | 2.0 | 1.6 | 28.5 | in the drum |
| 6 Feed | 2.0 | 1.6 | 6.0 | 6.0 |
| 7 Hot push | 2.0 | 1.6 | 1.1 | 1.1 |
| 8 Withdraw | 2.0 | 1.6 | 28.5 | 1.1 |
| 10 Lift and swap | 2.6 | 2.2 | 29.1 | 1.1 |
| 11 Press trip, flush | 0.4 | 0.0 | 26.9 | 0.0 |

## Firmware commands

Every A and U move goes through a command, so firmware can apply limits and the modes; every command does nothing while the insert's skip flag is set.

| RepRapFirmware | Klipper | Parameters | What it does |
|---|---|---|---|
| config.g | HEATSET_CONFIG | key, tool, pad drop, overtravel, surface_tol, temp_window, on_proud, mode, rehearse_lift, supply, pockets, index | Checks the values against the limits and the printer (tool, pin, drum stepper for a motor drum, float) and keeps them for this print. |
| require.g | HEATSET_REQUIRE | key, count, temp | Before the first layer: right key loaded, stock at least count (drum supply, not in rehearse), temp within limits, pin and drum homed. |
| preheat.g | HEATSET_PREHEAT | temp | Sets the pin heater target without waiting. |
| begin.g | HEATSET_BEGIN | key, temp, z_safe, count | Saves state and the current tool, lifts to z_safe, selects the heat-set tool, puts the pin at ready (not in rehearse), waits for temp, checks stock. |
| insert_start.g | HEATSET_INSERT_START | index, object, x, y, z_top | Resets the insert's state; skips a cancelled object; checks stock or asks for a hand-loaded insert; checks temperature and the float open. |
| probe.g | HEATSET_PROBE | speed | Probes, stores z_trip1 and s, checks surface_tol. |
| z.g | HEATSET_Z | height, speed | Moves the mouth to s + height. |
| feed.g | \_HS_FEED_START, \_HS_FEED_TICK, \_HS_FEED_END | total, step, speed, dwell | Pin from A0 down by total, stopping the insert if the float trips; marks the pocket used; then dwells. RepRapFirmware: one `G38.3 K<probe> A..`. |
| push.g | \_HS_PUSH_START, \_HS_PUSH_TICK, \_HS_PUSH_END | total, step, speed, wait, retries | The hot push with its resist waits. RepRapFirmware: G38.3 moves with waits. |
| withdraw.g | HEATSET_WITHDRAW | speed | Pin back to A0. |
| index.g | HEATSET_INDEX | none | Only with drum supply, a started feed, the pin at A0 and not in rehearse: asks for one click (hand), or turns the drum 360 / pockets (motor). |
| press.g | HEATSET_PRESS | speed, dwell, tol, guard | Needs the float open; probes, dwells, computes proud and acts. |
| insert_done.g | HEATSET_INSERT_DONE | none | Counts the pocket out (drum supply, feed started), saves the count, logs the insert; clears skip. |
| end.g | HEATSET_END | none | Lifts to z_safe, returns to the saved tool, restores state. |

refill.g / HEATSET_REFILL set the key and the count after loading a drum. Bring-up checks: check_float.g, check_pin.g, check_drum.g and check_probe.g; HEATSET_CHECK_FLOAT, HEATSET_CHECK_PIN and HEATSET_CHECK_DRUM. Print G-code never calls them.

Klipper tick, run once per emitted line (the feed tick is the same with `blocked` meaning a stop, not a wait):

```text
_HS_PUSH_TICK:
  if skip or done: stop
  if printer.probe.last_query is triggered:      # float tripped: insert resists
      waits += 1
      if waits > MAXWAITS: abort("insert resists")
      else: G4 P{WAIT*1000}; QUERY_PROBE
  elif progress < TOTAL:
      d = min(STEP, TOTAL - progress)
      G91; G1 A{d} F{SPEED*60}; G90; M400; QUERY_PROBE
      progress += d
  else:
      done = true                                 # at target, float open
```

Klipper constraints to design around:

- **Render before run:** Klipper renders a macro's whole template before any of its lines run, so a macro can't read a result it causes. Do the action, then call a follow-up macro, which renders when it is called.

- **No loops on sensor results:** macros can't call themselves, directly or through another macro. That's why the emitter unrolls the feed and the push into tick lines.

- **PROBE has no travel limit:** if the float never trips, it runs to the Z axis minimum. Guards: QUERY_PROBE must read open first, probe speeds stay slow, and the wiring reads triggered when unplugged.

- **Axes:** hs_pin is registered as A for prints. hs_drum stays a manual_stepper; HEATSET_INDEX sets its position to 0 and moves it 360 / pockets, so its position never grows.

- **Abort:** raise the pin to A0 if it is down, set skip, lift straight up to z_safe (no parking), set the pin heater to standby, and pause with the base pause command and a message naming the insert and the reason.

## Failures and safety limits

Firmware decides what happens on a failure. The G-code only passes thresholds, and firmware limits cap anything it passes.

| Failure | Caught by | Action |
|---|---|---|
| Float reads tripped before a probe, feed or press | the float query | Stop the insert: stuck float or debris. |
| Probed surface off by more than surface_tol | probe | Stop before heat touches the part: part moved, warped or wrong layer. |
| Float trips during the feed | feed | Stop the insert, naming how far in: missed index, jam in the tube, or plastic over the hole. The pocket counts as used and the drum turns on. |
| Insert still resists after resist_retries waits | push | Stop the insert. |
| Insert proud by more than flush_tol after the press | press | on_proud: warn (log, LED amber) or pause. |
| Press trips more than press_guard below the probe | press | Warn: plastic too soft or delta wrong. |
| Stock short (drum supply) | require, begin, insert_start | Pause or ask for a refill; require catches it before printing starts. |
| Pin heater outside temp_window | begin, insert_start | Wait up to temp_settle, then pause. |
| Object cancelled or excluded | insert_start | Skip the insert and log it. |

Every stop raises the pin to A0 before the tool lifts, so the pin never drags a half-set insert. Once the feed has started, the station pocket counts as used even if the insert is then stopped. RepRapFirmware asks (go on without it, or stop the print); Klipper pauses and resume goes on without it.

Hard limits live in limits.g and \_HS_LIMITS in the printer config, never in G-code:

- Pin heater at most 290 °C.

- A at most 0.5 mm per Klipper tick, 40 mm per feed and 8 mm per push.

- Dwells and waits at most 10 s; probe and press speeds at most 5 mm/s.

- The drum's index speed.

- Routine commands refuse to run outside a begin to end pair; config, require and preheat are the exceptions.

## Open questions

- **Is the insert on the pin?** Nothing proves it. An empty pocket, or an insert the O-ring keeps when the pin goes through, gives a feed and push that meet no resistance and a press that finds no insert proud. A later check could compare the press trip with the probe trip, or add a sensor at the tube.

- **The force sensor.** This spec has the whole tool float on a preloaded spring and end stop, as one probe for the pad and for push resistance. The CAD work is weighing a spring on the pin carriage instead, with an optical sensor that sees full installation. If that wins, the feed and push checks read that sensor and the routine's float reads split in two.

- **O-ring push-out force** must stay well below trip_force, or the feed trips the float as the insert leaves its pocket. Measure it on the printed drum in dry runs.

- **Withdraw speed.** The pin must come out of a hot insert without pulling it back; withdraw_speed may need a pause before it, to let the plastic set.

- **Homing.** Homing the pin must not drive it into the drum, and homing a motor drum must happen with the pin at ready.

- **A hand-turned drum** relies on the person turning exactly one click. Two clicks skip a full pocket (an insert left behind); none leaves the pin over the empty pocket, so the next feed meets no insert and nothing catches it yet. If RepRapFirmware is stopped at the drum prompt, the pocket is counted but not turned: turn it before the next print.

## Tests and acceptance

Each milestone ends with its tests passing.

1.  **Profile:** schema 3 with defaults and TBD markers, the concept D migration, and a test that breaks each validation rule.

2.  **Routine math:** derived values, feed + push = stroke, the tick counts, and the heights table above.

3.  **Emitters:** header, block and insert templates for both firmwares; the worked example as golden files, byte for byte; rehearse and dry output differing only in the mode; hand supply without the index.

4.  **Placement:** header after the start G-code, the require count, preheat lead and fallback, end_of_print and after_layer blocks, nearest-neighbour order.

5.  **Checks:** hole size, depth and wall, facing +Z, no plastic in the hole, and the keep-out footprints.

6.  **Firmware macros:** every command, run on the emitted G-code in tests/rrf_sim.py and tests/klipper_sim.py: a normal print, rehearse and dry mode, a hand-fed tool, and every failure path.

7.  **Bring-up (manual):** check the float and the pin; a rehearse air test; a dry air test over 16 pockets, turning the drum by hand at each prompt, with an empty drum, then a loaded one over a tray; measure and fill every TBD; then single inserts into flat coupons, tuning g, h and c.

Done means:

- Export refuses with a readable message for any failed rule, or any TBD left in normal mode.

- Every number in the emitted G-code traces to the profile, the model or a formula here; templates hold no other numbers.

- The worked-example golden files match.

- On the printer, a dry run turns the drum a whole turn with every feed clean, and a coupon insert ends within flush_tol with its log line.
