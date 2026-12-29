# Stage 3: 32x32 F30 Controlled Fanout & Timing Optimization OOC Step 1
# mode: base_constr | physopt_explore | fo24 | fo16 | repl3 | repl5
set name     [lindex $argv 0]
set rtl_dir  [file normalize [lindex $argv 1]]
set out_dir  [file normalize [lindex $argv 2]]
set mode     [lindex $argv 3]
set part_name xcvu065-ffvc1517-3-e
set_param general.maxThreads 4

file mkdir $out_dir
read_verilog [glob $rtl_dir/*.v]

if {$mode eq "fo24"} {
    synth_design -top top -part $part_name -mode out_of_context -fanout_limit 24
} elseif {$mode eq "fo16"} {
    synth_design -top top -part $part_name -mode out_of_context -fanout_limit 16
} else {
    synth_design -top top -part $part_name -mode out_of_context
}

# Provide combinational max-delay constraint so place/phys_opt actually optimize critical path
if {$mode ne "repl3_noconstr" && $mode ne "repl5_noconstr"} {
    set_max_delay -from [all_inputs] -to [all_outputs] 4.5
}

opt_design
place_design
if {$mode eq "physopt_explore"} {
    phys_opt_design -directive Explore
} elseif {$mode eq "fo24" || $mode eq "fo16"} {
    phys_opt_design -fanout_opt
}
route_design

report_utilization -file $out_dir/${name}_ooc_utilization.rpt
report_timing -delay_type max -from [all_inputs] -to [all_outputs] -max_paths 10 -file $out_dir/${name}_ooc_timing.rpt
report_design_analysis -timing -max_paths 10 -file $out_dir/${name}_design_analysis.rpt
report_high_fanout_nets -max_nets 15 -file $out_dir/${name}_high_fanout.rpt
write_checkpoint -force $out_dir/${name}_ooc_routed.dcp
write_verilog -mode funcsim -force $out_dir/${name}_funcsim.v
puts "STAGE3_STEP1_DONE: $name ($mode)"
exit
