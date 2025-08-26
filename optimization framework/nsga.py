import csv
import numpy as np
from pymoo.core.problem import Problem
from pymoo.core.repair import Repair
from pymoo.operators.sampling.rnd import IntegerRandomSampling

N_RANGE = (2, 16)
Q_RANGE = (0, 11)
NUM_IMAGES = 1000
CSV_LOG = "nsga_alexnet_pe_results.csv"

class PEProblem(Problem):
    def __init__(self, model, dataloader, hw_eval_fn=None):
        # 4 objectives: [-acc, area, delay, power]
        super().__init__(n_var=18, n_obj=4, xl=8, xu=16)
        self.model = model
        self.data = list(dataloader)[:NUM_IMAGES]
        self.generation = 0
        self.hw_eval_fn = hw_eval_fn  # function: pe_config -> (area, delay, power)

    def _evaluate(self, X, out, *args, **kwargs):
        from run_model import evaluate_population_metrics
        # returns list of tuples: (neg_acc, area, delay, power)
        F = evaluate_population_metrics(X, self.model, self.data, self.hw_eval_fn)

        out["F"] = np.array(F, dtype=float)

        # CSV log (optional)
        with open(CSV_LOG, "a", newline="") as f:
            writer = csv.writer(f)
            for i, row in enumerate(X):
                config = [(int(row[2*j]), int(row[2*j+1])) for j in range(9)]
                neg_acc, area, delay, power = out["F"][i]
                acc = -neg_acc
                writer.writerow([config, acc, area, delay, power])

class MyRepair(Repair):
    def _do(self, problem, X, **kwargs):
        X = np.round(X).astype(int)
        for i in range(X.shape[0]):
            for j in range(9):
                N = np.clip(X[i, 2*j], *N_RANGE)
                Q_max_valid = min(Q_RANGE[1], N - 2)
                Q = np.clip(X[i, 2*j+1], Q_RANGE[0], max(Q_RANGE[0], Q_max_valid))
                X[i, 2*j], X[i, 2*j+1] = N, Q
        return X