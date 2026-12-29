if {[catch {
  run 110ns
  open_saif C:/Users/palli/Music/ABM_Vivado_Projects/v2/RESULTS/timesim_glitch_power/V2C_16x16_Fr8_16_Fp_18_C8/V2C_16x16_Fr8_16_Fp_18_C8_ts.saif
  set objs [get_objects -r /tb_ts/dut/*]
  puts "TS_OBJ_COUNT=[llength $objs]"
  if {[llength $objs] == 0} { error "No DUT objects" }
  log_saif $objs
  run all
  close_saif
  puts "TS_SAIF_OK"
} err]} {
  puts "TS_TCL_ERR: $err"
  exit 1
}
exit 0
