import csv
import json
import math
import time
from dataclasses import asdict
from html import escape

from algorithms.backtracking import solve_backtracking
from algorithms.aco import solve_aco
from models import AcoParams, FAMILIES
from data.benchmark_loader import benchmark_manifest, generate_items, read_problem

def timed_run(items, capacity, params, timeout, cancel=None):
    start = time.perf_counter()
    bt = solve_backtracking(items, capacity, timeout, cancel)
    bt["ms"] = (time.perf_counter() - start) * 1000
    if cancel is not None and cancel.is_set():
        return bt, None
    start = time.perf_counter()
    ac = solve_aco(items, capacity, params, timeout, cancel)
    ac["ms"] = (time.perf_counter() - start) * 1000
    return bt, ac


def write_svg(path, rows, metric):
    """Write a standalone log-time or certified-gap chart grouped by family."""
    width, height, left, top, right, bottom = 900, 470, 85, 50, 35, 90
    pw, ph = width-left-right, height-top-bottom
    sizes = sorted({r["n"] for r in rows})
    vals = [r["bt_ms"] for r in rows] + [r["aco_ms"] for r in rows] if metric == "time" else [r["gap_pct"] for r in rows if r["gap_pct"] is not None]
    if metric == "time":
        lo = math.floor(math.log10(max(0.001, min(vals))))
        hi = max(lo + 1, math.ceil(math.log10(max(vals))))
        transform = lambda v: math.log10(max(0.001, v))
        ticks = list(range(lo, hi+1))
        title, ylabel = "Thời gian theo số vật phẩm", "Thời gian (ms, thang log)"
    else:
        lo, hi = 0, max(1, math.ceil(max(vals, default=0)))
        transform = lambda v: v
        ticks = [lo + (hi-lo)*i/5 for i in range(6)]
        title, ylabel = "Chênh lệch ACO so với tối ưu đã xác nhận", "Chênh lệch (%)"
    y = lambda v: top + ph * (1-(transform(v)-lo)/(hi-lo))
    x = lambda n: left + pw * sizes.index(n) / max(1, len(sizes)-1)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<g font-family="Arial, sans-serif" fill="#23354a">',
             f'<text x="{width/2}" y="26" text-anchor="middle" font-size="19" font-weight="bold">{escape(title)}</text>']
    if metric == "time":
        parts.append(f'<text x="{width/2}" y="43" text-anchor="middle" font-size="11">Dấu × biểu thị lần chạy chưa hoàn tất</text>')
    for tick in ticks:
        yy = top + ph*(1-(tick-lo)/(hi-lo))
        label = f"10^{tick}" if metric == "time" else f"{tick:g}"
        parts += [f'<path d="M{left} {yy}H{width-right}" stroke="#dce3eb"/>',
                  f'<text x="{left-8}" y="{yy+4}" text-anchor="end" font-size="12">{label}</text>']
    for n in sizes:
        parts.append(f'<text x="{x(n)}" y="{top+ph+20}" text-anchor="middle" font-size="12">{n}</text>')
    parts += [f'<text x="{left+pw/2}" y="{height-35}" text-anchor="middle" font-size="14">Số vật phẩm n</text>',
              f'<text transform="translate(19 {top+ph/2}) rotate(-90)" text-anchor="middle" font-size="13">{escape(ylabel)}</text>']
    series = [(f, alg) for f in FAMILIES for alg in (("bt", "aco") if metric == "time" else ("gap",))]
    colors = ["#1769aa", "#db6b23", "#25865a", "#9c4798"]
    for k, (family, alg) in enumerate(series):
        color = colors[k]
        points = []
        for n in sizes:
            group = [r for r in rows if r["family"] == family and r["n"] == n]
            if metric == "time":
                values = []
                for r in group:
                    if r[f"{alg}_status"] in ("optimal", "completed"):
                        values.append(r[f"{alg}_ms"])
                    else:
                        xx, yy = x(n), y(r[f"{alg}_ms"])
                        parts.append(f'<path d="M{xx-5} {yy-5}l10 10m-10 0l10 -10" stroke="{color}" stroke-width="2"/>')
            else:
                values = [r["gap_pct"] for r in group if r["gap_pct"] is not None]
            if values:
                # Repetitions are plotted individually; connect only single observations.
                for v in values:
                    parts.append(f'<circle cx="{x(n)}" cy="{y(v)}" r="4" fill="{color}"/>')
                if len(values) == 1:
                    points.append((x(n), y(values[0])))
        if len(points) > 1:
            parts.append('<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (color, " ".join(f"{a},{b}" for a,b in points)))
        label = ("Không tương quan" if family == "uncorrelated" else "Tương quan mạnh") + (" · " + ("BT" if alg == "bt" else "ACO") if metric == "time" else "")
        lx = left + k * (pw / len(series))
        parts.append(f'<text x="{lx}" y="{height-10}" fill="{color}" font-size="12">{escape(label)}</text>')
    parts.append('</g></svg>')
    path.write_text("\n".join(parts), encoding="utf-8")


def run_benchmark(sizes, families, repeats, timeout, params, output_dir, data_dir):
    if not math.isfinite(timeout) or timeout <= 0 or repeats < 1 or not sizes or not families or any(n < 1 for n in sizes):
        raise ValueError("Quy mô, số lần lặp và giới hạn thời gian phải lớn hơn 0.")
    params.validate()
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = benchmark_manifest(data_dir)
    rows = []
    for family in families:
        for n in sizes:
            for trial in range(repeats):
                seed = 20261219 + FAMILIES.index(family)*100000 + n*100
                record = manifest.get((family, n), {})
                standard = data_dir / f"{family}_{n}.kp"
                if standard.exists():
                    items, capacity = read_problem(standard)
                    if len(items) != n:
                        raise ValueError(f"{standard.name} không có đúng {n} món.")
                    source = f"{record.get('source', 'local')}:{record.get('instance_id', standard.name)}"
                else:
                    items = generate_items(n, family, seed)
                    capacity = max(1, sum(x.weight for x in items) // 2)
                    source = "generated"
                p = AcoParams(**{**asdict(params), "seed": params.seed + seed + trial})
                bt, ac = timed_run(items, capacity, p, timeout)
                reference = record.get("reference_optimum") if standard.exists() else None
                if reference is not None and bt["optimal"] and bt["value"] != reference:
                    raise ValueError(f"Nghiệm BT không khớp nghiệm tham chiếu của {standard.name}.")
                gap = (bt["value"] - ac["value"]) / max(1, bt["value"]) * 100 if bt["optimal"] else None
                row = {"family": family, "n": n, "trial": trial+1, "source": source,
                       "data_seed": seed if source == "generated" else None,
                       "reference_optimum": reference,
                       "aco_seed": p.seed, "capacity": capacity, "timeout_s": timeout,
                       "bt_value": bt["value"], "bt_weight": bt["weight"], "bt_ms": round(bt["ms"], 3),
                       "bt_nodes": bt["nodes"], "bt_status": bt["status"],
                       "aco_value": ac["value"], "aco_weight": ac["weight"], "aco_ms": round(ac["ms"], 3),
                       "aco_iterations": ac["iterations"], "aco_status": ac["status"],
                       "gap_pct": round(gap, 4) if gap is not None else None}
                rows.append(row)
                print(f"{family} n={n} trial={trial+1} BT={bt['status']} {row['bt_ms']}ms ACO={ac['status']} {row['aco_ms']}ms", flush=True)
    (output_dir / "results.json").write_text(json.dumps({"parameters": asdict(params), "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    with (output_dir / "results.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_svg(output_dir / "time_by_size.svg", rows, "time")
    write_svg(output_dir / "quality_by_size.svg", rows, "quality")
    lines = ["# Kết quả thực nghiệm Knapsack 0/1", "",
             f"Giới hạn mỗi thuật toán là {timeout:g} giây. Nguồn từng ca nằm trong cột Nguồn. Dữ liệu sinh dùng W bằng một nửa tổng trọng lượng, với v = w + r và r trong [1,20] cho nhóm tương quan mạnh. Các tệp benchmark giữ nguyên sức chứa của nguồn.", "",
             "| Dữ liệu | n | Nguồn | BT (ms) | Trạng thái BT | ACO (ms) | Trạng thái ACO | Giá trị BT | Giá trị ACO | Gap (%) |",
             "|---|---:|---|---:|---|---:|---|---:|---:|---:|"]
    for r in rows:
        gap = "Chưa xác nhận" if r["gap_pct"] is None else f"{r['gap_pct']:.4f}"
        lines.append(f"| {r['family']} | {r['n']} | {r['source']} | {r['bt_ms']:.3f} | {r['bt_status']} | {r['aco_ms']:.3f} | {r['aco_status']} | {r['bt_value']} | {r['aco_value']} | {gap} |")
    lines += ["", "## Nhận xét về ngưỡng thời gian", ""]
    for family in families:
        group = [r for r in rows if r["family"] == family]
        timeouts = sorted({r["n"] for r in group if r["bt_status"] == "timeout"})
        faster = sorted({r["n"] for r in group if r["bt_status"] == "optimal" and r["aco_status"] == "completed" and r["aco_ms"] < r["bt_ms"]})
        capped = sorted({r["n"] for r in group if r["bt_status"] == "timeout" and r["aco_status"] == "completed"})
        lines.append(f"- {family}: BT hết hạn lần đầu ở n = {timeouts[0] if timeouts else 'chưa quan sát'}. Khi cả hai hoàn tất, ACO nhanh hơn ở {faster if faster else 'chưa quan sát'}. ACO hoàn tất trong khi BT hết hạn ở {capped if capped else 'chưa quan sát'}.")
    lines += ["", "Các ngưỡng trên chỉ mô tả những mẫu đã chạy. Khi BT hết hạn, giá trị BT là nghiệm khả thi tốt nhất đã tìm thấy và gap tối ưu chưa xác nhận. Khi ACO hết hạn, giá trị là nghiệm tốt nhất tại thời điểm dừng. Cần thêm mẫu quanh ngưỡng để xác định điểm hòa vốn ổn định."]
    (output_dir / "nhan_xet.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return rows
