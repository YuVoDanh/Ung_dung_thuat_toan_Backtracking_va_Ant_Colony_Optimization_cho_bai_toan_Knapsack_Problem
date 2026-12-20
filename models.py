from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class Item:
    name: str
    weight: int
    value: int


@dataclass(frozen=True)
class AcoParams:
    ants: int = 36
    iterations: int = 90
    alpha: float = 1.0
    beta: float = 2.0
    evaporation: float = 0.25
    seed: int = 7

    def validate(self):
        if self.ants < 1 or self.iterations < 1:
            raise ValueError("Số kiến và số vòng phải lớn hơn 0.")
        if not all(math.isfinite(x) for x in (self.alpha, self.beta, self.evaporation)):
            raise ValueError("Tham số ACO phải là số hữu hạn.")
        if self.alpha < 0 or self.beta < 0 or not 0 < self.evaporation < 1:
            raise ValueError("Alpha, beta phải >= 0 và rho phải nằm giữa 0 và 1.")


SIZES = (30, 50, 100, 200, 500)
FAMILIES = ("uncorrelated", "strongly_correlated")

def validate_problem(items, capacity):
    if not items or capacity < 1:
        raise ValueError("Cần ít nhất một món và sức chứa lớn hơn 0.")
    if any(not x.name or x.weight <= 0 or x.value < 0 for x in items):
        raise ValueError("Tên món không được trống, trọng lượng > 0 và giá trị >= 0.")
