`timescale 1ns/1ps
module tb;
  reg clk=0,arst_n=1,run_clk=1;
  wire rst_n;
  reg business_started=0;
  reset_release dut(.*);
  always #5 if(run_clk) clk=~clk;
  // A real downstream process reads the OLD reset value on the release edge.
  always @(posedge clk or negedge rst_n) begin
    if(!rst_n) business_started<=0;
    else business_started<=1;
  end
  task release_check;
    @(negedge clk); #1; arst_n=1;
    #1; if(rst_n !== 0) $fatal(1,"release must not be asynchronous");
    @(posedge clk); #1; if(rst_n !== 0) $fatal(1,"released on first edge");
    @(posedge clk); #1; if(rst_n !== 1) $fatal(1,"not released on second edge");
    if(business_started !== 0) $fatal(1,"downstream ran on the release edge");
    @(posedge clk); #1;
    if(business_started !== 1) $fatal(1,"downstream did not run on third edge");
  endtask
  initial begin
    #2; arst_n=0; #1;
    if(rst_n !== 0) $fatal(1,"assertion must be asynchronous");
    release_check();
    #2; arst_n=0; #1; if(rst_n !== 0) $fatal(1,"reassert failed");
    release_check();
    @(negedge clk); run_clk=0;
    #2; arst_n=0; #1; if(rst_n !== 0) $fatal(1,"stopped-clock assert failed");
    arst_n=1; #20; if(rst_n !== 0) $fatal(1,"released without clock");
    run_clk=1;
    @(posedge clk); #1; if(rst_n !== 0) $fatal(1,"stopped-clock first edge");
    @(posedge clk); #1; if(rst_n !== 1) $fatal(1,"stopped-clock second edge");
    $display("PASS reset_release: async assert, two-edge release, reassert, stopped clock"); $finish;
  end
  initial begin #1000; $fatal(1,"timeout"); end
endmodule
