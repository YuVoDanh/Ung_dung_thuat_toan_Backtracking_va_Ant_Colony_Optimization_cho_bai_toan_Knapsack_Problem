import time
import bisect
from fractions import Fraction

from models import validate_problem
from algorithms.common import stop_reason

def solve_backtracking(items, capacity, timeout=None, cancel=None):
    """Exact branch-and-bound with an integer fractional-knapsack upper bound."""
    validate_problem(items, capacity)
    deadline = time.perf_counter() + timeout if timeout is not None else None
    order = sorted(range(len(items)), key=lambda i: Fraction(items[i].value, items[i].weight), reverse=True)
    ordered = [items[i] for i in order]
    n = len(order)
    pw, pv = [0], [0]
    for x in ordered:
        pw.append(pw[-1] + x.weight)
        pv.append(pv[-1] + x.value)

    def bound(i, weight, value):
        remaining = capacity - weight
        j = bisect.bisect_right(pw, pw[i] + remaining, lo=i, hi=n + 1) - 1
        result = value + pv[j] - pv[i]
        if j < n:
            left = remaining - (pw[j] - pw[i])
            result += ordered[j].value * left // ordered[j].weight
        return result

    # A feasible greedy incumbent makes early pruning effective.
    best_value = best_weight = best_mask = 0
    for original in order:
        x = items[original]
        if best_weight + x.weight <= capacity:
            best_weight += x.weight
            best_value += x.value
            best_mask |= 1 << original
    stack = [(0, 0, 0, 0)]
    nodes, status = 0, "optimal"
    while stack:
        reason = stop_reason(deadline, cancel)
        if reason:
            status = reason
            break
        i, weight, value, mask = stack.pop()
        nodes += 1
        if value > best_value:
            best_value, best_weight, best_mask = value, weight, mask
        if i == n or bound(i, weight, value) <= best_value:
            continue
        x = ordered[i]
        stack.append((i + 1, weight, value, mask))
        if weight + x.weight <= capacity:
            stack.append((i + 1, weight + x.weight, value + x.value, mask | (1 << order[i])))
    return {"value": best_value, "weight": best_weight,
            "indexes": [i for i in range(n) if best_mask & (1 << i)],
            "nodes": nodes, "status": status, "optimal": status == "optimal"}

