`timescale 1ns/1ps
module basys3_top_tb;
    reg clk=0; always #5 clk=~clk;
    reg btnC=0;
    wire [6:0] led;
    basys3_top dut(clk,btnC,led);
    integer i, cycles;
    task automatic restart;
        @(negedge clk); btnC=1;
        repeat(4) @(posedge clk);
        #1;
        if(led[5:0]!==0) $fatal(1,"button did not clear progress");
        @(negedge clk); btnC=0;
    endtask
    task automatic terminal(input [5:0] expected_led);
        cycles=0;
        while(led[5:4]===2'b00 && cycles<7000) begin
            @(posedge clk); #1; cycles=cycles+1;
        end
        if (led[5:0]!==expected_led)
            $fatal(1,"got LEDs=%b expected=%b",led[5:0],expected_led);
        repeat(8) begin
            @(posedge clk); #1;
            if(led[5:0]!==expected_led) $fatal(1,"terminal flags not sticky");
        end
    endtask
    initial begin
        repeat(4) @(posedge clk); #1;
        terminal(6'b011000); // passed, all eight blocks
        restart();
        terminal(6'b011000);
        restart();
        dut.rom[0]=16'h0001; // zero block must now fail
        terminal(6'b100000);
        // Simulate a failed ROM initialization in otherwise synthesizable RTL.
        restart();
        for(i=0;i<3200;i=i+1) dut.rom[i]=0;
        terminal(6'b100001); // zero block passed, nonzero negative rail failed
        $readmemh("fpga/basys3/samples.mem",dut.rom);
        restart();
        terminal(6'b011000);
        $display("PASS: power-on, retrigger, corrupt vector, all-zero ROM rejection, recovery");
        $finish;
    end
    initial begin #500000; $fatal(1,"testbench watchdog"); end
endmodule
