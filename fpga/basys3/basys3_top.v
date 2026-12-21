// Onboard synthetic-vector BIST only. No external sensor or motor wiring.
module basys3_top #(
    parameter ROM_FILE = "fpga/basys3/samples.mem"
)(
    input wire clk,
    input wire btnC,
    output wire [6:0] led
);
    // Button assertion is asynchronous; deassertion is synchronized.
    (* ASYNC_REG = "TRUE" *) reg [1:0] release_sync = 2'b00;
    always @(posedge clk or posedge btnC)
        if (btnC) release_sync <= 0;
        else release_sync <= {release_sync[0], 1'b1};
    wire rst = !release_sync[1];

    reg [26:0] heartbeat = 0;
    always @(posedge clk) heartbeat <= heartbeat + 1'b1;

    localparam FETCH=2'd0, SEND=2'd1, CHECK=2'd2, TERMINAL=2'd3;
    reg [1:0] state;
    reg [11:0] address;
    reg [8:0] sample_index;
    reg [3:0] checked_blocks;
    reg passed, failed;

    reg [15:0] rom [0:3199];
    initial $readmemh(ROM_FILE, rom);
    reg signed [15:0] sample;
    always @(posedge clk)
        if (!rst && state == FETCH) sample <= rom[address];

    wire stats_valid;
    wire signed [24:0] stats_sum;
    wire [38:0] stats_sum_sq;
    wire [15:0] stats_peak;
    wire [79:0] expected;
    vibration_expected reference(checked_blocks[2:0], expected);
    vibration_stats dut(clk, rst, state==SEND && !rst, sample,
                        stats_valid, stats_sum, stats_sum_sq, stats_peak);

    always @(posedge clk) begin
        if (rst) begin
            state <= FETCH;
            address <= 0;
            sample_index <= 0;
            checked_blocks <= 0;
            passed <= 0;
            failed <= 0;
        end else case (state)
            FETCH: state <= SEND;
            SEND: begin
                address <= address + 1'b1;
                if (sample_index == 399) state <= CHECK;
                else begin
                    sample_index <= sample_index + 1'b1;
                    state <= FETCH;
                end
            end
            CHECK: begin
                // Unknowns in simulation are failures, not successes.
                if ((stats_valid && {stats_sum, stats_sum_sq, stats_peak} == expected) !== 1'b1) begin
                    failed <= 1;
                    state <= TERMINAL;
                end else begin
                    checked_blocks <= checked_blocks + 1'b1;
                    sample_index <= 0;
                    if (checked_blocks == 7) begin
                        state <= TERMINAL;
                        passed <= 1;
                    end else state <= FETCH;
                end
            end
            TERMINAL: begin end
            default: begin state <= TERMINAL; failed <= 1; end
        endcase
    end

    assign led = {heartbeat[26], failed, passed, checked_blocks};
endmodule
