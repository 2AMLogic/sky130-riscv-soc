read_db /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/pnr/soc_top_floorplan.odb
read_liberty /home/ubuntu/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
set_dont_use {sky130_fd_sc_hd__lpflow_*}
set_dont_use {sky130_fd_sc_hd__probe*}
set_cmd_units -time ns -capacitance pF
set klt_root [get_ports -quiet clk_i]
if {[llength $klt_root] != 1 || ![string equal [get_full_name $klt_root] clk_i]} {
    error [format {cannot resolve clock port '%s'} clk_i]
}
create_clock -name clk_i -period 20.0 $klt_root
place_pins -hor_layers met3 -ver_layers met2
set_wire_rc -layer met2
global_placement -density 0.35 -routability_driven -timing_driven -random_seed 1
estimate_parasitics -placement
repair_design
repair_timing
detailed_placement
report_worst_slack_metric -setup
report_tns_metric -setup
report_worst_slack_metric -hold
report_design_area_metrics
report_fmax_metric
report_power_metric
set klt_roots [dict create]
foreach clk [all_clocks] {dict set klt_roots [get_name $clk] $clk}
foreach port [list clk_i] {
    set clk [dict get $klt_roots $port]
    set key [binary encode hex [encoding convertto utf-8 $port]]
    utl::metric_float clock__period_ns__$key [get_property $clk period]
    utl::metric_integer clock__registers__$key [llength [all_registers -clock $clk]]
}
puts "===KLT_SETUP_VIOLATIONS_BEGIN==="
report_check_types -max_delay -recovery -clock_gating_setup -violators -format end
puts "===KLT_SETUP_VIOLATIONS_END==="
puts "===KLT_HOLD_VIOLATIONS_BEGIN==="
report_check_types -min_delay -removal -clock_gating_hold -violators -format end
puts "===KLT_HOLD_VIOLATIONS_END==="
write_def /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/pnr/soc_top.place.def
write_db /home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z/repo/build/pnr/soc_top_place.odb
