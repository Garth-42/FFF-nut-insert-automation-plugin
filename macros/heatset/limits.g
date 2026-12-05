; heatset/limits.g: the printer's hard limits for the heat-set tool, and its wiring.
;
; Edit the values here, never in G-code. The G-code passes thresholds and these cap them
; (docs/HEATSET_GCODE_SPEC.md, "Failures and safety limits"). heatset/init.g runs this
; file at start-up; run it again after an edit:  M98 P"heatset/limits.g"

set global.hs_max_temp = 290.0     ; C: the pin heater at most. Keep its M143 limit at or below it
set global.hs_max_feed = 40.0      ; mm of axis A in one feed, ready down to the seat
set global.hs_max_push = 8.0       ; mm of axis A in one hot push
set global.hs_max_wait = 10.0      ; s: any dwell or wait the G-code asks for
set global.hs_max_speed = 5.0      ; mm/s: probe and press speeds
set global.hs_temp_settle = 60     ; s to reach the insert temperature before asking what to do
set global.hs_probe = 1            ; TBD: the float's probe number, as in M558 K<n>
set global.hs_lift_feed = 600      ; mm/min: lifts and pin returns the macros make on their own
set global.hs_drum_feed = 1800     ; deg/min: axis U (the drum, rotational, in degrees) in one index
