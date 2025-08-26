def generate_verilog(pe_config, output_file="pe_config.v"):
    with open(output_file, "w") as f:
        f.write("// Auto-generated Verilog PE config\n")
        for i, (N, Q) in enumerate(pe_config):
            f.write(f"// PE {i}: N={N}, Q={Q}\n")