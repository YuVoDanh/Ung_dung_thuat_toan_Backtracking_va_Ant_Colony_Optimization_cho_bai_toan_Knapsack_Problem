import tempfile
import unittest
from itertools import product
from pathlib import Path

from algorithms.backtracking import solve_backtracking
from algorithms.aco import solve_aco
from models import Item, AcoParams
from data.benchmark_loader import (
    BENCHMARK_DIR, SAMPLE_FILE, benchmark_manifest, compile_value_formula,
    generate_items, read_problem,
)
from data.benchmark import run_benchmark


class ProjectTests(unittest.TestCase):
    def test_backtracking_matches_exhaustive_search(self):
        items = [Item("A", 3, 7), Item("B", 4, 10), Item("C", 5, 12), Item("D", 2, 4)]
        capacity = 8
        expected = max(sum(x.value for x, bit in zip(items, bits) if bit)
                       for bits in product((0, 1), repeat=len(items))
                       if sum(x.weight for x, bit in zip(items, bits) if bit) <= capacity)
        result = solve_backtracking(items, capacity)
        self.assertTrue(result["optimal"])
        self.assertEqual(result["value"], expected)
        self.assertLessEqual(result["weight"], capacity)

    def test_aco_feasible_and_repeatable(self):
        items = generate_items(30, "uncorrelated", 12)
        params = AcoParams(8, 10, seed=42)
        a = solve_aco(items, 6000, params)
        b = solve_aco(items, 6000, params)
        self.assertEqual(a, b)
        self.assertLessEqual(a["weight"], 6000)
        self.assertEqual(a["value"], sum(items[i].value for i in a["indexes"]))

    def test_formula(self):
        self.assertEqual(compile_value_formula("2*w + r")(10, 3), 23)
        with self.assertRaises(ValueError):
            compile_value_formula("__import__('os')")

    def test_sample_and_benchmarks(self):
        items, _ = read_problem(SAMPLE_FILE)
        self.assertEqual(len(items), 20)
        records = benchmark_manifest(BENCHMARK_DIR)
        self.assertEqual(len(records), 10)
        for (_, n), record in records.items():
            items, capacity = read_problem(BENCHMARK_DIR / record["file"])
            self.assertEqual(len(items), n)
            self.assertGreater(capacity, 0)

    def test_benchmark_output(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            rows = run_benchmark([30], ["uncorrelated"], 1, 2,
                                 AcoParams(3, 3), output, BENCHMARK_DIR)
            self.assertEqual(rows[0]["bt_value"], rows[0]["reference_optimum"])
            self.assertTrue((output / "results.csv").exists())
            self.assertTrue((output / "time_by_size.svg").exists())


if __name__ == "__main__":
    unittest.main()

