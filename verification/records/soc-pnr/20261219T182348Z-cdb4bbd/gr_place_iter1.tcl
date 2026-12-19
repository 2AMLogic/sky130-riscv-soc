read_db /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/pnr_probe/out/soc_top_place.odb
read_liberty /home/ubuntu/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib
set_cmd_units -time ns -capacitance pF
create_clock -name clk_i -period 20.0 [get_ports clk_i]
set_wire_rc -layer met2
set_routing_layers -signal met1-met5
if {[catch {set g [ord::get_db_grid]} err]} { puts "DIAG get_db_grid: $err" } else { puts "DIAG grid=$g"; foreach m {getGridPointX getGridPointY getGridXSize getGridYSize getX getY getDX getDY} { if {[catch {$g $m 100} r]} { puts "DIAG $m -> err [string range $r 0 80]" } else { puts "DIAG $m -> $r" } } }
global_route -verbose -congestion_iterations 1 -congestion_report_file /home/ubuntu/GitHub/sky130-riscv-soc/.loom/worktrees/issue-37/build/pnr_probe/diag_cong.rpt
if {[catch {set g [ord::get_db_grid]} err]} { puts "DIAG2 get_db_grid: $err" } else { foreach m {getGridPointX getGridPointY getGridXSize getGridYSize} { if {[catch {$g $m 100} r]} { puts "DIAG2 $m -> err [string range $r 0 80]" } else { puts "DIAG2 $m 100 -> $r" } } ; foreach i {0 1 2 3 282 283} { foreach m {getGridPointX getGridPointY} { catch {puts "DIAG2 $m $i -> [$g $m $i]"} } } }
puts "DIAG_DONE"
