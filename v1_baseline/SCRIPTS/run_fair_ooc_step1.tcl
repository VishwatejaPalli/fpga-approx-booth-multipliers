# Step 1: Out-of-context synth + opt + place + route + funcsim netlist
set proj_name [lindex $argv 0]
set root_dir  [file normalize [lindex $argv 1]]
set part_name xcvu065-ffvc1517-3-e
set_param general.maxThreads 4

set out_dir $root_dir/v1_baseline/RESULTS/fair_baseline/$proj_name
file mkdir $out_dir
set rtl_dir $root_dir/$proj_name/rtl

read_verilog [glob $rtl_dir/*.v]
synth_design -top top -part $part_name -mode out_of_context
opt_design
place_design
route_design

report_utilization -file $out_dir/${proj_name}_ooc_utilization.rpt
report_timing -delay_type max -from [all_inputs] -to [all_outputs] -max_paths 10 -file $out_dir/${proj_name}_ooc_timing.rpt
write_checkpoint -force $out_dir/${proj_name}_ooc_routed.dcp
write_verilog -mode funcsim -force $out_dir/${proj_name}_funcsim.v
puts "FAIR_STEP1_DONE: $proj_name"
exit
