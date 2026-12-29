# V2 OOC Step 1 (2-stage pipelined): synth + opt + place + route with create_clock
set name     [lindex $argv 0]
set rtl_dir  [file normalize [lindex $argv 1]]
set out_dir  [file normalize [lindex $argv 2]]
set clk_ns   [lindex $argv 3]
set part_name xcvu065-ffvc1517-3-e
set_param general.maxThreads 4

file mkdir $out_dir
read_verilog [glob $rtl_dir/*.v]
synth_design -top top -part $part_name -mode out_of_context
create_clock -period $clk_ns -name clk [get_ports clk]
opt_design
place_design
route_design

report_utilization -file $out_dir/${name}_ooc_utilization.rpt
report_timing_summary -file $out_dir/${name}_ooc_timing_summary.rpt
report_timing -delay_type max -max_paths 10 -file $out_dir/${name}_ooc_timing.rpt
write_checkpoint -force $out_dir/${name}_ooc_routed.dcp
write_verilog -mode funcsim -force $out_dir/${name}_funcsim.v
puts "V2_PIPE_STEP1_DONE: $name"
exit
