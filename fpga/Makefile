# Invoke from the root: make -f fpga/Makefile check
PYTHON ?= python3
RTL = fpga/rtl/vibration_stats.v fpga/basys3/vibration_expected.v fpga/basys3/basys3_top.v

.PHONY: check vectors sim synth
check: vectors sim synth
vectors:
	$(PYTHON) fpga/basys3/generate_vectors.py --check
sim:
	mkdir -p build/basys3
	iverilog -g2012 -Wall -s vibration_stats_tb -o build/basys3/core_tb fpga/rtl/vibration_stats.v fpga/tb/vibration_stats_tb.sv
	vvp build/basys3/core_tb
	iverilog -g2012 -Wall -s basys3_top_tb -o build/basys3/board_tb $(RTL) fpga/tb/basys3_top_tb.sv
	vvp build/basys3/board_tb
synth:
	mkdir -p build/basys3
	yosys -Q -l build/basys3/yosys.log -p 'read_verilog $(RTL); synth_xilinx -family xc7 -top basys3_top; check -assert; stat'
