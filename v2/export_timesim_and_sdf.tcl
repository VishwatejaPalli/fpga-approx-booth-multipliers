# Export post-route timing-simulation Verilog netlist + slow-corner SDF from existing routed DCP
set name    [lindex $argv 0]
set dcp     [file normalize [lindex $argv 1]]
set out_dir [file normalize [lindex $argv 2]]
set_param general.maxThreads 4

file mkdir $out_dir
open_checkpoint $dcp
# Embed relative SDF filename inside timesim netlist (xsim resolves relative to cwd)
write_verilog -mode timesim -nolib -sdf_anno true -sdf_file ${name}_slow.sdf -force $out_dir/${name}_timesim.v
write_sdf -process_corner slow -force $out_dir/${name}_slow.sdf
puts "TIMESIM_EXPORT_DONE: $name"
exit
