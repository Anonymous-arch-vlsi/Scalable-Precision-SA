import os
import numpy as np
import torch
from torchvision import datasets, transforms

from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.optimize import minimize
from pymoo.termination import get_termination
from pymoo.operators.crossover.pntx import PointCrossover
from pymoo.operators.mutation.pm import PM

from model import Model
from nsga import PEProblem, MySampling, MyRepair
from verilog_generator import generate_verilog
from report_parser import parse_genus_reports
from run_synth import run_synthesis
import nsga

# ---------------- Defaults ----------------
WEIGHTS = "<pth_file>"
POP_SIZE = 50
GENERATIONS = 20
NUM_IMAGES = 1000
CSV_LOG = "<log file in csv format>"
SEED = 1
EMIT_VERILOG = True
VERILOG_FILE = "<verilog top module file>"
RUN_SYNTH = False
SYNTH_TOOL = "genus"

def _evaluate_hw_for_config(pe_config):

    generate_verilog(pe_config, output_file=VERILOG_FILE)

    run_synthesis("scripts/run_genus.sh", tool="bash")  # EDIT to your command
    ppa = parse_genus_reports()  # uses defaults in genus_report_parser.py
    return ppa.get("area"), ppa.get("delay"), ppa.get("power")

def main():
    # --- Data ---
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize((0.5,), (0.5,))
    ])
    testset = datasets.CIFAR10(root="./data", train=False, download=True, transform=transform)
    testloader = torch.utils.data.DataLoader(testset, batch_size=1, shuffle=False)

    # --- Model ---
    model = Model()
    model.load_state_dict(torch.load(WEIGHTS, map_location="cpu"))
    model.eval()

    # --- Override nsga globals ---

    nsga.NUM_IMAGES = NUM_IMAGES
    nsga.CSV_LOG = CSV_LOG

    if os.path.exists(CSV_LOG):
        os.remove(CSV_LOG)
    with open(CSV_LOG, "w") as f:
        f.write("PE_Config, Top1_Acc, Area, Delay, Power\n")

    problem = PEProblem(model, testloader, hw_eval_fn=_evaluate_hw_for_config if RUN_SYNTH else None)

    algorithm = NSGA2(
        pop_size=POP_SIZE,
        sampling=MySampling(),
        crossover=PointCrossover(n_points=2),
        mutation=PM(eta=20),
        eliminate_duplicates=True,
        repair=MyRepair()
    )

    res = minimize(
        problem,
        algorithm,
        termination=get_termination("n_gen", GENERATIONS),
        seed=SEED,
        save_history=True,
        verbose=True
    )
    F = np.copy(res.F)
    F[np.isnan(F)] = 1e9
    best_idx = np.argmin(F.sum(axis=1))
    best = res.X[best_idx]
    best_obj = res.F[best_idx]

    best_pe = [(int(best[2*i]), int(best[2*i+1])) for i in range(9)]
    best_acc = -best_obj[0]
    best_area, best_delay, best_power = best_obj[1], best_obj[2], best_obj[3]

    print("\nBest PE Configuration:", best_pe)
    print(f"Acc:  {best_acc * 100:.2f}%")
    print(f"Area: {best_area}")
    print(f"Delay:{best_delay}")
    print(f"Power:{best_power}")

if __name__ == "__main__":
    main()