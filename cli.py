import argparse
import sys
from pathlib import Path

from data.benchmark_loader import BENCHMARK_DIR, PROJECT_ROOT
from data.benchmark import run_benchmark
from models import AcoParams, FAMILIES, SIZES


def run_cli():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Knapsack 0/1")
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--sizes", type=int, nargs="+", default=list(SIZES))
    parser.add_argument("--families", choices=FAMILIES, nargs="+", default=list(FAMILIES))
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--ants", type=int, default=36)
    parser.add_argument("--iterations", type=int, default=90)
    parser.add_argument("--alpha", type=float, default=1.0)
    parser.add_argument("--beta", type=float, default=2.0)
    parser.add_argument("--rho", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "ket_qua_benchmark")
    parser.add_argument("--data-dir", type=Path, default=BENCHMARK_DIR)
    args = parser.parse_args()
    if args.benchmark:
        params = AcoParams(args.ants, args.iterations, args.alpha, args.beta, args.rho, args.seed)
        run_benchmark(args.sizes, args.families, args.repeats, args.timeout,
                      params, args.output_dir, args.data_dir)
        print(f"Kết quả: {args.output_dir.resolve()}")
    else:
        from ui.app import run_app
        run_app()


