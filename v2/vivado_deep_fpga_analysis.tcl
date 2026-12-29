# Native Vivado 2026.1 Deep FPGA Physical, Structural, QoR & Hierarchical SDF Power Analysis
# Single Vivado session iterating over 13 routed OOC DCPs via open_checkpoint / close_design.
set_param general.maxThreads 4
set root [file normalize [lindex $argv 0]]
set out_base "$root/v2/RESULTS/deep_vivado_analysis"
file mkdir $out_base

# Format: {name dcp_rel saif_rel}
set targets [list \
    [list "Exact_16x16"               "v1_baseline/RESULTS/fair_baseline/Exact_16x16/Exact_16x16_ooc_routed.dcp"                                "v2/RESULTS/timesim_glitch_power/Exact_16x16/Exact_16x16_ts_norm.saif"] \
    [list "ABM_16x16_F18"             "v1_baseline/RESULTS/fair_baseline/ABM_16x16_F18/ABM_16x16_F18_ooc_routed.dcp"                            "v2/RESULTS/timesim_glitch_power/ABM_16x16_F18/ABM_16x16_F18_ts_norm.saif"] \
    [list "ABM_16x16_F20"             "v1_baseline/RESULTS/fair_baseline/ABM_16x16_F20/ABM_16x16_F20_ooc_routed.dcp"                            "v2/RESULTS/timesim_glitch_power/ABM_16x16_F20/ABM_16x16_F20_ts_norm.saif"] \
    [list "V2C_16x16_Fr8_16_Fp_18_C8" "v2/RESULTS/V2C_16x16_Fr8_16_Fp_18_C8/V2C_16x16_Fr8_16_Fp_18_C8_ooc_routed.dcp"                           "v2/RESULTS/timesim_glitch_power/V2C_16x16_Fr8_16_Fp_18_C8/V2C_16x16_Fr8_16_Fp_18_C8_ts_norm.saif"] \
    [list "V2C_16x16_Fr8_18_Fp_20_C8" "v2/RESULTS/V2C_16x16_Fr8_18_Fp_20_C8/V2C_16x16_Fr8_18_Fp_20_C8_ooc_routed.dcp"                           "v2/RESULTS/timesim_glitch_power/V2C_16x16_Fr8_18_Fp_20_C8/V2C_16x16_Fr8_18_Fp_20_C8_ts_norm.saif"] \
    [list "A2_16x16_F18_CARRY8"       "v2/RESULTS/A2_16x16_F18_CARRY8/A2_16x16_F18_CARRY8_ooc_routed.dcp"                                       ""] \
    [list "Exact_32x32"               "v1_baseline/RESULTS/fair_baseline/Exact_32x32/Exact_32x32_ooc_routed.dcp"                                "v2/RESULTS/timesim_glitch_power_32x32/Exact_32x32/Exact_32x32_ts_norm.saif"] \
    [list "ABM_32x32_F30"             "v1_baseline/RESULTS/fair_baseline/ABM_32x32_F30/ABM_32x32_F30_ooc_routed.dcp"                            ""] \
    [list "V2C_32x32_Fr8_28_Fp_30_C8" "v2/RESULTS/scalability_32x32/V2C_32x32_Fr8_28_Fp_30_C8/V2C_32x32_Fr8_28_Fp_30_C8_ooc_routed.dcp"        ""] \
    [list "ABM_32x32_F40"             "v1_baseline/RESULTS/fair_baseline/ABM_32x32_F40/ABM_32x32_F40_ooc_routed.dcp"                            ""] \
    [list "V2C_32x32_Fr8_38_Fp_40_C8" "v2/RESULTS/scalability_32x32/V2C_32x32_Fr8_38_Fp_40_C8/V2C_32x32_Fr8_38_Fp_40_C8_ooc_routed.dcp"        ""] \
    [list "ABM_32x32_F50"             "v1_baseline/RESULTS/fair_baseline/ABM_32x32_F50/ABM_32x32_F50_ooc_routed.dcp"                            "v2/RESULTS/timesim_glitch_power_32x32/ABM_32x32_F50/ABM_32x32_F50_ts_norm.saif"] \
    [list "V2C_32x32_Fr8_48_Fp_50_C8" "v2/RESULTS/scalability_32x32/V2C_32x32_Fr8_48_Fp_50_C8/V2C_32x32_Fr8_48_Fp_50_C8_ooc_routed.dcp"        "v2/RESULTS/timesim_glitch_power_32x32/V2C_32x32_Fr8_48_Fp_50_C8/V2C_32x32_Fr8_48_Fp_50_C8_ts_norm.saif"] \
]

foreach t $targets {
    set name [lindex $t 0]
    set dcp  "$root/[lindex $t 1]"
    set saif_rel [lindex $t 2]
    set d "$out_base/$name"
    file mkdir $d
    puts "=== ANALYZING $name ==="
    if {![file exists $dcp]} {
        puts "ERROR: missing DCP $dcp"
        exit 1
    }
    open_checkpoint $dcp

    # 1. Routing integrity
    report_route_status -file "$d/route_status.rpt"
    # 2. DRC & Methodology (flags LUTLP-1 comb loops, packing issues, errors)
    report_drc -file "$d/drc.rpt"
    report_methodology -file "$d/methodology.rpt"
    # 3. Carry-chain structural report
    catch {report_carry_chains -file "$d/carry_chains.rpt"}
    # 4. Complexity (Rent exponent, avg fanout) & logic-level distribution
    catch {report_design_analysis -complexity -logic_level_distribution -file "$d/design_analysis.rpt"}
    # 5. High-fanout nets
    report_high_fanout_nets -max_nets 10 -file "$d/high_fanout.rpt"
    # 6. Hierarchical utilization
    report_utilization -hierarchical -hierarchical_depth 3 -file "$d/util_hier.rpt"
    # 7. QoR Assessment
    catch {report_qor_assessment -file "$d/qor_assessment.rpt"}
    # 8. Timing datasheet / top-10 paths (unconstrained I/O envelope)
    catch {report_timing -from [all_inputs] -to [all_outputs] -max_paths 5 -nworst 1 -delay_type max -file "$d/top5_paths.rpt"}

    # 9. If SDF timesim SAIF exists, run hierarchical glitch-aware power breakdown (10x scaled for 0.1 mW precision!)
    if {$saif_rel ne ""} {
        set saif_norm "$root/$saif_rel"
        set saif_10x "[file rootname $saif_norm]_10x.saif"
        set saif_use $saif_norm
        if {[file exists $saif_10x]} { set saif_use $saif_10x }
        if {[file exists $saif_use]} {
            catch {reset_switching_activity -all}
            read_saif -strip_path tb_ts/dut $saif_use
            report_power -hier all -file "$d/power_hier_sdf_10x.rpt"
            puts "  SDF_HIER_PWR_OK: $name ($saif_use)"
        }
    }

    close_design
}
puts "DEEP_VIVADO_ANALYSIS_COMPLETE: [llength $targets] designs"
exit 0
