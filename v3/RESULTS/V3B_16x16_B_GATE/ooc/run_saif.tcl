if {[catch {
  open_saif C:/Users/palli/Music/ABM_Vivado_Projects/v3/RESULTS/V3B_16x16_B_GATE/ooc/V3B_16x16_B_GATE_fair.saif
  set objs [get_objects -r /tb_fair/dut/*]
  if {[llength $objs] == 0} { error "No DUT objects" }
  log_saif $objs
  run all
  close_saif
  puts "V3_FS_SAIF_OK"
} err]} { puts "V3_ERR: $err"; exit 1 }
exit 0
