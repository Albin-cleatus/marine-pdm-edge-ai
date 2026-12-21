`timescale 1ns/1ps
module vibration_stats_tb;
    reg clk=0; always #5 clk=~clk;
    reg rst=1, sample_valid=0;
    reg signed [15:0] sample_data=0;
    wire stats_valid;
    wire signed [24:0] stats_sum;
    wire [38:0] stats_sum_sq;
    wire [15:0] stats_peak;
    vibration_stats dut(clk,rst,sample_valid,sample_data,stats_valid,
                        stats_sum,stats_sum_sq,stats_peak);

    reg [15:0] vectors[0:3199];
    integer block, i;
    longint signed total, squares, x, peak, mag;

    task automatic tick(input signed [15:0] data, input valid);
        @(negedge clk); sample_data=data; sample_valid=valid;
        @(posedge clk); #1;
    endtask

    initial begin
        $readmemh("fpga/basys3/samples.mem", vectors);
        repeat(3) @(posedge clk);
        @(negedge clk); rst=0;
        // Abort a partial block and require the next one to start from zero.
        repeat(31) tick(-16'sd123,1);
        @(negedge clk); rst=1;
        @(posedge clk); #1;
        if ({stats_valid,stats_sum,stats_sum_sq,stats_peak} !== 81'd0)
            $fatal(1,"reset did not clear stats");
        @(negedge clk); rst=0; sample_valid=0;

        for(block=0;block<8;block=block+1) begin
            total=0; squares=0; peak=0;
            for(i=0;i<400;i=i+1) begin
                // Deterministic input bubbles must not advance the sample count.
                if (i%17==0 && block!=1) begin
                    tick(16'sd777,0);
                    if(stats_valid!==0) $fatal(1,"result during bubble");
                end
                x=$signed(vectors[block*400+i]);
                mag=x<0 ? -x : x;
                total=total+x;
                squares=squares+x*x;
                if(mag>peak) peak=mag;
                tick(vectors[block*400+i],1);
                if (stats_valid !== (i==399)) $fatal(1,"early or missing result");
            end
            if ($signed(stats_sum)!==total || stats_sum_sq!==squares || stats_peak!==peak)
                $fatal(1,"block %0d mismatch: actual sum=%d square=%d peak=%d",block,stats_sum,stats_sum_sq,stats_peak);
        end
        tick(0,0);
        if(stats_valid!==0) $fatal(1,"result was not a one-cycle pulse");
        $display("PASS: 3200 accepted samples, reset, input bubbles and full signed rails");
        $finish;
    end
    initial begin #200000; $fatal(1,"timeout"); end
endmodule
