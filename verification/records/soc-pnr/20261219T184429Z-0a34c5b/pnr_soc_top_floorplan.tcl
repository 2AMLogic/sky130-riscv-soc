read_liberty /home/ubuntu/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
read_lef /home/ubuntu/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__nom.tlef
read_lef /home/ubuntu/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/lef/sky130_fd_sc_hd.lef
read_lef /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef
read_lef /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef
read_lef /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef
read_lef /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef
read_lef /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef
read_lef /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef
read_lef /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef
read_lef /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef
read_verilog /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/netlist/soc_top_synth.v
link_design soc_top
set_cmd_units -time ns -capacitance pF
create_clock -name clk_i -period 20.0 [get_ports clk_i]
initialize_floorplan -die_area {0 0 1950 1950} -core_area {10 10 1940 1940} -site unithd
place_macro -macro_name {u_fabric/g_isram_1rw1r.u_isram/g_bank\[0\].u_macro} -location {20.7 20.7} -orientation R180 -exact
place_macro -macro_name {u_fabric/g_isram_1rw1r.u_isram/g_bank\[1\].u_macro} -location {20.7 510.6} -orientation MY -exact
place_macro -macro_name {u_fabric/g_isram_1rw1r.u_isram/g_bank\[2\].u_macro} -location {20.7 1007.4} -orientation R180 -exact
place_macro -macro_name {u_fabric/g_isram_1rw1r.u_isram/g_bank\[3\].u_macro} -location {20.7 1504.2} -orientation MY -exact
place_macro -macro_name {u_fabric/u_dsram/g_bank\[0\].u_macro} -location {1255.8 20.7} -orientation MX -exact
place_macro -macro_name {u_fabric/u_dsram/g_bank\[1\].u_macro} -location {1255.8 510.6} -orientation R0 -exact
place_macro -macro_name {u_fabric/u_dsram/g_bank\[2\].u_macro} -location {1255.8 1007.4} -orientation MX -exact
place_macro -macro_name {u_fabric/u_dsram/g_bank\[3\].u_macro} -location {1255.8 1504.2} -orientation R0 -exact
create_blockage -region {13.799999999999999 13.799999999999999 710.7 444.14}
create_blockage -region {13.799999999999999 503.70000000000005 710.7 934.0400000000001}
create_blockage -region {13.799999999999999 1000.5 710.7 1430.8400000000001}
create_blockage -region {13.799999999999999 1497.3 710.7 1927.64}
create_blockage -region {1248.8999999999999 13.799999999999999 1945.8000000000002 444.14}
create_blockage -region {1248.8999999999999 503.70000000000005 1945.8000000000002 934.0400000000001}
create_blockage -region {1248.8999999999999 1000.5 1945.8000000000002 1430.8400000000001}
create_blockage -region {1248.8999999999999 1497.3 1945.8000000000002 1927.64}
make_tracks
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1
add_global_connection -net {VDD} -inst_pattern {.*} -pin_pattern {^VDD$} -power
add_global_connection -net {VDD} -inst_pattern {.*} -pin_pattern {^VDDPE$}
add_global_connection -net {VDD} -inst_pattern {.*} -pin_pattern {^VDDCE$}
add_global_connection -net {VDD} -inst_pattern {.*} -pin_pattern {VPWR}
add_global_connection -net {VDD} -inst_pattern {.*} -pin_pattern {VPB}
add_global_connection -net {VDD} -inst_pattern {.*} -pin_pattern {^vccd1$}
add_global_connection -net {VSS} -inst_pattern {.*} -pin_pattern {^VSS$} -ground
add_global_connection -net {VSS} -inst_pattern {.*} -pin_pattern {^VSSE$}
add_global_connection -net {VSS} -inst_pattern {.*} -pin_pattern {VGND}
add_global_connection -net {VSS} -inst_pattern {.*} -pin_pattern {VNB}
add_global_connection -net {VSS} -inst_pattern {.*} -pin_pattern {^vssd1$}
global_connect
set_voltage_domain -name {CORE} -power {VDD} -ground {VSS}
define_pdn_grid -name {grid} -voltage_domains {CORE} -pins {met5}
add_pdn_stripe -grid {grid} -layer {met1} -width {0.48} -pitch {5.44} -offset {0.0} -followpins
add_pdn_stripe -grid {grid} -layer {met4} -width {1.6} -pitch {27.14} -offset {13.57}
add_pdn_stripe -grid {grid} -layer {met5} -width {1.6} -pitch {27.2} -offset {13.6}
add_pdn_connect -grid {grid} -layers {met1 met4}
add_pdn_connect -grid {grid} -layers {met4 met5}
define_pdn_grid -macro -name {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[0\].u_macro} -voltage_domains {CORE} -instances {u_fabric/g_isram_1rw1r.u_isram/g_bank\\\\\\[0\\\\\\].u_macro} -halo {2.0 2.0 2.0 2.0} -grid_over_boundary
add_pdn_connect -grid {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[0\].u_macro} -layers {met4 met5}
add_pdn_connect -grid {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[0\].u_macro} -layers {met3 met4}
define_pdn_grid -macro -name {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[1\].u_macro} -voltage_domains {CORE} -instances {u_fabric/g_isram_1rw1r.u_isram/g_bank\\\\\\[1\\\\\\].u_macro} -halo {2.0 2.0 2.0 2.0} -grid_over_boundary
add_pdn_connect -grid {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[1\].u_macro} -layers {met4 met5}
add_pdn_connect -grid {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[1\].u_macro} -layers {met3 met4}
define_pdn_grid -macro -name {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[2\].u_macro} -voltage_domains {CORE} -instances {u_fabric/g_isram_1rw1r.u_isram/g_bank\\\\\\[2\\\\\\].u_macro} -halo {2.0 2.0 2.0 2.0} -grid_over_boundary
add_pdn_connect -grid {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[2\].u_macro} -layers {met4 met5}
add_pdn_connect -grid {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[2\].u_macro} -layers {met3 met4}
define_pdn_grid -macro -name {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[3\].u_macro} -voltage_domains {CORE} -instances {u_fabric/g_isram_1rw1r.u_isram/g_bank\\\\\\[3\\\\\\].u_macro} -halo {2.0 2.0 2.0 2.0} -grid_over_boundary
add_pdn_connect -grid {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[3\].u_macro} -layers {met4 met5}
add_pdn_connect -grid {macro_u_fabric/g_isram_1rw1r.u_isram/g_bank\[3\].u_macro} -layers {met3 met4}
define_pdn_grid -macro -name {macro_u_fabric/u_dsram/g_bank\[0\].u_macro} -voltage_domains {CORE} -instances {u_fabric/u_dsram/g_bank\\\\\\[0\\\\\\].u_macro} -halo {2.0 2.0 2.0 2.0} -grid_over_boundary
add_pdn_connect -grid {macro_u_fabric/u_dsram/g_bank\[0\].u_macro} -layers {met4 met5}
add_pdn_connect -grid {macro_u_fabric/u_dsram/g_bank\[0\].u_macro} -layers {met3 met4}
define_pdn_grid -macro -name {macro_u_fabric/u_dsram/g_bank\[1\].u_macro} -voltage_domains {CORE} -instances {u_fabric/u_dsram/g_bank\\\\\\[1\\\\\\].u_macro} -halo {2.0 2.0 2.0 2.0} -grid_over_boundary
add_pdn_connect -grid {macro_u_fabric/u_dsram/g_bank\[1\].u_macro} -layers {met4 met5}
add_pdn_connect -grid {macro_u_fabric/u_dsram/g_bank\[1\].u_macro} -layers {met3 met4}
define_pdn_grid -macro -name {macro_u_fabric/u_dsram/g_bank\[2\].u_macro} -voltage_domains {CORE} -instances {u_fabric/u_dsram/g_bank\\\\\\[2\\\\\\].u_macro} -halo {2.0 2.0 2.0 2.0} -grid_over_boundary
add_pdn_connect -grid {macro_u_fabric/u_dsram/g_bank\[2\].u_macro} -layers {met4 met5}
add_pdn_connect -grid {macro_u_fabric/u_dsram/g_bank\[2\].u_macro} -layers {met3 met4}
define_pdn_grid -macro -name {macro_u_fabric/u_dsram/g_bank\[3\].u_macro} -voltage_domains {CORE} -instances {u_fabric/u_dsram/g_bank\\\\\\[3\\\\\\].u_macro} -halo {2.0 2.0 2.0 2.0} -grid_over_boundary
add_pdn_connect -grid {macro_u_fabric/u_dsram/g_bank\[3\].u_macro} -layers {met4 met5}
add_pdn_connect -grid {macro_u_fabric/u_dsram/g_bank\[3\].u_macro} -layers {met3 met4}
pdngen
report_worst_slack_metric -setup
report_tns_metric -setup
report_worst_slack_metric -hold
report_design_area_metrics
write_db /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/pnr/soc_top_floorplan.odb
