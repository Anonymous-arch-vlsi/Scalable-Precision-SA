`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date: 03/11/2025 11:12:35 AM
// Design Name: 
// Module Name: fp_mul_1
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


module fp_mul1#(
	//Parameterized values
	parameter Q = 11,
	parameter N = 16
	)
	(
	 input			[N-1:0]	a,
	 input			[N-1:0]	b,
	 output         [N-1:0] result    //output quantized to same number of bits as the input
    
	 );
	 
	 	
	wire [2*N-1:0]	f_result;		
									
	wire [N-1:0]   q;
	wire [N-1:0]	p;
	wire [N-1:0]    a_2cmp, b_2cmp;
	wire [N-2:0]    q_re,q_re_2cmp;
	
	assign a_2cmp = {a[N-1],{(N-1){1'b1}} - a[N-2:0]+ 1'b1};  
	assign b_2cmp = {b[N-1],{(N-1){1'b1}} - b[N-2:0]+ 1'b1};  
	
    assign q = (a[N-1]) ? a_2cmp : a;              
    assign p   = (b[N-1]) ? b_2cmp : b;
    
    assign result[N-1] = a[N-1]^b[N-1];                      
    assign f_result = q[N-2:0] * p[N-2:0]; 
    assign q_re = f_result[N-2+Q:Q];               
    assign q_re_2cmp = {(N-1){1'b1}} - q_re[N-2:0] + 1'b1;  
    assign result[N-2:0] = (result[N-1]) ? q_re_2cmp : q_re; 
    
endmodule
