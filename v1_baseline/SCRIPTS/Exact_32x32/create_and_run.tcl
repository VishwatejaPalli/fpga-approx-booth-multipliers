# Independent project flow for Exact_32x32
# Usage: vivado -mode batch -source create_and_run.tcl
set project_name Exact_32x32
set project_dir [file normalize [file dirname [info script]]]
set part_name xcvu065-ffvc1517-3-e
set_param general.maxThreads 4

create_project -force $project_name $project_dir/$project_name -part $part_name
set_property target_language Verilog [current_project]
set_property simulator_language Mixed [current_project]

add_files [glob -nocomplain $project_dir/rtl/*.v]
set_property top top [get_filesets sources_1]
update_compile_order -fileset sources_1

add_files -fileset sim_1 $project_dir/sim/tb_top.v
add_files -fileset sim_1 $project_dir/rtl/top.v
set_property used_in_simulation true [get_files $project_dir/rtl/top.v]
set_property source_mgmt_mode All [current_project]
add_files -fileset sim_1 $project_dir/sim/random_signed_32bit_numbers.txt
set_property top tb_top [get_filesets sim_1]
set_property xsim.simulate.runtime 0ns [get_filesets sim_1]
set_property xsim.elaborate.debug_level typical [get_filesets sim_1]
update_compile_order -fileset sim_1

file mkdir $project_dir/reports
file mkdir $project_dir/sim

# Ensure stimulus file is in xsim working directory before simulation starts at 0ns.
set xsim_dir $project_dir/$project_name/${project_name}.sim/sim_1/behav/xsim
file mkdir $xsim_dir
file copy -force $project_dir/sim/random_signed_32bit_numbers.txt $xsim_dir/random_signed_32bit_numbers.txt

# 1) Run the same 1,000,000 ordered input pairs used for accuracy and SAIF.
# SAIF logs the DUT hierarchy only; this avoids counting testbench bookkeeping.
launch_simulation -simset sim_1 -mode behavioral
open_saif $project_dir/sim/${project_name}.saif
set dut_objects [get_objects -r /tb_top/dut/*]
if {[llength $dut_objects] == 0} {
    close_saif
    error "No DUT objects found for SAIF logging. Check simulator hierarchy."
}
log_saif $dut_objects
run all
close_saif
close_sim

if {[file exists $xsim_dir/sim_results.csv]} {
    file copy -force $xsim_dir/sim_results.csv $project_dir/sim/sim_results.csv
}

# 2) Parse simulation results into accuracy metrics. Python 3 is required.
set python_exe ""
foreach cand [list [auto_execok python3] [auto_execok python]] {
    set exe [lindex $cand 0]
    if {$exe ne "" && [catch {exec $exe -I -c "import sys; sys.exit(0 if sys.version_info\[0\] >= 3 else 1)"}] == 0} {
        set python_exe $exe
        break
    }
}
if {$python_exe eq ""} { error "Python 3 is required to calculate accuracy metrics." }
set metric_script $project_dir/sim/calculate_metrics.py
set metric_status [catch {exec $python_exe -I $metric_script 32 $project_dir/sim/sim_results.csv $project_dir/reports/Exact_32x32_accuracy.csv} metric_msg]
if {$metric_status != 0} { error "Accuracy metric calculation failed: $metric_msg" }

# 3) Synthesis and paper-style post-synthesis power using activity from SAIF.
launch_runs synth_1 -jobs 4
wait_on_run synth_1
open_run synth_1
report_utilization -file $project_dir/reports/${project_name}_post_synth_utilization.rpt
report_timing -delay_type max -from [all_inputs] -to [all_outputs] -max_paths 20 -file $project_dir/reports/${project_name}_post_synth_io_paths.rpt
# SAIF was captured from tb_top/dut; strip that testbench instance path when mapping to top.
read_saif -strip_path tb_top/dut -out_file $project_dir/reports/${project_name}_post_synth_saif_unmatched.rpt $project_dir/sim/Exact_32x32.saif
# Explicit defaults apply only where SAIF did not annotate a net.
set_switching_activity -default_toggle_rate 12.5 -default_static_probability 0.5
report_switching_activity -file $project_dir/reports/${project_name}_post_synth_switching_activity.rpt [get_nets -hierarchical]
report_power -file $project_dir/reports/${project_name}_post_synth_power_saif.rpt
close_design

# 4) Place and route; annotate the same SAIF for a comparable post-route estimate.
launch_runs impl_1 -to_step route_design -jobs 4
wait_on_run impl_1
open_run impl_1
report_utilization -file $project_dir/reports/${project_name}_post_route_utilization.rpt
report_timing_summary -file $project_dir/reports/${project_name}_post_route_timing_summary.rpt
report_timing -delay_type max -from [all_inputs] -to [all_outputs] -max_paths 20 -file $project_dir/reports/${project_name}_post_route_io_paths.rpt
read_saif -strip_path tb_top/dut -out_file $project_dir/reports/${project_name}_post_route_saif_unmatched.rpt $project_dir/sim/Exact_32x32.saif
set_switching_activity -default_toggle_rate 12.5 -default_static_probability 0.5
report_switching_activity -file $project_dir/reports/${project_name}_post_route_switching_activity.rpt [get_nets -hierarchical]
report_power -file $project_dir/reports/${project_name}_post_route_power_saif.rpt
close_design
puts "Completed $project_name: simulation, SAIF, accuracy, synthesis, implementation"
