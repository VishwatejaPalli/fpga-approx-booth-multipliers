if {[catch {
  open_saif C:/Users/palli/Music/ABM_Vivado_Projects/v2/RESULTS/V2C_16x16_Fr8_18_Fp_20_C8/V2C_16x16_Fr8_18_Fp_20_C8_fair.saif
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
