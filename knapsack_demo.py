from __future__ import annotations
import random, time, json, sys, math
from dataclasses import dataclass

@dataclass(frozen=True)
class Item:
    name: str
    weight: int
    value: int


DEFAULT_ITEMS = (
    ("A", 6, 30), ("B", 3, 14), ("C", 4, 16), ("D", 2, 9),
    ("E", 7, 25), ("F", 5, 18), ("G", 9, 33), ("H", 4, 13),
    ("I", 8, 28), ("J", 3, 11), ("K", 6, 21), ("L", 5, 17),
    ("M", 10, 36), ("N", 2, 8), ("O", 7, 24)
)


def solve_backtracking(items, capacity):
    """Branch-and-bound Backtracking with a fractional-knapsack upper bound."""
    n = len(items)
    # Search high value/weight items first, but preserve original indexes in output.
    order = sorted(range(n), key=lambda i: items[i].value / items[i].weight, reverse=True)
    ordered = [items[i] for i in order]
    best_value, best_weight, best_indexes = 0, 0, []
    nodes = 0
    chosen = []

    def upper_bound(i, weight, value):
        """Optimistic LP relaxation: allow taking a fraction of the next item."""
        remaining = capacity - weight
        bound = float(value)
        for j in range(i, n):
            item = ordered[j]
            if item.weight <= remaining:
                remaining -= item.weight
                bound += item.value
            else:
                if remaining > 0:
                    bound += item.value * remaining / item.weight
                break
        return bound

    def visit(i, weight, value):
        nonlocal best_value, best_weight, best_indexes, nodes
        nodes += 1
        if weight > capacity or upper_bound(i, weight, value) <= best_value:
            return
        if i == n:
            best_value, best_weight = value, weight
            best_indexes = [order[k] for k in chosen]
            return
        item = ordered[i]
        if weight + item.weight <= capacity:
            chosen.append(i)
            visit(i + 1, weight + item.weight, value + item.value)
            chosen.pop()
        visit(i + 1, weight, value)
    visit(0, 0, 0)
    return {"value": best_value, "weight": best_weight, "indexes": best_indexes, "nodes": nodes}


