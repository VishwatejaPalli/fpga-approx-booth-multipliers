# Load routed DCP, annotate SDF timesim SAIF (100 MHz and 10x scaled for 0.1 mW resolution), report power
set name      [lindex $argv 0]
set dcp       [file normalize [lindex $argv 1]]
set out_dir   [file normalize [lindex $argv 2]]
set saif_norm [file normalize [lindex $argv 3]]
set_param general.maxThreads 4

open_checkpoint $dcp
read_saif -strip_path tb_ts/dut -out_file $out_dir/${name}_ts_saif_unmatched.rpt $saif_norm
report_switching_activity -file $out_dir/${name}_ts_switching_activity.rpt [get_nets -hierarchical]
report_power -file $out_dir/${name}_ts_power_100mhz.rpt

set saif_10x [file rootname $saif_norm]_10x.saif
if {[file exists $saif_10x]} {
    catch {reset_switching_activity -all}
    read_saif -strip_path tb_ts/dut $saif_10x
    report_power -file $out_dir/${name}_ts_power_10x.rpt
}
puts "TIMESIM_PWR_DONE: $name"
exit
