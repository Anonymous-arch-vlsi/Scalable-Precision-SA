import torch
import numpy as np
from copy import deepcopy
from .top_framework import run_systolic_conv

def evaluate_individual(row, model, data, hw_eval_fn=None):
    PE_config = [(int(row[2*i]), int(row[2*i+1])) for i in range(9)]
    PE_config_np = np.array(PE_config)
    correct = 0
    m = deepcopy(model)

    for img, label in data:
        with torch.no_grad():
            try:
                x = run_systolic_conv(img, m.features[0], PE_config_np)
                for i in [1, 2, 3, 4, 5]:
                    x = m.features[i](x)
                x = run_systolic_conv(x, m.features[6], PE_config_np)
                x = m.features[7](x)
                x = run_systolic_conv(x, m.features[8], PE_config_np)
                x = m.features[9](x)
                x = run_systolic_conv(x, m.features[10], PE_config_np)
                x = m.features[11](x)
                x = m.features[12](x)
                x = x.view(x.size(0), -1)
                pred = m.classifier(x).argmax(1).item()
                correct += (pred == label.item())
            except Exception:
                continue
    neg_acc = -correct / len(data)

    area = delay = power = float("inf")
    if hw_eval_fn is not None:
        a, d, p = hw_eval_fn(PE_config)
        if a is not None: area = a
        if d is not None: delay = d
        if p is not None: power = p

    return (neg_acc, area, delay, power)

def evaluate_population_metrics(X, model, data, hw_eval_fn=None):
    return [evaluate_individual(row, model, data, hw_eval_fn) for row in X]