if {[catch {
  open_saif C:/Users/palli/Music/ABM_Vivado_Projects/v2/RESULTS/scalability_32x32/V2C_32x32_Fr8_28_Fp_30_C8/V2C_32x32_Fr8_28_Fp_30_C8_fair.saif
  set objs [get_objects -r /tb_fair/dut/*]
  if {[llength $objs] == 0} { error "No DUT objects" }
  log_saif $objs
  run all
  close_saif
  puts "V2_32_SAIF_OK"
} err]} {
  puts "V2_32_TCL_ERR: $err"
  exit 1
}
exit 0
