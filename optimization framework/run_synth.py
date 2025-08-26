import subprocess


def run_synthesis():
    with open("run_genus.tcl", "w") as f:
        f.write("""
        #exec sh -c "rm -rf /home/sneha_ms2024008/sneha/genus/genus/*/systolic_array"
        #exec sh -c "rm -rf /home/sneha_ms2024008/sneha/genus/*log*"
        #exec sh -c "rm -rf /home/sneha_ms2024008/sneha/genus/*cmd*"
        set tech_node "45nm"
        set cell_type "fast_vdd1v0_basicCells.lib"
        set hdl_file "systolic_array"
        set generic_effort "medium"
        set map_effort "medium"
        set opt_effort "medium"
        set_db hdl_unconnected_value 0
        set_db init_lib_search_path ./pdks/$tech_node/lib/
        set_db init_hdl_search_path ./
        set_db information_level 7
        set_db stdout_log ./genus/logs/${hdl_file}_log.txt
        set_db fail_on_error_mesg true
        set_db hdl_track_filename_row_col true
        set_db library $cell_type
        set_db hdl_parameter_naming_style _%s%d
        set_db auto_partition true
        set_db drc_first true
        set_db auto_ungroup none
        read_hdl -mixvlog ./$hdl_file.v
        set top_module $hdl_file
        elaborate
        check_design -unresolved > ./genus/reports/$hdl_file/$tech_node/design_check.rpt
        read_sdc ./constraints/$hdl_file/$hdl_file.sdc
        set_db syn_generic_effort $generic_effort
        syn_generic 
        write_hdl > ./genus/synthesis/$hdl_file/$tech_node/generic/${hdl_file}_syn_generic.v
        write_sdc > ./genus/synthesis/$hdl_file/$tech_node/generic/${hdl_file}_syn_generic.sdc
        report_power > ./genus/reports/$hdl_file/$tech_node/generic/${hdl_file}_syn_generic_power.rpt
        write_snapshot -outdir ./genus/reports/$hdl_file/$tech_node/generic/ -tag ${hdl_file}_syn_generic
        report_power > ./genus/reports/$hdl_file/$tech_node/generic/${hdl_file}_syn_generic_power.rpt
        set_db syn_map_effort $map_effort
        syn_map
        time_info MAPPED
        write_hdl > ./genus/synthesis/$hdl_file/$tech_node/mapped/${hdl_file}_syn_map.v
        write_sdc > ./genus/synthesis/$hdl_file/$tech_node/mapped/${hdl_file}_syn_map.sdc
        report_power > ./genus/reports/$hdl_file/$tech_node/mapped/${hdl_file}_syn_map_power.rpt
        write_snapshot -outdir ./genus/reports/$hdl_file/$tech_node/mapped/ -tag ${hdl_file}_syn_map
        report_power > ./genus/reports/$hdl_file/$tech_node/mapped/${hdl_file}_syn_map_power.rpt
        set_dont_touch [get_cells -hierarchical pe_*] 
        set_dont_touch [get_cells -hierarchical pe_*/multi*]
        set_dont_touch [get_cells -hierarchical pe_*/add*]
        set_db syn_opt_effort $opt_effort
        syn_opt -incr
        time_info OPT
        write_hdl > ./genus/synthesis/$hdl_file/$tech_node/opt/${hdl_file}_syn_opt.v
        write_sdc > ./genus/synthesis/$hdl_file/$tech_node/opt/${hdl_file}_syn_opt.sdc
        report_power > ./genus/reports/$hdl_file/$tech_node/opt/${hdl_file}_syn_opt_power.rpt
        write_snapshot -outdir ./genus/reports/$hdl_file/$tech_node/opt/ -tag ${hdl_file}_syn_opt
        report_summary -directory ./genus/reports/$hdl_file/$tech_node/
        report_power > ./genus/reports/$hdl_file/$tech_node/opt/${hdl_file}_syn_opt_power.rpt

        gui_show
        exit
        """)
    subprocess.run(["genus", "-batch", "-f", "run_genus.tcl"], check=True)
    print("Genus synthesis completed.")

