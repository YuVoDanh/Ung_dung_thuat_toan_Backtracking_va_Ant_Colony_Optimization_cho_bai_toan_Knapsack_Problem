import math
import random
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

from models import Item, AcoParams, validate_problem
from data.benchmark_loader import (
    BENCHMARK_DIR, benchmark_manifest, compile_value_formula, generate_items, read_problem,
)
from ui.dialogs import ItemDialog
from ui.handlers import RunHandlers

def run_app():

    root = tk.Tk()
    root.title("Knapsack | Backtracking và ACO")
    root.geometry(f"{min(1060, root.winfo_screenwidth()-40)}x{min(740, root.winfo_screenheight()-70)}")
    root.minsize(740, 480)
    frame = ttk.Frame(root, padding=10)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Knapsack", font=("Segoe UI", 16, "bold")).pack(anchor="w")

    controls = ttk.LabelFrame(frame, text="Dữ liệu đầu vào", padding=6)
    controls.pack(fill="x", pady=4)
    cap = tk.StringVar(value="1")
    size = tk.StringVar(value="30")
    labels = {"Uncorrelated (độc lập)": "uncorrelated",
              "Strongly correlated (tương quan mạnh)": "strongly_correlated"}
    family = tk.StringVar(value="Uncorrelated (độc lập)")
    ttk.Label(controls, text="Loại").grid(row=0, column=0, padx=3, sticky="w")
    family_combo = ttk.Combobox(controls, textvariable=family, values=list(labels), state="readonly", width=34)
    family_combo.grid(row=0, column=1, padx=3, sticky="ew")
    ttk.Label(controls, text="Số món").grid(row=0, column=2, padx=3)
    ttk.Entry(controls, textvariable=size, width=7).grid(row=0, column=3, padx=3)
    ttk.Label(controls, text="Sức chứa").grid(row=0, column=4, padx=3)
    ttk.Entry(controls, textvariable=cap, width=10).grid(row=0, column=5, padx=3)
    controls.columnconfigure(1, weight=1)
    ranges = ttk.Frame(controls)
    ranges.grid(row=1, column=0, columnspan=6, sticky="ew", pady=4)
    weight_lo, weight_hi = tk.StringVar(value="1"), tk.StringVar(value="1000")
    value_lo, value_hi = tk.StringVar(value="1"), tk.StringVar(value="1000")
    value_label = tk.StringVar(value="Giá trị từ")
    for label, var, width in (("Khối lượng từ", weight_lo, 6), ("đến", weight_hi, 6),
                              (value_label, value_lo, 6), ("đến", value_hi, 6)):
        if isinstance(label, tk.StringVar):
            ttk.Label(ranges, textvariable=label).pack(side="left", padx=3)
        else:
            ttk.Label(ranges, text=label).pack(side="left", padx=3)
        ttk.Entry(ranges, textvariable=var, width=width).pack(side="left", padx=2)
    ttk.Button(ranges, text="Tạo dữ liệu ngẫu nhiên", command=lambda: generate()).pack(side="left", padx=8)

    formula = tk.StringVar(value="w + r")
    def edit_formula():
        value = simpledialog.askstring("Sửa công thức", "Công thức", initialvalue=formula.get(), parent=root)
        if value is None:
            return
        try:
            value = value.strip()
            compile_value_formula(value)
            formula.set(value)
        except ValueError as exc:
            messagebox.showerror("Công thức chưa hợp lệ", str(exc), parent=root)

    formula_button = ttk.Button(controls, text="Sửa công thức", command=edit_formula, state="disabled")
    formula_button.grid(row=2, column=0, columnspan=2, sticky="w", padx=3, pady=3)

    def change_family(event=None):
        strong = labels[family.get()] == "strongly_correlated"
        value_label.set("Cộng thêm từ" if strong else "Giá trị từ")
        value_lo.set("1")
        value_hi.set("20" if strong else "1000")
        formula_button.configure(state="normal" if strong else "disabled")

    family_combo.bind("<<ComboboxSelected>>", change_family)

    settings = ttk.LabelFrame(frame, text="Tham số ACO và thời gian tối đa mỗi thuật toán", padding=6)
    settings.pack(fill="x", pady=4)
    fields = {}
    for col, (name, default) in enumerate((("m", "36"), ("T", "90"), ("alpha", "1"),
                                           ("beta", "2"), ("rho", "0.25"), ("seed", "7"), ("Giây", "10"))):
        ttk.Label(settings, text="Seed ACO" if name == "seed" else name).grid(row=0, column=col, padx=4)
        fields[name] = tk.StringVar(value=default)
        ttk.Entry(settings, textvariable=fields[name], width=8).grid(row=1, column=col, padx=4, sticky="ew")
        settings.columnconfigure(col, weight=1)

    actions = ttk.Frame(frame)
    actions.pack(fill="x", pady=5)
    status = tk.StringVar(value="Sẵn sàng. Chọn Backtracking, ACO hoặc So sánh.")
    ttk.Label(frame, textvariable=status, wraplength=700).pack(fill="x", pady=2)
    tabs = ttk.Notebook(frame)
    tabs.pack(fill="both", expand=True, pady=4)
    data_tab = ttk.Frame(tabs, padding=6)
    result_tab = ttk.Frame(tabs, padding=8)
    chart_tab = ttk.Frame(tabs, padding=8)
    tabs.add(data_tab, text="Danh sách món")
    tabs.add(result_tab, text="Kết quả và biểu đồ")
    tabs.add(chart_tab, text="Biểu đồ ACO")

    edit_buttons = ttk.Frame(data_tab)
    edit_buttons.pack(fill="x", pady=3)
    table_frame = ttk.Frame(data_tab)
    table_frame.pack(fill="both", expand=True)
    tree = ttk.Treeview(table_frame, columns=("name", "weight", "value"), show="headings")
    for col, title in (("name", "Tên món"), ("weight", "Trọng lượng"), ("value", "Giá trị")):
        tree.heading(col, text=title)
        tree.column(col, width=140, anchor="center")
    scroll = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    tabs.tab(result_tab, text="Kết quả")
    comparison = tk.StringVar(value="Chưa chạy thuật toán.")
    ttk.Label(result_tab, textvariable=comparison, font=("Segoe UI", 10, "bold"),
              wraplength=900).grid(row=0, column=0, sticky="ew", pady=(0, 8))
    panels = ttk.Frame(result_tab)
    panels.grid(row=1, column=0, sticky="nsew")
    result_tab.columnconfigure(0, weight=1)
    result_tab.rowconfigure(1, weight=1)
    panel_data = {}
    for col, (key, title) in enumerate((("bt", "Backtracking"), ("aco", "ACO"))):
        panels.columnconfigure(col, weight=1, uniform="results")
        panel = ttk.LabelFrame(panels, text=title, padding=8)
        panel.grid(row=0, column=col, sticky="nsew", padx=4)
        panel.columnconfigure(1, weight=1)
        panel.rowconfigure(5, weight=1)
        values = {}
        for row, label in enumerate(("Giá trị", "Trọng lượng", "Thời gian")):
            ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=3)
            values[label] = tk.StringVar(value="—")
            ttk.Label(panel, textvariable=values[label], font=("Segoe UI", 10, "bold")).grid(
                row=row, column=1, sticky="w", pady=3)
        values["status"] = tk.StringVar(value="Chưa chạy")
        ttk.Label(panel, textvariable=values["status"]).grid(row=3, column=0, columnspan=2, sticky="w", pady=3)
        ttk.Label(panel, text="Món được chọn").grid(row=4, column=0, columnspan=2, sticky="w", pady=(7, 2))
        names_frame = ttk.Frame(panel)
        names_frame.grid(row=5, column=0, columnspan=2, sticky="nsew")
        names = tk.Text(names_frame, height=4, width=20, wrap="word", state="disabled")
        bar = ttk.Scrollbar(names_frame, orient="vertical", command=names.yview)
        names.configure(yscrollcommand=bar.set)
        names.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        panel_data[key] = (values, names)
    panels.rowconfigure(0, weight=1)
    chart = tk.Canvas(chart_tab, bg="white", highlightthickness=1, highlightbackground="#ccd5df")
    chart.pack(fill="both", expand=True)
    chart_points = []

    def fill(items):
        tree.delete(*tree.get_children())
        for item in items:
            tree.insert("", "end", values=(item.name, item.weight, item.value))

    def clear_results(message="Đang tính kết quả…"):
        comparison.set(message)
        for values, names in panel_data.values():
            for label in ("Giá trị", "Trọng lượng", "Thời gian"):
                values[label].set("—")
            values["status"].set("Chưa có kết quả")
            names.configure(state="normal")
            names.delete("1.0", "end")
            names.configure(state="disabled")

    def show_result(key, items, sol):
        values, names = panel_data[key]
        values["Giá trị"].set(str(sol["value"]))
        values["Trọng lượng"].set(str(sol["weight"]))
        values["Thời gian"].set(f"{sol['ms']:.3f} ms")
        status_names = {"optimal": "Đã xác nhận tối ưu", "completed": "Đã chạy đủ vòng",
                        "timeout": "Hết thời gian", "cancelled": "Đã dừng"}
        values["status"].set(status_names[sol["status"]])
        selected = ", ".join(items[i].name for i in sol["indexes"]) or "Không chọn"
        names.configure(state="normal")
        names.insert("1.0", selected)
        names.configure(state="disabled")

    def draw():
        nonlocal chart_points
        chart_points = []
        chart.delete("all")
        w, h = max(300, chart.winfo_width()), max(180, chart.winfo_height())
        if not handlers.history:
            chart.create_text(w/2, h/2, text="Biểu đồ hội tụ ACO sẽ hiện sau khi chạy")
            return
        left, right, top, bottom = 105, w-25, 65, h-52
        low, high = min(handlers.history), max(handlers.history)
        pad = max(1, (high-low)*0.15, high*0.02)
        low, high = max(0, low-pad), high+pad
        chart.create_text(w/2, 16, text="Biểu đồ hội tụ ACO", font=("Segoe UI", 14, "bold"), fill="#20364c")
        chart.create_line(15, 39, 40, 39, fill="#16805d", width=3)
        chart.create_text(46, 39, text="Giá trị tốt nhất đã tìm được", anchor="w", fill="#254438")
        chart.create_text(right, 39, text="Di chuột lên đường để xem từng vòng", anchor="e", fill="#586a7c")
        chart.create_rectangle(left, top, right, bottom, fill="#f8fafc", outline="")
        for tick in range(6):
            y = bottom - (bottom-top)*tick/5
            value = low + (high-low)*tick/5
            chart.create_line(left, y, right, y, fill="#dce5ed", dash=(3, 3))
            chart.create_text(left-8, y, text=f"{value:,.1f}" if high-low < 10 else f"{value:,.0f}",
                              anchor="e", fill="#425466")
        count = len(handlers.history)
        for i in sorted({round((count-1)*t/5) for t in range(6)}):
            x = left + (right-left)*i/max(1, count-1)
            chart.create_line(x, top, x, bottom, fill="#e2e8f0", dash=(3, 3))
            chart.create_text(x, bottom+13, text=str(i+1), fill="#425466")
        chart.create_line(left, top, left, bottom, right, bottom, fill="#64748b", width=2)
        chart.create_text(18, (top+bottom)/2, text="Giá trị tốt nhất", angle=90, fill="#334155")
        chart.create_text((left+right)/2, h-12, text="Vòng lặp ACO", fill="#334155")
        for i, v in enumerate(handlers.history):
            x = left + (right-left)*i/max(1, count-1)
            y = bottom - (bottom-top)*(v-low)/(high-low)
            chart_points.append((x, y, i+1, v))
        if count > 1:
            chart.create_line(*(coord for point in chart_points for coord in point[:2]), fill="#16805d", width=3)
        x, y, _, _ = chart_points[-1]
        chart.create_oval(x-4, y-4, x+4, y+4, fill="#16805d", outline="white", width=1)

    def chart_hover(event):
        chart.delete("hover")
        if not chart_points:
            return
        x, y, iteration, value = min(chart_points, key=lambda p: abs(p[0]-event.x))
        chart.create_line(x, 65, x, max(65, chart.winfo_height()-52), fill="#7895ad", dash=(4, 3), tags="hover")
        chart.create_oval(x-5, y-5, x+5, y+5, fill="#16805d", outline="white", tags="hover")
        chart.create_text(chart.winfo_width()-25, 53, anchor="ne", fill="#174b3b",
                          text=f"Vòng {iteration}  ·  Giá trị {value:,}", tags="hover")

    def change_item(edit=False):
        if handlers.running:
            return
        selected = tree.selection()
        if edit and not selected:
            messagebox.showinfo("Chọn món", "Hãy chọn một món trong bảng.")
            return
        old = tree.item(selected[0], "values") if edit else ("", "", "")
        item = ItemDialog(root, "Sửa món" if edit else "Thêm món", old).result
        if item is None:
            return
        values = (item.name, item.weight, item.value)
        if edit:
            tree.item(selected[0], values=values)
        else:
            tree.insert("", "end", values=values)
        size.set(str(len(tree.get_children())))

    def remove_items():
        if not handlers.running:
            for ident in tree.selection():
                tree.delete(ident)
            size.set(str(len(tree.get_children())))

    ttk.Button(edit_buttons, text="Thêm món", command=change_item).pack(side="left", padx=3)
    ttk.Button(edit_buttons, text="Sửa món", command=lambda: change_item(True)).pack(side="left", padx=3)
    ttk.Button(edit_buttons, text="Xóa món", command=remove_items).pack(side="left", padx=3)
    tree.bind("<Double-1>", lambda event: change_item(True) if tree.identify_row(event.y) else None)

    def load_file():
        if handlers.running:
            return
        path = filedialog.askopenfilename(initialdir=str(BENCHMARK_DIR.parent),
            filetypes=[("TXT / CSV / KP", "*.txt *.csv *.in *.kp"), ("Tất cả", "*.*")])
        if path:
            try:
                items, capacity = read_problem(path)
                fill(items)
                size.set(str(len(items)))
                if capacity is None:
                    capacity = max(1, sum(x.weight for x in items) // 2)
                cap.set(str(capacity))
                status.set("Đã nạp tệp. Có thể chạy thuật toán.")
            except (OSError, ValueError) as exc:
                messagebox.showerror("Không nạp được tệp", str(exc))

    def generate():
        if handlers.running:
            return
        try:
            kind = labels[family.get()]
            n = int(size.get())
            if not 1 <= n <= 10000:
                raise ValueError("Số món cần nằm trong khoảng 1 đến 10000.")
            seed = random.SystemRandom().randrange(2**63)
            weights = (int(weight_lo.get()), int(weight_hi.get()))
            values = (int(value_lo.get()), int(value_hi.get()))
            items = generate_items(n, kind, seed, weights,
                                   values if kind == "uncorrelated" else (1, 1000),
                                   values if kind == "strongly_correlated" else (1, 20),
                                   formula.get() if kind == "strongly_correlated" else "w + r")
            capacity = max(1, sum(x.weight for x in items)//2)
            fill(items)
            size.set(str(len(items)))
            cap.set(str(capacity))
            tabs.select(data_tab)
            status.set(f"Đã tạo {n} món ngẫu nhiên. Nhấn nút thuật toán để chạy.")
        except ValueError as exc:
            messagebox.showerror("Dữ liệu chưa hợp lệ", str(exc))

    ttk.Label(controls, text="Tệp dữ liệu").grid(row=3, column=4, padx=3, sticky="e")
    ttk.Button(controls, text="Nạp tệp", command=load_file).grid(row=3, column=5, padx=3, sticky="w")
    data_dir = BENCHMARK_DIR
    try:
        records = benchmark_manifest(data_dir)
    except (OSError, ValueError, KeyError) as exc:
        records = {}
        status.set(f"Không đọc được danh mục benchmark: {exc}")
    choices = {}
    for (kind, n), record in sorted(records.items(), key=lambda pair: (pair[0][1], pair[0][0])):
        label = f"{n} món · {'Uncorrelated' if kind == 'uncorrelated' else 'Strongly correlated'} · {record['source']}"
        choices[label] = record
    selected_benchmark = tk.StringVar(value=next(iter(choices), ""))
    ttk.Label(controls, text="Benchmark chuẩn").grid(row=3, column=0, padx=3, sticky="w")
    ttk.Combobox(controls, textvariable=selected_benchmark, values=list(choices),
                 state="readonly", width=34).grid(row=3, column=1, padx=3, sticky="ew")

    def load_benchmark():
        if handlers.running:
            return
        record = choices.get(selected_benchmark.get())
        if not record:
            messagebox.showinfo("Benchmark", "Không tìm thấy danh mục benchmark.")
            return
        try:
            items, capacity = read_problem(data_dir / record["file"])
            if len(items) != record["n"]:
                raise ValueError("Số món không khớp danh mục.")
            fill(items)
            size.set(str(len(items)))
            cap.set(str(capacity))
            tabs.select(data_tab)
            status.set(f"Đã nạp {record['source']} · {record['instance_id']}. Nhấn nút chạy.")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Không nạp được benchmark", str(exc))

    ttk.Button(controls, text="Nạp benchmark", command=load_benchmark).grid(
        row=3, column=2, columnspan=2, padx=3, pady=3, sticky="w")

    def get_inputs(mode):
        items = [Item(str(a), int(b), int(c)) for a, b, c in
                 (tree.item(i, "values") for i in tree.get_children())]
        capacity = int(cap.get())
        validate_problem(items, capacity)
        p = AcoParams()
        if mode in ("aco", "both"):
            p = AcoParams(int(fields["m"].get()), int(fields["T"].get()),
                          float(fields["alpha"].get()), float(fields["beta"].get()),
                          float(fields["rho"].get()), int(fields["seed"].get()))
            p.validate()
        limit = float(fields["Giây"].get())
        if not math.isfinite(limit) or limit <= 0:
            raise ValueError("Giới hạn thời gian phải lớn hơn 0.")
        return items, capacity, p, limit

    run_buttons = []
    handlers = RunHandlers(root, get_inputs, clear_results, show_result, comparison,
                           status, draw, tabs, result_tab, run_buttons)
    for label, mode in (("Chạy Backtracking", "bt"), ("Chạy ACO", "aco"), ("So sánh", "both")):
        b = ttk.Button(actions, text=label, command=lambda m=mode: handlers.start(m))
        b.pack(side="left", padx=3)
        run_buttons.append(b)
    ttk.Button(actions, text="Dừng", command=handlers.cancel.set).pack(side="left", padx=3)

    chart.bind("<Configure>", lambda event: draw())
    chart.bind("<Motion>", chart_hover)
    chart.bind("<Leave>", lambda event: chart.delete("hover"))
    tabs.bind("<<NotebookTabChanged>>", lambda event: draw())
    root.protocol("WM_DELETE_WINDOW", handlers.close)
    generate()
    root.after(100, handlers.poll)
    root.mainloop()

