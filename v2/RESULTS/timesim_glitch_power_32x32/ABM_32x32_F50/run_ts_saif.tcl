if {[catch {
  run 110ns
  open_saif C:/Users/palli/Music/ABM_Vivado_Projects/v2/RESULTS/timesim_glitch_power_32x32/ABM_32x32_F50/ABM_32x32_F50_ts.saif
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
