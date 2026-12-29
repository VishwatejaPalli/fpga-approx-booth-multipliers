if {[catch {
  open_saif C:/Users/palli/Music/ABM_Vivado_Projects/v2/RESULTS/stage3_timing_32x32/F30_TRUE_REPL_NOCONST/F30_TRUE_REPL_NOCONST_fair.saif
  set objs [get_objects -r /tb_fair/dut/*]
  if {[llength $objs] == 0} { error "No DUT objects" }
  log_saif $objs
  run all
  close_saif
  puts "S3_SAIF_OK"
} err]} {
  puts "S3_TCL_ERR: $err"
  exit 1
}
exit 0
