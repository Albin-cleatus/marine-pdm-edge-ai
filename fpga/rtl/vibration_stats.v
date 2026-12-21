// 400 accepted signed 16-bit samples; no stalls on the input.
// Expanded widths preserve exact integer sufficient statistics for all inputs.
module vibration_stats(
    input wire clk, rst, sample_valid,
    input wire signed [15:0] sample_data,
    output reg stats_valid,
    output reg signed [24:0] stats_sum,
    output reg [38:0] stats_sum_sq,
    output reg [15:0] stats_peak
);
    reg [8:0] count;
    reg signed [24:0] sum;
    reg [38:0] sum_sq;
    reg [15:0] peak;
    wire signed [24:0] sample_ext = {{9{sample_data[15]}}, sample_data};
    wire signed [31:0] square = sample_data * sample_data;
    wire [15:0] magnitude = sample_data[15] ? (~sample_data + 16'd1) : sample_data;
    wire [15:0] next_peak = magnitude > peak ? magnitude : peak;

    always @(posedge clk) begin
        if (rst) begin
            count <= 0;
            sum <= 0;
            sum_sq <= 0;
            peak <= 0;
            stats_valid <= 0;
            stats_sum <= 0;
            stats_sum_sq <= 0;
            stats_peak <= 0;
        end else begin
            stats_valid <= 0;
            if (sample_valid) begin
                if (count == 9'd399) begin
                    stats_sum <= sum + sample_ext;
                    stats_sum_sq <= sum_sq + {7'b0, square};
                    stats_peak <= next_peak;
                    stats_valid <= 1;
                    count <= 0;
                    sum <= 0;
                    sum_sq <= 0;
                    peak <= 0;
                end else begin
                    count <= count + 1'b1;
                    sum <= sum + sample_ext;
                    sum_sq <= sum_sq + {7'b0, square};
                    peak <= next_peak;
                end
            end
        end
    end
endmodule
