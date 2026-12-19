read_db /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/pnr/soc_top_cts.odb
read_liberty /home/ubuntu/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
set_dont_use {sky130_fd_sc_hd__lpflow_*}
set_dont_use {sky130_fd_sc_hd__probe*}
set_cmd_units -time ns -capacitance pF
create_clock -name clk_i -period 20.0 [get_ports clk_i]
set_routing_layers -signal met1-met5
global_route -verbose -congestion_iterations 300 -congestion_report_file /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/pnr_probe/diag5_cong.rpt
puts "DIAG_DONE"
