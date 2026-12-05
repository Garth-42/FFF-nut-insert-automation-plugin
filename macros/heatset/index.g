; heatset/index.g: HEATSET_INDEX, step 9: turn the drum one pocket.
;
;   M98 P"heatset/index.g"
;
; Turns the drum on one pocket, always forward, bringing the next full pocket over the guide tube. It runs whenever this insert's feed emptied the station
; pocket, even if the insert then failed, so the next insert never meets an empty pocket.
; The pin must be at ready, its pilot clear of the drum. Only a drum-fed tool calls it;
; rehearse mode does not turn the drum. With index "motor", axis U (in degrees) turns
; 360 / the pockets in the drum. With index "hand", it asks you to turn the drum one detent
; click and waits.

if !global.hs_in_block
  abort "heatset/index.g: outside a heatset/begin.g to heatset/end.g block"
if !global.hs_fed || global.hs_supply != "drum" || global.hs_mode == "rehearse"
  M99
M400
if move.axes[global.hs_a].userPosition > 0.001
  M98 P"heatset/fail.g" S{"the pin is at A" ^ move.axes[global.hs_a].userPosition ^ ", not clear of the drum, before the index"}
  M99
if global.hs_turn == "hand"
  M291 R"Heat-set drum" P{"Turn the drum one click on, to the next pocket, then go on. Insert " ^ global.hs_index ^ " is done with its pocket."} S4 K{"Turned","Stop the print"}
  if input == 1
    set global.hs_count = max(0, global.hs_count - 1)
    M98 P"heatset/save.g"
    M98 P"heatset/stop.g" S"stopped at the drum prompt. The station pocket is empty: turn the drum one click before the next print"
  M99
G91
G1 U{360 / global.hs_pockets} F{global.hs_drum_feed}
G90
