# Extract physical FPGA implementation details from an existing routed DCP (read-only)
set name    [lindex $argv 0]
set dcp     [file normalize [lindex $argv 1]]
set out_dir [file normalize [lindex $argv 2]]
set_param general.maxThreads 4

file mkdir $out_dir
open_checkpoint $dcp
report_utilization -file $out_dir/${name}_phys_util.rpt
report_high_fanout_nets -max_nets 10 -load_types -file $out_dir/${name}_high_fanout.rpt
report_design_analysis -timing -congestion -logic_level_distribution -file $out_dir/${name}_design_analysis.rpt
puts "PHYS_DONE: $name"
exit
