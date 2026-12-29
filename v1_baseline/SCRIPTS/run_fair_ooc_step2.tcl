# Step 2: Load routed OOC checkpoint, read matched funcsim SAIF, report power
set proj_name [lindex $argv 0]
set root_dir  [file normalize [lindex $argv 1]]
set_param general.maxThreads 4

set out_dir $root_dir/v1_baseline/RESULTS/fair_baseline/$proj_name
open_checkpoint $out_dir/${proj_name}_ooc_routed.dcp
read_saif -strip_path tb_fair/dut -out_file $out_dir/${proj_name}_ooc_saif_unmatched.rpt $out_dir/${proj_name}_fair_norm.saif
# Explicit fallback removed? Kept only for any rare unannotated net; report_power logs exact % matched
set_switching_activity -default_toggle_rate 0.05 -default_static_probability 0.5
report_switching_activity -file $out_dir/${proj_name}_ooc_switching_activity.rpt [get_nets -hierarchical]
report_power -file $out_dir/${proj_name}_ooc_power_fair_saif.rpt
# Also read 10x-rate SAIF (identical static probabilities & transitions, DURATION/10 -> 0.1 mW resolution)
set saif_10x $out_dir/${proj_name}_fair_norm_10x.saif
if {[file exists $saif_10x]} {
    catch {reset_switching_activity -all}
    read_saif -strip_path tb_fair/dut $saif_10x
    report_power -file $out_dir/${proj_name}_ooc_power_fair_saif_10x.rpt
}
puts "FAIR_STEP2_DONE: $proj_name"
exit
