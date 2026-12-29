# V2 OOC Step 1: synth + opt + place + route + routed funcsim (combinational)
set name     [lindex $argv 0]
set rtl_dir  [file normalize [lindex $argv 1]]
set out_dir  [file normalize [lindex $argv 2]]
set part_name xcvu065-ffvc1517-3-e
set_param general.maxThreads 4

file mkdir $out_dir
read_verilog [glob $rtl_dir/*.v]
synth_design -top top -part $part_name -mode out_of_context
opt_design
place_design
route_design

report_utilization -file $out_dir/${name}_ooc_utilization.rpt
report_timing -delay_type max -from [all_inputs] -to [all_outputs] -max_paths 10 -file $out_dir/${name}_ooc_timing.rpt
write_checkpoint -force $out_dir/${name}_ooc_routed.dcp
write_verilog -mode funcsim -force $out_dir/${name}_funcsim.v
puts "V2_STEP1_DONE: $name"
exit
