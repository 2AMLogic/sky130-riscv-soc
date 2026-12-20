read_db /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/pnr_probe/out/soc_top_floorplan.odb
read_liberty /home/ubuntu/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
set_dont_use {sky130_fd_sc_hd__lpflow_*}
set_dont_use {sky130_fd_sc_hd__probe*}
set_cmd_units -time ns -capacitance pF
create_clock -name clk_i -period 20.0 [get_ports clk_i]
place_pins -hor_layers met3 -ver_layers met2
set_wire_rc -layer met2
global_placement -density 0.45 -routability_driven -timing_driven -random_seed 1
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
puts "===KLT_SETUP_VIOLATIONS_BEGIN==="
report_check_types -max_delay -recovery -clock_gating_setup -violators -format end
puts "===KLT_SETUP_VIOLATIONS_END==="
puts "===KLT_HOLD_VIOLATIONS_BEGIN==="
report_check_types -min_delay -removal -clock_gating_hold -violators -format end
puts "===KLT_HOLD_VIOLATIONS_END==="
write_def /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/pnr_probe/out/soc_top.place.def
write_db /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/pnr_probe/out/soc_top_place.odb
