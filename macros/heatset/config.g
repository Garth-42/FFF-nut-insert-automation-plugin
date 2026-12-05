; heatset/config.g: HEATSET_CONFIG, the first heat-set line of a print (in its header).
;
;   M98 P"heatset/config.g" K"<insert_key>" H<tool> D<pad_drop> O<trip_overtravel>
;       U<surface_tol> W<temp_window> Q"<on_proud>" B"<mode>" L<rehearse_lift> S"<supply>" C<pockets> J"<index>"
;
; S is where the inserts come from: "drum", the 16-pocket drum, or "hand", one insert
; loaded into the station pocket by hand before each insert. C is the pockets in the drum.
; J is how the drum turns: "hand", by you, one detent click at a prompt, or "motor", axis U
; turning 360 / C degrees. Left out, it is "motor". B "dry" runs the pin and the
; drum as a print does, with no heat and every height raised as in rehearse mode.
;
; Checks the values against the printer and keeps them for this print. Anything wrong
; ends the print here, before anything is printed. Not to be confused with /sys/config.g:
; this file lives in /sys/heatset/.

if !exists(global.hs_ready)
  abort "heatset: add M98 P""heatset/init.g"" to the end of /sys/config.g, then restart"
if !exists(param.K) || !exists(param.H) || !exists(param.D) || !exists(param.O) || !exists(param.U)
  abort "heatset/config.g: K, H, D, O and U are required"
if !exists(param.W) || !exists(param.Q) || !exists(param.B) || !exists(param.L) || !exists(param.S)
  abort "heatset/config.g: W, Q, B, L and S are required"
if param.S != "drum" && param.S != "hand"
  abort "heatset/config.g: S (supply) must be drum or hand"
var index = "motor"
if exists(param.J)
  set var.index = param.J
if var.index != "hand" && var.index != "motor"
  abort "heatset/config.g: J (index) must be hand or motor"
if param.B != "normal" && param.B != "rehearse" && param.B != "dry"
  abort "heatset/config.g: B (mode) must be normal, rehearse or dry"
if !exists(param.C) || param.C < 1
  abort "heatset/config.g: C, the pockets in the drum, must be 1 or more"
if param.Q != "warn" && param.Q != "pause"
  abort "heatset/config.g: Q (on_proud) must be warn or pause"
if param.D <= 0 || param.O < 0 || param.U <= 0 || param.W <= 0 || param.L < 0
  abort "heatset/config.g: D, U and W must be more than 0, O and L 0 or more"
if !exists(tools[param.H])
  abort "heatset/config.g: tool " ^ param.H ^ " is not defined (M563)"
if tools[param.H] == null
  abort "heatset/config.g: tool " ^ param.H ^ " is not defined (M563)"
if #tools[param.H].heaters < 1
  abort "heatset/config.g: tool " ^ param.H ^ " has no heater for the pin"
if global.hs_a < 0
  abort "heatset/config.g: there is no axis A for the pin (M584)"
if param.S == "drum" && var.index == "motor" && global.hs_u < 0
  abort "heatset/config.g: there is no axis U for the drum (M584). Use index hand or supply hand without one"
if !exists(sensors.probes[global.hs_probe])
  abort "heatset/config.g: probe " ^ global.hs_probe ^ ", the float in heatset/limits.g, is not defined"
if sensors.probes[global.hs_probe] == null
  abort "heatset/config.g: probe " ^ global.hs_probe ^ ", the float in heatset/limits.g, is not defined"

set global.hs_key = param.K
set global.hs_tool = param.H
set global.hs_pad_drop = param.D
set global.hs_overtravel = param.O
set global.hs_surface_tol = param.U
set global.hs_temp_window = param.W
set global.hs_on_proud = param.Q
set global.hs_mode = param.B
set global.hs_rehearse_lift = param.L
set global.hs_supply = param.S
set global.hs_pockets = param.C
set global.hs_turn = var.index
set global.hs_temp = 0.0
set global.hs_left = 0
set global.hs_print_skip = false
set global.hs_in_block = false
set global.hs_block_skip = false
set global.hs_skip = false
set global.hs_configured = true
if param.S == "drum"
  echo "heatset: " ^ param.B ^ " mode, key " ^ param.K ^ ", tool " ^ param.H ^ ", inserts from the drum, turned by " ^ var.index
else
  echo "heatset: " ^ param.B ^ " mode, key " ^ param.K ^ ", tool " ^ param.H ^ ", inserts loaded by hand"
