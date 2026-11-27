"""
精确分子量计算器 - 现代化 GUI
采用响应式布局，自适应窗口大小
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import csv
import os
from typing import List, Dict

from calculator import (
    calculate_exact_mass, calculate_with_adduct,
    batch_calculate, parse_input_text,
    parse_formula, formula_to_str
)
from elements import ADDUCT_MODES


class Theme:
    """现代化配色方案 - 科学工具风格"""
    BG = "#f0f2f5"
    CARD = "#ffffff"
    PRIMARY = "#2563eb"
    PRIMARY_HOVER = "#1d4ed8"
    SUCCESS = "#059669"
    DANGER = "#dc2626"
    TEXT = "#1f2937"
    TEXT_MUTED = "#6b7280"
    BORDER = "#e5e7eb"
    HEADER_BG = "#1e40af"
    ACCENT_POS = "#0891b2"   # 正离子 - 青色
    ACCENT_NEG = "#7c3aed"   # 负离子 - 紫色
    INPUT_BG = "#fafafa"


class MWCalculatorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("精确分子量计算器")
        self.root.geometry("1200x800")
        self.root.configure(bg=Theme.BG)
        self.root.minsize(900, 600)

        # DPI 感知
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except:
            pass

        self.font_main = ("Microsoft YaHei UI", 10)
        self.font_header = ("Microsoft YaHei UI", 11, "bold")
        self.font_title = ("Microsoft YaHei UI", 16, "bold")
        self.font_mono = ("Consolas", 10)
        self.font_small = ("Microsoft YaHei UI", 9)

        self.setup_styles()
        self.create_widgets()
        self.results_data = []

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')

        style.configure("Card.TFrame", background=Theme.CARD)
        style.configure("Title.TLabel", background=Theme.BG, foreground=Theme.TEXT, font=self.font_title)
        style.configure("Header.TLabel", background=Theme.BG, foreground=Theme.TEXT, font=self.font_header)
        style.configure("Normal.TLabel", background=Theme.BG, foreground=Theme.TEXT, font=self.font_main)

        style.configure("Primary.TButton",
                       background=Theme.PRIMARY, foreground="white", font=self.font_main, padding=(16, 6))
        style.map("Primary.TButton", background=[("active", Theme.PRIMARY_HOVER)])

        style.configure("Secondary.TButton",
                       background=Theme.CARD, foreground=Theme.TEXT, font=self.font_main, padding=(12, 5))
        style.map("Secondary.TButton", background=[("active", Theme.BORDER)])

        style.configure("Custom.Treeview", background=Theme.CARD, foreground=Theme.TEXT,
                       fieldbackground=Theme.CARD, font=self.font_main, rowheight=28)
        style.configure("Custom.Treeview.Heading", background=Theme.PRIMARY, foreground="white",
                       font=self.font_header, padding=(5, 6))
        style.map("Custom.Treeview.Heading", background=[("active", Theme.PRIMARY_HOVER)])

        style.configure("Custom.TNotebook", background=Theme.BG, tabmargins=[2, 5, 2, 0])
        style.configure("Custom.TNotebook.Tab", font=self.font_main, padding=(14, 7),
                       background=Theme.CARD, foreground=Theme.TEXT_MUTED)
        style.map("Custom.TNotebook.Tab",
                  background=[("selected", Theme.PRIMARY)],
                  foreground=[("selected", "white")],
                  expand=[("selected", [1, 1, 1, 0])])

    def create_widgets(self):
        # 主框架 - 使用 grid 实现响应式
        main = tk.Frame(self.root, bg=Theme.BG)
        main.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=2)
        main.rowconfigure(1, weight=1)

        # 标题栏
        header = tk.Frame(main, bg=Theme.HEADER_BG, height=56)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        header.pack_propagate(False)
        header.columnconfigure(0, weight=1)

        tk.Label(header, text="精确分子量计算器", bg=Theme.HEADER_BG, fg="white",
                font=self.font_title).pack(side=tk.LEFT, padx=16, pady=8)
        tk.Label(header, text="支持多种加合离子模式 | 批量计算 | 同位素标记",
                bg=Theme.HEADER_BG, fg="#93c5fd", font=self.font_small).pack(side=tk.LEFT, padx=4, pady=8)

        # 左侧面板
        left = self.create_left_panel(main)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 10))

        # 右侧面板
        right = self.create_right_panel(main)
        right.grid(row=1, column=1, sticky="nsew")

    def create_left_panel(self, parent) -> tk.Frame:
        panel = tk.Frame(parent, bg=Theme.BG)
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=1)  # 加合离子区域可扩展

        # === 输入区域 ===
        input_card = tk.Frame(panel, bg=Theme.CARD, highlightbackground=Theme.BORDER,
                              highlightthickness=1, bd=0)
        input_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        input_card.columnconfigure(0, weight=1)

        # 标题栏 + 按钮
        input_header = tk.Frame(input_card, bg=Theme.PRIMARY, height=40)
        input_header.pack(fill=tk.X)
        input_header.pack_propagate(False)

        tk.Label(input_header, text="分子式输入", bg=Theme.PRIMARY, fg="white",
                font=self.font_header).pack(side=tk.LEFT, padx=12, pady=6)

        # 操作按钮组
        btn_frame = tk.Frame(input_header, bg=Theme.PRIMARY)
        btn_frame.pack(side=tk.RIGHT, padx=8, pady=4)

        for text, cmd, bg in [("计算", self.calculate, "#1e3a8a"),
                              ("清空", self.clear_results, "#3b82f6"),
                              ("导出", self.export_csv, "#3b82f6")]:
            tk.Button(btn_frame, text=text, command=cmd, bg=bg, fg="white",
                     font=self.font_small, relief=tk.FLAT, padx=14, pady=2,
                     cursor="hand2", activebackground="#60a5fa").pack(side=tk.LEFT, padx=3)

        # Notebook
        self.input_notebook = ttk.Notebook(input_card, style="Custom.TNotebook")
        self.input_notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 单分子式
        self.tab_single = tk.Frame(self.input_notebook, bg=Theme.CARD)
        self.input_notebook.add(self.tab_single, text="单分子式")
        tk.Label(self.tab_single, text="分子式:", bg=Theme.CARD, font=self.font_main).pack(anchor=tk.W, pady=(4, 2))
        self.single_formula = tk.Entry(self.tab_single, font=self.font_mono, relief=tk.SOLID, bd=1,
                                      bg=Theme.INPUT_BG)
        self.single_formula.pack(fill=tk.X, pady=(0, 6))
        self.single_formula.insert(0, "C6H12O6")
        tk.Label(self.tab_single,
                text="示例: C6H12O6, C8H10N4O2, (CH3)2SO4\n"
                     "同位素: 13C6H12O6, D7C33H58NO3, H2(18O), 6Li2CO3, 57Fe2O3\n"
                     "支持: D/T, 13C, 15N, 18O, 33/34S, 37Cl, 29/30Si, 44Ca, 56/57Fe, 63/65Cu, 64/66Zn, 6/7Li, 10/11B",
                bg=Theme.CARD, fg=Theme.TEXT_MUTED, font=("Microsoft YaHei UI", 8), justify=tk.LEFT).pack(anchor=tk.W)

        # 批量粘贴
        self.tab_batch = tk.Frame(self.input_notebook, bg=Theme.CARD)
        self.input_notebook.add(self.tab_batch, text="批量粘贴")
        tk.Label(self.tab_batch, text="每行一个分子式（可包含名称）:",
                bg=Theme.CARD, font=self.font_main).pack(anchor=tk.W, pady=(4, 2))
        self.batch_text = scrolledtext.ScrolledText(self.tab_batch, height=6, font=self.font_mono,
                                                   relief=tk.SOLID, bd=1, bg=Theme.INPUT_BG)
        self.batch_text.pack(fill=tk.BOTH, expand=True)
        self.batch_text.insert(tk.END, "# 示例:\nC6H12O6\nC8H10N4O2\nC27H46O\n")

        # 文件导入
        self.tab_file = tk.Frame(self.input_notebook, bg=Theme.CARD)
        self.input_notebook.add(self.tab_file, text="文件导入")
        tk.Label(self.tab_file, text="支持 CSV/TXT 文件", bg=Theme.CARD, font=self.font_main).pack(anchor=tk.W, pady=(4, 8))
        file_row = tk.Frame(self.tab_file, bg=Theme.CARD)
        file_row.pack(fill=tk.X, pady=4)
        self.file_path_var = tk.StringVar()
        tk.Entry(file_row, textvariable=self.file_path_var, state="readonly", font=self.font_mono,
                relief=tk.SOLID, bd=1).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        ttk.Button(file_row, text="选择文件", command=self.load_file, style="Secondary.TButton").pack(side=tk.RIGHT)
        tk.Label(self.tab_file, text="CSV 支持 formula/name 列，TXT 每行一个分子式",
                bg=Theme.CARD, fg=Theme.TEXT_MUTED, font=("Microsoft YaHei UI", 8)).pack(anchor=tk.W, pady=8)

        # === 加合离子区域（可扩展）===
        adduct_card = tk.Frame(panel, bg=Theme.CARD, highlightbackground=Theme.BORDER,
                               highlightthickness=1, bd=0)
        adduct_card.grid(row=1, column=0, sticky="nsew")
        adduct_card.columnconfigure(0, weight=1)
        adduct_card.rowconfigure(1, weight=1)

        adduct_header = tk.Frame(adduct_card, bg=Theme.SUCCESS, height=36)
        adduct_header.grid(row=0, column=0, sticky="ew")
        adduct_header.pack_propagate(False)
        tk.Label(adduct_header, text="加合离子模式", bg=Theme.SUCCESS, fg="white",
                font=self.font_header).pack(side=tk.LEFT, padx=12, pady=6)

        # 内容区域 - 直接放 Frame，不用 Canvas，让 tkinter 自动处理滚动
        content = tk.Frame(adduct_card, bg=Theme.CARD)
        content.grid(row=1, column=0, sticky="nsew", padx=10, pady=8)

        # 自定义加合（最上方）
        tk.Label(content, text="自定义加合:", bg=Theme.CARD, font=self.font_header,
                fg=Theme.TEXT_MUTED).pack(anchor=tk.W, pady=(0, 4))
        self.custom_adduct_var = tk.StringVar()
        tk.Entry(content, textvariable=self.custom_adduct_var, font=self.font_mono,
                relief=tk.SOLID, bd=1, bg=Theme.INPUT_BG).pack(fill=tk.X, pady=(0, 2))
        tk.Label(content, text="格式: [M], [2M+H]+, [M+Na]+, [3M-H]- 等",
                bg=Theme.CARD, fg=Theme.TEXT_MUTED, font=("Microsoft YaHei UI", 8)).pack(anchor=tk.W)
        tk.Frame(content, bg=Theme.BORDER, height=1).pack(fill=tk.X, pady=8)

        # 正离子模式
        pos_frame = tk.Frame(content, bg=Theme.CARD)
        pos_frame.pack(fill=tk.X, pady=(0, 8))
        tk.Label(pos_frame, text="正离子模式:", bg=Theme.CARD, font=self.font_header,
                fg=Theme.ACCENT_POS).pack(anchor=tk.W)

        self.pos_vars = {}
        pos_modes = [k for k, v in ADDUCT_MODES.items() if v[1] >= 0]  # 包含 [M](电荷0) 和正离子

        pos_grid = tk.Frame(pos_frame, bg=Theme.CARD)
        pos_grid.pack(fill=tk.X, pady=4)

        for i, mode in enumerate(pos_modes):
            var = tk.BooleanVar(value=(mode == "[M]"))  # 默认勾选 [M]
            self.pos_vars[mode] = var
            text = f"{mode} ({ADDUCT_MODES[mode][2]})"
            cb = tk.Checkbutton(pos_grid, text=text, variable=var, bg=Theme.CARD,
                               font=("Microsoft YaHei UI", 9), selectcolor=Theme.CARD)
            cb.grid(row=i // 3, column=i % 3, sticky=tk.W, padx=4, pady=2)

        # 负离子模式
        neg_frame = tk.Frame(content, bg=Theme.CARD)
        neg_frame.pack(fill=tk.X)
        tk.Label(neg_frame, text="负离子模式:", bg=Theme.CARD, font=self.font_header,
                fg=Theme.ACCENT_NEG).pack(anchor=tk.W)

        self.neg_vars = {}
        neg_modes = [k for k, v in ADDUCT_MODES.items() if v[1] < 0]

        neg_grid = tk.Frame(neg_frame, bg=Theme.CARD)
        neg_grid.pack(fill=tk.X, pady=4)

        for i, mode in enumerate(neg_modes):
            var = tk.BooleanVar(value=False)
            self.neg_vars[mode] = var
            text = f"{mode} ({ADDUCT_MODES[mode][2]})"
            cb = tk.Checkbutton(neg_grid, text=text, variable=var, bg=Theme.CARD,
                               font=("Microsoft YaHei UI", 9), selectcolor=Theme.CARD)
            cb.grid(row=i // 3, column=i % 3, sticky=tk.W, padx=4, pady=2)

        return panel

    def create_right_panel(self, parent) -> tk.Frame:
        panel = tk.Frame(parent, bg=Theme.BG)
        panel.rowconfigure(0, weight=1)
        panel.columnconfigure(0, weight=1)

        result_card = tk.Frame(panel, bg=Theme.CARD, highlightbackground=Theme.BORDER,
                               highlightthickness=1, bd=0)
        result_card.grid(row=0, column=0, rowspan=2, sticky="nsew")
        result_card.rowconfigure(1, weight=1)
        result_card.columnconfigure(0, weight=1)

        result_header = tk.Frame(result_card, bg=Theme.PRIMARY, height=36)
        result_header.pack(fill=tk.X)
        result_header.pack_propagate(False)
        tk.Label(result_header, text="计算结果", bg=Theme.PRIMARY, fg="white",
                font=self.font_header).pack(side=tk.LEFT, padx=12, pady=6)

        columns = ("formula", "adduct", "charge", "base_mass", "mz")
        self.tree = ttk.Treeview(result_card, columns=columns, show="headings",
                                style="Custom.Treeview", height=20)

        col_config = {
            "formula": ("分子式", 180),
            "adduct": ("加合模式", 130),
            "charge": ("电荷", 60),
            "base_mass": ("精确质量 (Da)", 150),
            "mz": ("m/z", 150),
        }
        for col, (heading, width) in col_config.items():
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor=tk.CENTER)

        vsb = ttk.Scrollbar(result_card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        vsb.pack(side=tk.RIGHT, fill=tk.Y, pady=10)

        # 底部状态栏 + 店铺水印
        status_frame = tk.Frame(panel, bg=Theme.CARD)
        status_frame.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        status_frame.columnconfigure(0, weight=1)

        self.status_var = tk.StringVar(value="就绪")
        tk.Label(status_frame, textvariable=self.status_var, bg=Theme.CARD, fg=Theme.TEXT_MUTED,
                font=self.font_small, anchor=tk.W, padx=10, pady=6).grid(row=0, column=0, sticky="w")

        return panel

    def get_selected_adducts(self) -> List[str]:
        selected = []
        for mode, var in {**self.pos_vars, **self.neg_vars}.items():
            if var.get():
                selected.append(mode)
        custom = self.custom_adduct_var.get().strip()
        if custom:
            selected.append(custom)
        return selected

    def get_input_formulas(self) -> List[str]:
        tab_idx = self.input_notebook.index("current")
        if tab_idx == 0:
            formula = self.single_formula.get().strip()
            return [formula] if formula else []
        elif tab_idx == 1:
            text = self.batch_text.get("1.0", tk.END)
            return parse_input_text(text)
        else:
            return self.file_formulas if hasattr(self, 'file_formulas') else []

    def load_file(self):
        filepath = filedialog.askopenfilename(
            title="选择分子式文件",
            filetypes=[("CSV files", "*.csv"), ("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not filepath:
            return
        self.file_path_var.set(filepath)
        self.file_formulas = []
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                if filepath.endswith('.csv'):
                    reader = csv.DictReader(f)
                    for row in reader:
                        if 'formula' in row:
                            self.file_formulas.append(row['formula'].strip())
                        else:
                            self.file_formulas.append(list(row.values())[0].strip())
                else:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            self.file_formulas.append(line)
            self.status_var.set(f"已加载 {len(self.file_formulas)} 个分子式")
            messagebox.showinfo("成功", f"已加载 {len(self.file_formulas)} 个分子式")
        except Exception as e:
            messagebox.showerror("错误", f"读取文件失败: {str(e)}")

    def calculate(self):
        formulas = self.get_input_formulas()
        if not formulas:
            messagebox.showwarning("提示", "请输入分子式")
            return
        adducts = self.get_selected_adducts()
        if not adducts:
            messagebox.showwarning("提示", "请选择至少一种加合离子模式")
            return

        for item in self.tree.get_children():
            self.tree.delete(item)
        self.results_data = []

        success_count = 0
        error_count = 0

        for formula in formulas:
            try:
                counts = parse_formula(formula)
                standardized = formula_to_str(counts)
                for adduct in adducts:
                    try:
                        result = calculate_with_adduct(standardized, adduct)
                        self.tree.insert("", tk.END, values=(
                            result['formula'],
                            result['adduct'],
                            f"{result['charge']:+d}" if result['charge'] != 0 else "0",
                            f"{result['base_mass']:.6f}",
                            f"{result['mz']:.6f}"
                        ))
                        self.results_data.append(result)
                        success_count += 1
                    except Exception as e:
                        self.tree.insert("", tk.END, values=(formula, adduct, "-", "-", f"错误: {str(e)}"))
                        error_count += 1
            except Exception as e:
                self.tree.insert("", tk.END, values=(formula, "-", "-", "-", f"错误: {str(e)}"))
                error_count += 1

        self.status_var.set(f"计算完成: {success_count} 成功, {error_count} 失败")

    def clear_results(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.results_data = []
        self.status_var.set("已清空结果")

    def export_csv(self):
        if not self.results_data:
            messagebox.showwarning("提示", "没有可导出的结果")
            return
        filepath = filedialog.asksaveasfilename(
            title="保存结果", defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not filepath:
            return
        try:
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(["分子式", "加合模式", "加合名称", "电荷", "精确质量(Da)", "m/z", "加合物"])
                for r in self.results_data:
                    writer.writerow([
                        r['formula'], r['adduct'], r.get('adduct_name', ''),
                        r['charge'], f"{r['base_mass']:.6f}", f"{r['mz']:.6f}",
                        r.get('adduct_formula', '')
                    ])
            self.status_var.set(f"已导出到: {os.path.basename(filepath)}")
            messagebox.showinfo("成功", f"结果已保存到:\n{filepath}")
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {str(e)}")


def main():
    root = tk.Tk()
    app = MWCalculatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
