# V2 OOC Step 2: Load routed checkpoint, read NORMALIZED funcsim SAIF, report power
set name      [lindex $argv 0]
set out_dir   [file normalize [lindex $argv 1]]
set saif_file [file normalize [lindex $argv 2]]
set_param general.maxThreads 4

open_checkpoint $out_dir/${name}_ooc_routed.dcp
read_saif -strip_path tb_fair/dut -out_file $out_dir/${name}_ooc_saif_unmatched.rpt $saif_file
report_switching_activity -file $out_dir/${name}_ooc_switching_activity.rpt [get_nets -hierarchical]
report_power -file $out_dir/${name}_ooc_power_fair_saif.rpt
set saif_10x [file rootname $saif_file]_10x.saif
if {[file exists $saif_10x]} {
    catch {reset_switching_activity -all}
    read_saif -strip_path tb_fair/dut $saif_10x
    report_power -file $out_dir/${name}_ooc_power_fair_saif_10x.rpt
}
puts "V2_STEP2_DONE: $name"
exit
