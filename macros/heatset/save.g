; heatset/save.g: keep the drum count across restarts.
;
; Writes /sys/heatset/count.g, which heatset/init.g reads at start-up: how many full
; pockets are left and which key they hold.

echo >"heatset/count.g" "; written by heatset/save.g: the heat-set drum, read by heatset/init.g"
echo >>"heatset/count.g" "set global.hs_count = " ^ global.hs_count
echo >>"heatset/count.g" "set global.hs_loaded_key = """ ^ global.hs_loaded_key ^ """"
