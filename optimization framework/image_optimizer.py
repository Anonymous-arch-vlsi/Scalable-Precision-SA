import numpy as np
from PIL import Image, ImageFilter
#import cv2
import matplotlib.pyplot as plt
import random
import csv
import subprocess
import shutil
import os
from skimage.metrics import structural_similarity as ssim
from verilog_generator import generate_verilog
from run_synth import run_synthesis
from report_parser import *

BIT_WIDTHS = list(range(3,16))
Q_VALUES = list(range(1,11))
POP_SIZE = 10
MAX_GEN = 5
SSIM_THRESHOLD = 0.90

def generate_random_pe_params():
    return [(random.choice(BIT_WIDTHS), random.choice(Q_VALUES)) for _ in range(9)]

# Fixed-point helpers
def fixed_point_mul(a, b, N=16, Q=5):
    scale = 2 ** Q
    a_fp = int(a * scale)
    b_fp = int(b * scale)
    result = (a_fp * b_fp) >> Q
    max_val = 2**(N - 1) - 1
    min_val = -2**(N - 1)
    result = max(min(result, max_val), min_val)
    return result / scale

def fixed_point_add(a, b, N=16, Q=5):
    scale = 2 ** Q
    a_fp = int(a * scale)
    b_fp = int(b * scale)
    result = a_fp + b_fp
    max_val = 2**(N - 1) - 1
    min_val = -2**(N - 1)
    result = max(min(result, max_val), min_val)
    return result / scale

def weight_stationary_convolution(input_matrix, kernel, PE_configs):
    input_height, input_width = input_matrix.shape
    kernel_height, kernel_width = kernel.shape

    pad_h = kernel_height // 2
    pad_w = kernel_width // 2
    padded_input = np.pad(input_matrix, ((pad_h, pad_h), (pad_w, pad_w)), mode='constant', constant_values=0)

    output_matrix = np.zeros((input_height, input_width))

    for i in range(input_height):
        for j in range(input_width):
            input_patch = padded_input[i:i+kernel_height, j:j+kernel_width]
            sum_product = 0
            PE_counter = 0
            for m in range(kernel_height):
                for n in range(kernel_width):
                    N, Q = PE_configs[PE_counter % 9]
                    sum_product = fixed_point_add(sum_product, fixed_point_mul(input_patch[m, n], kernel[m, n], N, Q), N, Q)
                    PE_counter += 1
            output_matrix[i, j] = sum_product

    return output_matrix

def ssim_compare(img1, img2):
    img1 = img1.astype(np.float32)
    img2 = img2.astype(np.float32)
    return ssim(img1, img2, data_range=1.0)

def evaluate_config(pe_params, image_path, kernel, gen, idx):

    input_image = Image.open(image_path).convert('L')
    input_np = np.array(input_image).astype(np.float32) / 255.0

    attempts = 0
    while True:
        output = weight_stationary_convolution(input_np, kernel, pe_params)
        normalized_values = output
        scaled_values = np.where(
            (normalized_values > 0) & (normalized_values < 1),
            normalized_values * 255,
            ((normalized_values * 255) - 255)
        )
        output_img = np.clip(scaled_values, 0, 255).astype(np.uint8)

        reference_img = input_image.filter(ImageFilter.Kernel((3, 3), kernel.flatten(), scale=np.sum(kernel) or 1))
        reference_np = np.array(reference_img).astype(np.float32) / 255.0

        ssim_val = ssim_compare(reference_np, output_img.astype(np.float32) / 255.0)

        if ssim_val >= SSIM_THRESHOLD or attempts > 10:
            break
        pe_params = [(random.choice(BIT_WIDTHS), random.choice(Q_VALUES)) for _ in range(9)]
        if not all(n > q for n, q in pe_params):
            continue
        attempts += 1

    generate_verilog(pe_params)
    run_synthesis()
    area = parse_area()
    power = parse_power()
    delay = parse_timing()

    os.makedirs(f"results/Gen_{gen}/Design_{idx}", exist_ok=True)
    with open(f"results/Gen_{gen}/Design_{idx}/params.txt", "w") as f:
        f.write(str(pe_params))
    with open(f"results/Gen_{gen}/Design_{idx}/metrics.txt", "w") as f:
        f.write(f"SSIM: {ssim_val}\nArea: {area}\nPower: {power}\nDelay: {delay}\n")
    # Save reports to iteration folder
    rpt_src = "./genus/reports/systolic_array/45nm/opt"
    rpt_dst = f"results/Gen_{gen}/Design_{idx}/gen_{gen}_rpt"
    
    os.makedirs(rpt_dst, exist_ok=True)
    for rpt_file in os.listdir(rpt_src):
        full_src_path = os.path.join(rpt_src, rpt_file)
        full_dst_path = os.path.join(rpt_dst, rpt_file)
        shutil.copy(full_src_path, full_dst_path)
    Image.fromarray(output_img).save(f"results/Gen_{gen}/Design_{idx}/systolic_output.png")

    return pe_params, ssim_val, area, power, delay


