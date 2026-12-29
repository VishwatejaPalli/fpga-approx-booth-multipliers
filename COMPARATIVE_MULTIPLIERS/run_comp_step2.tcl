# Comparative Multiplier OOC Step 2 (100% matched funcsim SAIF power @ 100 MHz + 10x resolution)
set name      [lindex $argv 0]
set dcp       [file normalize [lindex $argv 1]]
set out_dir   [file normalize [lindex $argv 2]]
set saif_norm [file normalize [lindex $argv 3]]
set_param general.maxThreads 4

open_checkpoint $dcp
read_saif -strip_path tb_fair/dut -out_file $out_dir/${name}_saif_unmatched.rpt $saif_norm
report_switching_activity -file $out_dir/${name}_switching_activity.rpt [get_nets -hierarchical]
report_power -file $out_dir/${name}_ooc_power_100mhz.rpt

set saif_10x [file rootname $saif_norm]_10x.saif
if {[file exists $saif_10x]} {
    catch {reset_switching_activity -all}
    read_saif -strip_path tb_fair/dut $saif_10x
    report_power -file $out_dir/${name}_ooc_power_10x.rpt
}
puts "COMP_STEP2_DONE: $name"
exit
