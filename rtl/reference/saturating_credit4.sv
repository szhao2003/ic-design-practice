module saturating_credit4 (
    input  logic               clk,
    input  logic               rst,
    input  logic               inc,
    input  logic               dec,
    output logic [3:0]         credit
);
    // Synchronous active-high reset has priority over both requests.
    always_ff @(posedge clk) begin
        if (rst) begin
            credit <= 4'd0;
        end else begin
            case ({inc, dec})
                2'b10: begin
                    if (credit != 4'd15) begin
                        credit <= credit + 4'd1;
                    end
                end
                2'b01: begin
                    if (credit != 4'd0) begin
                        credit <= credit - 4'd1;
                    end
                end
                default: begin
                    // Both requests cancel, including at either endpoint.
                end
            endcase
        end
    end
endmodule
