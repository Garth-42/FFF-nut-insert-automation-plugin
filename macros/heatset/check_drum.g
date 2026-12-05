; heatset/check_drum.g: bring-up: turn the drum (axis U) on by whole pockets.
;
;   M98 P"heatset/check_drum.g" C1
;
; C: pockets to turn (default 1). K: pockets in the drum (default 16; the profile's
; magazine_capacity). Asks before it moves, and refuses unless the pin is at ready (A0),
; its pilot clear of the drum. Watch that each pocket stops centred over the guide tube: if
; not, correct the axis U steps per degree (M92). The drum count does not change.

if !exists(global.hs_ready)
  abort "heatset/check_drum.g: run heatset/init.g first, from config.g"
if global.hs_u < 0 || global.hs_a < 0
  abort "heatset/check_drum.g: needs axis A for the pin and axis U for the drum (M584)"
if !move.axes[global.hs_u].homed || !move.axes[global.hs_a].homed
  abort "heatset/check_drum.g: home the pin (axis A) and the drum (axis U) first"

var c = 1
if exists(param.C)
  set var.c = param.C
var n = 16
if exists(param.K)
  set var.n = param.K
if var.n < 1 || var.c < 1 || var.c > var.n
  abort "heatset/check_drum.g: K must be 1 or more, and C 1 to K"
M400
if move.axes[global.hs_a].userPosition > 0.001
  abort "heatset/check_drum.g: put the pin at ready (G1 A0) first"
M291 R"Drum check" P{"Turns the drum " ^ var.c ^ " pocket(s). Go?"} S4 K{"Turn","Cancel"}
if input == 1
  M99

var start = move.axes[global.hs_u].userPosition
G91
while iterations < var.c
  G1 U{360 / var.n} F{global.hs_drum_feed}
  M400
  G4 P500
G90
echo "heatset drum: U " ^ var.start ^ " to " ^ move.axes[global.hs_u].userPosition ^ ", " ^ var.c ^ " pocket(s)"
