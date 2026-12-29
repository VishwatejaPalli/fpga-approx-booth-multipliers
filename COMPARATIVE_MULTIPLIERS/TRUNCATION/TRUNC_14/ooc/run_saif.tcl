if {[catch {
  open_saif C:/Users/palli/Music/ABM_Vivado_Projects/COMPARATIVE_MULTIPLIERS/TRUNCATION/TRUNC_14/ooc/TRUNC_14_fair.saif
  set objs [get_objects -r /tb_fair/dut/*]
  if {[llength $objs] == 0} { error "No DUT objects" }
  log_saif $objs
  run all
  close_saif
  puts "COMP_SAIF_OK"
} err]} {
  puts "COMP_TCL_ERR: $err"
  exit 1
}
exit 0
