`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date: 02/28/2025 07:02:11 PM
// Design Name: 
// Module Name: PE
// Project Name: 
// Target Devices: 
// Tool Versions: 
// Description: 
// 
// Dependencies: 
// 
// Revision:
// Revision 0.01 - File Created
// Additional Comments:
// 
//////////////////////////////////////////////////////////////////////////////////


module PE0 (
    input wire clk,          // Clock signal
    input wire reset,        // Reset signal
    input wire control,      // Control signal (1: load weights, 0: data flow)
    input wire [11:0] data_in,  // Data input
    input wire [11:0] weight_in_top, // Left weight input (from previous PE)
    input wire [11:0] acc_in,
    output reg [11:0] data_out, // Data output
    output reg [11:0] acc_out,
    output reg [11:0] weight_out // Weight output
);

    reg [11:0] weight;  // Stored weight value in the PE
    reg [11:0] data_reg;  // Stored data value in the PE
    wire [11:0] acc_out_reg;
    wire [11:0] mult;

    // Process for handling weight loading and data flow
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            // Reset the PE registers
            weight <= 'd0;
            data_reg <= 'd0;
            data_out <= 'd0;
            weight_out <= 'd0;
            acc_out <= 'd0;
        end else begin
            if (control) begin
                // Load weights when control signal is 1
                weight <= weight_in_top;
                weight_out <= weight_in_top;  // Pass weight to the next PE
                data_out <= 'd0;     // No data processing, just load weight
                
            end else begin
                // Data flow when control signal is 0
                acc_out <= acc_out_reg;  // Perform multiplication (data * weight)               
                data_out <= data_in;  // Pass result to the next PE
                
            end
        end
    end
(*DONT_TOUCH="YES"*)
fp_add0 add0
	(
    .a({acc_in}),
    .b(mult),
    .c(acc_out_reg)
    );
    
(*DONT_TOUCH="YES"*)    
fp_mul0 multi0
	(
    .a(data_in),
    .b(weight),
	.result(mult)    //output quantized to same number of bits as the input
     //output			overflow             //signal to indicate output greater than the range of our format
	 );

endmodule