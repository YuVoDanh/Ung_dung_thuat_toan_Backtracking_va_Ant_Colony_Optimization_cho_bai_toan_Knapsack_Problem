from tkinter import ttk, messagebox, simpledialog

from models import Item, validate_problem

class ItemDialog(simpledialog.Dialog):
    def __init__(self, parent, title, initial):
        self.initial = initial
        self.result = None
        super().__init__(parent, title)

    def body(self, master):
        self.entries = []
        for row, (label, initial) in enumerate(zip(
                ("Tên món", "Trọng lượng", "Giá trị"), self.initial)):
            ttk.Label(master, text=label).grid(row=row, column=0, sticky="w", padx=6, pady=6)
            entry = ttk.Entry(master, width=28)
            entry.insert(0, str(initial))
            entry.grid(row=row, column=1, sticky="ew", padx=6, pady=6)
            self.entries.append(entry)
        return self.entries[0]

    def validate(self):
        try:
            name, weight, value = (entry.get().strip() for entry in self.entries)
            item = Item(name, int(weight), int(value))
            validate_problem([item], 1)
            self.result = item
            return True
        except ValueError:
            messagebox.showerror("Dữ liệu chưa hợp lệ",
                "Nhập tên món, trọng lượng nguyên dương và giá trị nguyên không âm.", parent=self)
            return False