def calculate_crowding_distance(front, metrics):
    distance = [0] * len(front)
    for m in range(len(metrics[0])):
        values = [metrics[i][m] for i in front]
        weight = 5.0 if m == 0 else 1.0  # Prioritize SSIM
        sorted_indices = sorted(range(len(values)), key=lambda i: values[i])
        distance[sorted_indices[0]] = distance[sorted_indices[-1]] = float('inf')
        for i in range(1, len(front) - 1):
            prev = values[sorted_indices[i - 1]]
            next = values[sorted_indices[i + 1]]
            distance[sorted_indices[i]] += weight * ((next - prev) / (max(values) - min(values) + 1e-9))
    return distance

def nsga2_ssim(image_path, kernel, generations=MAX_GEN, pop_size=POP_SIZE):
    population = [[(random.choice(BIT_WIDTHS), random.choice(Q_VALUES)) for _ in range(9)] for _ in range(pop_size)]

    while len(population) < pop_size:
        individual = [(random.choice(BIT_WIDTHS), random.choice(Q_VALUES)) for _ in range(9)]
        if all(n > q for n, q in individual):
            population.append(individual)
    
    results = []

    for gen in range(generations):
        print(f"Generation {gen}")
        gen_folder = f"results/Gen_{gen}"
        os.makedirs(gen_folder, exist_ok=True)
        gen_results = []
        for idx, individual in enumerate(population):
            pe_params, ssim_val, area, power, delay = evaluate_config(individual, image_path, kernel, gen, idx)
            gen_results.append((pe_params, ssim_val, area, power, delay))
            print(f"  Design {idx}: SSIM = {ssim_val:.4f}, Area = {area}, Power = {power}, Delay = {delay:.4f}")

        fronts = [[]]
        for i, ind_i in enumerate(gen_results):
            dominated = False
            for j, ind_j in enumerate(gen_results):
                if i != j and (ind_j[1] >= ind_i[1] and ind_j[2] <= ind_i[2] and ind_j[3] <= ind_i[3] and ind_j[4] <= ind_i[4]):
                    if ind_j[1] > ind_i[1] or ind_j[2] < ind_i[2] or ind_j[3] < ind_i[3] or ind_j[4] < ind_i[4]:
                        dominated = True
                        break
            if not dominated:
                fronts[0].append(i)

        metrics = [(ind[1], ind[2], ind[3], ind[4]) for ind in gen_results]
        crowding = calculate_crowding_distance(fronts[0], metrics)
        ranked = sorted(zip(fronts[0], crowding), key=lambda x: -x[1])
        elites = [gen_results[i] for i, _ in ranked[:2]]

        next_gen = [e[0] for e in elites]
        while len(next_gen) < pop_size:
            p1, p2 = random.sample(population, 2)
            child = [(random.choice([a, b])) for a, b in zip(p1, p2)]
            child = [(random.choice(BIT_WIDTHS), random.choice(Q_VALUES)) if random.random() < 0.1 else val for val in child]
            next_gen.append(child)

        population = next_gen
        results.extend([(gen, ind, ssim, area, power, delay) for ind, ssim, area, power, delay in gen_results])

    with open("results/nsga2_ssim_results.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Generation", "PE_Configs", "SSIM", "Area", "Power", "Delay"])
        for row in results:
            writer.writerow(row)

    # Plot example
    generations, ssim_vals, areas, powers, delays = zip(*[(g, s, a, p, d) for g, _, s, a, p, d in results])
    plt.figure(figsize=(12, 5))
    plt.subplot(1, 2, 1)
    plt.plot(generations, ssim_vals, label='SSIM')
    plt.xlabel("Generation")
    plt.ylabel("SSIM")
    plt.title("SSIM Across Generations")
    plt.legend()

    plt.subplot(1, 2, 2)
    plt.plot(generations, areas, label='Area')
    plt.plot(generations, powers, label='Power')
    plt.plot(generations, delays, label='Delay')
    plt.xlabel("Generation")
    plt.ylabel("Metrics")
    plt.title("Area/Power/Delay Across Generations")
    plt.legend()
    plt.tight_layout()
    plt.savefig("results/evolution_plots.png")
    plt.show()

if __name__ == '__main__':
    image_path = 'Original-cameraman-image.png'
    kernel = np.array(([1, 0, -1],
                       [2, 0, -2],
                       [1, 0, -1]))

    # kernel = np.array([[0.0625, 0.125, 0.0625],
    #                    [0.125,  0.25,  0.125],
    #                    [0.0625, 0.125, 0.0625]])
    nsga2_ssim(image_path, kernel)

