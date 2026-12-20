import time
import math
import random

from models import AcoParams, validate_problem
from algorithms.common import stop_reason

def solve_aco(items, capacity, params=None, timeout=None, cancel=None):
    """ACO with weighted sampling without replacement and elite pheromone updates."""
    params = params or AcoParams()
    params.validate()
    validate_problem(items, capacity)
    deadline = time.perf_counter() + timeout if timeout is not None else None
    rng = random.Random(params.seed)
    n = len(items)
    tau = [1.0] * n
    eta = [max(x.value / x.weight, 1e-12) for x in items]
    best = {"value": 0, "weight": 0, "indexes": []}
    history = []
    status = "completed"
    for _ in range(params.iterations):
        solutions = []
        # Normalize scores in log space to keep configurable exponents stable.
        logs = [params.alpha * math.log(max(t, 1e-300)) + params.beta * math.log(e)
                for t, e in zip(tau, eta)]
        for _ in range(params.ants):
            reason = stop_reason(deadline, cancel)
            if reason:
                status = reason
                break
            # Exponential races sample a weighted permutation of the items.
            ranked = sorted(range(n), key=lambda i: math.log(-math.log(max(rng.random(), 1e-300))) - logs[i])
            chosen, weight, value = [], 0, 0
            for i in ranked:
                x = items[i]
                if weight + x.weight <= capacity:
                    chosen.append(i)
                    weight += x.weight
                    value += x.value
            solutions.append((value, weight, chosen))
            if value > best["value"]:
                best = {"value": value, "weight": weight, "indexes": chosen}
        if status != "completed":
            break
        tau = [max(1e-12, t * (1 - params.evaporation)) for t in tau]
        for rank, (value, _, chosen) in enumerate(sorted(solutions, key=lambda s: s[0], reverse=True)[:max(1, params.ants // 6)]):
            deposit = value / max(1, capacity) / (rank + 1)
            for i in chosen:
                tau[i] += deposit
        history.append(best["value"])
    return {**best, "history": history, "iterations": len(history), "status": status}

