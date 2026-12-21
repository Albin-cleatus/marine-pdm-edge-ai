# Run from the repository root with Vivado, part XC7A35T-1CPG236C.
set out build/basys3
file mkdir $out
file delete -force $out/basys3_top.bit
set rom fpga/basys3/samples.mem
if {![file isfile $rom]} { error "Missing ROM: $rom" }
set f [open $rom r]
set words [split [string trim [read $f]] "\n"]
close $f
if {[llength $words] != 3200} { error "Expected 3200 ROM samples" }
foreach word $words {
    if {![regexp {^[0-9a-fA-F]{4}$} [string trim $word]]} { error "Malformed ROM word" }
}
if {[string trim [lindex $words 400]] ne "8000"} { error "Negative rail fixture missing" }
set_msg_config -id {Synth 8-4445} -new_severity ERROR
read_verilog {fpga/rtl/vibration_stats.v fpga/basys3/vibration_expected.v fpga/basys3/basys3_top.v}
read_mem $rom
read_xdc fpga/basys3/basys3.xdc
synth_design -part xc7a35tcpg236-1 -top basys3_top
opt_design
place_design
route_design
report_utilization -file $out/utilization.rpt
report_timing_summary -file $out/timing.rpt
report_drc -file $out/drc.rpt
foreach type {max min} {
    set paths [get_timing_paths -max_paths 1 -delay_type $type]
    if {[llength $paths] == 0} { error "No $type timing paths" }
    set slack [get_property SLACK [lindex $paths 0]]
    if {$slack < 0} { error "Negative $type slack; no bitstream written" }
}
write_bitstream -force $out/basys3_top.bit
