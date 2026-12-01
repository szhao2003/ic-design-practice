module seq1101_valid (
    input  logic               clk,
    input  logic               rst,
    input  logic               in_valid,
    input  logic               din,
    output logic               match
);
    typedef enum logic [1:0] {NONE, P1, P11, P110} state_t;
    state_t state, next_state;
    logic hit;

    // State is the longest suffix of accepted bits that is a pattern prefix.
    always_comb begin
        next_state = state;
        hit = 1'b0;
        case (state)
            NONE: begin
                if (din) begin
                    next_state = P1;
                end else begin
                    next_state = NONE;
                end
            end
            P1: begin
                if (din) begin
                    next_state = P11;
                end else begin
                    next_state = NONE;
                end
            end
            P11: begin
                // Another 1 keeps the longest matching suffix at "11".
                if (din) begin
                    next_state = P11;
                end else begin
                    next_state = P110;
                end
            end
            P110: begin
                // A hit ends in 1, which can start an overlapping match.
                if (din) begin
                    next_state = P1;
                end else begin
                    next_state = NONE;
                end
                hit = din;
            end
            default: begin
                next_state = NONE;
            end
        endcase
    end

    always_ff @(posedge clk) begin
        if (rst) begin
            state <= NONE;
            match <= 1'b0;
        end else begin
            // Invalid cycles do not consume bits, but the event output clears.
            match <= 1'b0;
            if (in_valid) begin
                state <= next_state;
                match <= hit;
            end
        end
    end
endmodule