def solve_aco(items, capacity, ants=36, iterations=90, alpha=1.0, beta=2.0,
              evaporation=0.25, seed=7):
    """From-scratch ACO. Ants roulette-select feasible items, guided by pheromone and value/weight."""
    if not items or capacity <= 0:
        return {"value": 0, "weight": 0, "indexes": [], "iterations": iterations,
                "history": [0] * iterations}
    rng = random.Random(seed)
    n = len(items)
    tau = [1.0] * n
    best = {"value": 0, "weight": 0, "indexes": []}
    history = []
    heuristic = [max(1e-9, item.value / item.weight) for item in items]
    for _ in range(iterations):
        iteration_solutions = []
        for _ant in range(ants):
            remaining = set(range(n))
            chosen, weight, value = [], 0, 0
            while remaining:
                feasible = [i for i in remaining if weight + items[i].weight <= capacity]
                if not feasible:
                    break
                desirabilities = [max(1e-12, tau[i] ** alpha * heuristic[i] ** beta) for i in feasible]
                total = sum(desirabilities)
                pick = rng.random() * total
                running = 0.0
                selected = feasible[-1]
                for i, d in zip(feasible, desirabilities):
                    running += d
                    if running >= pick:
                        selected = i
                        break
                remaining.remove(selected)
                chosen.append(selected)
                weight += items[selected].weight
                value += items[selected].value
                # Stop sometimes to diversify; an ant can also fill all remaining capacity.
                if remaining and rng.random() < 0.12:
                    break
            solution = {"value": value, "weight": weight, "indexes": chosen}
            iteration_solutions.append(solution)
            if value > best["value"]:
                best = solution
        tau = [max(1e-6, value * (1.0 - evaporation)) for value in tau]
        ranked = sorted(iteration_solutions, key=lambda s: s["value"], reverse=True)
        # Reinforce a small elite set; deposit is normalized by capacity.
        for rank, solution in enumerate(ranked[:max(1, ants // 6)]):
            deposit = (solution["value"] / max(1, capacity)) / (rank + 1)
            for i in solution["indexes"]:
                tau[i] += deposit
        history.append(best["value"])
    return {**best, "iterations": iterations, "history": history}


def parse_items(text):
    items = []
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 3:
            raise ValueError(f"Dòng {line_no}: dùng định dạng tên, trọng lượng, giá trị")
        name, weight_s, value_s = parts
        weight, value = int(weight_s), int(value_s)
        if weight <= 0 or value < 0:
            raise ValueError(f"Dòng {line_no}: trọng lượng phải > 0, giá trị phải >= 0")
        items.append(Item(name, weight, value))
    if not items:
        raise ValueError("Hãy nhập ít nhất một món.")
    return items


def benchmark():
    out = []
    # Use exactly the 15 items preloaded in the GUI and sample ten capacities.
    items = [Item(*row) for row in DEFAULT_ITEMS]
    total_weight = sum(item.weight for item in items)
    capacity_rng = random.Random(13_131)
    aco_seed_rng = random.Random(7)
    capacities = capacity_rng.sample(range(1, total_weight + 1), 10)
    for case_no, capacity in enumerate(capacities, 1):
        t0 = time.perf_counter()
        exact = solve_backtracking(items, capacity)
        bt_ms = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter()
        # Reproducible independent ACO seeds expose its run-to-run variation.
        aco_seed = aco_seed_rng.randrange(1, 1_000_000)
        approx = solve_aco(items, capacity, ants=36, iterations=90, seed=aco_seed)
        aco_ms = (time.perf_counter() - t0) * 1000
        gap = exact["value"] - approx["value"]
        out.append({
            "case": case_no,
            "n": len(items),
            "capacity": capacity,
            "capacity_seed": 13_131,
            "aco_seed": aco_seed,
            "capacity_density_actual": round(capacity / total_weight, 4),
            "items": [{"name": item.name, "weight": item.weight, "value": item.value} for item in items],
            "bt_value": exact["value"],
            "bt_weight": exact["weight"],
            "bt_ms": round(bt_ms, 3),
            "bt_nodes": exact["nodes"],
            "aco_value": approx["value"],
            "aco_weight": approx["weight"],
            "aco_ms": round(aco_ms, 3),
            "gap_value": gap,
            "gap_pct": round(gap / max(1, exact["value"]) * 100, 2),
            "status": "Bằng nhau" if gap == 0 else "Backtracking tốt hơn"
        })
    print(json.dumps(out, ensure_ascii=True, indent=2))


def main_gui():
    import tkinter as tk
    from tkinter import ttk, messagebox
    root = tk.Tk(); root.title("Knapsack Solver | Backtracking & ACO"); root.geometry("1120x760"); root.minsize(900, 650)
    style = ttk.Style(root); style.theme_use("clam")
    style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#17324d")
    style.configure("Sub.TLabel", font=("Segoe UI", 10), foreground="#52677d")
    style.configure("Run.TButton", font=("Segoe UI", 10, "bold"), padding=8)
    main = ttk.Frame(root, padding=18); main.pack(fill="both", expand=True)
    ttk.Label(main, text="Bài toán cái túi", style="Title.TLabel").pack(anchor="w")
    ttk.Label(main, text="Thêm món vào bảng, rồi chạy Backtracking hoặc ACO để so sánh.", style="Sub.TLabel").pack(anchor="w", pady=(2,12))
    top = ttk.Frame(main); top.pack(fill="x")
    ttk.Label(top, text="Sức chứa ba lô:").pack(side="left")
    capacity_var = tk.StringVar(value="42")
    ttk.Entry(top, textvariable=capacity_var, width=10).pack(side="left", padx=8)
    ttk.Label(top, text="ACO: 36 kiến, 90 vòng, seed 7 | benchmark: 10 sức chứa ngẫu nhiên").pack(side="left", padx=16)
    panes = ttk.Panedwindow(main, orient="horizontal"); panes.pack(fill="both", expand=True, pady=10)
    left = ttk.Frame(panes); right = ttk.Frame(panes); panes.add(left, weight=1); panes.add(right, weight=2)
    ttk.Label(left, text="Danh sách món").pack(anchor="w")
    table_frame = ttk.Frame(left)
    table_frame.pack(fill="both", expand=True, pady=(4,0))
    items_tree = ttk.Treeview(
        table_frame, columns=("name", "weight", "value"),
        show="headings", selectmode="browse", height=14
    )
    items_tree.heading("name", text="Tên món")
    items_tree.heading("weight", text="Trọng lượng")
    items_tree.heading("value", text="Giá trị")
    items_tree.column("name", width=90, anchor="w")
    items_tree.column("weight", width=85, anchor="center")
    items_tree.column("value", width=75, anchor="center")
    item_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=items_tree.yview)
    items_tree.configure(yscrollcommand=item_scroll.set)
    items_tree.pack(side="left", fill="both", expand=True)
    item_scroll.pack(side="right", fill="y")
    for row in DEFAULT_ITEMS:
        items_tree.insert("", "end", values=row)

    item_name_var = tk.StringVar()
    item_weight_var = tk.StringVar()
    item_value_var = tk.StringVar()
    item_form = ttk.Frame(left)
    item_form.pack(fill="x", pady=(8, 2))
    for col, label in enumerate(("Tên món", "Trọng lượng", "Giá trị")):
        ttk.Label(item_form, text=label).grid(row=0, column=col, sticky="w", padx=(0, 4))
    ttk.Entry(item_form, textvariable=item_name_var, width=11).grid(row=1, column=0, sticky="ew", padx=(0, 4))
    ttk.Entry(item_form, textvariable=item_weight_var, width=10).grid(row=1, column=1, sticky="ew", padx=(0, 4))
    ttk.Entry(item_form, textvariable=item_value_var, width=9).grid(row=1, column=2, sticky="ew")
    for column in range(3):
        item_form.columnconfigure(column, weight=1)

    def add_item():
        name = item_name_var.get().strip()
        try:
            weight = int(item_weight_var.get())
            value = int(item_value_var.get())
            if not name:
                raise ValueError("Nhập tên món.")
            if weight <= 0 or value < 0:
                raise ValueError("Trọng lượng phải lớn hơn 0, giá trị phải từ 0 trở lên.")
        except ValueError as exc:
            messagebox.showerror("Thông tin món chưa hợp lệ", str(exc) or "Trọng lượng và giá trị phải là số nguyên.")
            return
        items_tree.insert("", "end", values=(name, weight, value))
        item_name_var.set("")
        item_weight_var.set("")
        item_value_var.set("")

    def remove_item():
        selected = items_tree.selection()
        if selected:
            items_tree.delete(selected[0])

    def edit_item_cell(event):
        row_id = items_tree.identify_row(event.y)
        col_id = items_tree.identify_column(event.x)
        if not row_id or col_id not in ("#1", "#2", "#3"):
            return
        bounds = items_tree.bbox(row_id, col_id)
        if not bounds:
            return
        x, y, width, height = bounds
        values = list(items_tree.item(row_id, "values"))
        col_index = int(col_id[1:]) - 1
        editor = ttk.Entry(items_tree)
        editor.place(x=x, y=y, width=width, height=height)
        editor.insert(0, values[col_index])
        editor.select_range(0, "end")
        editor.focus_set()
        edit_committed = False

        def save_edit(_event=None):
            nonlocal edit_committed
            if edit_committed:
                return
            edit_committed = True
            new_value = editor.get().strip()
            try:
                if col_index == 0:
                    if not new_value:
                        raise ValueError("Tên món không được để trống.")
                    values[col_index] = new_value
                else:
                    number = int(new_value)
                    if col_index == 1 and number <= 0:
                        raise ValueError("Trọng lượng phải lớn hơn 0.")
                    if col_index == 2 and number < 0:
                        raise ValueError("Giá trị phải từ 0 trở lên.")
                    values[col_index] = number
                items_tree.item(row_id, values=values)
            except ValueError as exc:
                messagebox.showerror("Thông tin món chưa hợp lệ", str(exc) or "Trọng lượng và giá trị phải là số nguyên.")
            finally:
                editor.destroy()

        editor.bind("<Return>", save_edit)
        editor.bind("<FocusOut>", save_edit)

    items_tree.bind("<Double-1>", edit_item_cell)
    item_buttons = ttk.Frame(left)
    item_buttons.pack(fill="x", pady=(2, 4))
    ttk.Button(item_buttons, text="Thêm món", command=add_item).pack(side="left")
    ttk.Button(item_buttons, text="Xóa món đã chọn", command=remove_item).pack(side="left", padx=6)
    ttk.Label(left, text="Nhấp đúp vào ô để sửa.", style="Sub.TLabel").pack(anchor="w")
    ttk.Label(right, text="Kết quả", font=("Segoe UI", 11, "bold")).pack(anchor="w")
    result_frame = ttk.Frame(right)
    result_frame.pack(fill="x", expand=False, pady=(4, 0))
    result_columns = ("algorithm", "items", "weight", "value", "time", "detail")
    results_tree = ttk.Treeview(
        result_frame, columns=result_columns, show="headings", height=8,
        selectmode="browse"
    )
    result_headers = {
        "algorithm": "Thuật toán", "items": "Món được chọn",
        "weight": "Cân nặng", "value": "Giá trị",
        "time": "Thời gian", "detail": "Thông tin thêm"
    }
    result_widths = {
        "algorithm": 105, "items": 120, "weight": 85,
        "value": 55, "time": 75, "detail": 95
    }
    for column in result_columns:
        results_tree.heading(column, text=result_headers[column])
        results_tree.column(
            column, width=result_widths[column],
            anchor="w" if column in ("algorithm", "items", "detail") else "center",
            stretch=True
        )
    results_tree.tag_configure("best", background="#E3F2E8")
    results_tree.tag_configure("other", background="#F5F8FB")
    result_y_scroll = ttk.Scrollbar(result_frame, orient="vertical", command=results_tree.yview)
    result_x_scroll = ttk.Scrollbar(result_frame, orient="horizontal", command=results_tree.xview)
    results_tree.configure(yscrollcommand=result_y_scroll.set, xscrollcommand=result_x_scroll.set)
    results_tree.grid(row=0, column=0, sticky="nsew")
    result_y_scroll.grid(row=0, column=1, sticky="ns")
    result_x_scroll.grid(row=1, column=0, sticky="ew")
    result_frame.rowconfigure(0, weight=1)
    result_frame.columnconfigure(0, weight=1)
    comparison_var = tk.StringVar(value="Chọn thuật toán để xem kết quả.")
    ttk.Label(
        right, textvariable=comparison_var, style="Sub.TLabel",
        wraplength=540, justify="left"
    ).pack(fill="x", anchor="w", pady=(8, 0))

    ttk.Label(right, text="Biểu đồ hội tụ ACO", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(12, 2))
    chart = tk.Canvas(
        right, height=245, background="white", highlightthickness=1,
        highlightbackground="#D4DDE5"
    )
    chart.pack(fill="both", expand=True)
    chart_history = []

    def draw_convergence(history=None):
        nonlocal chart_history
        if history is not None:
            chart_history = list(history)
        chart.delete("all")
        width = max(chart.winfo_width(), 480)
        height = max(chart.winfo_height(), 220)
        left_pad, right_pad, top_pad, bottom_pad = 58, 20, 18, 42
        plot_w = width - left_pad - right_pad
        plot_h = height - top_pad - bottom_pad
        if not chart_history:
            chart.create_text(
                width / 2, height / 2,
                text="Chạy ACO hoặc So sánh cả hai để xem tiến trình hội tụ.",
                fill="#657789", font=("Segoe UI", 10)
            )
            return

        count = len(chart_history)
        max_value = max(chart_history) if chart_history else 0
        y_max = max(1, int(math.ceil(max_value / 10.0) * 10))
        grid_color = "#E3E9EF"
        axis_color = "#667788"
        for tick in range(6):
            fraction = tick / 5
            y = top_pad + plot_h * (1 - fraction)
            value = y_max * fraction
            chart.create_line(left_pad, y, width - right_pad, y, fill=grid_color)
            chart.create_text(left_pad - 9, y, text=f"{value:.0f}", anchor="e",
                              fill=axis_color, font=("Segoe UI", 8))
        x_ticks = min(6, max(1, count - 1))
        for tick in range(x_ticks + 1):
            fraction = tick / x_ticks if x_ticks else 0
            x = left_pad + plot_w * fraction
            iteration = round((count - 1) * fraction) + 1
            chart.create_line(x, top_pad, x, top_pad + plot_h, fill=grid_color)
            chart.create_text(x, top_pad + plot_h + 15, text=str(iteration),
                              fill=axis_color, font=("Segoe UI", 8))

        chart.create_line(left_pad, top_pad, left_pad, top_pad + plot_h,
                          fill=axis_color, width=1)
        chart.create_line(left_pad, top_pad + plot_h, width - right_pad,
                          top_pad + plot_h, fill=axis_color, width=1)
        chart.create_text(left_pad + plot_w / 2, height - 9,
                          text="Vòng lặp", fill=axis_color,
                          font=("Segoe UI", 9))
        chart.create_text(13, top_pad + plot_h / 2, text="Giá trị tốt nhất",
                          angle=90, fill=axis_color, font=("Segoe UI", 9))

        points = []
        for index, value in enumerate(chart_history):
            x_fraction = index / max(1, count - 1)
            x = left_pad + plot_w * x_fraction
            y = top_pad + plot_h * (1 - value / y_max)
            points.extend((x, y))
        if len(points) >= 4:
            chart.create_line(*points, fill="#247A54", width=2, smooth=True)
        elif len(points) == 2:
            chart.create_oval(points[0] - 3, points[1] - 3,
                              points[0] + 3, points[1] + 3,
                              fill="#247A54", outline="#247A54")
        final_value = chart_history[-1]
        chart.create_text(width - right_pad, top_pad + 2,
                          text=f"Cuối: {final_value}", anchor="ne",
                          fill="#247A54", font=("Segoe UI", 9, "bold"))

    chart.bind("<Configure>", lambda _event: draw_convergence())
    draw_convergence()

    def run(mode):
        try:
            items = []
            for row_id in items_tree.get_children():
                name, weight, value = items_tree.item(row_id, "values")
                items.append(Item(str(name), int(weight), int(value)))
            if not items:
                raise ValueError("Bảng cần có ít nhất một món.")
            cap = int(capacity_var.get())
            if cap <= 0: raise ValueError("Sức chứa phải lớn hơn 0.")
            runs = []
            if mode == "bt":
                t0 = time.perf_counter()
                sol = solve_backtracking(items, cap)
                elapsed = (time.perf_counter() - t0) * 1000
                runs.append(("Backtracking", sol, elapsed))
            elif mode == "aco":
                t0 = time.perf_counter()
                sol = solve_aco(items, cap)
                elapsed = (time.perf_counter() - t0) * 1000
                runs.append(("ACO", sol, elapsed))
            else:
                t0 = time.perf_counter()
                bt = solve_backtracking(items, cap)
                bt_elapsed = (time.perf_counter() - t0) * 1000
                t0 = time.perf_counter()
                ac = solve_aco(items, cap)
                ac_elapsed = (time.perf_counter() - t0) * 1000
                runs.extend((("Backtracking", bt, bt_elapsed), ("ACO", ac, ac_elapsed)))

            for row_id in results_tree.get_children():
                results_tree.delete(row_id)
            best_value = max(solution["value"] for _, solution, _ in runs)
            for algorithm, solution, elapsed in runs:
                names = ", ".join(items[i].name for i in solution["indexes"]) or "Không chọn món"
                detail = (
                    f"{solution['nodes']:,} nút" if algorithm == "Backtracking"
                    else f"{solution['iterations']} vòng; heuristic"
                )
                tag = "best" if solution["value"] == best_value else "other"
                results_tree.insert(
                    "", "end", values=(algorithm, names,
                    f"{solution['weight']} / {cap}", solution["value"],
                    f"{elapsed:.3f} ms", detail), tags=(tag,)
                )

            if len(runs) == 2:
                bt_value, aco_value = runs[0][1]["value"], runs[1][1]["value"]
                gap = bt_value - aco_value
                gap_pct = gap / max(1, bt_value) * 100
                if gap == 0:
                    comparison_var.set(
                        f"So sánh giá trị: hai thuật toán cùng đạt {bt_value}.\n"
                        f"Backtracking xác nhận tối ưu; ACO không bảo đảm luôn tối ưu."
                    )
                else:
                    comparison_var.set(
                        f"So sánh giá trị: Backtracking cao hơn ACO {gap} \n"
                        f"({gap_pct:.1f}%). Backtracking là nghiệm tối ưu trên dữ liệu này."
                    )
            elif runs[0][0] == "Backtracking":
                comparison_var.set("Backtracking tìm nghiệm tối ưu nếu hoàn tất chạy.")
            else:
                comparison_var.set("ACO là thuật toán heuristic; kết quả có thể chưa tối ưu.")
            aco_run = next((solution for algorithm, solution, _ in runs if algorithm == "ACO"), None)
            draw_convergence(aco_run["history"] if aco_run else [])
        except Exception as e: messagebox.showerror("Dữ liệu chưa hợp lệ", str(e))
    buttons=ttk.Frame(main); buttons.pack(fill="x", pady=(4,0))
    ttk.Button(buttons,text="Chạy Backtracking",style="Run.TButton",command=lambda:run("bt")).pack(side="left",padx=(0,8))
    ttk.Button(buttons,text="Chạy ACO",style="Run.TButton",command=lambda:run("aco")).pack(side="left",padx=8)
    ttk.Button(buttons,text="So sánh cả hai",style="Run.TButton",command=lambda:run("both")).pack(side="left",padx=8)
    ttk.Label(main,text="Lưu ý: Backtracking cho lời giải tối ưu; ACO là thuật toán heuristic nên không đảm bảo tối ưu.",style="Sub.TLabel").pack(anchor="w",pady=(8,0))
    root.mainloop()

if __name__ == "__main__":
    if "--benchmark" in sys.argv:
        benchmark()
    else:
        main_gui()
