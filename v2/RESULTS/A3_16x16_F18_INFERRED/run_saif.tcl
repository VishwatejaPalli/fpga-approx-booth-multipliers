if {[catch {
  open_saif C:/Users/palli/Music/ABM_Vivado_Projects/v2/RESULTS/A3_16x16_F18_INFERRED/A3_16x16_F18_INFERRED_fair.saif
  set objs [get_objects -r /tb_fair/dut/*]
  puts "SAIF_OBJ_COUNT=[llength $objs]"
  if {[llength $objs] == 0} { error "No DUT objects" }
  log_saif $objs
  run all
  close_saif
  puts "SAIF_DONE_OK"
} err]} {
  puts "SAIF_TCL_ERROR: $err"
  exit 1
}
exit 0
