; heatset/withdraw.g: HEATSET_WITHDRAW, step 8: the pin back up to ready.
;
;   M98 P"heatset/withdraw.g" V<withdraw_speed>
;
; Raises the pin to ready (A0) at V mm/s: the pilot slides out of the pressed insert and
; up through the empty station pocket until it clears the drum. Rehearse mode never moves
; A. After a failure heatset/fail.g has already raised it.

if !global.hs_in_block
  abort "heatset/withdraw.g: outside a heatset/begin.g to heatset/end.g block"
if global.hs_skip || global.hs_mode == "rehearse"
  M99
M400
G90
G1 A0 F{param.V * 60}
