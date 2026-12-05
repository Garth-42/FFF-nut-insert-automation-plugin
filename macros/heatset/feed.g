; heatset/feed.g: HEATSET_FEED, step 6: carry the insert down the guide tube.
;
;   M98 P"heatset/feed.g" D<feed> V<feed_speed> W<seat_dwell>
;
; From ready (A0) lowers the pin D with G38.3, so it stops if the float trips: its pilot
; spears the insert in the station pocket, the shoulder pushes it out of the O-ring and
; down the tube, and the insert stops seat_gap above the surface. Nothing should resist,
; so a trip means the pin met something: a missed index (the pilot on the web between
; pockets), an insert jammed in the tube, or plastic over the hole. Then holds W seconds
; while the insert heats on the pin. Rehearse mode never moves A; a dry run does, in the air.

if !global.hs_in_block
  abort "heatset/feed.g: outside a heatset/begin.g to heatset/end.g block"
if global.hs_skip
  M99
if global.hs_mode == "rehearse"
  echo "heatset: insert " ^ global.hs_index ^ ", rehearse: feed of " ^ param.D ^ " mm left out"
  M99
if param.D <= 0 || param.D > global.hs_max_feed
  M98 P"heatset/fail.g" S{"a feed of " ^ param.D ^ " mm is over the limit of " ^ global.hs_max_feed ^ " mm"}
  M99

var k = global.hs_probe
var a = global.hs_a
M400
if abs(move.axes[var.a].userPosition) > 0.001
  M98 P"heatset/fail.g" S{"the pin is at A" ^ move.axes[var.a].userPosition ^ ", not ready (A0), before the feed"}
  M99
if param.D > move.axes[var.a].max
  M98 P"heatset/fail.g" S"the feed would pass the pin's reach (axis A maximum)"
  M99
if sensors.probes[var.k].value[0] >= sensors.probes[var.k].threshold
  M98 P"heatset/fail.g" S"the float reads tripped before the feed: stuck float or debris"
  M99

set global.hs_fed = true
G38.3 K{var.k} A{param.D} F{param.V * 60}
M400
var got = move.axes[var.a].userPosition
if abs(var.got - param.D) >= 0.001
  M98 P"heatset/fail.g" S{"the pin met something " ^ var.got ^ " mm into a " ^ param.D ^ " mm feed: missed index, jam in the tube, or plastic over the hole"}
  M99
G4 S{min(param.W, global.hs_max_wait)}
