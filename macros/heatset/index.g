; heatset/index.g: HEATSET_INDEX, step 9: turn the drum one pocket.
;
;   M98 P"heatset/index.g"
;
; Turns the drum (axis U, in degrees) on by 360 / the pockets in the drum, always forward,
; bringing the next full pocket over the guide tube. It runs whenever this insert's feed emptied the station
; pocket, even if the insert then failed, so the next insert never meets an empty pocket.
; The pin must be at ready, its pilot clear of the drum. Only a drum-fed tool calls it;
; rehearse mode does not turn the drum.

if !global.hs_in_block
  abort "heatset/index.g: outside a heatset/begin.g to heatset/end.g block"
if !global.hs_fed || global.hs_supply != "drum" || global.hs_mode == "rehearse"
  M99
M400
if move.axes[global.hs_a].userPosition > 0.001
  M98 P"heatset/fail.g" S{"the pin is at A" ^ move.axes[global.hs_a].userPosition ^ ", not clear of the drum, before the index"}
  M99
G91
G1 U{360 / global.hs_pockets} F{global.hs_drum_feed}
G90
