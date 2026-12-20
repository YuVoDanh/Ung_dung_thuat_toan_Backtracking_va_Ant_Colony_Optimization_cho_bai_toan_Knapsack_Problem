import queue
import threading
import time
from tkinter import messagebox

from algorithms.backtracking import solve_backtracking
from algorithms.aco import solve_aco


class RunHandlers:
    """Run algorithms off the Tk thread and deliver results on the Tk thread."""

    def __init__(self, root, get_inputs, clear_results, show_result, comparison,
                 status, draw, tabs, result_tab, run_buttons):
        self.root = root
        self.get_inputs = get_inputs
        self.clear_results = clear_results
        self.show_result = show_result
        self.comparison = comparison
        self.status = status
        self.draw = draw
        self.tabs = tabs
        self.result_tab = result_tab
        self.run_buttons = run_buttons
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.running = False
        self.history = []

    def start(self, mode):
        if self.running:
            return
        try:
            items, capacity, params, limit = self.get_inputs(mode)
        except ValueError as exc:
            messagebox.showerror("Dữ liệu chưa hợp lệ", str(exc), parent=self.root)
            return
        self.running = True
        self.cancel.clear()
        self.history = []
        for button in self.run_buttons:
            button.configure(state="disabled")
        self.status.set("Đang chạy… Có thể nhấn Dừng.")
        self.clear_results("Đang tính kết quả…")
        self.tabs.select(self.result_tab)
        self.draw()

        def worker():
            try:
                results = []
                for algorithm in (("bt", "aco") if mode == "both" else (mode,)):
                    if self.cancel.is_set():
                        break
                    start = time.perf_counter()
                    solution = (solve_backtracking(items, capacity, limit, self.cancel)
                                if algorithm == "bt" else
                                solve_aco(items, capacity, params, limit, self.cancel))
                    solution["ms"] = (time.perf_counter() - start) * 1000
                    results.append((algorithm, solution))
                self.events.put(("done", (items, results)))
            except Exception as exc:
                self.events.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            kind, payload = self.events.get_nowait()
        except queue.Empty:
            self.root.after(100, self.poll)
            return
        self.running = False
        for button in self.run_buttons:
            button.configure(state="normal")
        if kind == "error":
            self.status.set("Có lỗi")
            messagebox.showerror("Lỗi khi chạy", payload, parent=self.root)
        else:
            items, results = payload
            for algorithm, solution in results:
                self.show_result(algorithm, items, solution)
                if algorithm == "aco":
                    self.history = solution["history"]
            if len(results) == 2:
                bt, ac = results[0][1], results[1][1]
                diff = bt["value"] - ac["value"]
                if diff == 0:
                    self.comparison.set("Hai thuật toán có cùng giá trị tối ưu." if bt["optimal"]
                                        else "Hai nghiệm hiện tại có cùng giá trị. Chưa xác nhận tối ưu.")
                elif diff > 0:
                    self.comparison.set(f"Backtracking có giá trị cao hơn {diff}." +
                                        (" Đã xác nhận tối ưu." if bt["optimal"] else " Chưa xác nhận tối ưu."))
                else:
                    self.comparison.set(f"ACO có giá trị cao hơn {-diff}. Chưa xác nhận tối ưu.")
            elif results:
                self.comparison.set("Kết quả Backtracking" if results[0][0] == "bt" else "Kết quả ACO")
            else:
                self.comparison.set("Đã dừng trước khi có kết quả.")
            self.draw()
            self.status.set("Đã dừng" if self.cancel.is_set() else "Đã hoàn tất")
        self.root.after(100, self.poll)

    def close(self):
        self.cancel.set()
        self.root.destroy()

