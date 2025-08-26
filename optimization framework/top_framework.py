import numpy as np
import torch
from numba import jit

@jit(nopython=True)
def fixed_point_mul(a, b, N, Q):
    scale = 1 << Q
    return max(min(((int(a * scale) * int(b * scale)) >> Q) / scale,
                   (1 << (N - 1)) - 1), -(1 << (N - 1)))

@jit(nopython=True)
def fixed_point_add(a, b, N, Q):
    scale = 1 << Q
    return max(min((int(a * scale) + int(b * scale)) / scale,
                   (1 << (N - 1)) - 1), -(1 << (N - 1)))

@jit(nopython=True, parallel=True)
def weight_stationary_convolution(input_matrix, kernel, PE_configs):
    H, W = input_matrix.shape
    KH, KW = kernel.shape
    pad_h, pad_w = KH // 2, KW // 2
    padded = np.zeros((H + 2 * pad_h, W + 2 * pad_w))
    padded[pad_h:pad_h + H, pad_w:pad_w + W] = input_matrix
    output = np.zeros((H, W), dtype=np.float32)
    for i in range(H):
        for j in range(W):
            acc = 0.0
            pe_idx = 0
            for m in range(KH):
                for n in range(KW):
                    a = padded[i + m, j + n]
                    b = kernel[m, n]
                    N, Q = PE_configs[pe_idx % len(PE_configs)]
                    acc = fixed_point_add(acc, fixed_point_mul(a, b, N, Q), N, Q)
                    pe_idx += 1
            output[i, j] = acc
    return output

def run_systolic_conv(input_tensor, conv_layer, PE_configs_np):
    input_np = input_tensor.squeeze(0).numpy()
    W = conv_layer.weight.detach().numpy()
    B = conv_layer.bias.detach().numpy()
    OC, IC, KH, KW = W.shape
    output_channels = []
    for out_ch in range(OC):
        acc_map = None
        for in_ch in range(IC):
            conv_input = input_np[in_ch]
            kernel = W[out_ch, in_ch]
            conv_output = weight_stationary_convolution(conv_input, kernel, PE_configs_np)
            acc_map = conv_output if acc_map is None else acc_map + conv_output
        acc_map += B[out_ch]
        output_channels.append(acc_map)
    return torch.tensor(np.stack(output_channels)).unsqueeze(0).float()