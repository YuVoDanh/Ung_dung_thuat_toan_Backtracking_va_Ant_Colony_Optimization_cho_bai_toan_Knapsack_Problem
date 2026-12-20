import ast
import csv
import json
import random
from pathlib import Path

from models import FAMILIES, Item, validate_problem

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BENCHMARK_DIR = Path(__file__).resolve().parent / "benchmark_data"
SAMPLE_FILE = Path(__file__).resolve().parent / "du_lieu_mau_knapsack.csv"

def compile_value_formula(expression):
    """Compile integer arithmetic using only w, r, +, -, *, and //."""
    if len(expression) > 120:
        raise ValueError("Công thức quá dài.")
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError) as exc:
        raise ValueError("Công thức không hợp lệ. Ví dụ w + r.") from exc
    if len(list(ast.walk(tree))) > 40:
        raise ValueError("Công thức quá phức tạp.")

    def evaluate(node, w, r):
        if isinstance(node, ast.Expression):
            return evaluate(node.body, w, r)
        if isinstance(node, ast.Constant) and type(node.value) is int:
            value = node.value
        elif isinstance(node, ast.Name) and node.id in ("w", "r"):
            value = w if node.id == "w" else r
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand, w, r) * (-1 if isinstance(node.op, ast.USub) else 1)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv)):
            a, b = evaluate(node.left, w, r), evaluate(node.right, w, r)
            if isinstance(node.op, ast.Add):
                value = a + b
            elif isinstance(node.op, ast.Sub):
                value = a - b
            elif isinstance(node.op, ast.Mult):
                value = a * b
            else:
                if b == 0:
                    raise ValueError("Công thức không được chia cho 0.")
                value = a // b
        else:
            raise ValueError("Chỉ dùng w, r, số nguyên và các phép +, -, *, //.")
        if abs(value) > 10**12:
            raise ValueError("Kết quả trung gian của công thức quá lớn.")
        return value

    # Validate syntax and operators before generating a potentially large set.
    def check(node):
        if isinstance(node, ast.Expression):
            check(node.body)
        elif isinstance(node, ast.Constant) and type(node.value) is int:
            pass
        elif isinstance(node, ast.Name) and node.id in ("w", "r"):
            pass
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            check(node.operand)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv)):
            check(node.left)
            check(node.right)
        else:
            raise ValueError("Chỉ dùng w, r, số nguyên và các phép +, -, *, //.")

    check(tree)
    return lambda w, r: evaluate(tree, w, r)


def generate_items(n, family, seed, weight_range=(1, 1000), value_range=(1, 1000),
                   offset_range=(1, 20), formula="w + r"):
    if n < 1 or family not in FAMILIES:
        raise ValueError("Quy mô hoặc dạng dữ liệu không hợp lệ.")
    if any(lo < 1 or hi < lo for lo, hi in (weight_range, value_range, offset_range)):
        raise ValueError("Khoảng ngẫu nhiên cần có cận dưới dương và cận trên lớn hơn hoặc bằng cận dưới.")
    rng = random.Random(seed)
    value_formula = compile_value_formula(formula) if family == "strongly_correlated" else None
    items = []
    for i in range(n):
        weight = rng.randint(*weight_range)
        value = rng.randint(*value_range) if value_formula is None else value_formula(weight, rng.randint(*offset_range))
        if value < 1:
            raise ValueError("Công thức phải tạo giá trị nguyên dương cho mọi món.")
        items.append(Item(f"M{i+1}", weight, value))
    return items


def parse_items(text):
    lines = [line.strip() for line in text.lstrip("\ufeff").splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if not lines:
        raise ValueError("Tệp không có dữ liệu.")
    delimiter = ";" if ";" in lines[0] else ","
    items = []
    for line_no, row in enumerate(csv.reader(lines, delimiter=delimiter), 1):
        row = [v.strip() for v in row]
        if line_no == 1 and len(row) == 3 and row[0].lower() in ("name", "tên", "tên món", "ten", "item"):
            continue
        try:
            if len(row) != 3:
                raise ValueError()
            item = Item(row[0], int(row[1]), int(row[2]))
            validate_problem([item], 1)
        except ValueError as exc:
            raise ValueError(f"Dòng {line_no} cần có tên, trọng lượng nguyên dương, giá trị nguyên không âm.") from exc
        items.append(item)
    if not items:
        raise ValueError("Tệp không có món hợp lệ.")
    return items


def benchmark_manifest(data_dir):
    path = Path(data_dir) / "manifest.json"
    if not path.exists():
        return {}
    records = json.loads(path.read_text(encoding="utf-8"))
    return {(r["family"], r["n"]): r for r in records}


def read_problem(path):
    """Read name,weight,value CSV/TXT or Jooken test.in (id,profit,weight; final capacity)."""
    text = Path(path).read_text(encoding="utf-8-sig")
    lines = [s.strip() for s in text.splitlines() if s.strip() and not s.lstrip().startswith("#")]
    if Path(path).suffix.lower() == ".kp":
        try:
            n, capacity = int(lines[0]), int(lines[1])
            if n < 1 or len(lines) != n + 2:
                raise ValueError()
            items = []
            for i, line in enumerate(lines[2:], 1):
                value, weight = map(int, line.split())
                items.append(Item(f"M{i}", weight, value))
            validate_problem(items, capacity)
            return items, capacity
        except (ValueError, IndexError) as exc:
            raise ValueError("Tệp .kp cần có n, sức chứa, rồi n dòng giá trị và trọng lượng.") from exc
    if lines and lines[0].isdigit():
        n = int(lines[0])
        if len(lines) != n + 2:
            raise ValueError("Tệp test.in phải gồm n, n dòng id giá trị trọng lượng và sức chứa.")
        try:
            items = []
            for line in lines[1:n+1]:
                ident, value, weight = map(int, line.split())
                items.append(Item(str(ident), weight, value))
            capacity = int(lines[-1])
        except ValueError as exc:
            raise ValueError("Định dạng test.in không hợp lệ.") from exc
        validate_problem(items, capacity)
        return items, capacity
    return parse_items(text), None
