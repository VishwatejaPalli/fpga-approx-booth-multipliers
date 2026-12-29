if {[catch {
  run 110ns
  open_saif C:/Users/palli/Music/ABM_Vivado_Projects/v3/RESULTS/V3A_16x16_OUT_GATE/timesim/V3A_16x16_OUT_GATE_ts.saif
  set objs [get_objects -r /tb_ts/dut/*]
  if {[llength $objs] == 0} { error "No DUT objects" }
  log_saif $objs
  run all
  close_saif
  puts "V3_TS_SAIF_OK"
} err]} { puts "V3_TS_ERR: $err"; exit 1 }
exit 0
